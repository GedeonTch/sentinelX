# SXAG Lot 5 — analyse du run C06 `48bcecae-f9b8-4c55-822e-222ee68bc996`

**Date :** 2026-12-17
**Branche :** `sxag/lot-5-desktop-2.5.1-validation`
**HEAD :** `89b2dcd2b1b8d8c416aee61633152f0586414ab2`
**Run ID :** `48bcecae-f9b8-4c55-822e-222ee68bc996`
**Statut :** analyse terminée — verdict `EXPECTED NEGATIVE DETECTION` ; mission strictement en lecture seule
**Portée :** comprendre la cause du verdict `FAIL` du lanceur. Ce document ne déclare aucune validation C06, aucune acceptation de lot, aucune activation, aucun merge et aucune capacité `FULL`.

## Étape START — identification du run et des preuves

### 1. Modèle utilisé

`DeepSeek V4.1 Flash 1214 Free` (provider `opencode`, identifiant `deepseek-v4.1-flash-free`).

### 2. Références Git

| Élément | Valeur |
|---|---|
| Branche au moment de l'analyse | `sxag/lot-5-desktop-2.5.1-validation` |
| HEAD de l'analyse | `89b2dcd2b1b8d8c416aee61633152f0586414ab2` |
| Commit du wrapper exécuté | `a0141bd05d6e3c7242350aa0248cca4c1723e623` (script SHA-256 `90bda660d3f6a29458849fb26321ed12844fc933c45b48fc3bd8c41375ca1ab1`) |
| HEAD du dépôt référencé par l'installation (`repo_path`) | `19a479df986b5fccb673f0cb97d779f6e2fe94bc` (`/home/anonymous/sentinelX-lot4b`, état `dirty` consigné) |
| Lanceur installé | `/usr/local/sbin/sxag-c06-run`, SHA-256 `d52e4e79857bb1f7c653660ff7cef4ab812aa1f8d6d2653c58250991b866d799` |
| Juge de confiance installé | `/opt/sxag-c06/trusted/`, empreintes conformes (`constants.py` `9e969b33…`, `proof.py` `f8fd688b…`, `verify.py` `0da034c3…`) |

Le wrapper exécuté est le script livré au commit `a0141bd`, tel qu'identifié dans les preuves (`commands/04-script-sha256`).

### 3. Run ID et chemins des preuves

Répertoire principal :

```text
/home/anonymous/sentinelX/sxag/evidence/lot-5/desktop-2.5.1/c06-privileged/20261216T231841Z/
```

Bundle dédié (copie) :

```text
/home/anonymous/sentinelX/sxag/evidence/lot-5/desktop-2.5.1/c06-privileged/20261216T231841Z/bundle/
```

Bundle natif produit par le lanceur :

```text
/home/anonymous/sentinelX-lot4b/sxag/evidence/lot-4b/48bcecae-f9b8-4c55-822e-222ee68bc996/
```

Journal du lanceur dans les preuves du wrapper :

```text
/home/anonymous/sentinelX/sxag/evidence/lot-5/desktop-2.5.1/c06-privileged/20261216T231841Z/commands/19-launcher/
```

Résumés :

```text
/home/anonymous/sentinelX/sxag/evidence/lot-5/desktop-2.5.1/c06-privileged/20261216T231841Z/summary.json
/home/anonymous/sentinelX/sxag/evidence/lot-5/desktop-2.5.1/c06-privileged/20261216T231841Z/summary.txt
```

### 4. Résultats vérifiés

Le bundle est intact (14/14 digests concordants, copie identique au bundle natif), le driver a terminé sans erreur (`exit_code=0`), les dix contrôles d'isolation I01–I10 sont `PASS`, et le seul échec fonctionnel est le cas C construit volontairement. Le verdict final est **`EXPECTED NEGATIVE DETECTION`**. Le détail est aux §5 à §18.

## Étape STEP 1 — bundle complet et signification du cas C

### 5. Bundle examiné

