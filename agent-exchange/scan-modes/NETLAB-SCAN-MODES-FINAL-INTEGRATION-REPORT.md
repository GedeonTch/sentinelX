# NETLAB-SCAN-MODES — Rapport final d'intégration

**Statut final : NETLAB-SCAN-MODES — CLOSED — PASS WITH RESERVATIONS**

**Intégration : INTEGRATED ON a4-arena**

**Branche protégée : main — UNCHANGED**

## 1. Objet

Réconcilier et intégrer les 9 commits de `origin/feature/scan-modes-01`
(`NETLAB-SCAN-MODES-IMPL-01`, T01–T10) dans `origin/a4-arena`, valider
l'arbre intégré, préserver les tickets déjà intégrés et publier la clôture
sur `origin/a4-arena` sans toucher à `main`.

## 2. Références Git

| Élément | Valeur |
|---|---|
| Branche source | `origin/feature/scan-modes-01` |
| HEAD source | `4d850246bb5e2bccbce6b99c11cebd39242d8263` |
| Branche cible initiale | `origin/a4-arena` |
| HEAD cible initial | `6606805dd92fa6ba8d0676a6ba16f5a389763ec1` |
| Base commune (merge-base) | `b7add939ec5583292e8a87c4f56a82bb651ba794` |
| Commits source à intégrer | 9 |
| Commits préalables de `a4-arena` depuis la base | 15 |
| Branche de travail d'intégration | `scan-modes/integration-closure-01` |
| Méthode | `git merge --no-ff origin/feature/scan-modes-01` (stratégie `ort`) |
| Conflits | aucun ; `cli.py` fusionné automatiquement |
| Commit d'intégration (merge) | `02666af6bec5bb74d89e541dd5c03d0567db945c` |
| Parent 1 (a4-arena) | `6606805dd92fa6ba8d0676a6ba16f5a389763ec1` |
| Parent 2 (scan modes) | `4d850246bb5e2bccbce6b99c11cebd39242d8263` |
| HEAD final publié sur `a4-arena` | commit de clôture documentaire enfant de `02666af6bec5bb74d89e541dd5c03d0567db945c` ; SHA complet vérifié après publication via `git ls-remote` / `git rev-parse` et consigné dans le checkpoint END et la réponse finale (un fichier ne peut pas contenir le SHA de son propre commit) |

## 3. Commits source intégrés

Ordre chronologique depuis la base commune `b7add939` :

1. `fa211e2` — `docs(scan-modes): add design documents for NETLAB-SCAN-MODES-IMPL-01`
2. `8d1db9b` — `docs(scan-modes): address design review findings F-01 to F-10`
3. `0527dd5` — `fix(scan-modes): address re-review findings NF-01 and NF-02 in design docs`
4. `ad92081` — `feat(scan-modes): make -sV optional and add targeted service detection pass (T01-T03)`
5. `c344aa0` — `feat(scan-modes): add --services/--os flags and auto_scan command (T04-T07)`
6. `3467baf` — `test(scan-modes): cover --services/--os wiring, preservation rules and auto_scan (T08)`
7. `5f642a2` — `docs(scan-modes): add pedagogical READMEs and record APPROVED code review (T09/T10)`
8. `4d01451` — `chore(scan-modes): record implementation, test and docs checkpoints`
9. `4d85024` — `chore(scan-modes): close the NETLAB-SCAN-MODES-IMPL-01 checkpoint chain`

## 4. Intégration réalisée

- Worktree isolée créée depuis `origin/a4-arena` (`6606805…`), branche
  `scan-modes/integration-closure-01` ; workspace principal non modifié.
- Merge non destructif `--no-ff` de `origin/feature/scan-modes-01` ; aucun
  rebase, aucune réécriture de la branche source, aucun force-push.
- Aucun conflit. La fusion automatique de `cli.py` combine les apports Scan
  Modes (`--services`, `--os`, `auto_scan`, `SERVICE_DETECTION_FLAGS`,
  pipeline étendu) avec les apports déjà présents dans `a4-arena` (VERIFY-01,
  CLI-UX-01, SCAN-01, etc.).
- Volumétrie du delta intégré depuis `origin/a4-arena` :
  **19 fichiers, 3840 insertions, 18 suppressions** — identique au périmètre
  du delta source `b7add939..4d85024` ; aucun fichier hors périmètre modifié.
