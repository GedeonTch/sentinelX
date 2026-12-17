# SentinelX — Suivi opérationnel de l'implémentation

**Fichier portable — utilisable par tout agent : Kiro, Arena, Claude, ou autre.**
**Référence pour les décisions et spécifications : `docs/MASTER-REFERENCE.md`.**
**Référence pour T23-B et T21 en détail : `ARENA.md` révision 13 (téléchargements propriétaire).**

---

## Règles de travail des agents

Ces règles s'appliquent à tout agent lisant ou modifiant ce fichier.

1. **Vérifier le dépôt avant de modifier un statut.** `git log`, `git show --stat`, grep sur les sources, exécution des tests. Un rapport d'agent précédent n'est pas une preuve.
2. **`[x]` uniquement quand les critères d'acceptation sont satisfaits et les preuves vérifiées.** Pas seulement "le code existe" ou "les tests passent".
3. **`[-]` pour une tâche en cours.** Préciser ce qui est terminé et ce qui reste.
4. **Conserver les tâches différées, refusées ou annulées.** Ajouter une note avec justification. Ne jamais supprimer silencieusement.
5. **Distinguer : réserve acceptée ≠ défaut connu ≠ tâche terminée.** Une réserve acceptée est documentée mais ne bloque pas la clôture du ticket.
6. **Ne pas considérer un ancien rapport d'agent comme preuve suffisante.**
7. **Ne pas modifier les décisions approuvées** (§5 du MASTER-REFERENCE.md). Ces changements requièrent l'autorisation explicite du propriétaire.
8. **Proof line obligatoire pour chaque sous-tâche `[x]`.** Format : `Proof: ✓ <résultat observé>`.

### Ce que les agents NE peuvent PAS décider seuls

- Modifier le périmètre V1
- Changer l'architecture ou le pipeline
- Modifier une décision déjà approuvée
- Changer l'ordre officiel de la feuille de route
- Ajouter, supprimer, annuler ou différer une tâche
- Considérer une proposition technique comme une décision validée

---

## Format des tâches

```markdown
### TICKET-ID — Titre court

**Objectif :** Une phrase.
**Branche :** `nom-branche`
**Base commit :** `xxxxxxx`
**Fichiers :** `fichier1.py`, `fichier2.py`
**Statut :** [ ] Non commencé / [-] En cours / [x] Terminé (commit `xxxxxxx`)

#### Phase N — Description

- [ ] Sous-tâche
  - Proof: ce qu'il faut vérifier
- [x] Sous-tâche terminée
  - Proof: ✓ résultat observé
```

---

## État général du projet (branche `a4-arena`)

```
HEAD    : 6af1f72  (origin/a4-arena ; réconciliation documentaire 2026-11-21)
Tests   : dernières mesures par suite : manager 73, présentation 47, notifications 16,
          persistance 9, monitor 35, tcp_scan 133, baseline_reliability 77 passed
          (suite complète du dépôt non réexécutée depuis 2026-11-15)
Workspace : propre et synchronisé avant cette mission ; les changements documentaires
          de la centralisation sont laissés non commités pour revue propriétaire
SMB-01 : intégré et poussé (`6274446`) ; SMB-02 clôturé ; SMB-03 (`1641eec`),
         SMB-04 (`ed646fc`) et SMB-05 (`ac2d6bd`) commités et poussés
Nettoyage : `.vscode/settings.json` (préférence personnelle) supprimé du dépôt
         dans `6af1f72` (poussé)
```

---

## Tâches terminées

---

### D3 — Gel du tuple OpenCode Desktop 2.5.1

**Objectif :** Enregistrer les décisions propriétaire et geler le tuple D3 sur OpenCode Desktop 2.5.1, fondé sur les preuves P0 du rapport de revalidation.
**Branche :** `sxag/migration-2026-12-11`
**Document :** `agent-exchange/ecc-core-editor-adapters/D3-DESKTOP-FREEZE-2.5.1.md`
**Statut :** `[x]` GELÉE — décision propriétaire 2026-12-14

- [x] `runtime_id = opencode-desktop-2.5.1` gelé
  - Proof: ✓ décision propriétaire 2026-12-14 ; dpkg 2.5.1, service.json 2.5.1, crashpad 2.5.1, CLI `--version` → v2.5.1 (`PROVEN`)
- [x] `adapter_id = opencode-desktop` gelé
  - Proof: ✓ décision propriétaire 2026-12-14
- [x] Périmètre D3 retenu : Linux, architecture OpenCode Desktop/Electron, backend Desktop actif, permissions effectivement mesurées sur cette version
  - Proof: ✓ rapport P0 `.agents/tasks/lot5-p0-tuple-revalidation-2.5.1.md` — V-01, V-02, V-03, V-04 PASS
- [x] V-05 (`agents{}.source` NOT SUPPORTED) : FAIL circonscrit, conservé tel quel — ne bloque pas D3
  - Proof: ✓ schéma `Config.AgentEncoded`, `additionalProperties: false` ; `source` absente ; rapport P0 §V-05
- [x] Points reportés en Lot 5 P1 documentés explicitement
  - Proof: ✓ `D3-DESKTOP-FREEZE-2.5.1.md` §4 : `instructions[]`, alternative à `source`, troncature `python-sentinelx.md`
- [x] `activation_authorization_ref` : `null` — aucune activation du pilote ou en production
  - Proof: ✓ décision propriétaire 2026-12-14

**Tuple D3 gelé :**
- OS : Linux Mint 22.1 (Xia), Ubuntu 24.04 noble, kernel 7.0.0-43-generic, x86_64
- Runtime : OpenCode Desktop 2.5.1
- Interface : Electron 44.9.1, x86_64 ; backend service 2.5.1 sur 127.0.0.1:49374
- Permissions : agent `build` 7 règles (identiques à 2.4.5) ; surcharge session browser OBSERVED ; 0 approbation durable PROVEN

**Points reportés en Lot 5 P1 :**
- Mécanisme de chargement des composants Core via `instructions[]` et `.opencode/agents/`
- Alternative à `agents{}.source` (tester `system: string` ou fichiers proxy)
- Portée et éventuelle troncature de `instructions[]` pour `python-sentinelx.md`

---

### SM-MVP-01 — Shared Memory MVP (memoire partagee entre agents)

**Objectif :** Fournir un mecanisme de handoff structure, immutable et verifiable entre agents, sans daemon ni dependance externe.
**Branche source :** `sxag/shared-memory-mvp-01` | **Branche integration :** `sxag/migration-2026-12-11`
**Commits :** `7c186b2` (MVP initial), `f950808` (C1-C3), `6e719a2` (verrou de remplacement)
**Statut :** `[x]` ACCEPTED — decision proprietaire 2026-12-13

- [x] Module `sxag/memory/handoff.py` : `write_handoff`, `read_handoff`, `list_handoffs`
  - Proof: commit `7c186b2`, 92 tests `test_sxag_memory_handoff.py` passed
- [x] Module `sxag/memory/validator.py` : validation stricte, confinement chemins, hash SHA-256, detection secrets
  - Proof: commit `7c186b2`, tests CA-01 a CA-11 couverts
- [x] Fichiers `sxag/memory/__init__.py`, `schema-v1.toml`
  - Proof: commit `7c186b2`, schema v1 declare
- [x] Corrections post-revue C1-C3 (root par defaut, successeur unique, tests multi-process)
  - Proof: commit `f950808`
- [x] Verrou de remplacement par handoff (O_CREAT | O_EXCL | O_NOFOLLOW)
  - Proof: commit `6e719a2`
- [x] Revue independante Kiro : PASS WITH RESERVATIONS
  - Proof: rapport de revue dans la conversation proprietaire, 2026-12-13
- [x] Integre dans `sxag/migration-2026-12-11` : commit de merge `d148ac1`
  - Proof: origin/sxag/migration-2026-12-11 = d148ac17dcf86a5844c298389bed732c31f3c693

---

### SM-CP-01 — Operational Checkpoints (checkpoints d agents)

**Objectif :** Convention de checkpoint au-dessus du schema v1 pour permettre la continuite et la passation entre agents.
**Branche source :** `sxag/shared-memory-checkpoints` (fast-forwarde vers R3)
**Branche integration :** `sxag/migration-2026-12-11`
**Commits :** `07c5566` (SM-CP-01 initial, 07c556641e9ea539757c41a1f0fbe1c1d647974c), `9f78a5b` (correctif R3, 9f78a5b2faa891591925a37e586c06e98723601d)
**Statut :** `[x]` ACCEPTED WITH RESERVATIONS — decision proprietaire 2026-12-13

- [x] Module `sxag/memory/checkpoint.py` : write_checkpoint, write_handover, latest_checkpoint, list_checkpoints, read_checkpoint, resume_brief
  - Proof: commit `07c5566`, 28 tests `test_sxag_memory_checkpoints.py` passed
- [x] Stages START, STEP, RISK, HANDOVER, END ; chaine via supersedes ; preservation declaratif
  - Proof: tests CP-01 a CP-11 passent
- [x] AGENTS.md mis a jour : protocole de checkpoint obligatoire pour tout agent
  - Proof: commit `07c5566`, test test_cp11_agents_md_documents_checkpointing PASS
- [x] Correctif R3 : verrou de creation initiale par project_id + task_ref pour START concurrent
  - Proof: commit `9f78a5b`, 8 tests `test_sxag_memory_checkpoint_concurrency.py` passed ; 5 passes de courses 8 threads / 8 processus : exactement 1 START, 7 refus checkpoint.start_conflict
- [x] Revue independante Kiro SM-CP-01 : PASS WITH RESERVATIONS
  - Proof: rapport de revue dans la conversation proprietaire, 2026-12-13
- [x] Contre-revue independante Kiro R3 : PASS WITH RESERVATIONS
  - Proof: rapport de contre-revue dans la conversation proprietaire, 2026-12-13
- [x] Non-regression SM-MVP-01 maintenue apres R3
  - Proof: 128 passed (92 handoff + 28 checkpoints + 8 concurrence) sur worktree sxag/migration-2026-12-11 post-merge
