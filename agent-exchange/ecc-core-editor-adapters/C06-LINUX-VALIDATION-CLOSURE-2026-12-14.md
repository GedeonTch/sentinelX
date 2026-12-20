# C06 Linux — Rapport définitif de clôture

**Projet :** SentinelX × SXAG  
**Ticket :** Lot 4B — C06 Linux — Validation réelle de l'isolation  
**Branche :** `sxag/lot-4b-c06-linux`  
**Commit technique final :** `920d2db29dd9f11bfb22504dee5b11721364ac6b`  
**Run de référence :** `e1b85a1f-431e-4253-8dd3-3b56ce37c487`  
**Date de clôture documentaire :** 14 décembre 2026  
**Statut officiel :** `CLOSED — TECHNICAL VALIDATION COMPLETED`

**Périmètre exact :** C06 Linux — validation réelle du mécanisme d'isolation, d'exécution contrôlée, de nettoyage et de production des preuves.

---

## 1. Décision de clôture

Le sous-ticket C06 Linux est **clos** au titre de la validation technique réelle de son mécanisme d'isolation et de production de preuves.

Cette clôture ne signifie **pas** que le Lot 4B complet est terminé, ni qu'un adapter ECC est accepté, ni que la validation fonctionnelle globale SentinelX est achevée. Elle porte uniquement sur le périmètre C06 Linux décrit ci-dessus.

| Élément | Résultat |
|---|---|
| Isolation I01–I10 | **PASS** (10/10) |
| Détection du scénario C | **PASS** — comportement attendu |
| Verdict fonctionnel brut du run | **FAIL** (code 1) — attendu par le scénario négatif |
| Vérification du bundle | **PASS** — 14 fichiers, zéro erreur |
| Mission technique C06 Linux | **CLOSED — TECHNICAL VALIDATION COMPLETED** |

Le verdict brut `FAIL` **ne doit jamais être présenté comme un PASS**. Il est la conséquence contractuelle de la détection d'un Finding orphelin construit volontairement par le scénario C (voir §8). Le dispositif d'isolation, lui, est intégralement PASS.

---

## 2. Environnement réel et tuple testé

Vérifications effectuées sur la machine du propriétaire :

| Élément | Valeur observée |
|---|---|
| Système | Linux Mint 22.1 (Xia), x86_64 |
| Noyau | `7.0.0-43-generic` |
| systemd | `255 (255.4-1ubuntu8.19)` |
| Python | `3.12.3` (dépôt et runtime `/opt/sxag-c06/venv/bin/python`) |
| Dépôt | `/home/anonymous/sentinelX-lot4b` |
| Branche | `sxag/lot-4b-c06-linux` |
| Commit | `920d2db29dd9f11bfb22504dee5b11721364ac6b` |
| Version de suite | `4b.1` |
| Lanceur installé | `/usr/local/sbin/sxag-c06-run`, SHA-256 `d52e4e79857bb1f7c653660ff7cef4ab812aa1f8d6d2653c58250991b866d799` |
| Juge de confiance | `/opt/sxag-c06/trusted/`, `verify.py` SHA-256 `0da034c32f12242f2992a18711f7bb04c894a2abc861a15bdfd535300b8a2010`, `proof.py` `f8fd688b87b8c330442ab8889ef0223c1c474c2b3cb7a3f46b5997d98fa5cf2b`, `constants.py` `9e969b33603a04e5ff17a0f1ded94672a7e23aeff4eea4f08dd3ca72d3f4bd24` |
| Sudoers C06 | `/etc/sudoers.d/sxag-c06`, SHA-256 `6d442578e13ca57cc947154bcfb1cf537ac39490202fcd2a0ea763c3d900baa1` |
| Run de référence | `e1b85a1f-431e-4253-8dd3-3b56ce37c487` |
| Compte / scope | `c06-e1b85a1f431e` / `c06-e1b85a1f431e.scope` |

Le contexte du run consigne `repo_commit = 920d2db…` et `repo_dirty = true` : l'arbre de travail contenait les bundles de preuve non suivis, préservés par conception. Le code exécuté correspond bien au commit `920d2db`.

---

## 3. Historique synthétique des cinq incidents précédents

Les cinq incidents ci-dessous ont tous été traités en **fail-closed**. Aucun n'a été masqué par un PASS de complaisance.