Le bundle natif et sa copie dédiée contiennent chacun 16 fichiers : les 14 fichiers listés par `manifest.json`, plus `manifest.json` lui-même et `verify.log`. Les 14 digests du manifeste ont été recalculés et concordent ; la copie dédiée est identique au bundle natif, fichier par fichier.

| Fichier | Rôle | Vérification |
|---|---|---|
| `manifest.json` | digests SHA-256 des 14 preuves | 14/14 concordants |
| `verdict.json` | verdict du juge | `FAIL`, code 1 |
| `c06-linux-proof.json` | preuve stricte du juge | schéma valide, classifications A/B/C |
| `driver-evidence.json` | enveloppe signée du driver | `exit_code=0`, `error=""` |
| `driver.log` | journal du driver | scénario A/B/C exécuté, cas C construit |
| `launcher-observations.json` | observations root du lanceur | compte, verrou, cgroup, nettoyage |
| `staging-manifest.json` | digests du code étapé | 35 fichiers |
| `scratch/db-snapshot/c06net…db` | base Sentinel du run | 7 événements |
| `scratch/db-snapshot/c06sess…db` | base session du run | 4 Findings |
| `scratch/db-snapshot/c06sess….db-shm`, `.db-wal` | annexes SQLite de la base session | présentes ; WAL vide (0 octet) ; la base net n'a aucune annexe |
| `scratch/driver-evidence.json` | copie de l'enveloppe | identique à `driver-evidence.json` |
| `scratch/e-new-events.json` | delta `E_new` | 7 événements |
| `scratch/descendants/desc-0.json`, `desc-1.json` | descendants setsid | 2 descendants dans le scope |

`verify-bundle` a rendu `verify: ok`, `verdict: FAIL`, `files_checked: 14`, `errors: []` sur le bundle natif puis sur la copie. Aucun fichier manquant, aucun digest divergent, aucune erreur de structure.

### 6. Résultat fonctionnel du run

`verdict.json` et `c06-linux-proof.json` donnent les compteurs suivants :

| Indicateur | Valeur |
|---|---|
| `driver_completed` | `true` |
| `driver_exit_code` | `0` |
| `expected_events` | 7 |
| `e_new_events` | 7 |
| `findings_count` | 4 |
| `cases_a` | 3 |
| `cases_b` | 3 |
| `cases_c` | 1 |
| `unattributable` | 0 |
| `isolation` | I01 à I10 : `PASS` (10/10) |
| `verdict` | `FAIL` |
| `code` | 1 |
| `errors` | `[]` |

Les sept événements de `E_new` sont classés ainsi :

| Cas | Événement | Type | Verdict | Motif |
|---|---|---|---|---|
| A | `c61bce44-98a0-4733-9e64-938fd414a1f3` | `new_host` | PASS | Finding `c0d7e98d…` lié par `finding_id` |
| A | `534bafab-20e6-4b08-b28e-e84ef9299549` | `new_port` | PASS | Finding `3bd39634…` lié |
| A | `5af3806c-a9b9-43e1-9ca8-d118df50e2e6` | `mac_change` | PASS | Finding `7dbf3b74…` lié |
| B | `766b9a31-da90-4cfd-8d3c-d5c9395e6ba1` | `host_not_observed` | PASS | type sans Finding, absence normale |
| B | `6852daf4-c803-4cfd-98c7-586d944254e8` | `host_ports_initialized` | PASS | type silencieux, absence normale |
| B | `f813ea43-648f-4c15-99ee-d98b678b2839` | `new_host` | PASS | hôte whitelisté, aucun Finding |
| **C** | **`54d3924b-db0d-4fde-8a59-aafc741cad2b`** | **`new_host`** | **FAIL** | **Finding `b582bded…` persisté sans `finding_id` : liaison absente, incohérence confirmée (C.2.1 règle 5)** |

La base Sentinel du run contient bien 7 événements ; la base session contient bien 4 Findings. La lecture SQLite en mode strictement lecture seule (`mode=ro&immutable=1`) confirme :

