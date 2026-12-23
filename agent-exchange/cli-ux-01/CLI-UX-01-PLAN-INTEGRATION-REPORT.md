# CLI-UX-01 — Rapport d'intégration et de nettoyage

**Ticket :** `CLI-UX-01-PLAN-INTEGRATION-CLEANUP-01`  
**Agent :** Freebuff  
**Date :** 2026-12-23  
**Verdict :** `PASS WITH RESERVATIONS` (réserve unique : checkpoints Shared Memory bloqués par des entrées historiques invalides préexistantes ; aucun impact sur le plan ni sur l'intégration)

---

## 1. Synthèse Git

```text
Branche source              : cli-ux-01/implementation-plan
Commit source d'origine     : 5b554904a31ef82aaad906f2ce57852135da198d
Corrections documentaires   : 1ee5bdf (références et faits), 1a195a8 (espaces de fin de ligne)
Branche candidate           : integration/cli-ux-01-plan-integration-01
a4-arena — HEAD de départ   : 73303f0472b64cf8595cb0c3481374893605d2a6
Merge commit                : 57533d2 (merge normal --no-ff, sans réécriture)
HEAD final de origin/a4-arena : commit de ce rapport, au-dessus du merge 57533d2
```

Le merge normal intègre uniquement le plan `agent-exchange/cli-ux-01/CLI-UX-01-IMPLEMENTATION-PLAN.md` (356 lignes). La branche source `cli-ux-01/implementation-plan` est conservée (local et `origin`). Aucun force-push, aucun `git add -A`, aucun rebase.

---

## 2. Revue du plan

### 2.1 Référence de base et provenance

- `104c8d3499f6bbb2ae326f2207b7cfd5b93f0d10` est un ancêtre de `73303f0472b64cf8595cb0c3481374893605d2a6` (`git merge-base --is-ancestor` = 0). La branche source est bien créée depuis `73303f0`.
- `git diff --stat 104c8d3 73303f0 -- cli.py detect/smb_enum.py detect/tcp_scan.py recon/device_fingerprint.py` → vide.
- `git diff --stat 73303f0 HEAD -- cli.py detect/smb_enum.py detect/tcp_scan.py recon/device_fingerprint.py` → vide.
- Les références de lignes et diagnostics existants du plan sont donc valides sur `73303f0`.

### 2.2 Axe A — confirmé

- `_is_inventory_observation()` : `cli.py:3140-3142`, ne reconnaît que `device_fingerprint` (`_INVENTORY_MODULE`). Confirmé.
- Findings `smb_enum` : domaine (`NETWORK/INFO`, `detect/smb_enum.py:356-360`), `smb_access_refused` (`NETWORK/INFO`, 362-368), `smb_users_enumerated` (`NETWORK/INFO`, 446-458), partages non-admin (`SERVICE/INFO`, 349-354 via `_classify_share` 958-976). Confirmé.
- Findings de sécurité `smb_enum` : `SMBv1` (`SERVICE/HIGH`, 397), `smb_signing_not_required` (`CONFIG/MEDIUM`, 400), `smb_anonymous_share_access` (`SERVICE/MEDIUM`, 373), `smb_share_writable` (`CONFIG/HIGH` ou `MEDIUM`, 419-438), `smb_weak_password_policy` (`CONFIG/HIGH` ou `MEDIUM`, 472-482), `ADMIN$` accessible (`CREDENTIAL/MEDIUM`, 974-975). Aucun Finding de sécurité à `INFO`. Confirmé.
- `_render_smb_results()` : classification manuelle `cli.py:688-692`, Panel « SMB Inventory » sans compteur `680-685`, pas de décomptes dynamiques. Confirmé.
- Perte de `smb_access_refused` : exclu de `domain_names` (`cli.py:628-631`), hors `share_findings` (`663-667`, catégorie NETWORK) et hors `security` (`688-692`, INFO hors exceptions). Confirmé.
- `findings show` : la ligne d'aide `cli.py:3329` n'explique pas l'état ; `Status` existe déjà dans le panneau. `FindingStatus` (`core/finding.py:85-98`) contient bien `OPEN`, `VERIFIED`, `REMEDIATED`, `ACCEPTED`. Confirmé.

### 2.3 Axe B — confirmé

- `recon/device_fingerprint.py:88` : `[device_fingerprint] Démarrer la découverte d'hôtes sur {target}?`. Confirmé.
- `recon/device_fingerprint.py:294` dans `discovery_with_context()` (fonction réelle à la ligne 249) : `Host discovery cancelled.`. Confirmé.
- `detect/tcp_scan.py:369` : prompt `[tcp_scan] Analyser les ports TCP...`. Confirmé.
- `detect/tcp_scan.py:562, 565` : prompt et message d'annulation anglais avec `[tcp_scan]`. Confirmé.
- `detect/tcp_scan.py:386, 886` : messages de résultat mentionnant `nmap`. Confirmé.
- Diagnostics à conserver : lignes `705, 709, 712, 715, 736, 739, 742, 746, 870, 973, 997` (dont le timeout du chemin strict et le diagnostic de `portid` invalide, ajoutés au plan). Confirmé.
- `detect/smb_enum.py:188-191` (`_report_failure`) : message anglais. Confirmé.

### 2.4 Exclusions et non-régression

- Diagnostics techniques : CA-3 les préserve explicitement, y compris `netlab doctor` dans les messages `nmap not found` et `enum4linux-ng not found`.
- `evidence.command` : CA-4 exige sa conservation ; aucune proposition ne touche `command=` (`detect/tcp_scan.py:1027`, `detect/smb_enum.py:1016`, `recon/device_fingerprint.py:595`).
- `netlab doctor` : sorties conservées, le fichier n'est pas dans la liste des fichiers à modifier.
- T21 : `_render_grouped_findings()` (`cli.py:3154-3176`) et `_render_inventory_block()` (`3266-3289`) existent. Vérification réelle : `pytest tests/test_cli.py -k "T21 or grouped" -q` → **11 passed**, 133 deselected (le plan annonçait 14 ; corrigé).
- `recon/passive_recon.py` et `recon/dns_enum.py` : aucune mention `nmap` ni `enum4linux`. Confirmé.

### 2.5 CLI-UX-01-B

- CLI-UX-01-B est intégré dans `a4-arena` : merge `6d051a4` (et commit de clôture `0eeb2b9`) est ancêtre de `73303f0`.
- Le plan ne réimplémente pas CLI-UX-01-B. Il cible des libellés encore présents et documente désormais l'alignement nécessaire de tests existants issus de CLI-UX-01-B : `tests/test_device_fingerprint.py:360-365`, `tests/test_scan_confirmations.py:27, 140, 150`, `tests/test_cli.py:777` (lot B1) ; `tests/test_cli.py:2267` et `tests/test_smb_enum.py:1828` (lot B3).

### 2.6 Lots, fonctions et tests proposés

Les fonctions citées existent toutes : `_is_inventory_observation`, `_render_smb_results`, `_render_finding_detail`, `_render_inventory_block`, `_render_security_block`, `confirm_discovery`, `discovery_with_context`, `tcp_scan`, `tcp_scan_with_context`, `_run_nmap_tcp`, `_run_nmap_tcp_strict`, `_check_tcp_xml`, `_report_failure`. Les quatre modules de test cités existent (`test_cli.py`, `test_tcp_scan.py`, `test_device_fingerprint.py`, `test_smb_enum.py`).

Les exemples de tests de prompt B1/B2 ont été corrigés : le prompt est rendu par `typer.confirm` (Typer), pas par `display()` ; le test doit vérifier l'argument de l'appel `typer.confirm`.

### 2.7 Clarifications propriétaire

C1, C2 et C3 (§10 du plan) restent ouvertes, avec leurs options par défaut non adoptées. Aucun critère d'acceptation (CA-1 à CA-7) n'a été modifié. Aucune décision propriétaire n'a été prise et CLI-UX-01 n'est pas déclaré autorisé à être implémenté. Le verdict du plan reste `READY FOR OWNER APPROVAL`.

---

## 3. Incohérences corrigées dans le plan

1. Référence `HEAD connu` : `104c8d3…` → `73303f0…` (en-tête, provenance, justification finale).
2. Provenance : mention de l'identité des quatre fichiers entre `104c8d3` et `73303f0`, et de l'intégration préalable de CLI-UX-01-B.
3. Diagnostics `tcp_scan` : ajout des lignes `739` et `997` à la liste B5b à conserver.
4. CA-6 : comptage corrigé de `14 passed` à `11 passed` (mesure réelle sur `73303f0`).
5. Tests proposés B1/B2 : vérification du prompt via l'appel `typer.confirm` au lieu de la sortie `display()`.
6. Note factuelle ajoutée sur les assertions de tests existantes à aligner pour B1 et B3.

Aucune refonte du document, aucune modification des critères d'acceptation, aucune recommandation transformée en décision.

---

## 4. Fichiers intégrés

Diff final par rapport à `origin/a4-arena` de départ (`73303f0`) :

```text
agent-exchange/cli-ux-01/CLI-UX-01-IMPLEMENTATION-PLAN.md   (ajout + corrections)
agent-exchange/cli-ux-01/CLI-UX-01-PLAN-INTEGRATION-REPORT.md
```

Aucun autre fichier suivi modifié. Aucun fichier fonctionnel ni test applicatif modifié.

---

## 5. Nettoyage du workspace

### Supprimé (worktrees temporaires propres)

- `.review-cli-ux-01` : worktree `cli-ux-01/independent-review`, propre avant suppression, retiré avec `git worktree remove`. Branche `cli-ux-01/independent-review` conservée (`fc12ade`, local + `origin`) ; son rapport reste dans la branche.
- `.worktrees/d2-8-c04-scope` : worktree `fix/d2-8-c04-scope`, propre avant suppression, commit `c011d60` déjà intégré dans `origin/a4-arena`, retiré avec `git worktree remove`. Branche `fix/d2-8-c04-scope` conservée.

### Conservé et signalé

- `.worktrees/c06-simplification` : branche SXAG `sxag/c06-contract-compliance` — non touchée.
- `.worktrees/opencode-primary-shell-policy` : branche SXAG `sxag/opencode-primary-shell-policy` — non touchée.
- `.worktrees/doc-02-impl` : modifications locales (2 fichiers) — conservé.
- `.worktrees/t24-final-validation` : modifications locales (2 fichiers) — conservé.
- `.worktrees/tool-01-a4-final` : modifications locales (2 fichiers) — conservé.
- `.worktrees/t24-integration-01` : worktree propre mais lié à T24, caractère inutilisé non établi — conservé.
- `.worktrees/tool-01-integration-candidate` : worktree propre mais lié à TOOL-01 (acceptation en attente), caractère inutilisé non établi — conservé.
- `.worktrees/netid-cliux-reports` : worktree propre, branche d'intégration NETID/CLI-UX ; suppression non établie comme sûre — conservé.
- `.agents/tasks/d2-8-c04-scope/review.md`, `review.json` : contenus d'une tâche antérieure, pas de preuve qu'ils soient strictement temporaires et sans usage — conservés.
- `.agents/tasks/sm-mvp-02/`, `sm-mvp-03/` : rapports antérieurs — conservés.
- `.kilo/plans/1798060996619-next-ticket-selection.md` : plan de sélection de ticket — conservé (`.kilo/` préservé).
- `agent-exchange/validation/D2-WORKTREE-CONTEXT-VALIDATION-01.md` : pièce de validation D2-3, non suivie, explicitement à préserver — conservée et non commitée.
- `agent-exchange/validation/D2-8-C04-SCOPE-CORRECTION-REPORT.md` : suivi et déjà commité — non modifié.

Aucun `git clean -fd`/`-fdx`, aucun `git reset --hard`, aucun fichier non suivi sans rapport committé, aucun répertoire `.worktrees/` supprimé globalement.

---

## 6. Vérifications exécutées

- `git diff --stat 104c8d3 73303f0 -- cli.py detect/smb_enum.py detect/tcp_scan.py recon/device_fingerprint.py` → vide.
- `git diff --stat 73303f0 HEAD -- cli.py detect/smb_enum.py detect/tcp_scan.py recon/device_fingerprint.py` → vide.
- `python3 -m pytest tests/test_cli.py -k "T21 or grouped" -q` → `11 passed, 133 deselected`.
- `git diff --check` → propre avant les commits d'intégration.
- `git diff --stat origin/a4-arena(de départ)..HEAD` vérifié : plan + rapport uniquement.
- Aucune suite complète exécutée : mission documentaire, aucun code fonctionnel ni test modifié.

### Shared Memory — checkpoints

Tentative d'écriture d'un checkpoint `START` (`write_checkpoint`, tâche `CLI-UX-01-PLAN-INTEGRATION-CLEANUP-01`) → **BLOCKED** par une erreur préexistante : `HandoffValidationError: reference.missing: field 'evidence_refs' references a file that does not exist`. Les entrées historiques invalides (`CP/LOT-5-C06-RUN-48BCECA-ANALYSIS`, `CP/D3-freeze-opencode-desktop-2.5.1`, etc.) bloquent la lecture globalement. Conformément à `sxag/AGENT-ROUTING.md`, aucune entrée existante n'a été modifiée ni supprimée. Aucun checkpoint n'a donc été écrit et aucun verrou n'a été laissé.

---

## 7. Confirmation de périmètre

Aucune modification de `cli.py`, `detect/smb_enum.py`, `detect/tcp_scan.py`, `recon/device_fingerprint.py`, des tests fonctionnels, de `CLI-UX-01-B`, de SXAG / Shared Memory / Registry / Harness, ni de TOOL-01, T24 ou autre ticket. Aucun début d'implémentation de CLI-UX-01. Les clarifications C1–C3 restent ouvertes et le plan reste `READY FOR OWNER APPROVAL`.
