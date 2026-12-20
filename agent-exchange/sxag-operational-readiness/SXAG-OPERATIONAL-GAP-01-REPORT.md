# SXAG-OPERATIONAL-GAP-01 — Ce qui manque réellement pour rendre SXAG opérationnel dans OpenCode

**Date :** 2026-12-20
**Mission :** `SXAG-OPERATIONAL-GAP-01` — analyse ciblée en lecture seule
**Agent :** Freebuff
**Branche d'analyse :** `sxag/operational-readiness-review-freebuff`, créée depuis `3c825e4bedbe94c5561bed475d4e9761b473abf5`
**Verdict :** analyse factuelle, sans implémentation. Toute décision reste au propriétaire.

---

**Pour rendre SXAG opérationnel dans OpenCode, il reste exactement 3 éléments indispensables.**

1. Le fichier de configuration SXAG n'est pas chargé par le projet réel (`opencode.json` présent = autre configuration, sans composant SXAG ; `install` refuse hors `--sandbox`).
2. Les agents ne peuvent pas écrire dans le workspace (`edit` refusé globalement) : SXAG peut seulement conseiller.
3. Aucun moyen permis en session d'écrire les checkpoints Shared Memory (`shell` refusé, aucun outil dédié), alors que le protocole est obligatoire.

Les autres points (Lot 6, C06/C11 « BLOCKED », `lifecycle: PENDING`, merge de branches, capacité `FULL`) concernent la gouvernance ou la clôture formelle. Aucun n'empêche l'utilisation.

---

## 1. État Git vérifié

| Élément | Valeur constatée |
|---|---|
| `origin/sxag/opencode-operational-integration` | `3c825e4bedbe94c5561bed475d4e9761b473abf5` (SHA attendu) |
| `origin/sxag/opencode-independent-review-freebuff` | `26fce8bb17d4f3dd67655141c9681609fc09be74` |
| `origin/sxag/lot-4b-c06-linux` | `19a479df986b5fccb673f0cb97d779f6e2fe94bc` |
| `origin/sxag/migration-2026-12-11` | `6a231305033db5f5a02bc1a19e1ecaecf846c917` — ne contient pas l'adapter OpenCode ni le Task Router (`git diff 3c825e4 origin/sxag/migration-2026-12-11` supprime 111 fichiers / 23 504 lignes) |
| `origin/sxag/lot-5-desktop-2.5.1-validation` | `e3d707ab87db7aba1e263a5872f48a03df40198a` |
| `origin/sxag/task-router` | `d2a531614fb8a1ba371393c2d93d1fccf0d09381` (base du candidat) |
| `main` / `origin/main` | `8366722f742fcab0c76881b3b74629025b84eb44` (inchangée) |

Le candidat `3c825e4` est le seul arbre vérifié contenant l'intégration opérationnelle (Task Router + Skills + spécialistes). La branche de migration est en retard et divergente : elle n'est pas la source de l'état examiné.

---

## 2. Réponse à la question A — SXAG est-il déjà fonctionnel ?

Statuts utilisés : `IMPLEMENTED` (code présent), `FUNCTIONALLY PROVEN` (démontré en session réelle), `PARTIAL`, `MISSING`, `NOT VERIFIED`.

| Élément | État réel | Preuve |
|---|---|---|
| Core et ses 15 composants | `FUNCTIONALLY PROVEN` (chargement) | `manifest.json` : 15 `source_refs`, 15 `exposed_components` ; `instructions[]` = 10 entrées ; `render --check` → `current: true` ; revue indépendante confirmée |
| Shared Memory et Operational Checkpoints | `IMPLEMENTED` — `PARTIAL` pour l'usage en session | `sxag/memory/checkpoint.py` opérationnel (checkpoints START/STEP/RISK/END réellement écrits lors de missions) ; mais aucun outil permis en session SXAG pour l'appeler (voir §4.3) |
| Skills natifs | `FUNCTIONALLY PROVEN` | `sxag/evidence/lot-5/desktop-2.5.1/task-router/task-router-evidence.json` : découverte native unique, 5 scénarios sélectifs, corps exacts (SHA-256 recalculés) |
| Agents spécialistes | `FUNCTIONALLY PROVEN` | preuve `task-router` : 4 sessions enfant réelles, agent exact, résultat retourné, refus réel de `general`, `children: []` |
| Task Router | `FUNCTIONALLY PROVEN` | `sxag/AGENT-ROUTING.md` chargé à l'index 1 de `instructions[]`, lu par `read` avant chaque Skill |
| Adapter OpenCode | `IMPLEMENTED` | `sxag/tools/opencode_adapter.py` : `validate`, `release-id`, `render`, `gate`, `register`, `install`, `rollback` |
| Chargement des instructions et permissions | `FUNCTIONALLY PROVEN` | `router_loading.instructions_ok=true`, règles résolues inspectées (`permissions_summary`) |
| Invocation des spécialistes depuis une session principale | `FUNCTIONALLY PROVEN` | preuve `task-router` §specialists |
| Installation et rollback | `PARTIAL` | installation limitée à `--sandbox` ; rollback testé sur installation de test uniquement |