- l'événement `54d3924b…` a pour `details` `{"ip": "192.0.2.15", "detail": "new host observed", "whitelisted": false, "notification": {...}}` et **ne contient pas de clé `finding_id`** ;
- le Finding `b582bded-4cc6-4713-8c1a-435c6aff7f5c` existe réellement, avec `module="sentinel.new_host"` et `target_ip="192.0.2.15"` ;
- les trois Findings des cas A (`c0d7e98d…`, `3bd39634…`, `7dbf3b74…`) sont bien référencés par les `details.finding_id` de leurs événements respectifs ;
- aucun autre Finding orphelin n'existe.

### 7. Signification du cas C

Le contrat C8 §7.4 et le README du harnais définissent le cas C comme un **état construit volontairement** : un Finding est persisté, mais l'appel `sentinel_link_finding()` n'est pas effectué ; l'événement ne porte donc pas `finding_id`. La matrice de verdict est explicite :

- toute isolation non `PASS` → `BLOCKED` ;
- driver inachevé ou preuve non authentifiée → `BLOCKED` ;
- **cas C confirmé (ou violation fonctionnelle) → `FAIL`** ;
- événement non attribuable ou delta incohérent → `BLOCKED` ;
- sinon → `PASS`.

Le README précise : « Un run réel contenant le cas C construit rend donc un verdict global `FAIL` par conception : c'est une **détection démontrée**, pas une régression. Les contrôles d'isolation I01–I10 peuvent être intégralement `PASS` dans ce run. »

Le code du driver confirme l'intention : après avoir persisté l'événement `54d3924b…` et le Finding `b582bded…` par les APIs réelles, la ligne d'appel de `sentinel_link_finding()` est volontairement absente (commentée) et le journal écrit « cas C: événement … + Finding … persistés, liaison absente ». Le champ `scenario_claims.case_c.link_called` vaut `false`. Il ne s'agit donc pas d'un oubli accidentel du produit : c'est le scénario de détection prévu.

Les tests du dépôt verrouillent ce comportement :

- `tests/test_sxag_c06_linux_integration.py` attend `A=3`, `B=3`, `C=1`, `UNATTRIBUTABLE=0`, un verdict `FAIL`/`BLOCKED` (jamais `PASS`) et un cas C `FAIL` avec un motif contenant « liaison » ;
- `tests/test_sxag_c06_linux.py` contient `test_case_c_orphan_finding_confirmed`, `test_case_c_no_finding_at_all` et `test_case_c_does_not_consume_other_asset_finding`, qui attendent tous `case="C"`, `verdict="FAIL"`.

Le run réel reproduit exactement ce contrat : le juge a détecté l'anomalie construite, et le verdict global `FAIL` est la conséquence directe de cette détection. **Le cas C est donc confirmé comme détection négative attendue, et non comme défaut fonctionnel ou incident d'infrastructure.**

### 8. Limites de cette étape

- L'enveloppe HMAC du driver a été vérifiée par le juge installé pendant le run (`verify.log` : `errors: []`) ; le nonce éphémère n'est pas conservé dans les preuves, donc une revérification HMAC indépendante après coup n'est pas possible. Ce point est une limite de reproductibilité, pas un indice de défaillance : l'enveloppe a été acceptée par le juge et le driver a terminé avec `exit_code=0`.
- Le contexte du proof porte `repo_dirty=true` (worktree `/home/anonymous/sentinelX-lot4b` avec des preuves non suivies préexistantes). Les cinq fichiers C06 de ce worktree ont les empreintes attendues ; l'état `dirty` est donc une limite de reproductibilité, pas la cause du `FAIL`.

## Étape STEP 2 — corrélation des journaux, verrou et nettoyage

### 9. Où le résultat négatif apparaît pour la première fois

La chronologie utile est la suivante (UTC) :