- Le delta inverse depuis le parent source
  (`git diff HEAD^2 HEAD`) conserve exactement la volumétrie du delta
  `b7add939..6606805` de `a4-arena` : **33 fichiers, 5046 insertions,
  43 suppressions** — aucune fonctionnalité `a4-arena` perdue.
- Les 9 commits source et leur chaîne de checkpoints
  `sxag/memory/handoffs/sentinelx-scan-modes/` sont préservés dans
  l'historique.

## 5. Périmètre fonctionnel T01–T10

| Tâche | Livraison constatée sur l'arbre intégré |
|---|---|
| T01 | `detect/tcp_scan.py` : `PROFILE_FLAGS` sans `-sV` ni `--version-intensity` ; `SERVICE_DETECTION_FLAGS` séparé avec `-sV` et intensités 5/3/7 |
| T02 | `tests/test_tcp_scan.py` adapté et étendu ; 429 tests ciblés passent |
| T02b | `tests/test_pipeline_integration.py` compatible sans `-sV` ; tests passent |
| T03 | `run_service_detection_pass()` et `_run_nmap_svc()` présents ; consentement pris par l'appelant ; returncode non nul toléré si stdout XML exploitable ; échec propre sur stdout vide/absence nmap/timeout |
| T04 | `recon/device_fingerprint.py` : `run_os_detection() -> Optional[str]` attrape `DiscoveryFailed` et ne lève jamais ; timeout OS fixe 60 s ; XML tronqué jamais parsé |
| T05 | `cli.py` : `PipelineResult.active_ips`, étapes `services_detection` et `os_detection`, `_extract_open_ports()`, `_merge_service_versions()`, `_update_os_findings()` ; persistance des Findings d'origine enrichis via `dataclasses.replace()`, sans UUID orphelin ; re-scoring via `core/risk_scorer.py` uniquement |
| T06 | `scan --services` et `scan --os` combinables, attachés à `scan` uniquement ; `netlab --os 127.0.0.1` rejeté (code 2) |
| T07 | `auto_scan` présent avec workflow standard → présentation → proposition `-sV` → proposition `-O` indépendante ; préservation des résultats standard ; `--yes` et Ctrl-C/non-interactif (exit 130) couverts |
| T08 | Tests ajoutés dans `test_cli.py`, `test_tcp_scan.py`, `test_device_fingerprint.py` ; 429 passed |
| T09 | `detect/README.md` et `recon/README.md` mis à jour |
| T10 | `detect/README_scan_modes.md` créé ; revue de code `APPROVED` intégrée (`NETLAB-SCAN-MODES-IMPL-01-CODE-REVIEW.md`, `code-review.json`) |

## 6. Fichiers intégrés

Delta `origin/a4-arena..HEAD` (hors commit de clôture documentaire) :

### Code et tests

- `cli.py` (modifié)
- `detect/tcp_scan.py` (modifié)
- `recon/device_fingerprint.py` (modifié)
- `tests/test_cli.py` (modifié)
- `tests/test_tcp_scan.py` (modifié)
- `tests/test_device_fingerprint.py` (modifié)

### Documentation

- `detect/README.md` (ajouté)
- `detect/README_scan_modes.md` (ajouté)
- `recon/README.md` (ajouté)

### Documents de conception, revue et checkpoints source

- `agent-exchange/scan-modes/NETLAB-SCAN-MODES-DESIGN-01-DESIGN.md`
- `agent-exchange/scan-modes/NETLAB-SCAN-MODES-DESIGN-01-REQUIREMENTS.md`
- `agent-exchange/scan-modes/NETLAB-SCAN-MODES-DESIGN-01-TASKS.md`
- `agent-exchange/scan-modes/NETLAB-SCAN-MODES-IMPL-01-CODE-REVIEW.md`
- `agent-exchange/scan-modes/code-review.json`
- `sxag/memory/handoffs/sentinelx-scan-modes/*.md` (5 checkpoints source)

### Clôture documentaire (commit de clôture)

- `agent-exchange/scan-modes/NETLAB-SCAN-MODES-FINAL-INTEGRATION-REPORT.md` (ce rapport)
- `sxag/memory/handoffs/sentinelx-scan-modes-integration/*.md` (checkpoints START/STEP/RISK de la mission ; le checkpoint END est émis après publication avec le SHA final)