| # | Date / commit | Symptôme observé | Correctif | Conséquence du run |
|---|---|---|---|---|
| 1 | 2026-12-13 — `5f5ab37` | La chaîne `rich==15.0.0 PyYAML==6.0.3 typer==0.27.2` était passée comme **un seul argument** à `pip install` (subprocess sans shell) ; pip la refusait comme exigence unique invalide. L'installateur échouait. | Chaque exigence épinglée devient un argument `argv` distinct ; `shell=False` conservé. | Aucun run C06 : échec à la construction du venv runtime, avant tout compte ou scope. |
| 2 | 2026-12-13 — `40ce590` | La sonde post-pip exécutait `print(rich.__version__)` ; l'attribut a disparu dans rich 15.0.0. L'installateur échouait alors que les dépendances étaient installées et importables. | Sonde fondée sur les vrais modules et sur `importlib.metadata` avec les noms de distribution PyPI ; échec explicite si une version diffère. | Aucun run C06 : échec à la validation du runtime, avant tout compte ou scope. |
| 3 | 2026-12-13 — `7823f32` | `systemd-run --scope --pipe` est refusé par systemd 255 (`--pty/--pipe is not compatible in timer or --scope mode`) ; le scope n'était jamais créé et le driver n'était jamais exécuté. | Retrait de `--pipe` ; capture des sorties conservée par `Popen(stdout=driver.log, stderr=STDOUT)`. | Run 3 `346022b1-729e-47d2-a72a-2dfce291e5fb` : **BLOCKED**, aucune enveloppe produite, barrière non franchie, compte et HOME conservés. |
| 4 | 2026-12-13 — `a96481a` | `scope_finished()` supposait que `systemctl show --value` restituait les propriétés dans l'ordre demandé. systemd 255 les renvoie dans son propre ordre (observé : `LoadState` avant `ActiveState`) ; un scope réellement terminé était déclaré `ActiveState='not-found' inattendu`. | Lecture sans `--value`, correspondance par **nom** de propriété, présence unique exigée, refus des réponses incomplètes ou dupliquées. | Run 4 `1cdbd873-e08f-441c-beba-69084886ae64` : driver `exit 0` et enveloppe signée, mais **BLOCKED** par la barrière de suppression ; compte et HOME conservés. |
| 5 | 2026-12-14 — `920d2db` | Le juge s'exécutait **avant** `finalize()` : il ne voyait ni `after_run` ni `released_at` (I06 FAIL). Le relevé `cgls_during` n'était pris qu'après 5 s, qu'un driver court dépassait (I07 FAIL). Enfin, `finalize()` réécrivait la copie des observations après le manifeste, ce qui faisait diverger le digest de `launcher-observations.json`. | Observations définitives figées avant le juge ; sonde `flock` indépendante ; copie sans écriture post-copie ; relevé `cgls` immédiat au premier processus observé ; libération du verrou en dernier, consignée dans un journal root hors manifeste. | Run 5 `a91db845-0332-458b-93a5-364eb7a2bf64` : **BLOCKED** (I06 FAIL, I07 FAIL, divergence de digest). La barrière avait été franchie, donc le compte et le HOME ont été supprimés. Bundle conservé. |

Les comptes et HOMEs des runs 3 et 4 (`c06-346022b1729e`, `c06-1cdbd873e08f`) restent présents et n'ont pas été supprimés par cette clôture. Les bundles des runs 3, 4 et 5 sont conservés intacts.

---

## 4. Corrections finales — commit `920d2db`

Le commit `920d2db29dd9f11bfb22504dee5b11721364ac6b` est le commit technique final, poussé sur `origin/sxag/lot-4b-c06-linux`. Il ne modifie que :

- `sxag/harness/c06_linux/launcher.py` ;
- `sxag/harness/c06_linux/verify.py` ;
- `tests/test_sxag_c06_linux.py`.

### 4.1 Cycle de vie du verrou (I06)