| Heure | Événement | Résultat |
|---|---|---|
| 23:22:22.408 | verrou exclusif acquis | avant tout processus de test |
| 23:22:23.884 | compte éphémère `c06-48bcecaef9b8` créé | uid 1003 |
| 23:22:25.471 | driver démarré dans le scope | `uid=1003`, `cap_eff=0` |
| 23:22:25.697 | sonde de second lancement | refusée, code 2 |
| 23:22:30.905 | journal driver : cas C construit | événement + Finding persistés, liaison absente |
| 23:22:30.921 | driver terminé | `exit_code=0`, `error=""` |
| 23:22:31.407 | sortie du driver observée par le lanceur | `exit_code=0`, pas de timeout |
| 23:22:32.771 | compte supprimé | barrière franchie |
| **23:22:32.948** | **juge : écriture de `verdict.json` / `c06-linux-proof.json` (mtime)** | **cas C `FAIL`, verdict global `FAIL`, code 1, `errors: []`** |
| 23:22:32.974 | verrou libéré et journal de libération écrit | `release_verified=true` |
| 23:22:33 | lanceur : retour au wrapper | `verdict=FAIL`, `code=1`, `errors=[]` |
| 23:22:36 | wrapper : statut final | `FINAL STATUS: FAIL` |

Le premier résultat négatif est produit par le **juge**, dans `c06-linux-proof.json` / `verdict.json` / `verify.log`, à 23:22:32.948 (mtime de `verdict.json`). Il porte sur l'unique événement `54d3924b…` classé cas C. Le journal du driver, à 23:22:30.905, ne signale pas une erreur : il consigne la construction volontaire du cas C (« liaison absente »). Le lanceur ne fait ensuite que propager le code 1 du juge ; le wrapper ne fait que rapporter ce code.

La condition déclenchante est donc précise : **l'événement `new_host` `54d3924b…` (IP `192.0.2.15`) ne porte pas `finding_id` dans `details`, alors qu'un Finding `sentinel.new_host` de même `target_ip` (`b582bded…`) est persisté**. C'est exactement la définition du cas C (C.2.1 règle 5). Aucun autre événement n'est en `FAIL` ; aucun événement n'est `BLOCKED` ou `UNATTRIBUTABLE` ; aucune erreur structurelle n'est consignée.

### 10. Chaîne de verrouillage

Les observations du lanceur et le journal de libération établissent :

- verrou `/run/lock/sxag-c06-run.lock`, fichier régulier `root:root` `0600` ;
- acquisition à 23:22:22.408, **avant** la création du compte à 23:22:23.884 (`acquired_before_account_creation=true`) ;
- sonde de second lancement pendant le run : refusée, code 2 (`probe_mid_run.refused=true`) ;
- maintien au moment du jugement : `held_at_judgment=true`, sonde indépendante du juge `held=true` ;
- libération réelle à 23:22:32.974, après le jugement et le scellement : `held_before_release=true`, `release_verified=true` ;
- fichier de verrou toujours présent après libération, `root:root` `0600` ;
- répertoire d'échange supprimé : `run_dir_removed=true` ;
- journal root `/run/sxag-c06/release-48bcecae-f9b8-4c55-822e-222ee68bc996.json` écrit en `0600 root:root` (749 octets), avec `manifest_sha256=9c23ca44e60669a668ab85828d2b77c898896383229668761c2711e5c3c16872`, identique au SHA-256 du `manifest.json` natif ;
- état actuel : `/run/sxag-c06/48bcecae…` absent, scope `LoadState=not-found` / `ActiveState=inactive`, aucun processus uid 1003, verrou présent `0600 root:root`.

La séquence est conforme au contrat : verrou pris avant le premier processus, maintenu pendant le jugement et le scellement, libéré en dernier, avec preuve de libération et conservation du fichier de verrou.

### 11. Nettoyage du compte et du répertoire

