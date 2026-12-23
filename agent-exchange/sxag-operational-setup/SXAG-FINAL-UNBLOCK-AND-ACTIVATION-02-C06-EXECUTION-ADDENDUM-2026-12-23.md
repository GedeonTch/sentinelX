# SXAG-FINAL-UNBLOCK-AND-ACTIVATION-02 — Addendum C06 réel du 2026-12-23

**Mission :** `SXAG-FINAL-UNBLOCK-AND-ACTIVATION-02`
**Date :** 2026-12-23
**Branche :** `sxag/final-unblock-activation-02`
**Worktree d'exécution :** `/home/anonymous/sentinelx-final-unblock-activation-02`
**HEAD au moment de l'exécution :** `b05b35f1bb60a947cb724eff4a1269d2f0db7c52`
**Statut final inchangé :** **`BLOCKED`**

> Le propriétaire a exécuté lui-même le wrapper privilégié dans son terminal interactif et a saisi son mot de passe sudo uniquement dans ce terminal. Aucun mot de passe n'a été lu, affiché, journalisé, copié ni transmis à l'agent. Le résultat réel est un nouveau bundle distinct dont le verdict est `FAIL` (détection négative attendue du cas C construit) ; il n'est ni converti ni présenté comme `PASS`.

---

## 1. Exécutions enregistrées

Deux répertoires distincts ont été produits par le wrapper dans `sxag/evidence/lot-5/opencode-desktop/c06-privileged/` :

| Répertoire | Mode | Confirmation | Statut final | Run / bundle |
|---|---|---|---|---|
| `20261223T042111Z` | `execute` | refusée par le propriétaire | `BLOCKED` / `NOT_EXECUTED`, code 2, `owner declined the privileged execution; no sudo command was run` | aucun run, aucun sudo |
| `20261223T042235Z` | `execute` | confirmée par le propriétaire (`C06`) | `FAIL`, code 1, `launcher verdict FAIL; owner review of the bundle is required` | run `5170363a-2cd5-4f88-9b2a-decb4eb34375` |

- `summary.json` du run refusé : SHA-256 `8688080f8ba14d3a10328ebca1ca4ba97f82090df302eaafe90cf135990ad7ab`.
- `summary.json` de l'exécution confirmée : SHA-256 `b5b3236d4b2aa47b6d9298edf835b41e9705fd3d75af4462279559a2eadd0aa4`.
- Script exécuté : `/home/anonymous/sentinelx-final-unblock-activation-02/scripts/sxag-c06-privileged-validation.sh`, SHA-256 `d83b6ed5a21f59d9b95b999e12c286f1ae047e0dcc7d23107a4d06c25a85d21a`.

### 1.1 Contrôles du wrapper pour `20261223T042235Z`

| Étape | Résultat | Détail |
|---|---|---|
| Préconditions C06 | `PASS` | `preflight` non-root `check=ok`, `failed=[]` |
| Tests ciblés C06 | `PASS` | `178 passed, 1 skipped in 24.37s` |
| Installation Lot 4B existante | `PASS` | métadonnées puis phase complète : lanceur, juge de confiance, venv runtime et deux fichiers root-only vérifiés ; `repo_path=/home/anonymous/sentinelX-lot4b` |
| `sudo python3 -m sxag.harness.c06_linux.installer --check` | `PASS` | `check=ok`, aucune installation, réinstallation, désinstallation ni reconstruction |
| Lanceur `/usr/local/sbin/sxag-c06-run` | `FAIL` (code 1) | driver achevé sans erreur, isolation I01–I10 `PASS`, seul le cas C construit est classé `FAIL` |
| `verify-bundle` natif | `PASS` | 14 fichiers manifestes contrôlés, 0 erreur |
| Copie dédiée du bundle | `PASS` | copie identique au bundle natif (16 fichiers présents, arborescence et SHA-256 identiques) |
| `verify-bundle` copie | `PASS` | 14 fichiers manifestes contrôlés, 0 erreur |
| Preuves protégées | `PASS` | manifeste scellé `desktop-2.5.1` vérifié avant/après (16/16), hashes inchangés |
| Nettoyage | vérifié | compte `c06-5170363a2cd5` absent, scope `c06-5170363a2cd5.scope` absent, verrou `/run/lock/sxag-c06-run.lock` régulier `root:root 0600` |