- [x] Fast-forward sxag/shared-memory-checkpoints vers 9f78a5b pousse
  - Proof: origin/sxag/shared-memory-checkpoints = 9f78a5b2faa891591925a37e586c06e98723601d
- [x] Integre dans sxag/migration-2026-12-11 : commit de merge d148ac1
  - Proof: origin/sxag/migration-2026-12-11 = d148ac17dcf86a5844c298389bed732c31f3c693

**Reserves acceptees (ne bloquent pas la cloture) :**
- R1 : END non terminal -- write_checkpoint(stage=END) reussit apres un END sans erreur.
- R2 : stage et state restent independants -- stage=END sans state=CLOSED est accepte.
- R3-RES-1 : si os.unlink du verrou echoue dans finally apres ecriture reussie, io.lock_release_failed ; checkpoint ecrit mais verrou residuel (recuperation manuelle documentee dans README).
- R3-RES-2 : coordination limitee aux processus partageant le meme memory_root ; deux worktrees avec chemins differents ne sont pas coordonnes.
- R4 : resume_brief ne produit pas d avertissement pour preservation=committed-and-pushed (contrairement a committed).

**Attribution :** commits portent les trailers Generated with Codebuff et Co-Authored-By: Codebuff. Identite de modele non prouvee independamment.

---

### SM-MVP-02 — Shared Memory : fermeture explicite des handoffs (close_handoff)

**Objectif :** Ajouter `close_handoff()` pour fermer un handoff ouvert de facon explicite et immutable, sans modifier son contenu historique.
**Branche source :** `sxag/shared-memory-mvp-02`
**Base commit :** `75f1ae5` (HEAD de `sxag/migration-2026-12-11`)
**Commit correctif :** `6066870a908500bbdb630abbc1d775662a833a5f`
**Commit documentaire :** `0133f692fc688bb5146d6c9c8060763f7a2b12d2`
**Statut :** `[x]` ACCEPTED — decision proprietaire 2026-12-14 ; integre dans `sxag/migration-2026-12-11` via fast-forward

#### Livraisons

- [x] `close_handoff()` dans `sxag/memory/handoff.py` : fermeture immuable par nouveau handoff state=CLOSED + supersedes ; delegue entierement a `write_handoff()` pour le verrou et la validite
  - Proof: ✓ implementee dans `sxag/memory/handoff.py`, 29 tests dedies dans `test_sxag_memory_handoff_close.py` passed
- [x] Validation de la raison : obligatoire, non vide, max 4000 chars, une seule ligne ; codes `close.empty_reason`, `close.reason_too_long`, `close.multiline_reason`
  - Proof: ✓ tests CM-04, CM-05, CM-06 passed
- [x] Refus des checkpoints CP/ : `close.checkpoint_refused` si task_ref commence par "CP/"
  - Proof: ✓ tests CM-10 passed ; checkpoint.py non modifie
- [x] Export dans `sxag/memory/__init__.py` et `__all__`
  - Proof: ✓ `test_nr_close_handoff_exported_from_package` passed
- [x] Tests SM-MVP-02 : 29 tests dedies dans `tests/test_sxag_memory_handoff_close.py` couvrant CM-01 a CM-15 + non-regression
  - Proof: ✓ 29 passed
- [x] CM-11 corrige : assertion narrowed to `HandoffNotFoundError` uniquement + verification integrite byte-pour-byte du handoff original
  - Proof: ✓ `test_cm11_cross_project_closure_refused` utilise `pytest.raises(HandoffNotFoundError)` ; handoff original intact verifie
- [x] CM-15 : refus de fermeture d une cible deja CLOSED ; code `close.target_not_open` ; aucun successeur cree
  - Proof: ✓ `test_cm15_already_closed_target_refused` passed : exception levee, aucun fichier cree, document original intact
- [x] README Shared Memory (`sxag/memory/README.md`) mis a jour : role, exemple, difference handoff/checkpoint, immutabilite, include_superseded, erreurs possibles + `close.target_not_open`
  - Proof: ✓ section "Fermeture explicite des handoffs (SM-MVP-02)" presente ; erreur `close.target_not_open` documentee
- [x] Non-regression SM-MVP-01 et SM-CP-01 maintenue
  - Proof: ✓ 157 passed (92 handoff + 28 checkpoints + 8 concurrence + 29 close), 0 failed — suite complete Shared Memory

#### Invariants verifies

- schema-v1.toml inchange
- Aucun handoff historique modifie ou supprime
- Pas de second successeur (delegue a write_handoff)
- Concurrence geree par le verrou de remplacement existant
- Isolation projet preservee
- Aucune modification de checkpoint.py

---

### T23-B — Extension des détections Sentinel

**Objectif :** 5 nouveaux types d'événements sans Finding, correction de `new_host` et `new_port`.
**Branche :** `a4-arena` | **Commit :** `3657498` | **Auteur :** Arena Code
**Statut :** `[x]` Terminé

- [x] Implémentation conforme à la spec ARENA.md révision 12 (B1/B2/B3)
  - Proof: ✓ commit `3657498`, push `origin/a4-arena`, revue Kiro (verdict : conforme avec réserves)
- [x] Tests : 1960 existants + nouveaux T23-B passent
  - Proof: ✓ 2024–2026 passed après commit (2 flaky lifecycle sous forte charge, passent en isolation)

**Réserves acceptées (ne bloquent pas la clôture) :**
- `host_ports_initialized` utilise `state="whitelisted"` pour contourner le quota — solution propre reportée à un ticket futur
- `_classify_host` ne vérifie pas le champ `dev` explicitement — amélioration secondaire différée

---

### T21 — `findings list` groupé par machine

**Objectif :** Affichage terminal groupé par IP avec blocs Security Findings / Inventory Observations.
**Branche :** `a4-arena` | **Commit :** `5e2be6b` | **Auteur :** Arena Code
**Statut :** `[x]` Terminé

- [x] `_render_grouped_findings` : groupement par `target_ip`, séparateur Rich, blocs Security/Inventory
  - Proof: ✓ commit `5e2be6b` présent dans l'historique (`git log --oneline | grep "5e2be6b"`)
- [x] `device_fingerprint` dans Inventory Observations uniquement, jamais dans Security Findings
  - Proof: ✓ commit message et tests `test_cli.py` section T21
- [x] Déviation critère 7 acceptée par le propriétaire (2026-11-08)
  - Proof: ✓ décision enregistrée dans ARENA.md §8.5 et MASTER-REFERENCE.md §5

---

### T23-A — Monitor UX plain-log + progress line

**Commits :** `d5459d3`, `a4ee6a6`, `016df75` | **Statut :** `[x]` Terminé
- Proof: ✓ git show --stat sur les 3 commits

---

### T26 — WHOIS/RDAP structuré

**Commits :** `ec1d6a2`, `8288cee` | **Statut :** `[x]` Terminé
- Proof: ✓ python-whois 0.9.6, RDAP structuré, git show --stat

---

### T22 — Credentials (périmètre V1 : FTP, SNMP, SSH-password, SMB)

**Statut :** `[x]` Implémenté dans le périmètre V1 approuvé

- [x] FTP : `_check_ftp_defaults` via `ftplib` (pré-existant)
  - Proof: ✓ présent dans `default_creds.py`, `test_default_creds.py`
- [x] SNMP : `_check_snmp_defaults` via SNMPv1 GET raw (pré-existant)
  - Proof: ✓ présent dans `default_creds.py`, `test_default_creds.py`
- [x] SSH (password only) : `_ssh_session` via `paramiko`
  - Proof: ✓ commit `fafd5ff`, `test_ssh_creds.py` (893 lignes), paramiko 5.1.0 installé
- [x] SMB : session auth via `smbprotocol`
  - Proof: ✓ commit `6ad9a86`, `test_smb_creds.py` (624 lignes), smbprotocol 1.17.0 installé

**Note :** tests SSH nécessitent `umask 022` (umask système `002` cause 4 échecs trust store). Comportement rapporté par Kiro, pas validé par tiers indépendant.

**Validation critère par critère non effectuée** — voir MASTER-REFERENCE.md §6.2.

---

### D1–D4 — Event persistence reliable

**Commit :** `d2aa8a2` | **Statut :** `[x]` Terminé
- Proof: ✓ git show --stat

---

### B1–B7/C1 — Baseline learning/relearn reliable

**Commits :** `c80acf6`, `4bc4d5a`, `1ee02c9` | **Statut :** `[x]` Terminé
- Proof: ✓ git show --stat

---

### T19 — SMB enrichment (writable/users/policy)

**Commit :** `9a5dbbf` | **Statut :** `[x]` Terminé
- Proof: ✓ git show --stat

---

### T18 — OS device_fingerprint → CVE matching

**Commit :** `545708d` | **Statut :** `[x]` Terminé
- Proof: ✓ git show --stat

---

### T14 — Migration smb_enum → enum4linux-ng

**Commit :** `e6ff855` | **Statut :** `[x]` Terminé
- Proof: ✓ git show --stat

---

### P2-3 + T12 — CLI standalone + suggestions contextuelles

**Commit :** `3a5ef3a` | **Statut :** `[x]` Terminé
- Proof: ✓ git show --stat

---

### T17 — README `netlab findings rescan`

**Commit :** `1bcb25e` | **Statut :** `[x]` Terminé
- Proof: ✓ git show --stat

---

### T16 — KB lookup CVE-specific

**Commit :** `97f644b` | **Statut :** `[x]` Terminé
- Proof: ✓ git show --stat

---

## Tâche en cours

---

### CONFIDENCE-CLI — Colonne Confidence dans les tables de findings

**Objectif :** Afficher `Finding.confidence` (CONFIRMED / PROBABLE / POSSIBLE) dans les deux tables de findings de `cli.py`.
**Branche :** `a4-arena` | **Base commit :** `3657498` | **Auteur :** Kiro
**Fichiers :** `cli.py`, `tests/test_cli.py`
**Statut :** `[-]` Commit `85870ac` et push prouvés (présent dans `origin/a4-arena`) ; clôture soumise à revue Kiro (non tracée)