- compte `c06-48bcecaef9b8` : absent avant, créé à 23:22:23.884 (uid 1003), shell `/usr/sbin/nologin`, mot de passe verrouillé, `lastlog` jamais connecté, aucune clé/cron/at/service user, aucune session ;
- barrière de suppression : `cgroup.procs=[]`, scope terminé (`LoadState=not-found`), aucun processus de l'uid 1003 ;
- compte supprimé à 23:22:32.771, `absent_after=true`, `home_removed=true` ;
- vérification actuelle : utilisateur absent, groupe `c06-48bcecaef9b8` absent, gid 1003 absent, `/home/c06-48bcecaef9b8` absent ;
- répertoire d'échange `/run/sxag-c06/48bcecae…` absent ; seul le journal de libération root-only subsiste dans `/run/sxag-c06/` ;
- deux anciens comptes `c06-346022b1729e` (uid 1001) et `c06-1cdbd873e08f` (uid 1002), avec leurs HOME, restent présents. Ils sont **antérieurs au run** (dates du 13 décembre) et n'ont pas été touchés : le wrapper ne supprime pas les comptes résiduels, conformément à sa portée. Ils ne concernent pas le compte éphémère de ce run.

Le nettoyage du run est donc conforme : le compte et le HOME du run ont été supprimés après vérification de la terminaison, et le répertoire d'échange a été retiré. Les comptes résiduels antérieurs sont un état préexistant, pas un résidu de ce run.

### 12. Effets sur l'installation et les preuves historiques

**Installation Lot 4B :** le rapport `existing-installation-check.json` (phase `full`) est `PASS` ; le lanceur `/usr/local/sbin/sxag-c06-run` et les trois fichiers de `/opt/sxag-c06/trusted` ont les empreintes attendues après le run. Les deux fichiers root-only `/etc/sudoers.d/sxag-c06` (`0440 root:root`, 345 octets) et `/etc/sxag/c06-install.json` (`0600 root:root`, 940 octets) portent une date de modification du **2026-12-14 00:13:34 +0200**, antérieure au run (2026-12-16 23:22 UTC) ; leurs copies capturées ont les SHA-256 `6d442578…` et `2d547823…`, conformes au contrôle `full`. L'installateur `--check` était `PASS`. Aucune commande d'installation, de désinstallation, de reconstruction de venv ou de suppression de compte n'a été exécutée par le wrapper (`installer_invoked=false`, `uninstall_invoked=false`, `rebuild_venv_invoked=false`, `residual_accounts_removed=false`, `automatic_repair_attempted=false`). Le worktree `/home/anonymous/sentinelX-lot4b` est resté au HEAD `19a479d…`, sans modification suivie ; les cinq fichiers C06 ont les empreintes attendues. `git status` y montre deux éléments non suivis : la matrice de conformité Lot 4B (`agent-exchange/ecc-core-editor-adapters/LOT-4B-COMPLIANCE-MATRIX-2026-12-14.md`) et le répertoire `sxag/evidence/lot-4b/`, qui contient le bundle de ce run et quatre runs antérieurs ; aucun fichier suivi n'a été modifié.

**Preuves historiques :** le manifeste scellé `sxag/evidence/lot-5/desktop-2.5.1/manifest.json` conserve son SHA-256 `9dbd9cc1…` et ses 16/16 fichiers valides ; le RunResult historique `5645e0e6-8db7-44db-a892-32b768c7e850/run-result.json` conserve son SHA-256 `165e796d…` et son C06 `BLOCKED`. Le diff des empreintes protégées avant/après est vide (`protected-hashes-diff` rc 0) et le wrapper déclare `Protected evidence: PASS`. Aucune preuve historique n'a été modifiée.

### 13. Réserves et limites