## 7. Résultats réels des tests sur l'arbre intégré

Exécutés dans la worktree `scan-modes/integration-closure-01` sur le commit
d'intégration `02666af6bec5bb74d89e541dd5c03d0567db945c` :

```text
$ TERM=xterm-256color python -m pytest tests/test_cli.py tests/test_tcp_scan.py tests/test_device_fingerprint.py tests/test_pipeline_integration.py -q
429 passed in 36.63s

$ TERM=xterm-256color python -m pytest tests/test_verify_sentinel.py tests/test_verify.py tests/test_verify_lot3.py tests/test_scan_phase.py tests/test_session_lock.py -q
128 passed in 80.66s

$ TERM=xterm-256color python -m pytest tests/test_smb_enum.py tests/test_cli_doctor.py -q
213 passed in 1.26s

$ TERM=xterm-256color python -m pytest tests/test_ports_json.py -q
39 passed in 0.22s

$ TERM=xterm-256color python -m pytest tests/test_scan_sudo.py tests/test_scan_confirmations.py -q
52 passed in 15.84s

$ git diff --check
propre (code de sortie 0)
```

Total des suites obligatoires : **809 passed**, complété par **52 passed**
pour SCAN-SUDO-01 et les confirmations de scan.

### Sensibilité d'environnement connue (réserve)

Sous un environnement sans couleur (`TERM=dumb`, `NO_COLOR` non défini), la
première commande produit **427 passed, 2 failed** : les deux tests
`TestOperationalMessages` de `tests/test_device_fingerprint.py`
(`test_pass_one_progress_label_is_operational`,
`test_pass_two_progress_label_is_operational`) ne voient pas les frames
intermédiaires Rich. Ce comportement est :

- **préexistant** : reproduit à l'identique sur la base `a4-arena` (`6606805`)
  et sur la source (`4d85024`) dans deux worktrees temporaires dédiées ;
- **déjà documenté** dans `docs/IMPLEMENTATION-TRACKING.md` (section
  CLI-UX-01-B : échec sous Rich 15.0.0, prouvé sur baseline, indépendant des
  corrections) ;
- **non lié à l'intégration** : les deux tests passent sous
  `TERM=xterm-256color` (ou `NO_COLOR=1 TERM=xterm-256color`), et la suite
  complète passe alors à 429/429.

Aucun code n'a été modifié pour contourner cette sensibilité d'affichage.

## 8. Contrôles architecturaux et contrats Scan Modes

Vérifiés par inspection/AST et exécution sur l'arbre intégré :

- `PROFILE_FLAGS` : `{'normal': ['-T3'], 'stealth': ['-sS', '-T2'], 'aggressive': ['-T4']}` — aucun `-sV`.
- `SERVICE_DETECTION_FLAGS` : chaque profil contient `-sV` avec
  `--version-intensity` 5/3/7 ; jamais fusionné dans `PROFILE_FLAGS`.
- `--services` et `--os` présents dans `scan --help` et absents de l'aide
  globale ; `netlab --os 127.0.0.1` rejeté (code 2).
- `auto_scan` présent dans l'aide globale et `auto_scan --help` fonctionnel.
- `run_os_detection()` retourne `Optional[str]`, attrape `DiscoveryFailed`,
  timeout fixe de 60 s dans `_run_nmap_os()`, aucun parsing de XML tronqué.
- Aucun `print()` dans `cli.py`, `detect/tcp_scan.py`,
  `recon/device_fingerprint.py`, `knowledge/ports_lookup.py`,
  `core/risk_scorer.py`.
- Aucun import `sqlite3` dans les modules de production hors
  `core/database.py` (l'import du harness `sxag/harness/c06_linux/driver.py`
  est préexistant et inchangé).
- Aucun calcul de score hors `core/risk_scorer.py` ; seules les
  initialisations `risk_score=None` des objets `Finding` subsistent dans les
  modules scanners.
- Aucun UUID orphelin : `_merge_service_versions()` met à jour les Findings
  TCP d'origine via `dataclasses.replace()` et ne persiste jamais les
  Findings `-sV` temporaires.

## 9. Préservation des tickets et périmètres existants