Conclusion A : **le mécanisme SXAG fonctionne**. Ce qui manque n'est pas la logique, c'est son branchement sur le projet réel et le droit d'agir dessus.

---

## 3. Pourquoi l'installation est limitée à `--sandbox`

Faits de code (`sxag/tools/opencode_adapter.py`) :

- `install_derived_config()` : `if not sandbox: raise BlockedError("installation refusee: aucune activation autorisee (sandbox requis)")` (lignes ~607-608). Le paramètre `--sandbox` n'est pas une option de confort : c'est la seule branche d'installation existante.
- `validate_manifest()` refuse tout `activation_authorization_ref` non nul et tout `lifecycle` hors `NOT IMPLEMENTED` / `PENDING` (lignes ~215-219). Le manifeste ne peut donc pas décrire un état activé.
- `evaluate_gate()` (lignes ~488-533) existe réellement et est exposé par `opencode_adapter gate --registry-root`. Il ne rend que `TEST_ONLY` : il refuse si l'autorisation d'activation est présente, si le Registry n'a pas la release adapter, si le Core manque, ou si un état est `STALE`. Il n'écrit jamais d'autorisation.
- `register_adapter()` écrit la release avec `state: PENDING`, `verification_state: PENDING`.

Vérification directe : `gate --registry-root /tmp/nonexistent-registry` → `{"status": "BLOCKED", "reason": "adapter release absente du Registry"}`.

Pourquoi `lifecycle` reste `PENDING` : aucune commande ne le fait changer. Le champ est validé en entrée, jamais promu ; aucune écriture `activation_authorized` n'existe dans le code (seul `runresult.py` tolère `gate_authorized: true` en lecture, sans producteur).

Le mécanisme d'installation hors sandbox **existe donc à moitié** : écriture atomique, sauvegarde 0600, état `<cible>.sxag-install.json`, vérification post-installation et rollback sont déjà écrits et testés. Seule la condition d'autorisation manque (une garde, pas un moteur).

---

## 4. Réponse à la question B — ce qui empêche l'utilisation réelle

### 4.1 Ce que l'installation normale refuserait aujourd'hui

Le projet réel `/home/anonymous/sentinelX` contient un `opencode.json` non suivi (1 901 octets, daté du 8 décembre), qui définit un agent `sx-automation` et `"automations": true`. Il ne contient **aucun** composant SXAG (pas de `skills`, pas des quatre agents, pas les instructions Core, pas de Router). Le fichier rendu SXAG n'est donc pas chargé par le projet.

Conséquence : même sans installer, OpenCode Desktop n'applique pas SXAG dans ce projet. Et l'outil `install` refuse de remplacer ce fichier hors sandbox.

### 4.2 Permissions : conseiller ou implémenter ?

Le rendu `sxag/adapters/opencode/rendered/opencode.json.derived` contient :

```json
{"action": "edit",  "effect": "deny", "resource": "*"}
{"action": "shell", "effect": "deny", "resource": "*"}
{"action": "webfetch" / "websearch" / "external_directory": "deny"}
```

`read`, `glob`, `grep`, `question` sont autorisés ; `skill` est limité aux 3 IDs ; `subagent` est limité aux 4 spécialistes. Les agents peuvent donc **conseiller, analyser, router et déléguer en lecture seule**, mais pas modifier un fichier ni exécuter une commande. La frontière C03 est volontairement *fail-closed*.

Modification minimale pour permettre le travail sur les fichiers du projet, sans ouvrir inutilement les permissions :