Bundle natif : `/home/anonymous/sentinelX-lot4b/sxag/evidence/lot-4b/5170363a-2cd5-4f88-9b2a-decb4eb34375`.
Copie dédiée versionnée : `sxag/evidence/lot-5/opencode-desktop/c06-privileged/20261223T042235Z/bundle`.

### 1.2 Empreintes du bundle `5170363a-2cd5-4f88-9b2a-decb4eb34375`

| Artefact | SHA-256 | Taille |
|---|---|---|
| `bundle/c06-linux-proof.json` | `5788d49df51eb1977e6989d0ec2a9581c9638c8271a4fdd9b263a8f43bcec404` | 9 822 octets |
| `bundle/verdict.json` | `53e32d96ef607935d7b3a5f9923bda79d80f006a20f25ad1ee3ebe12cf070989` | 1 017 octets |
| `bundle/manifest.json` | `16c7424cd72ad4c79b24efac15463eade367d61333349eeba8d4275184315f93` | 1 467 octets |

Vérification par le vérificateur existant `verify_c06_bundle()` (sans affaiblissement) :

- `result=FAIL`, `verdict=FAIL`, `run_id=5170363a-2cd5-4f88-9b2a-decb4eb34375`, `files_checked=14` ;
- motifs : `verdict C06 non PASS: FAIL` et `classification C06 non PASS presente` ;
- preuve et manifeste couverts par le manifeste, empreinte de preuve concordante, matrice de verdict calculée identique au verdict déclaré ;
- aucun fichier manquant, aucun digest divergent, aucune erreur d'isolation.

---

## 2. Analyse du verdict `FAIL` : détection négative attendue

Le bundle réel confirme :