| Périmètre | Preuve sur l'arbre intégré |
|---|---|
| VERIFY-01 | `_verify_closure_authorized`, `sentinel.new_port`, `is_valid_port`, `_verify_control`, `_run_verify` présents dans `cli.py` ; suites VERIFY/scan/session : `128 passed` |
| SCO-03 | `knowledge/ports.json` et `knowledge/ports_lookup.py` inchangés par le merge ; `tests/test_ports_json.py` : `39 passed` ; R-09 maintenue (non branché au pipeline de production) |
| CLI-01 | La résolution option B déjà présente dans `a4-arena` est conservée ; `tests/test_smb_enum.py` et `tests/test_cli.py` passent (213 + 429) |
| CLI-UX-01 | Messages et libellés français préservés ; `tests/test_cli.py` : `429 passed` |
| TOOL-01 | Aucun fichier TOOL-01 modifié ; `tests/test_cli_doctor.py` et `tests/test_smb_enum.py` : `213 passed` |
| SCAN-01 | Contrats timeout/XML/états TCP préservés ; `test_tcp_scan.py`, `test_pipeline_integration.py` et suites scan inclus dans les `429 passed` |
| SCAN-SUDO-01 | Mécanisme de sudo ciblé non modifié ; `tests/test_scan_sudo.py` + `tests/test_scan_confirmations.py` : `52 passed` |
| D6-C3 | Exclu du périmètre ; aucun changement dans `sentinel/` (`git diff origin/a4-arena HEAD -- sentinel/` vide) |

## 10. Réserves et limites

- **Réserve non bloquante (environnement)** : les 2 tests
  `TestOperationalMessages` dépendent de la capacité de rendu Rich à capter
  des frames intermédiaires ; ils échouent sous `TERM=dumb` sans `NO_COLOR`
  et passent avec `TERM=xterm-256color`. Échec préexistant sur `a4-arena` et
  sur `feature/scan-modes-01`, déjà consigné dans le suivi CLI-UX-01-B.
- **Limite de validation** : la validation d'intégration repose sur les suites
  automatisées (nmap/sudo simulés) ; aucun scan Nmap réel ni aucune passe sudo
  privilégiée n'ont été exécutés dans cette mission.
- **Espace blanc préexistant dans les documents source** :
  `git diff --check origin/a4-arena HEAD` signale des fins de ligne avec
  espaces dans les documents Markdown ajoutés par les commits source
  (design/requirements/tasks/review), héritées de `feature/scan-modes-01`.
  Elles n'ont pas été réécrites pour préserver l'identité du contenu source ;
  `git diff --check` sur l'arbre de travail est propre (code de sortie 0).

## 11. Registre et documentation

- `docs/IMPLEMENTATION-TRACKING.md` : aucune entrée `NETLAB-SCAN-MODES` ou
  `SCAN-MODES` n'existait dans ce fichier ; conformément à la consigne
  conditionnelle, il n'est pas modifié.
- `docs/MASTER-REFERENCE.md` : non modifié.
- Le présent rapport constitue le registre de clôture de
  `NETLAB-SCAN-MODES-IMPL-01`.

## 12. Protections transversales et publication

- `main` : inchangée (`8366722f742fcab0c76881b3b74629025b84eb44`).
- `origin/feature/scan-modes-01` : inchangée
  (`4d850246bb5e2bccbce6b99c11cebd39242d8263`).
- `stash@{0}` et les autres stashes : non touchés.
- `opencode.json` et sa sauvegarde : non touchés.
- Workspace principal : non modifié (fichiers non suivis préexistants
  conservés).
- Aucun force-push, aucun reset destructif, aucune réécriture de l'histoire
  source.
- Publication sans force : `git push origin scan-modes/integration-closure-01:a4-arena`.
  Le HEAD final publié est vérifié après publication via
  `git ls-remote origin refs/heads/a4-arena` et `git rev-parse origin/a4-arena`.

## 13. Statut final

**NETLAB-SCAN-MODES — CLOSED — PASS WITH RESERVATIONS**

**INTEGRATED ON a4-arena**

**main — UNCHANGED**

---

*Rapport de clôture NETLAB-SCAN-MODES — mission NETLAB-SCAN-MODES-INTEGRATION-AND-FINAL-CLOSURE-01.*