- ajouter **une seule règle** d'écriture limitée au workspace, après le refus global : `{"action": "edit", "resource": "<racine du projet>/**", "effect": "allow"}` (ou supprimer le `deny edit` uniquement si l'on accepte que l'agent principal hérite de l'`edit` par défaut) ;
- conserver tels quels `shell`, `webfetch`, `websearch`, `external_directory` et `*.env*` ;
- ne pas toucher au `subagent deny *` des quatre spécialistes : ils restent en lecture seule, sauf décision explicite contraire.

Cette modification se fait en un point : `build_render()` dans `sxag/tools/opencode_adapter.py`, puis régénération du rendu. Aucun autre mécanisme n'est nécessaire.

### 4.3 Shared Memory dans une session

`AGENTS.md` impose des checkpoints au démarrage, aux étapes, avant risque et à la fin. Or, avec les permissions rendues, l'agent n'a **aucun outil permis** pour appeler `write_checkpoint` : `shell` est refusé et il n'existe pas d'outil natif de checkpoint. Le protocole est donc utilisable par un agent externe (comme Freebuff, qui a un shell hors SXAG) mais pas par une session OpenCode sous configuration SXAG.

C'est le troisième manque réel : soit un petit point d'entrée permis (commande ciblée ou outil), soit une décision explicite que les checkpoints sont écrits hors session.

---

## 5. Réponse à la question C — Lot 4B et C06

Faits :

- La clôture C06 Linux existe : `agent-exchange/ecc-core-editor-adapters/C06-LINUX-VALIDATION-CLOSURE-2026-12-14.md`, run `e1b85a1f-431e-4253-8dd3-3b56ce37c487`, `CLOSED — TECHNICAL VALIDATION COMPLETED`, I01–I10 PASS.
- Le Lot 4B est clos avec réserves depuis le 2026-12-17 : `agent-exchange/ecc-core-editor-adapters/LOT-4B-CLOSURE-2026-12-17.md`, décision propriétaire `CLOSED WITH RESERVATIONS` (run `48bcecae-…` = `EXPECTED NEGATIVE DETECTION`, attestation C11 `c1f2ede9-…`).
- Pourquoi le manifeste OpenCode affiche encore C06 `BLOCKED` : le texte est une **limitation historique recopiée** dans `sxag/adapters/opencode/manifest.json` (ligne 100) et `sxag/adapters/opencode/README.md` (ligne 145). Elle décrit le RunResult fonctionnel historique `5645e0e6-…`, où C06 et C11 valent `BLOCKED` et `overall = PARTIAL`. Ce RunResult est conservé immuable par la décision de clôture (§4.1 du rapport Lot 4B). Le manifeste n'a pas été mis à jour après le 17 décembre.
- Effet réel : **aucun**. `evaluate_gate()` et `install_derived_config()` ne lisent jamais C06 ; aucune référence C06 n'existe dans `sxag/tools/opencode_adapter.py`. Le harnais C06 est un dispositif de validation séparé, pas une dépendance de l'adapter.
- Ce qui manque au Lot 4B « complet » : la promotion formelle de C11 (`BLOCKED` → revue acceptée) et la validation d'un rollback réel (D13), plus un `overall` non `PARTIAL`. Ce sont des actes de gouvernance, pas des fonctionnalités d'utilisation.

Preuve du manque documentaire : `manifest.json` ligne 100 « C06 reste BLOCKED : aucune preuve Linux reelle d'isolation n'est presente dans ce checkout ». La seconde partie de la phrase reste vraie dans ce checkout : le bundle `sxag/evidence/lot-4b/` n'y est pas suivi. La clôture, elle, est suivie.

---

## 6. Réponse à la question D — Lot 6

Fonctionnalité attendue (plan §12, contrat C8 §7.1) : une **gate d'activation fail-closed** qui vérifie tuple, intégrité, contrôles/refus, revue, autorisation propriétaire limitée au tuple et enregistrement de l'événement `activation_authorized` ; refus sans autorisation, refus d'une autorisation de test seule, refus sur un autre tuple ; rollback testé.

État réel :