- les observations définitives (`lock.after_run`, `lock.held_at_judgment`) sont figées **avant** l'exécution du juge ;
- `released_at` est **absent** du bundle au moment du jugement : aucun état futur n'est présenté comme réalisé ;
- le verrou reste tenu pendant le jugement et pendant la copie des preuves ;
- le juge exécute une **sonde `flock` indépendante** sur `/run/lock/sxag-c06-run.lock` : `EWOULDBLOCK` prouve que le lanceur le détient encore ; une acquisition ou une erreur ne donne jamais PASS ;
- après le scellement, le répertoire d'échange est supprimé, puis le verrou est libéré **en dernier** ; la libération réelle est horodatée et consignée dans un journal root `0600` :
  `/run/sxag-c06/release-e1b85a1f-431e-4253-8dd3-3b56ce37c487.json` ;
- le journal contient le `manifest_sha256` du bundle scellé et `release_verified: true` ; il est **hors du manifeste** et n'est jamais réinjecté dans les observations.

### 4.2 Relevé `systemd-cgls` (I07)

- `cgls_start` et `cgls_end` sont conservés ;
- `cgls_during` est capturé **immédiatement au premier processus réellement observé** dans `cgroup.procs`, puis rafraîchi périodiquement ;
- chaque relevé consigne `cgls_during_at`, `cgls_during_trigger` (`process-observed` ou `periodic`) et `cgls_during_procs` ;
- aucun relevé n'est fabriqué si le groupe est vide ; le contrôle reste bloqué sans preuve ;
- le juge vérifie la cohérence : déclencheur valide, horodatage antérieur à la fin observée du driver, PID du relevé présents dans les échantillons `procs_during`, relevé non inexploitable refusé.

### 4.3 Scellement du bundle

- le juge calcule le manifeste sur des fichiers **définitifs** ;
- la copie des preuves ne modifie plus aucun octet après le manifeste ;
- `launcher-observations.json` reste couvert par le manifeste ;
- aucune vérification de digest n'a été désactivée et aucun fichier n'a été exclu ;
- les tests ajoutés couvrent le cycle complet verrou → jugement → copie → libération, l'absence de divergence de digest, la détection d'altération et les cas I06/I07 négatifs.

Aucune protection n'a été affaiblie : pas de déplacement de `finalize()` avant `run_judge()`, pas de suppression d'I06, pas de désactivation de contrôle.

---

## 5. Run de référence — résultats vérifiés

Run : `e1b85a1f-431e-4253-8dd3-3b56ce37c487`  
Bundle : `sxag/evidence/lot-4b/e1b85a1f-431e-4253-8dd3-3b56ce37c487/`

### 5.1 Chronologie

| Heure UTC (2026-12-13) | Événement observé |
|---|---|
| `22:16:23.635559` | début du contexte du run |
| `22:16:23.770844` | verrou exclusif acquis |
| `22:16:24.631040` | compte `c06-e1b85a1f431e` (uid 1003) créé |
| `22:16:25.236367` | sonde de second lancement : **refusée** (`exit_code: 2`) |
| `22:16:25.382438` | `cgls_during` immédiat, `trigger=process-observed`, PID `[203798]` |
| `22:16:29.584951` | fin du driver observée, `exit_code: 0`, `timed_out: false` |
| `22:16:30.813752` | compte supprimé ; HOME retiré |
| `22:16:30.833813` | `held_at_judgment: true` (verrou encore tenu) |
| `22:16:31.149423` | libération du verrou, après scellement ; `release_verified: true` |

### 5.2 Fonctionnel

| Indicateur | Valeur |
|---|---|
| Driver terminé | oui, `exit 0` |
| Événements attendus | 7 |
| Événements neufs | 7 |
| Findings | 4 |
| Cas A | 3 |
| Cas B | 3 |
| Cas C | 1 |
| Non attribuables | 0 |

Le delta est cohérent : 7 événements attendus, 7 observés, aucun non attribuable.

---

## 6. Contrôles d'isolation I01–I10

Tous les contrôles sont **PASS** dans `c06-linux-proof.json` et dans `verdict.json`.