- fonctionnel : `cases_a=3`, `cases_b=3`, `cases_c=1`, `e_new_events=7` pour `expected_events=7`, `findings_count=4`, `unattributable=0`, `driver_completed=true`, `driver_exit_code=0`, `errors=[]` ;
- isolation : `I01` à `I10` tous `PASS` (compte éphémère, scope systemd, verrou, chemin d'élévation étroit, nettoyage, bases SQLite dédiées) ;
- classifications : 6 événements `PASS` (3 cas A liés à un Finding, 3 cas B sans Finding), 1 événement `FAIL` correspondant au **cas C construit** :
  - événement `f42e01d3-914b-4f39-8ed4-2db4590300a7` (`new_host`, IP `192.0.2.15`) ;
  - Finding `21c18208-54d5-4e41-ae69-3eab76c47e2c` persisté sans `finding_id` dans `events.details` ;
  - `scenario_claims.case_c.link_called=false` : la liaison `sentinel_link_finding()` est volontairement absente ;
  - classification C.2.1 règle 5 : « liaison absente, incohérence confirmée » → `FAIL`.

Ce comportement est identique par nature au bundle historique `48bcecae-f9b8-4c55-822e-222ee68bc996` : **`EXPECTED NEGATIVE DETECTION`**, pas une régression fonctionnelle ni un échec d'infrastructure. Le harnais C06 construit toujours le cas C et sa matrice `decide_verdict` impose alors un verdict global `FAIL` (`sxag/harness/c06_linux/README.md` §Scénarios A/B/C). Aucun `PASS` n'est fabriqué, le harnais, le juge, le vérificateur et les preuves ne sont pas modifiés.

Conséquences strictes :

- le bundle `5170363a…` est un **nouveau bundle réel distinct** conservé, mais ce n'est pas un bundle C06 `PASS` ;
- `verify_c06_bundle()` retourne `FAIL` ; la gate Lot 6 exige un bundle sémantiquement `PASS` et ne convertit jamais `FAIL` en `PASS` ;
- **C06 pour la gate d'activation reste `BLOCKED`** ; le statut `PASS` ne peut pas être atteint avec le contrat C06 actuel qui inclut le cas C. Toute évolution du contrat (par exemple une voie positive distincte ou une décision propriétaire sur la portée du cas C) relèverait d'une décision et d'une autorisation propriétaire explicites distinctes, non prises dans cette mission.

Le bundle historique `48bcecae…` reste `FAIL` et intact ; le bundle `5170363a…` est conservé comme preuve réelle du 2026-12-23 ; le run refusé `20261223T042111Z` reste `NOT_EXECUTED`/`BLOCKED`.

---

## 3. Impact sur C11, Lot 6 et le Registry réel

- **C11 externe inchangé :** `verify_c11_evidence()` reste `PASS` avec la review `1703f508-4d73-496a-9e87-6a3e3423b578` (session Copilot CLI `108b7982-6c8f-4297-b8fd-467b48cbb37f`, verdict `CONFORME AVEC RÉSERVES`) ; le RunResult immuable `e3893945-1826-474d-9d83-c66d4d29333d` reste SHA-256 `293fd2875186d403fc43d9e737980182ec5799ea8b8507d1262cf52992054571`, `overall=PARTIAL`, `C06=BLOCKED`, `C11=BLOCKED`, `reviewer_ref=NOT VERIFIED`.
- **Registry réel non muté avant/après :** `verify()` retourne `status=OK`, `events=2`, `committed_seq=2`, `state_digest=f2b3303d6621f3709a00816ad869c46beac8dc5f829a2734632c6209b76e0d84`, `snapshot_event_hash=425fd47cc0839e1c014e6421d11bf06327cd7ef83ca8be781d557964b91efd87`, `core_releases=1`, `adapter_releases=1`, `compatibility_records=0`, `runs=0` ; `registry.toml` SHA-256 `6f4e2fd6688889c975d57ec9d81d376b50ca43100ebb08044ab81b6125ae0ac6` et `events.jsonl` SHA-256 `acf569dd0e57727a8b8e3e1b57d01f6ecb08f30d37c8ad28f557699e07a31aad`, taille et mtime inchangés.
- Release `adapter:opencode-desktop:0.1.0:cb286ec8…` toujours absente du Registry réel ; `activation_authorization_ref=null` ; aucune autorisation d'activation propriétaire stricte n'est fournie ; aucune écriture `activation_authorized`, aucune activation `FULL`.
- La gate Lot 6 reste **`BLOCKED`** (C06 non `PASS`, release absente du Registry, autorisation d'activation absente). L'autorisation de mission ne vaut pas autorisation d'activation.
- Diagnostic complémentaire de gate sans aucune écriture réelle : sur le Registry réel, `evaluate_activation_gate(manifest, state)` rend `BLOCKED` / `adapter release absente du Registry` ; sur une copie isolée temporaire avec autorisation synthétique de diagnostic (non réelle, non enregistrée), la gate rend `BLOCKED` / `C06 non etabli: verdict C06 non PASS: FAIL; classification C06 non PASS presente` en pointant le bundle `5170363a…`. L'état isolé reste `PENDING`, `activation_authorization_ref=""`, seuls les événements d'enregistrement `PREPARE`/`COMMIT` existent, aucune activation ; le Registry réel est vérifié identique avant/après (`state_digest=f2b3303d…`).

---

## 4. Verdict final

**`BLOCKED`** — inchangé.

- `READY_FOR_OWNER_APPROVAL` : non atteint, car aucun bundle C06 sémantiquement `PASS` n'existe avec le contrat actuel et l'approbation propriétaire n'est pas acquise.
- `FULL_ACTIVATED` : non atteint, sans C06 `PASS`, sans autorisation propriétaire stricte liée au tuple exact et sans activation effective dans le Registry réel.
- Exécution privilégiée réelle : **effectuée le 2026-12-23 par le propriétaire** ; résultat brut **`FAIL`**, détection négative attendue du cas C construit ; **aucun `PASS` fabriqué ou converti**.

## 5. Décisions propriétaire ouvertes

1. Revoir le bundle réel `5170363a-2cd5-4f88-9b2a-decb4eb34375` et confirmer la lecture `EXPECTED NEGATIVE DETECTION` du cas C (le wrapper indique `owner_review_required=yes`, `c06_validation_declared=no`).
2. Si un bundle C06 `PASS` est requis pour la gate Lot 6, décider et autoriser explicitement une évolution de contrat distincte (sans réécrire le FAIL ni affaiblir le juge) ; aucune modification n'a été faite en ce sens.
3. Si l'activation reste souhaitée après preuves complètes, fournir une autorisation propriétaire stricte distincte (référence, décision `AUTHORIZED`, `owner_ref`, tuple exact, capabilities, date, périmètre, conditions, compensations). Aucune écriture dans le Registry réel avant cette décision.