| Élément du Lot 6 | Présent ? | Preuve |
|---|---|---|
| Gate de release fail-closed | Partiel : `evaluate_gate()` rend `TEST_ONLY`, jamais d'autorisation | `opencode_adapter.py:488-533` |
| Refus sans autorisation | Oui (installation sans `--sandbox` refusée) | `opencode_adapter.py:607` |
| Refus d'une autorisation de test seule | Oui, par construction (`test_authorization_ref` jamais lue par la gate) | `opencode_adapter.py:488-533` |
| Écriture de `activation_authorization_ref` | **Absent** | aucune commande, aucun producteur ; `runresult.py:189-199` ne fait que tolérer `gate_authorized: true` |
| Événement `activation_authorized` | **Absent** | `sxag/registry/events.py` ne contient aucun type d'activation |
| Transition `lifecycle` PENDING → activé | **Absent** | `validate_manifest()` interdit tout état autre que `NOT IMPLEMENTED` / `PENDING` |
| Rollback réel testé | Partiel : procédure et rollback de test existent | `rollback/procedure.md`, `rollback_install()` |

Le Lot 6 est donc **partiellement implémenté** (garde et refus), et **absent** sur la partie activation (autorisation, événement, transition). Il n'est **pas indispensable** pour charger et utiliser SXAG : il conditionne seulement la clôture formelle du cycle de gouvernance et une activation « officielle ». À noter : toute activation resterait de toute façon inutile pour l'usage quotidien, car la configuration se charge par le fichier projet, indépendamment de `lifecycle`.

---

## 7. Tableau obligatoire

| Élément | État réel | Ce qui manque | Nature |
|---|---|---|---|
| Core / 15 composants | Prouvé (chargement) | Rien | — |
| Shared Memory | Implémenté, prouvé hors session | Un moyen permis d'écrire les checkpoints en session | Implémentation (petit) ou Décision |
| Skills natifs | Prouvé | Rien | — |
| 4 agents spécialistes | Prouvé | Rien | — |
| Task Router | Prouvé | Rien | — |
| Adapter : rendu, validate, render | Prouvé | Rien | — |
| Adapter : installation réelle | Partiel (`--sandbox` obligatoire) | Autoriser l'installation hors sandbox sous autorisation (une garde) | Implémentation (une condition) + Décision |
| Config SXAG dans le projet réel | Absent | Installer le rendu dans `/home/anonymous/sentinelX/opencode.json` en conservant ou non `sx-automation` | Action |
| Permissions d'écriture | Refus global `edit` | Une règle `edit allow` limitée au workspace | Implémentation (une règle) + Décision de périmètre |
| Invocation des spécialistes depuis la session principale | Prouvé | Rien | — |
| Rollback | Partiel (test uniquement) | Validation d'un rollback réel (D13) | Décision / gouvernance |
| Lot 4B (C06 + C11) | Clos avec réserves ; C06/C11 `BLOCKED` dans le RunResult historique | Promotion formelle C11, statut non `PARTIAL` | Décision / gouvernance |
| Mention « C06 BLOCKED » dans le manifeste | Texte historique exact au 2026-12-14, obsolète depuis le 17 | Mise à jour documentaire | Facultatif |
| Lot 6 — Activation Gate | Partiel (`TEST_ONLY`), activation absente | Autorisation, événement, transition, rollback réel | Décision (ouverture) + Implémentation (si activé) |
| `lifecycle: PENDING` | Conforme, sans effet sur le chargement | Rien pour utiliser | Facultatif |
| Capacité `FULL` | Absente (toutes `PARTIAL`) | Rien pour utiliser | Facultatif |
| Merge des branches (migration, candidat) | Divergent | Décision de merge | Décision, non bloquant |

---

## 8. Classement

### INDISPENSABLE AVANT UTILISATION

1. **Charger la configuration SXAG dans le projet réel.** Aujourd'hui `opencode.json` existe mais ne contient aucun composant SXAG, et `install` refuse hors sandbox.
   - Fichier : `sxag/tools/opencode_adapter.py` (garde `--sandbox`), `sxag/adapters/opencode/rendered/opencode.json.derived` (source), `opencode.json` (cible).
   - Preuve : `install_derived_config()` lève `BlockedError` sans `sandbox=True` ; le fichier racine ne contient ni `skills` ni les IDs SXAG.
2. **Autoriser l'écriture dans le workspace pour les agents autorisés.** Sinon SXAG reste un conseiller en lecture seule.
   - Fichier : `sxag/adapters/opencode/rendered/opencode.json.derived` (règle `edit deny *`), générée par `build_render()` dans `sxag/tools/opencode_adapter.py`.
   - Preuve : règle `{"action":"edit","effect":"deny","resource":"*"}` présente ; revue indépendante §1 le confirme.