| Check | Statut | Preuve observée (résumé) |
|---|---|---|
| I01 | PASS | compte `c06-e1b85a1f431e` unique, uid 1003, absent avant, supprimé après, HOME retiré |
| I02 | PASS | shell nologin, mot de passe verrouillé, aucune clé/cron/at/service, aucune session, jamais connecté |
| I03 | PASS | lanceur `/usr/local/sbin/sxag-c06-run` root:root 0755, parents non inscriptibles, empreinte `d52e4e79…` conforme ; juge de confiance root:root 0444, empreintes conformes ; code du dépôt jamais exécuté en root |
| I04 | PASS | verrou `/run/lock/sxag-c06-run.lock` root:root 0600, fichier régulier, chemin unique |
| I05 | PASS | règle sudoers unique limitée au lanceur, sans NOPASSWD, `visudo` validé, aucun autre fragment ne vise c06 |
| I06 | PASS | acquisition avant le compte, second lancement refusé, maintien au jugement confirmé par sonde indépendante, libération réelle après scellement (voir §7) |
| I07 | PASS | scope `c06-e1b85a1f431e.scope` dédié, `Delegate=no`, `CapEff` nul, `cgroup.procs` suivi au démarrage/pendant/fin, `cgls` start/during/end, descendants rattachés par le noyau (8 relevés) |
| I08 | PASS | aucun processus du UID du run hors du groupe sur la fenêtre (scans start/during/end, 8 échantillons) |
| I09 | PASS | fin vérifiée (groupe vide, aucun processus résiduel, sortie 0) avant suppression du compte, du HOME et du répertoire |
| I10 | PASS | bases temporaires dédiées vérifiées deux fois : `PRAGMA database_list` + `realpath` + `stat` côté driver (0600, sous HOME, requête exacte) et audit root indépendant |

Le détail complet, y compris les motifs et les empreintes, est dans `c06-linux-proof.json` ; le tableau ci-dessus n'en est qu'une synthèse.

---

## 7. Preuves I06 et I07 du run de référence

### 7.1 I06 — verrou

| Élément | Valeur observée |
|---|---|
| Acquisition | `2026-12-13T22:16:23.770844+00:00`, avant la création du compte (`22:16:24.631040`) |
| Ordre verrou → compte | `acquired_before_account_creation: true` |
| Sonde mi-run | `ran: true`, `refused: true`, `exit_code: 2`, à `22:16:25.236367` |
| État après run | fichier présent, régulier, `uid=0`, `gid=0`, mode `0o600` |
| Maintien au jugement | `held_at_judgment: true`, `held_at: 2026-12-13T22:16:30.833813+00:00` |
| `released_at` dans le bundle | **absent** — aucun état futur |
| Sonde indépendante du juge | `held: true` (flock détenu, `EWOULDBLOCK`) |
| Libération réelle | `2026-12-13T22:16:31.149423+00:00`, après scellement |
| Journal de libération | `/run/sxag-c06/release-e1b85a1f-431e-4253-8dd3-3b56ce37c487.json`, root:root 0600 |
| Vérification de libération | `held_before_release: true`, `release_verified: true`, `run_dir_removed: true` |
| Manifeste au moment de la libération | `manifest_sha256 = 4f41c04f4ab669be843165992d0af835412f06954a3507c5ece4bcfe081a5354` |

Le verrou est resté tenu pendant tout le jugement et le scellement. Le journal de libération est **hors du manifeste** : le bundle reste scellé sur des observations définitives, et la libération réelle est consignée au moment où elle se produit.

### 7.2 I07 — cgroup et `systemd-cgls`

| Élément | Valeur observée |
|---|---|
| `ControlGroup` vérifié | `/system.slice/c06-e1b85a1f431e.scope` |
| Chemin sysfs | `/sys/fs/cgroup/system.slice/c06-e1b85a1f431e.scope` |
| `Delegate` | `no` |
| `cgls_start` | arbre réel avec le processus `203798` |
| `cgls_during` | relevé à `22:16:25.382438`, `trigger=process-observed`, PID `[203798]` |
| Corrélation | PID `203798` présent dans les 8 échantillons `procs_during` (de `22:16:25.073563` à `22:16:29.055758`) |
| Fin du driver | observée à `22:16:29.584951`, `exit 0` |
| `procs_end` | `[]` |
| `cgls_end` | `scope déjà collecté (sysfs absent)` — état terminal réel après `--collect` |
| Descendants | `setsid` + double fork rattachés par le noyau, index 0 et 1 |

Le relevé `cgls_during` a bien été pris **pendant** la vie du driver, avant sa fin observée, et il est corrélé aux PID réellement lus dans `cgroup.procs`.

---

## 8. Classifications A/B/C et signification du verdict FAIL