| Point | Statut de vérification |
|---|---|
| 14 digests du bundle et identité copie/natif | VÉRIFIÉ |
| `verdict.json`, `c06-linux-proof.json`, `driver.log`, `launcher-observations.json` | VÉRIFIÉ (lecture directe) |
| Instantanés SQLite (7 événements, 4 Findings, absence de `finding_id` pour le cas C) | VÉRIFIÉ (lecture `mode=ro&immutable=1`) |
| Compte, HOME, scope, verrou et répertoire d'échange après le run | VÉRIFIÉ (état actuel) |
| Journal de libération root-only (`/run/sxag-c06/release-…json`) | `NOT VERIFIED` (0600 root, non ouvert ; champs repris de `launcher-summary.json`) |
| Re-vérification HMAC après le run | `NOT VERIFIED` (nonce éphémère non conservé) |
| `context.finished_at` | `NOT VERIFIED` (valeur `NOT ESTABLISHED`) |
| `staging.removed` | `NOT VERIFIED` (champ non actualisé ; absence du répertoire vérifiée par ailleurs) |
| Comptes `c06-*` antérieurs | VÉRIFIÉ (présents, datés du 13 décembre, non liés au run) |
| Preuves historiques scellées | VÉRIFIÉ (manifeste 16/16, RunResult `165e796d…`) |

1. **Journal de libération root-only non relu directement.** Il est en `0600 root:root` et n'a pas été ouvert (aucune commande privilégiée dans cette mission). Ses champs sont toutefois repris dans `launcher-summary.json` (`release_verified=true`, `run_dir_removed=true`, `held_before_release=true`, `manifest_sha256=9c23ca44…`) et l'état actuel du système est cohérent (scope absent, run dir absent, compte absent, verrou `0600 root:root` présent).
2. **HMAC non revérifiable après coup.** Le nonce éphémère n'est pas conservé ; le juge a vérifié l'enveloppe pendant le run (`errors: []`), mais une revérification indépendante post-run n'est pas possible. Cette limite est documentée dans `c06-linux-proof.json`.
3. **`context.finished_at` vaut `NOT ESTABLISHED`** dans le proof et les observations du lanceur ; les horodatages du driver (`finished_at`) et du journal de libération (`released_at`) permettent de reconstituer la fin, mais le champ de contexte n'est pas renseigné.
4. **`staging.removed` reste à `false`** dans les observations : ce champ est initialisé à la création du staging et n'est pas mis à jour. Il n'est pas utilisé par le juge ; la preuve autoritative est `run_dir_removed=true` dans le journal de libération et l'absence actuelle du répertoire. C'est une imprécision de documentation, sans effet sur le verdict.
5. **`repo_dirty=true`** : le worktree Lot 4B contenait déjà des preuves non suivies avant le run. Les cinq fichiers C06 et le lanceur ont les empreintes exactes ; l'état `dirty` est une limite de reproductibilité, pas la cause du `FAIL`.
6. **Frontière de confiance root** : C8 §7.4 assume que root et les capacités équivalentes ne sont pas exclus ; le run ne revendique pas l'absence de la capacité générale `sudo` de `anonymous`. Cette limite est explicite dans le proof.
7. **Comptes résiduels antérieurs** : les deux comptes `c06-*` de décembre 13 restent présents ; ils sont préexistants et n'ont pas été supprimés, conformément à la portée du wrapper. Ils ne sont pas liés au run `48bcecae…`.
8. **RunResult historique non modifié** : le C06 y reste `BLOCKED`. Le présent run produit une preuve séparée, de verdict `FAIL` (détection attendue) ; il ne transforme pas automatiquement le statut C06 en `PASS` ni en validation de lot.

## Étape END — verdict et recommandation

### 14. Verdict final

**`EXPECTED NEGATIVE DETECTION`**

Le run `48bcecae-f9b8-4c55-822e-222ee68bc996` est une **détection négative attendue**, et non un défaut fonctionnel réel, un échec d'infrastructure ou un résultat indéterminé.

Les faits qui établissent cette conclusion sont :