3. **Permettre l'écriture des checkpoints depuis une session.** Sinon le protocole imposé par `AGENTS.md` ne peut pas être respecté.
   - Fichier : permissions du rendu (`shell` refusé) ; aucun outil de checkpoint dans `sxag/tools/`.
   - Preuve : `shell deny *` ; `write_checkpoint()` n'est appelable que depuis Python.

### ACTION DU PROPRIÉTAIRE

- Décider d'utiliser SXAG dans le projet réel et d'y installer la configuration (et trancher le sort de l'agent `sx-automation` existant : conservation par fusion dans le même fichier, ou remplacement).
- Fixer le périmètre d'écriture autorisé (racine du projet uniquement).
- Si l'installation passe par l'outil : autoriser explicitement une installation hors sandbox (référence d'autorisation) ; sinon installation manuelle assumée.
- Si le Lot 6 doit être ouvert : D12 (gate) et D13 (rollback réel) ; ouverture du Lot 6 par décision.
- Décider du merge éventuel de `sxag/opencode-operational-integration` (aucun merge n'est nécessaire pour utiliser le fichier de configuration).

### NON BLOQUANT

- `lifecycle: PENDING` et `activation_authorization_ref: null` : sans effet sur le chargement du fichier projet.
- Lot 6 (activation officielle) : gouvernance, inutile au fonctionnement quotidien.
- C06/C11 `BLOCKED` dans le RunResult historique et `overall = PARTIAL` : statuts immuables, déjà clos avec réserves.
- Mention « C06 reste BLOCKED » dans `manifest.json` et `README.md` : documentaire, à corriger quand un autre changement touchera ces fichiers.
- Identité de modèle `NOT ESTABLISHED`, UI Electron non automatisée.
- Merge de `sxag/migration-2026-12-11` : divergence à traiter un jour, sans effet sur l'utilisation locale.
- Capacité `FULL` : objectif de gouvernance, pas prérequis d'usage.

---

## 9. Séquence d'actions, dans l'ordre

1. **Propriétaire** : décider d'activer l'usage réel de SXAG dans `/home/anonymous/sentinelX` et fixer le périmètre d'écriture (racine du projet).
2. **Implémentation minimale (une passe)** : dans `build_render()`, remplacer le refus global `edit` par un `allow` limité au workspace, et ajouter la garde d'installation hors sandbox pilotée par une référence d'autorisation ; régénérer `rendered/opencode.json.derived` et relancer `render --check`.
3. **Installer** : produire l'`opencode.json` du projet (installation outillée avec sauvegarde et état, ou copie manuelle après sauvegarde), en conservant `sx-automation` si le propriétaire le souhaite.
4. **Checkpoints** : ajouter le point d'entrée permis (commande ciblée ou outil) ou acter que les checkpoints sont écrits hors session.
5. **Vérifier en session réelle** : charger le projet, lire le Router, charger un Skill, invoquer un spécialiste, modifier un fichier autorisé, écrire un checkpoint, puis rollback.

Aucune étape de cette séquence n'est commencée par la présente mission.

---

## 10. Limites de cette analyse

- Lecture seule : aucun fichier de code, manifeste, rendu, preuve ou décision n'a été modifié.
- Aucune installation, aucun `sudo`, aucune activation, aucun merge, aucun changement de `main`.
- C06 n'a pas été relancé ; le bundle `sxag/evidence/lot-4b/` n'est pas présent dans ce checkout, donc son intégrité n'est pas revérifiée ici (`NOT VERIFIED` à ce titre) ; le rapport de clôture est suivi et fait foi documentaire.
- Aucun test n'a été exécuté : la mission ne porte pas sur un comportement modifié. `validate`, `release-id`, `render --check` et `gate` ont été lus/exécutés pour constater les gardes, sans écriture.
- La configuration réelle d'OpenCode Desktop hors projet n'a pas été inspectée.

**Conclusion :** SXAG fonctionne déjà techniquement. Trois éléments seulement manquent pour l'utiliser normalement : charger sa configuration dans le projet, autoriser l'écriture dans le workspace, et permettre les checkpoints depuis la session. Le reste relève de décisions ou de clôture formelle.