| Cas | Nombre | Événements | Lecture |
|---|---|---|---|
| A | 3 | `57bceca2…` (`new_host`), `d170c339…` (`new_port`), `f235c9a7…` (`mac_change`) | Finding créé et lié par `finding_id` — PASS |
| B | 3 | `13e5d184…` (`host_not_observed`), `57cb3e56…` (`new_host` whitelisté), `c0b6555d…` (`host_ports_initialized`) | Absence normale ou whitelist — PASS |
| C | 1 | `4fc333fe-7ddb-4a38-b25b-5e28aff86876` (`new_host`) | Finding `e877b5e1-0a4e-4437-9bf7-0d46ffa689c0` persisté **sans `finding_id`** dans `events.details` — liaison absente, incohérence confirmée (C.2.1 règle 5) — **FAIL attendu** |
| Non attribuable | 0 | — | Aucun événement incohérent ou non classable |

Le scénario C est **construit volontairement** : un Finding est persisté et l'appel de liaison n'est pas effectué. Le classifieur doit détecter cette anomalie et produire un `FAIL` fonctionnel. C'est précisément ce qui est observé.

La matrice de verdict est la suivante :

1. toute isolation non PASS → `BLOCKED` ;
2. driver inachevé ou preuve non authentifiée → `BLOCKED` ;
3. cas C confirmé (ou violation fonctionnelle) → `FAIL` ;
4. événement non attribuable ou delta incohérent → `BLOCKED` ;
5. sinon → `PASS`.

Ici, toutes les isolations sont PASS, le driver est terminé, et le cas C est confirmé : le verdict global est donc **`FAIL` (code 1)**, conformément au contrat. Il ne s'agit pas d'un défaut du dispositif de validation. Il ne doit pas être transformé en PASS dans les preuves ou dans le code.

---

## 9. Intégrité du bundle et préservation des preuves

### 9.1 Bundle scellé

Commande exécutée à la clôture :

```bash
cd /home/anonymous/sentinelX-lot4b
python3 -m sxag.harness.c06_linux.runner verify-bundle \
  --evidence-dir sxag/evidence/lot-4b/e1b85a1f-431e-4253-8dd3-3b56ce37c487
```

Résultat observé :

```json
{
  "verify": "ok",
  "evidence_dir": "sxag/evidence/lot-4b/e1b85a1f-431e-4253-8dd3-3b56ce37c487",
  "run_id": "e1b85a1f-431e-4253-8dd3-3b56ce37c487",
  "verdict": "FAIL",
  "files_checked": 14,
  "errors": []
}
```

Le manifeste couvre 14 fichiers. Tous les digests ont été recalculés localement et sont conformes, y compris `launcher-observations.json`.

SHA-256 du manifeste :

```text
4f41c04f4ab669be843165992d0af835412f06954a3507c5ece4bcfe081a5354  manifest.json
```

### 9.2 Journal de libération

Le journal est root-only dans `/run`, donc temporaire par nature. Une copie durable a été créée **hors du bundle scellé** :

- original : `/run/sxag-c06/release-e1b85a1f-431e-4253-8dd3-3b56ce37c487.json`
- copie : `sxag/evidence/lot-4b/release-e1b85a1f-431e-4253-8dd3-3b56ce37c487.json`
- SHA-256 identique pour les deux : `6e32b2a2603170ef867366c47f65426c680acf1aea6a487ee6b18026609991db`

La copie est conservée à côté des bundles, non suivie par Git, comme les bundles eux-mêmes. Elle ne modifie ni le manifeste ni le bundle.

### 9.3 Fichiers du bundle

Le manifeste couvre notamment :

- `c06-linux-proof.json`
- `verdict.json`
- `launcher-observations.json`
- `driver-evidence.json`
- `driver.log`
- `staging-manifest.json`
- les instantanés SQLite et les fichiers de descendants sous `scratch/`

`verify.log` est le journal du juge ; il n'est pas couvert par le manifeste, conformément au protocole existant. `manifest.json` ne se couvre pas lui-même.

### 9.4 Préservation

- le bundle du run de référence n'a pas été modifié ;
- les bundles des runs 3, 4 et 5 sont conservés ;
- les comptes et HOMEs des runs 3 et 4 sont conservés ;
- aucun bundle non suivi n'a été ajouté au commit documentaire.

---

## 10. Tests exécutés à la clôture