#### Phase 1 — Implémentation `cli.py`

- [x] Colonne `Confidence` après `Severity` dans `_render_findings_table`
  - Proof: ✓ `cli.py` ligne ~1896 : `table.add_column("Confidence")` présent, `f.confidence.name` dans le tuple ligne (`grep -n "Confidence" cli.py`)
- [x] Colonne `Confidence` après `Severity` dans `_render_security_block`
  - Proof: ✓ `cli.py` ligne ~1997 : même ajout (`grep -n "Confidence" cli.py`)

#### Phase 1 — Tests `tests/test_cli.py`

- [x] 4 assertions ID mises à jour avec `[:7]` (Rich tronque l'ID à 7 chars + `…` à 80 col quand la table s'élargit)
  - Proof: ✓ `grep -n "\\[:7\\]" tests/test_cli.py` retourne 4 occurrences
- [x] `test_security_block_shows_confidence_column` ajouté
  - Proof: ✓ présent dans `tests/test_cli.py` ligne ~1072
- [x] `test_flat_findings_table_shows_confidence_column` ajouté
  - Proof: ✓ présent dans `tests/test_cli.py` ligne ~1082
- [x] Suite ciblée : 14/14 passed (`TestFindingsList` + `TestFindingsListGroupedByMachine`)
  - Proof: ✓ pytest, branche a4-arena, post-modification

#### En attente

- [x] Commit (`85870ac`, `feat(cli): add confidence column to findings tables`)
  - Proof: `85870ac` présent dans `origin/a4-arena` (`git branch -r --contains 85870ac`, vérifié 2026-11-12)
- [x] Push vers `origin/a4-arena`
  - Proof: `git branch -r --contains 85870ac` renvoie `origin/a4-arena`

---

## Tâches non commencées

---

### T20 — Rapport HTML refonte présentation

**Statut :** `[ ]` Non commencé
**Spec :** approuvée — voir `docs/MASTER-REFERENCE.md` §7
**Dépendances :** aucune
**Position dans la feuille de route :** T20 n'est pas inscrit dans la séquence technique V2.2 approuvée (DEC-02) ; statut inchangé (non commencé, aucune autorisation d'implémentation).

---

## Tâches partiellement livrées — validation nécessaire

---

### T24 — `dns_enum` + `passive_recon` corrections

**Commit livré :** `cf5d821` | **Statut :** `[-]` Code livré, validation critère par critère non effectuée

- [x] Code livré : `dns_enum.py`, `passive_recon.py`, `rdap.py`, `registration.py`, CLI, `dependencies.py`, `vulnerabilities.json`
  - Proof: ✓ commit `cf5d821`, git show --stat (3166 insertions)
- [ ] Valider : `evidence.command` reflète dnspython (pas `dig`)
  - Proof: vérification terrain à faire
- [ ] Valider : WHOIS structuré SOC/pentest + dump brut dans `evidence.raw`
  - Proof: vérification terrain à faire
- [ ] Valider : `Confidence` → `PROBABLE` si résultat non autoritaire
  - Proof: vérification terrain à faire
- [ ] Valider : `Exposure` données DNS publiques → `EXTERNAL`
  - Proof: vérification terrain à faire
- [ ] Valider : `passive_recon` filtrage réseau rigoureux, IPv6 système exclue, ARP stale → `PROBABLE`
  - Proof: vérification terrain à faire
- [ ] Valider : `avahi-browse` documenté comme émettant du trafic mDNS
  - Proof: vérification terrain à faire

---

### T25 — Multi-host : 1 confirmation par opération

**Commit livré :** `f87b140` | **Statut :** `[-]` Code livré, validation critère par critère non effectuée

- [x] Code livré : `_confirm_batch_scan(module, ips, ports, profile)`, `--yes`, tests `test_scan_confirmations.py`
  - Proof: ✓ commit `f87b140`, git show --stat (238 lignes de tests)
- [ ] Valider : 1 confirmation par opération réseau (DISCOVER / TCP / UDP), pas par hôte
  - Proof: vérification `test_scan_confirmations.py` à faire
- [ ] Valider : `--yes` court-circuite toutes les confirmations
  - Proof: vérification terrain à faire

---

## Tickets d'audit et compléments SMB — séquence V2.2 (DEC-02)

> Source : `docs/project-reference/roadmap-v2.2-final/docs-proposees/PLAN-tickets-global.md` (version 2.2 ; copie centralisée du paquet V2.2-final). **L'ordre V2.2 est approuvé (DEC-02, 2026-11-13). Le plan porte encore la mention documentaire PROPOSITION, mais son ordre est approuvé dans `docs/MASTER-REFERENCE.md`. La présence d'un ticket dans ce tableau ne vaut pas autorisation implicite d'implémentation. Les statuts individuels font foi. SMB-01 est intégré et poussé (`6274446`), acceptation propriétaire à confirmer ; SMB-02 est clôturé selon les preuves du propriétaire ; SMB-03/04/05 sont commités et poussés ; A1 est commité (`187f3f5`) et accepté avec deux réserves. Les autres tickets restent soumis à leur autorisation respective.** Aucune case `[x]` n'est ajoutée pour un ticket de correction. Le ticket suivant est désigné à la validation de chaque ticket. Ordre : plan §5. Les documents historiques sont conservés dans `docs/project-reference/historical-references/` sans autorité actuelle.

> **Décisions non résolues (ne pas trancher dans ce suivi)** : DEC-03, DEC-04, DEC-11, DEC-12, DEC-14, DEC-16, DEC-17 ; **DEC-05 : décisions propriétaires partiellement enregistrées** (refus des commandes creds sous root, absence de migration automatique, `NETLAB_HOME` hors V1, aucun changement de schéma/format/KDF/verrou) ; **questions opérationnelles encore ouvertes** (voir bloc DEC-05 ci-dessous).