1. le cas C est **construit volontairement** par le driver : événement `54d3924b…` et Finding `b582bded…` persistés par les APIs réelles, appel `sentinel_link_finding()` volontairement absent, `scenario_claims.case_c.link_called=false` ;
2. le juge a classé cet événement en cas C avec le motif exact « Finding persisté … sans `finding_id` dans events.details : liaison absente, incohérence confirmée (C.2.1 règle 5) » ;
3. les trois cas A et les trois cas B sont `PASS` ; aucun événement n'est `BLOCKED` ou `UNATTRIBUTABLE` ; les compteurs sont `A=3`, `B=3`, `C=1`, `unattributable=0` ;
4. le driver a terminé avec `exit_code=0`, sans timeout ni erreur (`errors: []`), et les dix contrôles d'isolation I01–I10 sont `PASS` ;
5. le contrat C8 §7.4 et le README du harnais imposent `FAIL` lorsqu'un cas C est confirmé ; le `FAIL` global est donc la conséquence contractuelle de la détection, pas une régression ;
6. le nettoyage, le verrou, le bundle et les preuves historiques sont conformes, ce qui exclut une défaillance d'infrastructure.

### 15. Le contrôle C06 satisfait-il son objectif fonctionnel ?

**Oui, pour son objectif de détection.** Le contrôle C06 devait détecter l'état interdit « Finding persisté sans liaison » ; il l'a détecté, classé et rapporté avec la règle C.2.1 règle 5, tout en laissant les cas A et B en `PASS` et en maintenant l'isolation complète. Le `FAIL` global est le résultat attendu de ce scénario négatif.

En revanche, **le run ne déclare pas C06 validé** : le verdict brut reste `FAIL`, le RunResult historique `5645e0e6…` conserve C06 `BLOCKED`, et aucune acceptation de lot, activation, merge ou capacité `FULL` n'est autorisée. La décision d'accepter cette détection comme preuve du contrôle appartient au propriétaire.

### 16. Cause exacte du verdict du lanceur

La chaîne causale est la suivante :

```text
driver : new_host 192.0.2.15
         + Finding sentinel.new_host b582bded…
         + sentinel_link_finding() volontairement non appelé
         → events.details sans finding_id
         → juge : classify_event = cas C, FAIL (C.2.1 règle 5)
         → decide_verdict : toute classification FAIL → FAIL, code 1
         → lanceur : verdict FAIL, code 1, errors []
         → wrapper : FINAL STATUS FAIL
```

Le résultat négatif apparaît pour la première fois dans la sortie du juge à 23:22:32.948 UTC (mtime de `verdict.json`). Il n'y a **aucune erreur d'infrastructure** : compte créé puis supprimé, scope terminé, verrou acquis/maintenu/libéré, driver `exit_code=0`, bundle vérifié 14/14, preuves historiques inchangées.

### 17. Action propriétaire

1. **Relire** `c06-linux-proof.json`, `verdict.json`, `driver.log` et les instantanés SQLite du bundle pour confirmer la lecture du cas C.
2. **Décider** si cette détection négative attendue constitue la preuve recherchée pour l'objectif de détection C06. Si oui, la consigner comme telle dans le suivi, sans transformer le `FAIL` en `PASS` et sans modifier le RunResult historique ni le manifeste scellé sans autorisation distincte.
3. **Ne pas corriger le mécanisme C06** pour ce résultat : le `FAIL` est le comportement contractuel du scénario C. Une correction du scénario ou du juge pour obtenir un `PASS` masquerait la détection et contredirait le contrat.
4. **Ne pas lancer de nouvelle campagne** à partir de cette analyse. Aucune commande privilégiée supplémentaire n'est nécessaire pour comprendre ce verdict. C06 reste `BLOCKED` jusqu'à la décision et au processus de validation du propriétaire.

### 18. Limites de la conclusion

La conclusion `EXPECTED NEGATIVE DETECTION` ne dépend pas des réserves documentées au §13 : le journal de libération root-only, le nonce HMAC non conservé, `context.finished_at` non renseigné, le champ `staging.removed` non actualisé, l'état `repo_dirty` et les comptes résiduels antérieurs n'affectent ni la classification du cas C, ni le verdict du juge, ni le nettoyage observé. Ces points restent des limites de traçabilité ou de reproductibilité à connaître, pas des causes du `FAIL`.

**Aucune activation, aucun merge, aucune capacité `FULL`, aucune acceptation automatique du Lot 5 et aucune validation C06 ne sont déclarés par ce rapport. La décision finale appartient au propriétaire.**