| Périmètre | Commande | Résultat |
|---|---|---|
| C06 + intégration | `pytest tests/test_sxag_c06_linux.py tests/test_sxag_c06_linux_integration.py -q` | **178 passed, 1 skipped** |
| Surface de régression 14 fichiers | voir §12.2 | **404 passed, 1 skipped** ; 1 échec pré-existant D2-3, hors C06 |

L'échec `tests/test_sxag_registry_transactions.py::test_d2_check_reports_eight_points_on_real_workspace` (D2-3) est **pré-existant** et lié à l'environnement du worktree (le test examine le workspace réel `/home/anonymous` et accepte un ancêtre avec pouvoir de capture). Il ne touche aucun fichier C06 et n'a pas été introduit par le commit `920d2db`. Il reste documenté comme réserve d'environnement, sans modification du test dans cette mission.

---

## 11. Commandes et procédure de vérification

### 11.1 Vérifier l'état Git

```bash
cd /home/anonymous/sentinelX-lot4b
git branch --show-current
git rev-parse HEAD
git status --porcelain
git rev-parse origin/sxag/lot-4b-c06-linux
```

Attendu :

- branche `sxag/lot-4b-c06-linux` ;
- HEAD technique `920d2db29dd9f11bfb22504dee5b11721364ac6b` ;
- aucun fichier suivi modifié ; seul `sxag/evidence/lot-4b/` non suivi.

### 11.2 Vérifier le bundle

```bash
cd /home/anonymous/sentinelX-lot4b
python3 -m sxag.harness.c06_linux.runner verify-bundle \
  --evidence-dir sxag/evidence/lot-4b/e1b85a1f-431e-4253-8dd3-3b56ce37c487
sha256sum sxag/evidence/lot-4b/e1b85a1f-431e-4253-8dd3-3b56ce37c487/manifest.json
sha256sum sxag/evidence/lot-4b/release-e1b85a1f-431e-4253-8dd3-3b56ce37c487.json
```

Attendu : `verify: ok`, `files_checked: 14`, `errors: []` ; manifeste `4f41c04f…` ; journal `6e32b2a2…`.

### 11.3 Relire les contrôles et classifications

```bash
python3 - <<'PY'
import json
d = "sxag/evidence/lot-4b/e1b85a1f-431e-4253-8dd3-3b56ce37c487"
proof = json.load(open(d + "/c06-linux-proof.json"))
verdict = json.load(open(d + "/verdict.json"))
print("verdict:", verdict["verdict"], verdict["code"])
print("isolation:", [(r["id"], r["status"]) for r in proof["isolation"]])
print("functional:", proof["functional"])
print("classifications:", [(c["event_id"], c["case"], c["verdict"])
                            for c in proof["event_classifications"]])
PY
```

### 11.4 Rejouer les tests

```bash
cd /home/anonymous/sentinelX-lot4b
/home/anonymous/sentinelX/venv/bin/python -m pytest \
  tests/test_sxag_c06_linux.py \
  tests/test_sxag_c06_linux_integration.py -q
```

Pour la surface de régression complète, utiliser les 14 fichiers listés dans le rapport de mission précédent ; le résultat attendu est `404 passed, 1 skipped` avec l'échec D2-3 pré-existant.

---

## 12. Réserves et travaux explicitement hors périmètre

### 12.1 Réserves de lecture du run

- **`context.finished_at = NOT ESTABLISHED`** : le juge s'exécute avant la fin réelle ; l'horodatage de fin véritable est le `released_at` du journal de libération, hors du bundle scellé. Il n'y a donc aucun état futur fictif dans le bundle.
- **`repo_dirty = true`** : l'arbre de travail contenait les bundles de preuve non suivis, préservés par conception. Le code exécuté correspond au commit `920d2db` et ce fait est consigné dans le contexte et les limitations de la preuve.
- **`cgls_end = "scope déjà collecté (sysfs absent)"`** : c'est l'état terminal réel après `--collect`, pas un arbre inventé.
- **Journal de libération hors bundle** : il est root-only et conservé en copie durable ; il n'est pas couvert par le manifeste, par conception.
- **Échec D2-3** : pré-existant, environnemental, hors périmètre C06.

### 12.2 Travaux qui restent ouverts

La clôture de C06 Linux ne signifie **pas** :