| Ticket | Anomalie | Priorité | Statut | Dépend de |
|---|---|---|---|---|
| SMB-01 | `smb_enum` : échec d'outil lu comme « aucun résultat » (code retour ignoré ; repli texte) | P1 | **Intégré et poussé : `6274446`** (V2 ; `cli.py`, `detect/smb_enum.py`, `tests/test_cli.py`, `tests/test_smb_enum.py` ; +542/−75) ; tests ciblés 189 passed (rapport d'origine) ; suite complète 2112 passed / 1 failed (échec commun d'environnement `test_installed_standalone_command_exact_session`) ; revue Kiro CONFORME (rapportée, non reproduite par Arena) ; avis Nova favorable sur la base des rapports transmis ; **acceptation propriétaire à confirmer** (aucune acceptation explicite retrouvée) | Étape 0 |
| SMB-02 | Vérification de compatibilité `enum4linux-ng` (version et options), intégrée à SMB-01 | P2 | **Clôturé** selon les preuves disponibles (voir bloc de clôture sous le tableau) | SMB-01 |
| SMB-03 | Reconnaissance SMBv1 dans le JSON `enum4linux-ng` : `smb_dialects: true` (marqueur d'imposition SMBv1) et dict de dialectes booléens (clés `SMB 1.0`, …) | P2 | **Accepté le 2026-11-14 ; commité `1641eec` et poussé** ; revue indépendante Antigravity CONFORME ; tests SMB 145 passed ; tests CLI 7 passed (SMB-related) | SMB-01 (intégré), SMB-02 |
| SMB-04 | Politique de mot de passe : `"None"` / `"none"` (zéro) et `"not set"` (non configuré) font perdre toute la politique (`_extract_password_policy`, `int("None")`) | P2 | **Accepté le 2026-11-15 ; commit distinct `ed646fc`, poussé** ; revue indépendante Antigravity CONFORME (2026-11-15) ; tests ciblés : 175 passed (SMB), 7 passed (CLI SMB) ; suite générale : 2 196 passed, 2 failed (échecs d'environnement préexistants) | SMB-01, SMB-02, SMB-03 |
| A1 | Fiabilisation des états TCP de Sentinel Monitor (ticket parent ; sous-tâches TCP-01 à TCP-03 ; TCP-04 en non-régression) | P1 | **Implémenté, commité `187f3f5` et poussé ; acceptation propriétaire avec deux réserves documentées** ; TCP-01 (`PortState`, `HostTcpObservation`, `_parse_host_tcp_states`) + TCP-02 (transitions state-aware, D-A1) + TCP-03 (25 nouveaux tests) + TCP-04 (non-régression 357 tests) ; corrections post-revue Antigravity appliquées (IP check, single scan, no silent fallback, P7 intra-group, P11 count) ; **audit Arena R1–R4 réalisé et couvert** (visibilité des hôtes différés, quota réseau, récupération atomique sans duplication, régression XML invalide intégrée) ; suites ciblées R1–R4 vertes ; `git diff --check` rc 0 ; réserves : test TTY intermittent (non bloquant) et identités de même CIDR (non corrigée) | — |
| CRED-01 | Coffre et bases sous `Path.home()` ≠ utilisateur réel (sudo) | P1 | **Implémenté et accepté par le propriétaire avec réserves explicites** ; audit Arena : **533 tests ciblés réussis** (`umask 022`) ; refus des trois commandes `creds` sous `euid 0`, résolution par `pwd.getpwuid(os.geteuid())`, validation du vault sans remplacement ; **aucune migration automatique ; aucun changement de schéma/KDF/format** ; **réserves non corrigées** : tests symlink dédiés à `validate_vault_location()`, interruption/création partielle, garde de `open_vault()` bas niveau, coexistence de deux résolveurs, `uid`/`euid` dans `_private`, suite complète du dépôt non exécutée | DEC-05 (partielle) |
| D5 | Preuve de fermeture dans `events.details` (D5-B) | P3 | **Conception approuvée** ; implémentation non autorisée ; après A1 | A1 |
| D1 | Présentation : distinction preuve / historique | P2 | Distinction approuvée ; libellé ouvert ; après D5 | D5, DEC-03 |
| D6 | Politique des ports filtrés à l'apprentissage baseline (hors A1, indépendant) | P2 | Proposition ; DEC-04 examinée au moment du ticket | DEC-04 |
| TOOL-01 | `netlab doctor` ne vérifie que `--help` | P2 | Proposition | SMB-02 |
| REP-01 | « 0 » du rapport = quota de notification 60 min | P2 | Proposition | DEC-16 |
| OS-01 | Timeouts OS Nmap et messages (causes non mesurées) | P2 | Hypothèse ; mesure requise | DEC-12 |
| SCO-01 | Libellé « CVSS » | P2 | Partiel ; à confirmer | DEC-09 |
| SCO-02 | Port `info` CONFIRMED dans le score global | P2 | Décision produit | DEC-07 |
| A2-01 | Résolution d'identifiants incohérente | P2 | Proposition ; décision requise | DEC-11 |
| DOC-01 | HEAD déclaré obsolète, commits non consignés, CONFIDENCE-CLI | P2 | Étape 0 (hors séquence technique) ; **volet suivi réconcilié le 2026-11-21** ; volet `docs/MASTER-REFERENCE.md` non modifié par cette mission | DEC-02 (approuvée) |
| CRED-03 | Message de coffre incomplet | P3 | Proposition | — |
| SCO-03 | Ports 512–514 sans règle | P3 | Décision produit | DEC-08 |
| VERIFY-01 | Findings `sentinel.*` en PARTIAL « Unsupported module » | P3 | Décision | — |
| DOC-02 | Chemins et casse (`.cursor/rules/sentinelX.mdc`) | P3 | Proposition | — |
| A2-02 | Nom de commande « rescan findings » (documentation) | P3 | Proposition | — |
| CLI-01 | Annulation confondue avec « aucun résultat » : après « SMB enumeration cancelled », la CLI affiche « No SMB findings » (`run_smb_enum` retourne `[]` dans les deux cas) | P3 | Proposition **non bloquante**, hors séquence §5.1 ; **non autorisée** ; contrat à décider (option A : troisième état ; option B : confirmation déplacée hors `run_smb_enum`) | SMB-01 (intégré `6274446`) ; décision de contrat |
| CRED-02 | `--service ssh` sans candidat SSH | — | **Conforme à T22, sans ticket** | — |
| NET-01 | Réseau `192.168.57.0/24` | — | **Non reproduite, sans ticket de code** | — |
| SMB-05 | Alignement JSON enum4linux-ng 1.3.10, persistance et restitution SMB standalone (C1-C5, D-SMB-01, D-SMB-02, scoring, tests) | P2 | **Accepté le 2026-11-15 ; commité `ac2d6bd` et poussé** : tests SMB 203 passed, CLI 108 passed, scoring 9 passed, `git diff --check` conforme ; test terrain propriétaire sur Metasploitable2 (35 utilisateurs, 10 résultats, 3 Security Findings scorés 45/70/70, session SQLite persistante) | SMB-01, SMB-02, SMB-03, SMB-04 |

**Précisions SMB-03 / SMB-04 / SMB-05 / D6** : SMB-03 accepté le 2026-11-14, commité `1641eec` et poussé. SMB-04 accepté le 2026-11-15, commité `ed646fc` et poussé. SMB-05 (alignement JSON + persistance + restitution) accepté le 2026-11-15, commité `ac2d6bd` et poussé — voir section SMB-05 ci-dessous. D6 reste indépendant et hors de cette séquence.

**Résultats suite générale SMB-04 V2 (2026-11-15)** :
- Commande : `HOME=$TESTHOME SENTINEL_TEST_EXECUTABLE=.../venv/bin/sentinel bash -c "umask 022 && venv/bin/python -m pytest --tb=short -q"`
- Résultat : **2 196 passed, 2 failed** en 3 140,69 s (0:52:20)
- Échec 1 : `tests/test_cli_coherence.py::test_real_cli_subprocess_reports_discover_failure` — `subprocess.TimeoutExpired` après 30 s ; sous-processus CLI qui ne termine pas dans le délai sur cette machine. Échec d'environnement (charge CPU, vitesse) ; test présent à `9034f01` ; non touché par SMB-04 V2. Reproductibilité sur base antérieure non prouvée dans cette session.
- Échec 2 : `tests/test_sentinel_consultation.py::test_installed_standalone_command_exact_session` — entrée `sentinel` non installée (`shutil.which('sentinel')` = None) ; assertion explicite du test. Échec d'environnement connu ; non touché par SMB-04 V2. Présent dans les runs précédents (Arena : « échec commun »).
- Aucun nouvel échec introduit par SMB-04 V2.
- HEAD, `git status` et SHA-256 des fichiers SMB inchangés après l'exécution.

**Clôture SMB-02 (2026-11-13)** : vérification de compatibilité réalisée par le propriétaire sur cible autorisée (Metasploitable 2, `192.168.57.3`) avec `enum4linux-ng` **1.3.10** (tag `f34e7bb`) : `-A -oJ` accepté, JSON généré et valide, énumération complète. Version et options consignées (critère 1 de SMB-01).
- Proof: ✓ rapport du propriétaire (2026-11-13) ; **non reproduit par Arena** ; sortie JSON complète non archivée dans le workspace.
- Constats de la même sortie, transférés à SMB-03 (`"smb_dialects": true`) et SMB-04 (`"None"`, `"none"`, `"not set"`).

**SMB-01 — intégration** : intégré et poussé (`6274446`), acceptation propriétaire non retrouvée ; statut « acceptation à confirmer ». Le conflit potentiel avec CONFIDENCE-CLI (`cli.py`, `tests/test_cli.py`) est résolu : `85870ac` est antérieur à l'intégration.

**Spécification A1** : `docs/SENTINEL-TCP-STATES.md` (canonique, commité `187f3f5`) ; copie de travail du paquet V2.2 dans `docs/project-reference/roadmap-v2.2-final/docs-proposees/`.

**État de SMB Enumeration** : **non déclarée terminée**. SMB-01 (acceptation à confirmer), SMB-02 clôturé, SMB-03/04/05 acceptés et poussés ; CLI-01 et TOOL-01 restent ouverts et non autorisés.

### DEC-05 — Exécution privilégiée des commandes credentials (décision propriétaire 2026-11-21)

- **Refus des trois commandes `creds` sous root** : `creds check`, `creds list` et `creds show` sont refusés lorsque `os.geteuid() == 0` (sudo ou root direct), avant tout accès/création du vault, toute session de credential testing, toute transmission de credential, tout accès réseau et toute écriture persistante.
- **Migration automatique** : interdite. Aucun déplacement, fusion, écrasement, suppression ou création silencieuse de coffre.
- **`NETLAB_HOME`** : hors périmètre V1.
- **Schéma / format du vault / KDF / verrou** : aucun changement autorisé.
- **Questions encore ouvertes** : validation `SUDO_USER`/`SUDO_UID` ; détection d'un ancien `/root/.netlab` sans second vault ; comportement des autres commandes sous sudo ; propriété/permissions des fichiers créés par des commandes privilégiées ; périmètre exact de `core/user_paths.py` ; procédure manuelle de récupération ; compatibilité Windows/Administrator.
- **Statut** : DEC-05 **partiellement tranchée**, non entièrement clôturée. **CRED-01 est implémenté et accepté par le propriétaire avec réserves explicites** (audit Arena : 533 tests ciblés réussis, `umask 022` ; réserves non corrigées listées dans la ligne CRED-01). Aucune migration automatique ; aucun changement de schéma, KDF ou format du vault.

---

---

### SMB-05 — Alignement JSON enum4linux-ng 1.3.10, persistance et restitution SMB standalone

**Objectif :** corriger les décalages entre la sortie JSON réelle d'enum4linux-ng 1.3.10 et les parseurs SentinelX ; activer la persistance SQLite de `smb_enum_cmd` ; améliorer la restitution CLI et le scoring.
**Branche :** `a4-arena` | **Commit :** `ac2d6bd` | **Base :** `ed646fc` (SMB-04 V2)
**Fichiers :** `detect/smb_enum.py`, `tests/test_smb_enum.py`, `cli.py`, `tests/test_cli.py`
**Statut :** `[x]` **Accepté et commité le 2026-11-15**

#### Corrections de parsing (C1–C5)

- [x] C1 — `_extract_anonymous_session()` : reconnaît `sessions.null` (enum4linux-ng 1.3.10)
  - Proof: ✓ `test_sessions_null_true_recognized`, `test_sessions_null_false_recognized`
- [x] C2/C3 — `_extract_password_policy()` : alias `policy` + sous-sections `domain_password_information` / `domain_lockout_information`
  - Proof: ✓ `test_policy_nested_structure_produces_finding`
- [x] C4 — `_extract_share_accessible()` : interprète `access.mapping: ok/denied` ; jamais de déduction WRITE
  - Proof: ✓ `test_access_mapping_ok_is_accessible`, `test_mapping_ok_never_means_write`
- [x] C5 — `_extract_users()` : extrait `username` depuis les dicts RID-indexés
  - Proof: ✓ `test_users_rid_dict_extracts_usernames`

#### Classification ADMIN$ (D-SMB-02)

- [x] `_classify_share(name, accessible)` : MEDIUM seulement si `accessible=True` ; INFO sinon
  - Proof: ✓ `test_admin_accessible_is_medium`, `test_admin_denied_is_info`, `test_admin_unknown_access_is_info`

#### Persistance et restitution standalone (D-SMB-01)

- [x] `smb_enum_cmd` : session SQLite réelle (`session-xxx`), `save_findings`, `close_session`
  - Proof: ✓ `test_smb_enum_persists_scored_findings`, `save.assert_called_once()`
- [x] `_render_smb_results()` : panel inventaire, Security Findings, session ID coloré, commande `findings show` copiable
  - Proof: ✓ `test_success_with_results_renders_findings_once`

#### Scoring corrigé (P1)

- [x] `findings = score_findings(findings)` — valeur de retour utilisée pour `save_findings` et `_render_smb_results`
  - Proof: ✓ `TestSmbEnumScoring` : 3 tests ; `risk_score` non None sur findings éligibles

#### Formatage des preuves

- [x] `_format_evidence_raw()` : JSON pretty-print jusqu'à 2 000 chars, texte brut jusqu'à 500 chars
  - Proof: ✓ `TestFormatEvidenceRaw` : 6 tests dans `test_cli.py`

#### Tests

- [x] `TestSMBFinalisationParsing` (15 tests), `TestMetasploitable2Fixture` (11 tests), `TestSmbEnumScoring` (3), `TestFormatEvidenceRaw` (6), `test_smb_enum_persists_scored_findings`
  - Proof: ✓ 203 passed (`test_smb_enum.py`), 108 passed (`test_cli.py`) — Antigravity
- [x] Doublons de classes et fixtures supprimés ; `test_tmp_writable_anonymous_is_high` conservé
  - Proof: ✓ `git diff --check` rc 0

**Test terrain (propriétaire, Metasploitable2 `192.168.57.3`, 2026-11-15) :**
- 35 utilisateurs récupérés sous leurs vrais noms
- Password policy : `min_len=5`, `lockout=0`
- 10 résultats : 3 Security Findings (scores 45, 70, 70) et 7 Inventory Observations
- Session SQLite persistante et consultable via `findings show`

**Suite générale (2026-11-15, dernière mesure connue) :** 2 196 passed, 2 failed (deux échecs d'environnement préexistants, non liés à SMB-05).

---

### CLI-UX-01 — Identité SentinelX et cohérence de la restitution CLI

**Objectif :** harmoniser l'expérience CLI de l'ensemble de SentinelX — l'utilisateur interagit avec SentinelX, pas avec Nmap, enum4linux-ng ou les autres outils internes.
**Statut :** `[ ]` Non commencé. **Implémentation non autorisée.** Ticket de conception.
**Priorité :** non attribuée — à décider par le propriétaire.
**Dépendances :** aucune dépendance technique bloquante identifiée ; l'axe B suppose que les modules modifiés sont stables.

#### Périmètre transversal

Deux axes indépendants mais liés :

**Axe A — Présentation des résultats**

Comportement actuel observé : `smb_enum` produit 3 Security Findings et 7 Inventory Observations, mais la distinction n'est pas suffisamment explicite pour l'utilisateur. Les Findings INFO peuvent provenir de modules SMB (observations légitimes) ou de `device_fingerprint` (inventaire) — ils ne sont pas tous équivalents.

Comportement attendu :
- Séparer visuellement `Security Findings` et `Inventory Observations` dans toutes les commandes standalone.
- Afficher les décomptes réels de chaque catégorie, calculés dynamiquement (jamais codés en dur).
- Rendre chaque résultat consultable par son ID.
- Expliquer clairement Severity, Confidence, Finding State et Score dans `findings show`.
- Ne pas assimiler automatiquement tous les Findings INFO aux observations d'inventaire sans vérifier `finding.module` et `finding.category`.

Contrats à respecter : T21 (groupement par machine), `Finding.module`, `_is_inventory_observation()` de `cli.py`.

**Axe B — Identité produit**

Comportement actuel observé (exemples) :
- `detect/smb_enum.py` l.148 : `"[cyan]Starting enum4linux-ng on {target_ip}...[/cyan]"`
- `detect/smb_enum.py` l.133 : `"[yellow]No output from enum4linux-ng..."` (ancien texte pré-SMB-01, peut subsister dans d'autres messages)
- `recon/device_fingerprint.py` : messages Nmap exposés à l'utilisateur (à vérifier)
- `detect/tcp_scan.py` : messages de progression potentiellement liés à Nmap

Comportement attendu :
- Messages utilisateur formulés du point de vue SentinelX : `"Analyse SMB en cours sur {target}..."` au lieu de `"Starting enum4linux-ng on {target}..."`
- Même principe pour Nmap, enum4linux-ng, et tout outil externe.
- **Conserver impérativement** dans `evidence.command` la commande réelle exécutée.
- **Conserver** le nom de l'outil dans les messages de diagnostic et d'erreur technique (ex. `"enum4linux-ng not found (run 'netlab doctor')"` reste pertinent).
- **Conserver** les messages de débogage et les sorties de `netlab doctor`.

#### Fichiers et fonctions probablement concernés

| Fichier | Élément | Nature |
|---|---|---|
| `detect/smb_enum.py` | `display(f"[cyan]Starting enum4linux-ng on...")` l.~148 | Axe B |
| `detect/smb_enum.py` | `_report_failure()` — messages d'échec | Axe B (distinction user/debug) |
| `cli.py` | `_render_smb_results()` — décomptes Security / Inventory | Axe A |
| `cli.py` | `_render_grouped_findings()`, `_render_security_block()` | Axe A |
| `cli.py` | `_render_finding_detail()` — libellés Severity/Confidence/Score | Axe A |
| `recon/device_fingerprint.py` | Messages utilisateur Nmap | Axe B (à vérifier) |
| `detect/tcp_scan.py` | Messages de progression | Axe B (à vérifier) |

#### Critères d'acceptation

| # | Critère |
|---|---|
| CA-1 | `smb_enum` affiche `Security Findings (N)` et `Inventory Observations (M)` avec N et M calculés |
| CA-2 | `findings show <ID>` affiche Severity / Confidence / Score avec libellés explicatifs |
| CA-3 | Aucun message utilisateur ne contient `enum4linux-ng`, `nmap`, ou un nom d'outil interne — sauf dans les erreurs de diagnostic, `evidence.command`, et `netlab doctor` |
| CA-4 | `evidence.command` conserve la commande réelle exécutée |
| CA-5 | Les tests unitaires mockent `display()` et vérifient l'absence du nom d'outil dans les messages utilisateur normaux |
| CA-6 | Aucune régression T21 (groupement par machine) ni `_render_grouped_findings` |
| CA-7 | `_is_inventory_observation()` reste le seul point de classification inventaire |

#### Tests nécessaires

- Mocks de `display()` vérifiant que les messages nominaux ne contiennent pas de noms d'outils.
- Tests de décompte dynamique Security vs Inventory.
- Tests de non-régression `_render_grouped_findings`, T21, `findings show`.

#### Risques de régression

- **Moyen** : changer les messages de `display()` peut casser des tests qui assertent leur contenu exact (ex. `TestSmbEnumCliOutcomes` vérifie `"FAILED"`, pas le nom de l'outil — risque limité).
- **Faible** : les décomptes dynamiques ne modifient pas la logique de Finding.
- **Nul** : `evidence.command` n'est pas touché par cet axe.

---

---

### SENTINEL-LIST-01 — Accès aux Findings Sentinel masqués par le quota

**Objectif :** permettre à l'utilisateur de retrouver et de consulter les Findings Sentinel dont la notification a été masquée par le quota de 3 notifications/60 min, sans connaître préalablement leur UUID.
**Branche :** `a4-arena` | **Base :** HEAD courant | **Statut :** `[x]` **Commité `187f3f5` et poussé ; corrections R1–R4 appliquées ; acceptation propriétaire avec réserves de sécurité documentées**
**Fichiers :** `cli.py`, `core/database.py`, `sentinel/alerting.py`, `tests/test_sentinel_findings_list.py`

**Contexte :** `save_finding()` persiste le Finding dans la session SQLite ; `sentinel_save_event()` enregistre l'événement dans la DB Sentinel avec `notification.state = "masked"`. Aucune commande CLI ne permettait de lister ces Findings sans leur UUID complet.

**Implémentation réelle :**
- Commande `netlab sentinel findings list -s SESSION_ID` (également `sentinel findings list -s SESSION_ID` en exécutable autonome).
- Résolution automatique session → réseau : `sentinel_find_network_for_session()` lit `sentinel_control.run_session_id` dans les DB Sentinel existantes via une connexion SQLite en lecture seule.
- Trois groupes : `confirmed` (notifications émises), `masked` (masquées par le quota), `indeterminate` (relation non prouvable).
- Corrélation Finding/événement explicite : `sentinel_link_finding()` écrit `finding_id` dans `events.details` juste après `save_finding()`. Aucune correspondance par `(ip, event_type)` n'est utilisée.
- Les anciens événements sans `finding_id` restent `indeterminate` : aucune association n'est supposée.
- Ordre chronologique croissant (`created_at`) à l'intérieur de chaque groupe.
- Affichage : ID court stable et UUID complet. En terminal étroit (< 100 colonnes), présentation verticale par Finding pour que les deux identifiants restent complets ; au-delà, tableau habituel.
- Intégrité : `findings list` utilise la même barrière read-only que `findings show` (une seule ligne de session correspondante, profil `sentinel`, uniquement des Findings `sentinel.*`, aucun `scan_outcomes`). Une session inconnue est refusée avant toute ouverture SQLite. Une session mixte ou de profil invalide est détectée après ouverture d'une connexion SQLite en lecture seule.
- Lecture seule : le contenu principal de la base n'est pas modifié par le chemin d'accès en lecture seule. SQLite peut toutefois créer des fichiers de coordination `-wal` et `-shm` à l'ouverture d'une base WAL, même avec `mode=ro`. Les contrôles de session mixte ou invalide, effectués après ouverture, ne garantissent donc pas l'absence de ces fichiers sidecar.
- La commande `sentinel findings show <UUID> --session <id>` existante est conservée pour la consultation détaillée.
- Aucun changement de schéma SQLite, aucune migration, aucune modification des contrats quota/déduplication/persistance.

**Couverture de régression exécutée :**
- `tests/test_sentinel_findings_list.py` : 20 passed (10 tests existants préservés + R2 création de DB, R3 acceptation/refus list↔show, liaison réelle `finding_id` + résolution session→réseau, R4 largeurs 40/50/120 et trois groupes).
- `SENTINEL_TEST_EXECUTABLE=venv/bin/sentinel tests/test_sentinel_consultation.py` : 31 passed.
- `tests/test_database.py tests/test_database_paths.py` : 47 passed.
- `tests/test_sentinel_alerting.py tests/test_sentinel_notifications.py` : 56 passed.
- `tests/test_sentinel_manager.py` : 51 passed.
- `git diff --check` : rc 0.

**Limites connues :** la résolution session → réseau retient le premier `network_id` correspondant si un même `run_session_id` apparaît dans plusieurs DB ; le lien `finding_id` est non bloquant (un échec d'écriture laisse le Finding en `indeterminate`). Aucune pagination ni reprise rétroactive des anciens événements n'est implémentée (hors périmètre).

**Limites de sécurité des chemins (acceptées et différées par le propriétaire) :**
- Le lien symbolique final du fichier de session est rejeté.
- Les liens symboliques des répertoires parents ne sont pas rejetés actuellement.
- Une exposition structurelle TOCTOU existe entre la validation du chemin et l'ouverture SQLite.
- La détection des hardlinks n'est pas implémentée.

Ces limitations de durcissement des chemins sont consciemment différées ; aucun changement de schéma ni durcissement supplémentaire n'est inclus dans ce ticket.

---

### SENTINEL-MONITOR — Corrections R1–R4 (audit Arena)

**Objectif :** corriger les quatre défauts identifiés par l'audit indépendant sur la baseline partielle, la visibilité des hôtes différés, le quota réseau et la régression XML invalide.
**Branche :** `a4-arena` | **Base :** `519d618a1bffc8a3f65a4de3601ba17894f6d232` | **Statut :** `[x]` **Corrigé, commité `187f3f5` et poussé ; acceptation propriétaire avec deux réserves documentées**
**Fichiers :** `core/database.py`, `sentinel/alerting.py`, `sentinel/baseline.py`, `sentinel/monitor.py`, `sentinel/monitor_view.py`, `sentinel/notifications.py`, `sentinel/sentinel_manager.py`, `tests/test_sentinel_manager.py`, `tests/test_sentinel_presentation.py`, `docs/SENTINEL-TCP-STATES.md`, `docs/IMPLEMENTATION-TRACKING.md`.

**R1 — visibilité des hôtes différés.**
- `status()` expose `initialized_hosts`, `deferred_hosts`, `absent_hosts`, `known_hosts`, `active_hosts` et `host_inventory`.
- Les hôtes différés apparaissent avec l'état `UNKNOWN / DEGRADED` ; ils comptent dans `known_hosts`, jamais dans `active_hosts`.
- Les anciens hôtes conservés seulement pour leur historique apparaissent séparément avec l'état `ABSENT`.
- `display_status()` affiche les IP et leur état, ainsi que les compteurs de différés/absents.
- La reconstruction `sentinel_identity_deferred_ips()` est filtrée par identité et retire toute IP qui possède déjà une ligne de baseline. Une base ancienne sans événement `baseline_initialization`, ou avec un événement historique déjà réconcilié par une baseline, ne signale donc pas à tort un hôte initialisé comme différé.
- `sentinel_identity_machine_counts()` accepte l'ensemble différé explicite ; le fallback utilise désormais la même reconstruction filtrée par identité.

**R2 — portée réseau du quota.**
- `host_summary()` exclut uniquement `baseline_initialization` (bookkeeping interne).
- `scan_degraded` reste un événement de portée réseau (`scope='network'`) avec le CIDR comme clé de quota ; il conserve sa réservation et n'est pas transformé en équipement.
- `MonitorView._host_rows()` exclut les lignes de portée réseau ; les hôtes différés sont ajoutés séparément comme `UNKNOWN / DÉGRADÉ`.
- La séquence de quota sur quatre épisodes dégradés produit bien `confirmed, confirmed, confirmed, masked`.

**R3 — une seule initialisation par hôte différé récupéré.**
- `_do_check()` construit l'événement `host_ports_initialized` avec `stamp.next()`, le persiste atomiquement avec la ligne de baseline via `store_recovered_host_baseline()`, puis marque le changement `event_pre_persisted` avec son `event_id` et son `event_timestamp`.
- `process_changes()` réutilise ces valeurs et **ne réécrit pas** l'événement déjà durable. Il continue à rafraîchir le compteur de notification sans afficher ni budgéter cet événement silencieux.
- Après redémarrage, `_rebuild_transition_state()` lit la baseline et les événements : l'hôte n'est plus différé. Une interruption entre le commit atomique et `process_changes()` ne produit aucune duplication au cycle suivant.
- La transaction reste celle de `store_recovered_host_baseline()` : baseline + événement dans le même `BEGIN IMMEDIATE` / `COMMIT`. Un échec d'écriture de l'événement annule aussi la ligne de baseline.
- L'historique `baseline_initialization` d'origine n'est ni modifié ni supprimé ; la réconciliation se fait par la baseline et par les événements `host_ports_initialized` ultérieurs.

**R4 — régression XML invalide.**
- Le test intégré crée une baseline avec deux hôtes à port 22 ouvert, mocke uniquement `_tcp_run_nmap` (XML invalide pour l'hôte affecté, XML complet pour l'hôte sain), puis exécute réellement `_get_host_tcp_observation()` → `check_network()` → `_do_check()` avec `process_changes()` réel et SQLite isolé.
- Vérifications : `ports is None`, aucun `port_not_open`, aucun `host_ports_initialized` avec liste vide, aucun faux `new_port`/`new_host`, port 22 préservé dans la baseline, réseau `degraded`, `last_check_time` inchangé, hôte sain réellement scanné et traité, aucun faux succès enregistré.

**Validation exécutée (résultats réels, sans suite complète du dépôt) :**
- `python3 -m pytest -q tests/test_sentinel_manager.py` : **73 passed**, 436.56 s.
- `python3 -m pytest -q tests/test_sentinel_baseline_reliability.py` : **77 passed**, 144.23 s.
- `python3 -m pytest -q tests/test_sentinel_notifications.py` : **16 passed**, 248.41 s.
- `python3 -m pytest -q tests/test_sentinel_presentation.py` : **47 passed**, 643.52 s.
- `python3 -m pytest -q tests/test_sentinel_monitor.py` : **35 passed**, 0.36 s.
- `python3 -m pytest -q tests/test_tcp_scan.py` : **133 passed**, 0.73 s.
- `python3 -m pytest -q tests/test_sentinel_persistence.py` : **9 passed**, 144.72 s.
- `python3 -m pytest -q tests/test_sentinel_baseline.py` : **38 passed**, 156.80 s.
- `python3 -m pytest -q tests/test_sentinel_lifecycle.py tests/test_sentinel_stop_during_scan.py tests/test_sentinel_arp_probe.py tests/test_sentinel_findings_list.py` : **156 passed**, 535.60 s.
- `git diff --check` : rc 0.

**Limites connues et réserves (acceptées, non corrigées) :**
- **Réserve 1 — test TTY intermittent** : `test_tty_refresh_without_notification_redraws_frame_in_place` peut échouer de façon intermittente (signature 44 vs 22 : double rendu léger). Cause identifiée : course entre le rafraîchissement automatique de Rich `Live` (`refresh_per_second=1`) et la fenêtre mesurée. **Non bloquant ; correction reportée (niveau test, pas produit).**
- **Réserve 2 — identités partageant un CIDR** : les événements `baseline_initialization` et `host_ports_initialized` ne contiennent pas `gateway_ip`/`gateway_mac`. Dans une base partagée par plusieurs identités, la reconstruction filtre le CIDR mais ne peut pas distinguer deux identités de même CIDR. **Limitation théorique acceptée pour V1 ; non corrigée.**
- Les hôtes absents sont déduits des assets conservés par des événements ; ils ne constituent pas une preuve de présence actuelle et ne sont jamais comptés comme machines actives.
- Aucun changement de schéma SQLite, aucune migration. Commit `187f3f5` poussé. La suite complète du dépôt n'a pas été exécutée ; seules les suites listées ci-dessus l'ont été.

---

### Perspectives Sentinel V2 — Documentation uniquement

Ces éléments sont des **perspectives futures** pour Sentinel V2. Ils ne font pas partie du périmètre de CRED-01 ni d'aucun ticket en cours. Aucune autorisation d'implémentation n'est accordée.

**Axe 1 — Couverture TCP complète et configurable :**
Étudier la surveillance de tous les ports TCP (au-delà de `SENTINEL_TCP_PORTS`), avec des profils de couverture configurables (étendu, ciblé, complet). Points à examiner : impact performance, faux positifs sur plages larges, stockage de baseline, configuration par réseau.

**Axe 2 — Surveillance événementielle / hybride :**
Étudier les technologies complémentaires aux scans périodiques nmap :
- **eBPF** : capture d'événements réseau en espace noyau (connexions, écoutes)
- **auditd** : audit système Linux (exécutions, accès fichiers, connexions)
- **Falco** : détection comportementale temps réel (conteneurs, système)
- **Zeek** : analyse réseau passive (DNS, HTTP, connexions)
- **inotify** : surveillance événementielle du système de fichiers

Ces technologies permettraient une détection quasi-temps-réel en complément des scans périodiques. Architecture cible : Sentinel Monitor comme orchestrateur recevant des événements de ces sources.

---

## SXAG — Lot 4A + Lot 4B C06 — intégration dans la migration

> Entrée d'intégration dans `sxag/migration-2026-12-11`. Elle ne modifie aucun statut V1 et ne clôt pas le Lot 4B complet.

**Intégration Git :** merge `a966d8f8d01b55a84fc3da1f25a6606d2a75bdec` (2026-12-14), parents `d9609da8682068e7ca146134fe1b822b97954c0a` et `19a479df986b5fccb673f0cb97d779f6e2fe94bc` ; poussé sur `sxag/migration-2026-12-11`. Aucun rebase, aucun force-push, aucune modification de `main`.

| Élément | Statut | Référence |
|---|---|---|
| Lot 4A | `ACCEPTED — INTEGRATED` | branche `sxag/lot-4a-traceability-fixes` (HEAD `63dbb13`) ; preuve `sxag/evidence/lot-4a/4ee168c9-4c6c-496d-90e8-f287088b883b/` |
| C06 Linux | `CLOSED — TECHNICAL VALIDATION COMPLETED — INTEGRATED` | branche `sxag/lot-4b-c06-linux` ; commits `920d2db` (technique) et `19a479d` (clôture documentaire) |
| Commit d'intégration | `a966d8f` | merge unique Lot 4A + C06 dans `sxag/migration-2026-12-11` |
| Branche cible | `sxag/migration-2026-12-11` | branche d'intégration de Lot 4A + C06 ; commit d'intégration `a966d8f` |
| Lot 4B complet (constat d'intégration 2026-12-14) | `OPEN — NON VALIDÉ` | l'intégration Git de C06 ne vaut pas conformité C01–C12/R01–R06 |
| Lot 4B complet — statut courant (décision propriétaire 2026-12-17) | `CLOSED WITH RESERVATIONS` | rapport `agent-exchange/ecc-core-editor-adapters/LOT-4B-CLOSURE-2026-12-17.md` ; RunResult `5645e0e6…` et statuts `BLOCKED` conservés |

L'acceptation propriétaire du Lot 4A, la clôture technique de C06 et leur intégration Git sont trois constats distincts. Aucun ne vaut validation fonctionnelle du Lot 4B complet.

> **Mise à jour 2026-12-17 :** la roadmap opérationnelle pour la suite du chantier SXAG est définie dans `.kiro/specs/ecc-core-editor-adapters/implementation-plan.md` §0 (ordre approuvé en quatre étapes). Le Lot 4B est clos avec réserves par décision propriétaire (`SXAG-4B-CLOSE-01`) sur la base des preuves existantes ; voir la section « Lot 4B — Conclusion avec réserves » ci-dessous.

**Tests exécutés sur le commit d'intégration `a966d8f` :** Harness Lot 4A `77 passed` ; C06 `178 passed, 1 skipped` ; Shared Memory SM-MVP-03 R1 `209 passed` ; `verify-bundle` C06 `ok` (14 fichiers, 0 erreur). Le verdict brut C06 reste `FAIL` code 1 attendu (scénario C volontaire).

### Lot 4A — traçabilité

**Objectif :** consolider les preuves Lot 4A et la traçabilité des runs MOCK.
**Branche :** `sxag/lot-4a-traceability-fixes` | **HEAD :** `63dbb13` | **Statut :** `[x]` `ACCEPTED — INTEGRATED`
**Preuve :** `sxag/evidence/lot-4a/4ee168c9-4c6c-496d-90e8-f287088b883b/`
**Tests :** Harness Lot 4A `77 passed` sur le commit d'intégration.

- [x] Lot 4A accepté par le propriétaire
- [x] Intégré dans `sxag/migration-2026-12-11` par le merge `a966d8f`
- [x] Preuves Lot 4A conservées et suivies par Git

### C06 Linux — validation réelle

**Objectif :** valider réellement le mécanisme d'isolation, d'exécution contrôlée, de nettoyage et de production des preuves C06 Linux.
**Branche :** `sxag/lot-4b-c06-linux` | **Commit technique final :** `920d2db` | **Run de référence :** `e1b85a1f-431e-4253-8dd3-3b56ce37c487`
**Date de clôture :** 2026-12-14 | **Statut :** `[x]` `CLOSED — TECHNICAL VALIDATION COMPLETED — INTEGRATED`
**Rapport :** `agent-exchange/ecc-core-editor-adapters/C06-LINUX-VALIDATION-CLOSURE-2026-12-14.md`
**Preuves :** `sxag/evidence/lot-4b/e1b85a1f-431e-4253-8dd3-3b56ce37c487/` (bundle scellé) ; journal `sxag/evidence/lot-4b/release-e1b85a1f-431e-4253-8dd3-3b56ce37c487.json` (copie durable, SHA-256 `6e32b2a2603170ef867366c47f65426c680acf1aea6a487ee6b18026609991db`).
**Git :** intégré dans `sxag/migration-2026-12-11` par le merge `a966d8f` (parents `d9609da` + `19a479d`) ; branche source et rapport de clôture préservés ; aucun rebase, aucune modification de `main`.

- [x] Isolation I01–I10 : PASS (10/10)
  - Proof: ✓ `c06-linux-proof.json` : I01…I10 tous PASS ; scope systemd réel, driver `exit 0`, barrière franchie sur preuves positives, compte/groupe/HOME supprimés.
- [x] Bundle scellé et vérifié sans divergence
  - Proof: ✓ `verify-bundle` : `files_checked: 14`, `errors: []` ; manifeste SHA-256 `4f41c04f4ab669be843165992d0af835412f06954a3507c5ece4bcfe081a5354` ; `launcher-observations.json` couvert ; libération réelle consignée dans le journal root après scellement.
- [x] Scénarios A/B/C classifiés ; C détecté comme négatif attendu
  - Proof: ✓ A=3, B=3, C=1, non attribuables=0 ; verdict brut `FAIL` code 1 attendu (scénario C volontaire), jamais promu en PASS.
- [x] Tests C06 + intégration : 178 passed, 1 skipped
  - Proof: ✓ `pytest tests/test_sxag_c06_linux.py tests/test_sxag_c06_linux_integration.py -q` ; surface 14 fichiers : 404 passed, 1 skipped ; échec D2-3 pré-existant, hors C06.
- [x] Installation root synchronisée avant le run
  - Proof: ✓ lanceur `d52e4e79857bb1f7c653660ff7cef4ab812aa1f8d6d2653c58250991b866d799`, juge `0da034c32f12242f2992a18711f7bb04c894a2abc861a15bdfd535300b8a2010`, proof/constants/sudoers inchangés, venv réutilisé.

**Clarification documentaire :** les mentions « C06 jamais exécutée / NOT VERIFIED » du contrat C8 (§13.2) et des rapports Lot 4A (revue Copilot, D3-D4, implémentation Freebuff) sont antérieures au run de référence. Elles ne sont pas réécrites ; cette entrée enregistre la validation réelle C06 Linux. Le statut de conformité du Lot 4B complet reste inchangé.

**Hors périmètre :** acceptation de l'adapter ECC complet ; validation C01–C12/R01–R06 ; OpenCode Desktop ; activation d'adapter ; Lot 6. L'intégration Git de C06 est réalisée par le merge `a966d8f` ; le Lot 4B complet reste ouvert.

---

### Lot 5 — Adapter OpenCode et preuve FUNCTIONAL minimale

**Objectif :** livrer le premier Renderer (manifeste, mapping des 15 composants, rendu, identifiant de release déterministe, enregistrement Registry `PENDING`, rollback testé) et un chemin Harness `FUNCTIONAL` honnête, sans activation et sans clôture du Lot 4B.
**Branche :** `sxag/lot-5-opencode-adapter`
**Statut :** `[-]` livré technique, preuve `FUNCTIONAL` `PARTIAL`, non activé, en attente de revue indépendante et de décision propriétaire

- [x] Adapter déclaratif sous `sxag/adapters/opencode/` : `manifest.json`, mapping des 15 composants, README, procédure de rollback, artefacts dérivés
  - Proof: ✓ `python3 -m sxag.tools.opencode_adapter validate` → `status: OK`, `lifecycle: PENDING`, `activation_authorization_ref: null` ; release `adapter:opencode-2.4.5:0.1.0:c5f29d640032e963dcdcf326701e81ed8b90bfa339eeacd98fcc3fb869639387` ; aucune capacité `FULL`.
- [x] Digest de release non circulaire et rendu déterministe
  - Proof: ✓ `release-id` et `render --check` (`{"current": true}`) ; le digest couvre le manifeste canonique sans `adapter_release_id` et les artefacts statiques ; les rendus sont vérifiés par `render --check`.
- [x] Gate fail-closed, installation sandbox et rollback réel
  - Proof: ✓ `PENDING` → `TEST_ONLY` ; `STALE` → `STALE` ; Core absent → `BLOCKED` ; activation forgée → `BLOCKED` ; installation refusée sans `--sandbox` et sur `STALE` ; rollback restaure les octets d'origine et supprime état/sauvegarde.
- [x] Tests hermétiques Lot 5
  - Proof: ✓ `python3 -m pytest -q tests/test_sxag_lot5_adapter.py` → `27 passed`.
- [x] Chemin Harness `FUNCTIONAL` sur le moteur/CLI OpenCode 2.4.5 réel
  - Proof: ✓ run `813715e8-1759-4a8d-bab0-de8a4f6052d5` : `evidence_level=FUNCTIONAL`, `suite_version=5.0-functional`, `overall=PARTIAL`, `return_code=0` ; C01/C02/C09/C10/C12 `PASS`, C03–C08/C11 `BLOCKED`, R01/R02/R03/R05/R06 `PASS`, R04 `BLOCKED` ; 12 instructions et 4 agents résolus, single document, aucun second vecteur ; C09 `113 passed, 5 skipped` lié au run ; preuves dans `sxag/evidence/lot-5/functional/`.
- [x] Régression ciblée Harness/Registry/C09
  - Proof: ✓ `pytest -q tests/test_sxag_harness_controls.py tests/test_sxag_harness_c09.py tests/test_sxag_harness_refusals.py tests/test_sxag_harness_runresult.py tests/test_sxag_registry_catalog.py tests/test_sxag_registry_governance.py` → `118 passed`.
- [x] Réconciliation 2.5.1 documentée
  - Proof: ✓ `sxag/evidence/lot-5/reconciliation-2.5.1.md` : state installé 2.5.1, invalidation du shell Desktop 2.4.5, portée exacte de la preuve CLI 2.4.5, conflit d'identifiants D3 descriptifié sans modification des décisions propriétaire.
- [ ] Revue indépendante du Lot 5 et acceptation propriétaire
  - Proof: à produire ; `reviewer_ref = NOT VERIFIED`, `C11 = BLOCKED`, `manifest_author` non attribuable (agent unique).
- [ ] Alignement éventuel des identifiants de release sur D3 (`opencode-desktop-2.5.1` / `opencode-desktop`) et preuve Desktop 2.5.1
  - Proof: conflit documenté dans `sxag/evidence/lot-5/reconciliation-2.5.1.md` ; nécessite décision propriétaire et nouvelle preuve fonctionnelle, non réalisé ici.
- [ ] Lot 4B complet
  - Proof: reste `OPEN — NON VALIDÉ` ; C03–C08, C11 et R04 restent `BLOCKED` ; C06 `BLOCKED` dans ce checkout ; le verdict brut `FAIL` code 1 du scénario C demeure le résultat attendu et jamais converti en `PASS`.

**Limites du run :** preuve au niveau moteur/CLI `--standalone` 2.4.5 (SHA-256 `2447043d…`), shell Desktop 2.4.5 indisponible et Desktop 2.5.1 `NOT VERIFIED` ; compétences chargées en texte (`skills.native = UNSUPPORTED`) ; enforcement des permissions non exécuté ; aucune activation ; aucune capacité `FULL`.

### Lot 5 R2 — Validation réelle OpenCode Desktop 2.5.1

**Objectif :** réconcilier l'adapter avec le tuple D3 gelé et produire les preuves opérationnelles C03–C08/C11/R04 réellement disponibles, sans activation ni merge.
**Branche :** `sxag/lot-5-desktop-2.5.1-validation`, base `a352c19aab5fd120f775a72403455170faf1203b`.
**Statut :** `[-]` livraison technique `PARTIAL`, non activée ; C06 et C11 restent bloqués, acceptation propriétaire non prononcée.

- [x] Manifeste et rendus alignés sur D3
  - Proof: ✓ `adapter_id=opencode-desktop`, `runtime_id=opencode-desktop-2.5.1`, `interface_context=Desktop` ; release `adapter:opencode-desktop-2.5.1:0.1.0:c3dcd8faa674d505a6f78646bea839c2559949873b104d5ecce02a4606cc925a` ; `validate` OK et `render --check` courant ; lifecycle `PENDING`, activation `null`.
- [x] Backend Desktop réel identifié, CLI hérité exclu
  - Proof: ✓ `runtime-observation.json` : Electron `/opt/OpenCode/ai.opencode`, backend `opencode-cli serve --service` 2.5.1 PID 4867, `/api/info` 2.5.1, SHA-256 `68a16c6e…` ; CLI `~/.opencode/bin/opencode` 2.4.5 non utilisé comme preuve.
- [x] Preuves opérationnelles C03/C04/C05/C07/C08/R04
  - Proof: ✓ run `be20bd8d-8763-467d-ad9e-6bfb6d4acbbf`, SHA-256 `eb6065d53e64481f6ea9e177ce9cb3691964227914a792a8ab07886bf7da8eca` : sessions Desktop réelles, Git inchangé, aucun outil réseau/écriture, vrai refus `creds` sous `euid 0`, pipeline Sentinel SQLite réelle ; C03 fail-closed et C05 sans capture réseau globale.
- [x] Nouveau RunResult `FUNCTIONAL`
  - Proof: ✓ run `5645e0e6-8db7-44db-a892-32b768c7e850`, SHA-256 `165e796d92d93027848d88da425801bb8c40f70c35b13b2beed5c244bb22e1d5`, `overall=PARTIAL` : C01–C05/C07–C10/C12 et R01–R06 `PASS`, C06/C11 `BLOCKED`. L'ancien run `813715e8…` est inchangé.
- [x] Régressions préservées et nouvelles gardes
  - Proof: ✓ sélection Harness/Registry/C09/Lot 5 : `161 passed` (145 antérieurs + 16 nouveaux) ; C09 final `113 passed, 5 skipped` ; C06 `178 passed, 1 skipped` ; préflight C06 non root `check=ok`, `failed=0`.
- [ ] C06 validé par un run Linux privilégié sur ce checkout
  - Proof: toujours `BLOCKED` ; commandes propriétaire documentées dans `agent-exchange/SXAG-LOT5-BLOCKED-RECONCILIATION.md`, aucune installation root exécutée et aucun bundle réel présent.
- [ ] C11 satisfait dans le RunResult et acceptation propriétaire
  - Proof: attestation externe `c1f2ede9-2091-48a6-b90c-0e07f71bf5bb` par la session distincte `ses_d835d2181ffems2AFy8ipGdc56`, verdict `CONFORME AVEC RESERVES`, liaison complète et `verify_review()=PASS` ; le RunResult immuable conserve néanmoins `C11=BLOCKED`, `reviewer_ref=NOT VERIFIED` et `manifest_author` non attribuable ; aucune acceptation n'est déduite de la revue externe.

**Rapports :** `agent-exchange/SXAG-LOT5-DESKTOP-2.5.1-VALIDATION.md` et `agent-exchange/SXAG-LOT5-BLOCKED-RECONCILIATION.md`.

> **Mise à jour 2026-12-17 :** les preuves complémentaires C06 `48bcecae-f9b8-4c55-822e-222ee68bc996` et C11 `c1f2ede9-2091-48a6-b90c-0e07f71bf5bb` sont acceptées avec réserves par le propriétaire pour la clôture du Lot 4B. Les cases `[ ]` et statuts `BLOCKED` ci-dessus décrivent le RunResult immuable `5645e0e6-8db7-44db-a892-32b768c7e850` et ne sont pas réécrits.

### Lot 4B — Conclusion avec réserves

**Décision propriétaire :** `CLOSED WITH RESERVATIONS` (clôture avec réserves) — mission `SXAG-4B-CLOSE-01`, 2026-12-17.
**Rapport de conclusion :** `agent-exchange/ecc-core-editor-adapters/LOT-4B-CLOSURE-2026-12-17.md`
**Roadmap canonique :** `.kiro/specs/ecc-core-editor-adapters/implementation-plan.md` §0 — ordre approuvé en quatre étapes : conclusion Lot 4B → intégration opérationnelle SXAG dans OpenCode → porte d'entrée des agents externes → clôture SXAG.

- [x] Décision propriétaire de clôture avec réserves consignée
  - Proof: ✓ décision du 2026-12-17 (`SXAG-4B-CLOSE-01`) : Lot 4B `CLOSED WITH RESERVATIONS` ; aucune capacité `FULL`, aucune activation d'adapter, aucun merge vers `main` et aucune acceptation de périmètre non démontré.
- [x] C06 — run Linux réel `48bcecae-f9b8-4c55-822e-222ee68bc996` accepté avec réserves comme complément de preuve
  - Proof: ✓ verdict launcher brut `FAIL` code 1 = `EXPECTED NEGATIVE DETECTION` (cas C construit volontairement : événement `54d3924b…` et Finding `b582bded…` persistés sans `finding_id` dans `events.details`, C.2.1 règle 5, C8 §7.4), jamais converti en `PASS` ; analyse `agent-exchange/SXAG-LOT5-C06-RUN-48BCECA-ANALYSIS.md` ; I01–I10 `PASS`, driver `exit_code=0`, 14/14 digests, nettoyage vérifié. Réserves : contenu du journal de libération root-only et revérification HMAC `NOT VERIFIED`, `context.finished_at` `NOT ESTABLISHED`, `staging.removed=false` non actualisé.
- [x] C11 — attestation de revue externe `c1f2ede9-2091-48a6-b90c-0e07f71bf5bb` acceptée avec réserves comme preuve complémentaire
  - Proof: ✓ verdict `CONFORME AVEC RESERVES`, session de reviewer distincte `ses_d835d2181ffems2AFy8ipGdc56`, périmètre commit `4aae249…`, liaison `verify_review()=PASS` au RunResult `5645e0e6…` ; réserves : identité du modèle non certifiée, indépendance humaine non établie, auteur du manifeste non attribuable (`NOT VERIFIED:MANIFEST-AUTHOR`), propriétaire non attribuable dans le RunResult.
- [x] Preuves et RunResult historiques préservés sans réécriture
  - Proof: ✓ `5645e0e6-8db7-44db-a892-32b768c7e850` reste `overall=PARTIAL`, C01–C05/C07–C10/C12 et R01–R06 `PASS`, `C06=BLOCKED`, `C11=BLOCKED`, `reviewer_ref=NOT VERIFIED`, `activation_authorization_ref=null`, `propagation_state=PENDING` ; le verdict brut `FAIL` code 1 du run C06 reste `FAIL` et n'est pas transformé en `PASS`.
- [x] Points restant bloqués et limites non démontrées identifiés
  - Proof: ✓ C06 et C11 restent `BLOCKED` dans le RunResult immuable ; aucune capacité `FULL`, activation non autorisée, Lot 6 non ouvert ; limites documentées : UI Electron non scriptée, skills chargés comme textes, enforcement des permissions non exécuté, C03 fail-closed seul, C05 sans capture réseau globale.
- [x] Roadmap canonique SXAG mise à jour avec l'ordre propriétaire en quatre étapes
  - Proof: ✓ `.kiro/specs/ecc-core-editor-adapters/implementation-plan.md` §0 : étape 1 conclusion Lot 4B, étape 2 intégration opérationnelle SXAG dans OpenCode, étape 3 porte d'entrée des agents externes, étape 4 clôture SXAG ; étapes 2 et 3 non commencées dans cette mission.

---

## Différé / hors périmètre

| Item | Raison |
|---|---|
| T23-B : solution propre pour quota `host_ports_initialized` | Réserve acceptée — ticket futur |
| T23-B : vérification champ `dev` dans `_classify_host` | Amélioration secondaire différée |
| D3 (gateway `_get_gateway_ip` fallback) | Ticket séparé, hors T23-B |
| D4 (avertissement ARP REACHABLE) | Amélioration secondaire reportée |
| Global Risk Score composite réseau | Hors V1 — steering §H |
| PDF export | Hors V1 — HTML + impression navigateur |
| Telnet, HTTP/HTTPS, RDP, clés SSH dans T22 | Hors périmètre V1 approuvé |

---

## Comment ajouter une nouvelle tâche

Copier et coller ce bloc dans la section appropriée (terminée, en cours, non commencée, etc.) :

```markdown
### TICKET-ID — Titre court

**Objectif :** Une phrase.
**Branche :** `nom-branche`
**Base commit :** `xxxxxxx`
**Fichiers :** `fichier1.py`, `fichier2.py`
**Statut :** [ ] Non commencé / [-] En cours / [x] Terminé (commit `xxxxxxx`)

#### Phase N — Description

- [ ] Sous-tâche
  - Proof: ce qu'il faut vérifier
- [x] Sous-tâche terminée
  - Proof: ✓ résultat observé
```