- acceptation de l'adapter ECC complet ;
- validation fonctionnelle complète C01–C12 et R01–R06 ;
- validation OpenCode Desktop ;
- activation d'un adapter ;
- autorisation du Lot 6 ;
- intégration automatique de la branche C06 dans la branche de migration.

En particulier, le scénario C ne doit pas être masqué : il démontre que le Harness détecte le défaut de liaison Finding/événement. Il ne certifie pas que toutes les capacités fonctionnelles SentinelX sont conformes.

Le statut de conformité du **Lot 4B complet** reste inchangé.

---

## 13. État Git et divergence des branches

État vérifié à la clôture :

| Élément | Valeur |
|---|---|
| Branche C06 | `sxag/lot-4b-c06-linux` |
| HEAD technique | `920d2db29dd9f11bfb22504dee5b11721364ac6b` (avant le commit documentaire de clôture) |
| Remote C06 | `origin/sxag/lot-4b-c06-linux` contenait `920d2db…` avant le commit documentaire |
| Branche de migration | `origin/sxag/migration-2026-12-11` à `f8324fc70ec6e8dd9d541f13610eaa4c82ca22a3` |
| Merge-base | `334ca82b89e4002b2e5e470e2bc2e92cee1a2eeb` |
| Divergence | `11` commits côté migration, `13` commits côté C06 depuis le merge-base |

Le commit documentaire de clôture est celui qui introduit ce rapport et l'entrée de suivi ; il est poussé sur la même branche, sans force-push. Les branches sont **divergentes**. Aucun merge, rebase, force-push ou modification de `main` ou de `sxag/migration-2026-12-11` n'a été effectué dans cette mission. La divergence reste à traiter par une intégration future autorisée ; le présent rapport se limite à la constater.

---

## 14. Clarifications documentaires

Les mentions suivantes étaient exactes à leur date, mais ne décrivent plus l'état après le run de référence :

- `agent-exchange/ecc-core-editor-adapters/ECC-IMPLEMENTATION-CONTRACT-C8.md`, §13.2 : « La méthode C06 est conçue, jamais exécutée. Son statut reste `NOT VERIFIED`. »
- `agent-exchange/ecc-core-editor-adapters/LOT-4A-INDEPENDENT-REVIEW-COPILOT.md` : `C06 = NOT TESTED`.
- `agent-exchange/ecc-core-editor-adapters/D3-D4-PILOT-RECONNAISSANCE-DEEPSEEK.md` : C06 reste `BLOCKED`, méthode jamais exécutée.
- `agent-exchange/ecc-core-editor-adapters/LOT-4A-IMPLEMENTATION-FREEBUFF.md` : C06 reste `BLOCKED`.

Ces documents **n'ont pas été modifiés** : le contrat C8 reste le document normatif, et les rapports Lot 4A restent des documents historiques. Le présent rapport et l'entrée ajoutée à `docs/IMPLEMENTATION-TRACKING.md` constituent la clarification factuelle et référencée. Aucun critère normatif de C8 n'a été changé, et le statut de conformité du Lot 4B complet n'est pas modifié.

---

## 15. Décision de clôture

```text
CLOSED — TECHNICAL VALIDATION COMPLETED
```

**Périmètre :** C06 Linux — validation réelle du mécanisme d'isolation, d'exécution contrôlée, de nettoyage et de production des preuves.

**Preuves de référence :**

- commit technique : `920d2db29dd9f11bfb22504dee5b11721364ac6b` ;
- run : `e1b85a1f-431e-4253-8dd3-3b56ce37c487` ;
- bundle : `sxag/evidence/lot-4b/e1b85a1f-431e-4253-8dd3-3b56ce37c487/` ;
- manifeste : `4f41c04f4ab669be843165992d0af835412f06954a3507c5ece4bcfe081a5354` ;
- journal de libération : copie `sxag/evidence/lot-4b/release-e1b85a1f-431e-4253-8dd3-3b56ce37c487.json`, SHA-256 `6e32b2a2603170ef867366c47f65426c680acf1aea6a487ee6b18026609991db` ;
- vérification : `verify-bundle` OK, 14 fichiers, zéro erreur ;
- tests : 178 passed / 1 skipped (C06 + intégration) ; 404 passed / 1 skipped (surface), échec D2-3 pré-existant documenté.

**Le Lot 4B complet n'est pas clôturé par ce document.**
