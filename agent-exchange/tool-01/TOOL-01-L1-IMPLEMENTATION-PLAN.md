# SENTINELX — TOOL-01 — Plan d'implémentation L1

**Destinataires :** propriétaire SentinelX, ChatGPT, modèle implémenteur
**Nature :** plan de transmission — **aucune implémentation réalisée par la présente mission**
**Date :** 2026-11-28
**Branche / HEAD de référence :** `a4-arena` / `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`
**Définition de L1 utilisée :** `TOOL-01-ARCHITECTURE-PROPOSAL-V2.1.md` **§12, ligne 502** — « L1 — plateforme et exécution locale ». Les « L1 » des propositions V1 et V2 (qui concernaient `ScanContext`) **ne s'appliquent pas** et ne doivent pas être utilisés.
**SHA-256 du document V2.1 :** `27105adbdfb782935a8d59cce91882f1b426620cbe5cb29ece1dfb02d29bda5a` — vérifié ; le présent plan est aligné sur cette version V2.1, pas sur V1/V2.
**Révision du 2026-11-28 (précisions propriétaire) :** ajout des confirmations ci-dessous, sans modification du périmètre L1.

## 0. Précisions de révision

1. **Version de référence :** V2.1, SHA-256 `27105adbdfb782935a8d59cce91882f1b426620cbe5cb29ece1dfb02d29bda5a` ; L1 = §12 ligne 502.
2. **`run_process_raw` :** réutilise le mécanisme commun de `run_process` (aucune duplication de `Popen`, du timeout ou de `_stop_child`) ; `ScanInterrupted` est préservée et propagée.
3. **`HOME` / `SUDO_*` :** `HOME` est résolu par le résolveur L0 **avant** le filtrage `SUDO_*` appliqué à l'environnement enfant.
4. **Capacités Linux :** présentées comme des **indices de disponibilité**, jamais comme une preuve du fonctionnement réel d'un scan sans test approprié.
5. **`NMAP_PRIVILEGED` :** n'est **jamais** défini automatiquement par SentinelX.

---

---

## 1. Confirmation de synchronisation des 12 décisions

Les décisions suivantes sont **acquises et non rouvertes**. Elles sont intégrées comme contraintes du présent plan.

| ID | Décision acquise | Impact direct sur L1 |
|---|---|---|
| **D-01** | Contextes et observations conservés dans des tables séparées append-only | L1 ne crée ni ne modifie aucune table ; L4 uniquement |
| **D-02** | `scan_outcomes` reste strictement à quatre colonnes | L1 ne touche ni `scan_outcomes` ni `get_scan_outcomes()` |
| **D-03** | Opérations persistantes refusées par défaut sous root ; `doctor` autorisé en lecture seule | L1 préserve `core/storage_paths.py` et le comportement L0 ; aucune écriture sous root |
| **D-04** | DEC-05 maintenu : aucune commande `creds` sous root | L1 ne touche ni `core/user_paths.py` ni les commandes `creds` |
| **D-05** | `doctor` strictement read-only : aucun `mkdir`, fichier sonde ni écriture automatique | L1 conserve `check_netlab_dir()` read-only ; aucun probe ajouté |
| **D-06** | Absence d'`enum4linux-ng` = fonctionnalité SMB indisponible seulement | **Non implémenté en L1** (L2) ; L1 ne modifie pas `EXTERNAL_TOOLS` ni `environment_ready()` |
| **D-07** | VERIFY CONNECT→SYN ne produit jamais automatiquement `VERIFIED` | L1 n'implémente pas VERIFY ; aucune règle de statut |
| **D-08** | Windows reste V1, disponibilité par fonctionnalité | L1 Linux-first ; les branches Windows sont gardées mais les spécificités Npcap/Admin peuvent être différées |
| **D-09** | D2 exclu V1 ; D1 facultatif, externe, jamais activé automatiquement ; Nmap et Scapy indépendants | L1 **ne pose jamais** `NMAP_PRIVILEGED`, n'exécute jamais `setcap`, ne privilégie pas Scapy |
| **D-10** | Version Nmap hors clé de comparabilité | L1 détecte la version pour diagnostic uniquement ; aucune clé de comparabilité |
| **D-11** | `--relearn` confirmation explicite, jamais de dégradation | L1 ne touche ni `learn_baseline` ni `--relearn` |
| **D-12** | Aucune purge automatique des observations | L1 n'introduit aucune purge ni rétention |

### Contradictions techniques concrètes à signaler

Aucune contradiction bloquante. Trois tensions de séquencement sont explicitées :

1. **V2.1 §12 L1 mentionne « Npcap/admin sous Windows »**, alors que la priorité Linux autorise le report des particularités Windows. **Résolution de plan :** L1 livre les **gardes** plateforme et une évaluation Windows `INDÉTERMINÉ` (stub documenté), sans validation Windows réelle ; Npcap/Admin complet relève de L2/L7 ou d'un ticket Windows ultérieur. Aucune promesse de support Windows n'est faite.
2. **V2.1 §10.1 évoque `NMAP_PRIVILEGED=1` sous conditions**, tandis que **D-09 interdit l'activation automatique**. **Résolution :** L1 ne définit ni ne pose jamais `NMAP_PRIVILEGED` ; la détection D1 est strictement read-only. Toute activation externe relève de l'administrateur (L7), jamais du code.
3. **D-06 (SMB-only) et D-10 (version hors comparabilité)** sont des décisions de L2/L3, **pas de L1** ; le plan ne les anticipe pas.

---

## 2. État de référence

| Élément | État vérifié | Source |
|---|---|---|
| Branche | `a4-arena` | `git rev-parse --abbrev-ref HEAD` |
| HEAD | `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3` (D1) | `git rev-parse HEAD` |
| Proposition V2.1 | SHA-256 `27105adbdfb782935a8d59cce91882f1b426620cbe5cb29ece1dfb02d29bda5a` ; L1 = §12 ligne 502 | vérification documentaire |
| Commits L0 | **aucun** | `git log` |
| Working tree | 15 fichiers `M`, **+614/−225** ; 3 non suivis : `agent-exchange/`, `core/storage_paths.py`, `tests/test_storage_paths.py` | `git status --short` |
| Stash | `stash@{0}` intact | `git stash list` |
| L0 | **livré et accepté**, non commité | `TOOL-01-L0-HANDOFF-DELIVERY.md` ; décision propriétaire |
| L1 | **non commencé** | aucun code/commit L1 ; `git log` s'arrête à `163a73c` |
| Agent actif | **aucun** au moment de la rédaction | processus système ; mtimes (code 14:03, rapports 20:53) |
| Tests L0 | 2495 passed / 1 échec environnemental préexistant | `TOOL-01-L0-HANDOFF-DELIVERY.md` §6 |
| Décisions A.1–A.7 | tranchées par D-01…D-12 | mission propriétaire |

**Règle de préservation :** l'implémenteur doit préserver tous les changements préexistants (L0 et documents), et **ne rien committer**.

---

## 3. Périmètre exact de L1

### 3.1 Objectif technique

Construire la **couche plateforme et exécution locale** nécessaire aux lots suivants :

- un **helper plateforme étroit** (nom proposé : `core/platform_runtime.py`) fournissant un **snapshot de privilèges** et un **environnement de sous-processus contrôlé** ;
- l'extension de `core/process_control.py` avec un **résultat Nmap brut structuré interne** (`RawNmapResult`), sans casser les contrats publics existants ;
- l'application de l'environnement contrôlé et de la vérification `returncode == 0` aux **sondes de version** de `core/dependencies.py` (Nmap et `enum4linux-ng`), sans modifier la logique `doctor` de L2.

### 3.2 Inclus

- Lecture Linux de `Uid`/`euid`, `CapEff`, `CapPrm`, `CapBnd`, `CapInh`, `CapAmb`, `NoNewPrivs`, `ping_group_range` (si présent).
- Détection **read-only** de file capabilities sur le binaire Nmap (présence xattr ; jamais d'application).
- Les capacités (`CapEff/Prm/Bnd/Inh/Amb`, `NoNewPrivs`) et les file capabilities sont des **indices de disponibilité** : elles ne prouvent pas le fonctionnement réel d'un scan sans test approprié.
- Construction d'environnement de sous-processus :
  - Linux : filtrage `LD_LIBRARY_PATH`, `LD_PRELOAD`, `PYTHONPATH`, `PYTHONHOME`, `SUDO_*` ; préservation des chemins personnalisés/installation/tests ; `HOME` issu du résolveur L0, **résolu avant le filtrage `SUDO_*`** ; variables temporaires ; locale `C.UTF-8` si installée sinon `C`.
  - Windows : préservation de `SystemRoot`, `WINDIR`, `SystemDrive`, `COMSPEC`, `PATHEXT`, `TEMP`, `TMP`, `USERPROFILE`, `PATH` ; aucune primitive POSIX.
  - Jamais de `NMAP_PRIVILEGED`, jamais de `setcap`.
- `RawNmapResult` : `argv_redacted`, `returncode`, `stdout`, `stderr_redacted`, `timed_out`, `cancelled`, `launch_error`, `duration`.
- Sondes de version : `returncode == 0` requis, version lue **stdout uniquement**, stderr conservé en diagnostic (Nmap et `enum4linux-ng`).
- Tests unitaires et tests locaux déterministes (aucun scan réseau).

### 3.3 Exclu explicitement

- Toute activation D1 ou D2, tout `sudo`, tout `setcap`.
- Toute acquisition de privilèges Scapy (le snapshot Python est diagnostic ; aucune sonde réseau).
- Le doctor complet (statuts par fonction, options groupées, `enum4linux-ng -A/-oJ`) → **L2**.
- `--write-probe` → non décidé, hors L1.
- Contextes, comparabilité, VERIFY → **L3**.
- Persistance, tables append-only → **L4**.
- Baseline, `--relearn` → **L5**.
- Rapports → **L6** ; documentation D1 → **L7**.
- Toute modification de `Finding`, `scan_outcomes`, du schéma SQLite, de `EXTERNAL_TOOLS`/`environment_ready` (D-06 = L2).
- Toute modification des scanners (`detect/tcp_scan.py`, `detect/udp_scan.py`, `recon/device_fingerprint.py`) : le **branchement** de l'environnement et de `RawNmapResult` dans les scanners est **L3**.

### 3.4 Fichiers et modules concernés

**Autorisés (création/modification) :**

| Fichier | Nature |
|---|---|
| `core/platform_runtime.py` | **Nouveau** — helper plateforme (nom proposé ; peut être ajusté si justifié) |
| `core/platform_runtime_README.md` | **Nouveau, court** — règle projet : README par module (français) |
| `core/process_control.py` | Modification ciblée : `RawNmapResult`, `run_process_raw`, paramètre `env` optionnel |
| `core/dependencies.py` | Modification ciblée : sondes de version (rc=0, stdout) + `env` contrôlé ; **préserver L0** |
| `tests/test_platform_runtime.py` | **Nouveau** |
| `tests/test_process_control.py` | **Nouveau** |
| `tests/test_dependencies.py` | Extension ciblée (version/env) uniquement |

**Protégés (lecture seule, aucune modification) :**

`core/database.py`, `core/storage_paths.py`, `core/user_paths.py`, `core/finding.py`, `core/logger.py`, `cli.py`, `sentinel/*`, `reports/*`, `cleanup/*`, `detect/*`, `recon/*`, `docs/*`, `tests/test_storage_paths.py`, `tests/test_database_paths.py`, `tests/test_sentinel_lifecycle.py`, `tests/test_sentinel_stop_during_scan.py`, `tests/test_tcp_scan.py`, `tests/test_udp_scan.py`, `tests/test_device_fingerprint.py`.

### 3.5 Dépendances techniques réelles

- L0 livré (résolveur `core/storage_paths.py`, doctor read-only) — **non commité**, à préserver.
- Python ≥ 3.11 ; `subprocess`, `os`, `sys`, `locale`, `shutil`, `dataclasses`, `time` (stdlib uniquement).
- Aucune dépendance à SCAN-01, à SENTINEL-NETID-01 ou à une décision supplémentaire.

### 3.6 Contrats à préserver

- `run_process(cmd, timeout, should_stop=None)` : signature positionnelle et comportement existants (retour `subprocess.CompletedProcess`, `ScanInterrupted` levée, `TimeoutExpired` levée).
- `ScanInterrupted` reste une `BaseException` (ne pas la convertir en `Exception`).
- `DependencyCheck`, `check_environment`, `environment_ready`, `check_status` : signatures et sémantique inchangées.
- `check_netlab_dir()` reste strictement read-only (L0/D-05).
- `Finding` et `scan_outcomes` inchangés (D-02).
- Aucun `print`, aucun `import sqlite3` hors `core/database.py`, typage complet.

### 3.7 Résultats attendus sous Linux

- Snapshot de privilèges correct sur un processus non privilégié (euid = uid utilisateur, caps vides ou restreintes, `NoNewPrivs` lu, `ping_group_range` lu si présent).
- Environnement de sous-processus reproductible, sans `LD_*`/`PYTHON*`/`SUDO_*`, avec `HOME` résolu par L0.
- Sondes de version : version Nmap lue uniquement sur `rc 0` + stdout ; un échec linker (`GLIBCXX`) sur stderr avec `rc != 0` ne produit **aucune** version.
- `RawNmapResult` distingue succès, code non nul, timeout, erreur de lancement et durée, sans scan réseau.

---

## 4. Architecture et fichiers concernés

```text
core/platform_runtime.py   (nouveau)
  ├─ PlatformInfo / CapabilitySnapshot (dataclasses frozen)
  ├─ platform_family() -> "linux" | "windows" | "other"
  ├─ read_linux_status(path="/proc/self/status") -> dict champs
  ├─ detect_file_capabilities(path) -> bool | None   (read-only, getxattr gardé)
  ├─ privilege_snapshot(nmap_path=None) -> CapabilitySnapshot
  └─ build_tool_env(binary_path, base_env=None) -> dict[str, str]

core/process_control.py    (modifié)
  ├─ RawNmapResult (dataclass frozen)
  ├─ run_process_raw(cmd, timeout, *, should_stop=None, env=None) -> RawNmapResult
  └─ run_process(..., *, env=None)  (rétrocompatible)

core/dependencies.py       (modifié, L0 préservé)
  ├─ _probe_version(executable, args) -> VersionProbe (rc, stdout, stderr, timed_out)
  ├─ _detect_version(...)   rc=0 + stdout uniquement
  └─ _detect_ng_version(...) rc=0 + stdout uniquement
```

**Décisions de conception imposées au plan :**

- `run_process` conserve son comportement par défaut : `env=None` ⇒ héritage de l'environnement (aucune régression des appelants L0/L3).
- `run_process_raw` **réutilise `run_process`** : il l'appelle avec `env` et convertit le `CompletedProcess` en `RawNmapResult`. **Aucune duplication** de `Popen`, du timeout, de `_stop_child` ou de la boucle de polling. Il ne capture **jamais** `ScanInterrupted` : celle-ci est préservée et propagée telle quelle. Il retourne un résultat pour succès, code non nul, timeout et erreur de lancement.
- `build_tool_env` **ne pose jamais** `NMAP_PRIVILEGED` ; il ne crée aucun répertoire ni fichier.
- **Ordre `HOME`/`SUDO_*` :** `build_tool_env` résout d'abord `HOME` via `storage_paths.resolve_home()` (le résolveur L0 lit `SUDO_USER`/`SUDO_UID` du processus parent sous euid 0), puis construit la copie de l'environnement enfant et **seulement ensuite** retire `SUDO_*` de cette copie avant d'injecter `HOME`. Le filtrage ne doit jamais précéder la résolution.
- Aucune sonde réseau, aucun `sudo`, aucun `setcap` dans le module.

---

## 5. Étapes d'implémentation

### Étape 0 — Préflight obligatoire

- Lire `docs/MASTER-REFERENCE.md`, `docs/IMPLEMENTATION-TRACKING.md`, V2.1 §12 L1, §10.1-10.3, §6.1, §13 T17/T19/T20.
- Relever `git status`, `git diff --stat`, `git log -3`, `git stash list`.
- **Ne rien committer, ne rien nettoyer, ne pas changer de branche.**
- Vérifier que `core/dependencies.py` contient bien les modifications L0 (`check_netlab_dir` read-only, `storage_paths`) et les préserver.

**Critère de sortie :** état Git relevé et consigné ; modifications L0 identifiées.

### Étape 1 — Snapshot de privilèges Linux

- **Fichier :** `core/platform_runtime.py`.
- **Modifications :** dataclass `CapabilitySnapshot` ; lecture de `/proc/self/status` (lignes `Uid:`, `CapEff:`, `CapPrm:`, `CapBnd:`, `CapInh:`, `CapAmb:`, `NoNewPrivs:`) ; lecture `ping_group_range` (`/proc/sys/net/ipv4/ping_group_range`) si présente ; `os.geteuid`/`os.getuid` **uniquement** si disponibles.
- **Comportement nominal :** champs renseignés en hexadécimal/entiers ; champs absents = `None` (UNKNOWN), jamais une valeur inventée.
- **Cas limites :** fichier `/proc` absent, permission refusée, ligne malformée → `None` + `errors` (tuple), aucune exception.
- **Tests :** `tests/test_platform_runtime.py` avec fixtures de contenu `/proc` (fichier temporaire ou mock `open`).
- **Validation :** snapshot non privilégié cohérent ; champs manquants = `None`.
- **Qualification :** ces valeurs sont des **indices de disponibilité**. Elles ne constituent pas une preuve du fonctionnement réel d'un scan ; seule une validation labo appropriée peut conclure.
- **Risque :** parsing trop strict ; ne jamais déduire un privilège effectif d'une simple présence de file cap.

### Étape 2 — Détection read-only des file capabilities

- **Fichier :** `core/platform_runtime.py`.
- **Modifications :** `detect_file_capabilities(path)` : Linux uniquement ; `os.getxattr(path, "security.capability")` gardé ; retour `True`/`False`/`None` + erreur.
- **Comportement nominal :** présence de l'attribut = information, **pas** une preuve d'efficacité (`NoNewPrivs`, `CapBnd`, `nosuid` peuvent la neutraliser).
- **Cas limites :** `AttributeError`, `OSError`, `PermissionError`, chemin absent → `None` ; Windows → `None` sans appel POSIX.
- **Tests :** mocks `getxattr` (présent, absent, refusé) ; test Windows (`os.name='nt'`/`sys.platform='win32'`) vérifiant l'absence d'appel à `getxattr`/`/proc`/`pwd`.
- **Validation :** aucun `setcap` exécuté ; aucune modification d'attribut.
- **Risque :** confondre détection et activation (D-09).

### Étape 3 — Constructeur d'environnement contrôlé

- **Fichier :** `core/platform_runtime.py`.
- **Modifications :** `build_tool_env(binary_path, base_env=None)`.
  - Linux : résoudre le répertoire du binaire et l'ajouter en tête du `PATH` ; conserver les chemins personnalisés existants + chemins système validés ; supprimer `LD_LIBRARY_PATH`, `LD_PRELOAD`, `PYTHONPATH`, `PYTHONHOME`, `SUDO_*` ; `HOME` = `storage_paths.resolve_home()` (ne pas créer) ; conserver `TMPDIR`/`TMP`/`TEMP` ; locale `C.UTF-8` si installée sinon `C` (sonde `locale -a` en lecture seule, timeout court, résultat mis en cache) ; ne jamais poser `NMAP_PRIVILEGED`.
  - Windows : préserver `SystemRoot`, `WINDIR`, `SystemDrive`, `COMSPEC`, `PATHEXT`, `TEMP`, `TMP`, `USERPROFILE`, `PATH` (binaire + `System32` + Npcap/DLL si présents) ; aucune variable `LD_*` ; aucune primitive POSIX.
- **Ordre obligatoire (préserver L0) :** (1) résoudre `HOME` via `storage_paths.resolve_home()` en laissant le résolveur lire `SUDO_USER`/`SUDO_UID` du processus parent sous euid 0 ; (2) construire la copie de l'environnement enfant ; (3) filtrer `LD_*`, `PYTHON*`, `SUDO_*` dans cette copie ; (4) injecter `HOME` résolu. **Le filtrage `SUDO_*` ne doit jamais précéder la résolution de `HOME`.**
- **Comportement nominal :** dictionnaire d'environnement déterministe, sans secrets, sans création de fichier.
- **Cas limites :** binaire introuvable → chemin non ajouté mais env construit ; `StoragePathError` → propager ou omettre `HOME` selon décision d'implémentation **documentée** (recommandation : propager et laisser l'appelant décider) ; locale indisponible → `C`.
- **Tests :** `tests/test_platform_runtime.py` (Linux : filtrage, chemins personnalisés, HOME résolu ; Windows mocké : variables préservées, aucun appel POSIX).
- **Validation :** aucun `NMAP_PRIVILEGED` dans l'env produit ; `LD_*` absent sous Linux.
- **Risque :** casser un `PATH` de test/fake Nmap (V2.1 §10.1) — préserver les entrées existantes.

### Étape 4 — `RawNmapResult` et exécution brute

- **Fichier :** `core/process_control.py`.
- **Modifications :**
  - dataclass `RawNmapResult` (champs V2.1 §6.1) ;
  - `run_process_raw(cmd, timeout, *, should_stop=None, env=None)` : **réutilise `run_process`** (aucune duplication de `Popen`/timeout/`_stop_child`) ; mesure `duration`, capture stdout/stderr, distingue `returncode`, `timed_out`, `launch_error` ; **préserve et propage `ScanInterrupted` sans la capturer** ;
  - `run_process(..., *, env=None)` : rétrocompatible, transmet `env` à `subprocess.run`/`Popen`.
- **Comportement nominal :** succès → `returncode=0`, `timed_out=False`, `launch_error=None` ; timeout → `timed_out=True` ; `OSError` → `launch_error` ; arrêt demandé → `ScanInterrupted` propagée.
- **Cas limites :** `UnicodeDecodeError` (conserver le comportement existant ou `stderr_redacted` avec remplacement) ; sortie vide ; code non nul.
- **Tests :** `tests/test_process_control.py` avec `sys.executable -c` (pas Nmap, pas réseau) : succès, code non nul, timeout court, binaire inexistant, `env` personnalisé, `ScanInterrupted` avec `should_stop`.
- **Validation :** tous les tests existants `test_sentinel_stop_during_scan.py`, `test_tcp_scan.py`, `test_device_fingerprint.py` restent verts.
- **Risque :** régression de la sémantique `ScanInterrupted` (BaseException) ou de la signature `run_process`.

### Étape 5 — Sondes de version `rc=0` + stdout

- **Fichier :** `core/dependencies.py`.
- **Modifications :**
  - helper interne `_probe_version(executable, args)` → `VersionProbe(returncode, stdout, stderr, timed_out)` ;
  - `_detect_version` : **rc doit être 0** ; version extraite **stdout uniquement** ; stderr conservé en diagnostic (jamais parsé) ;
  - `_detect_ng_version` : même règle (ne plus fusionner stdout+stderr, ne plus ignorer rc) ;
  - passer `env=build_tool_env(...)` aux deux sondes ;
  - **ne pas modifier** `EXTERNAL_TOOLS`, `environment_ready`, `check_status` (D-06 = L2), ni `check_netlab_dir` (L0/D-05).
- **Comportement nominal :** `rc 0` + stdout version → version ; `rc != 0` → `version=None` (présent mais exécution cassée ; le statut `INDISPONIBLE` sera décidé en L2) ; stderr `GLIBCXX_3.4.32` → jamais une version.
- **Cas limites :** stdout vide, stderr seul, timeout, OSError, `StoragePathError` → `None`, aucune exception.
- **Tests :** extension de `tests/test_dependencies.py` : `rc!=0` + stderr linker ; `rc=0` + stdout ; stdout vide/stderr version-like ; env contrôlé (mock `subprocess.run` vérifie `env`).
- **Validation :** les tests existants de version restent verts ou sont adaptés **strictement** au nouveau contrat documenté ; aucun changement CLI.
- **Risque :** chevauchement avec L2 — rester au niveau « probe », ne pas produire les statuts doctor.

### Étape 6 — Tests, régression et rapport

- Exécuter les tests ciblés, puis la suite complète (HOME isolé, `umask 022`).
- Vérifier `git status` : aucun fichier hors périmètre modifié ; L0 intact ; aucune suppression.
- Rédiger le rapport de livraison L1 (format §9).
- **Ne pas committer.**

---

## 6. Stratégie de tests

### 6.1 Tests unitaires (obligatoires)

| Fichier | Cas |
|---|---|
| `tests/test_platform_runtime.py` | Parsing `/proc` (complet, partiel, malformé, absent) ; `NoNewPrivs` ; `ping_group_range` ; file caps (présent/absent/refusé) ; Linux env (filtrage `LD_*`/`PYTHON*`/`SUDO_*`, chemin custom, HOME résolu, locale) ; Windows mocké (variables préservées, aucun appel POSIX) ; absence de `NMAP_PRIVILEGED` |
| `tests/test_process_control.py` | `run_process_raw` succès / code non nul / timeout / binaire absent / env personnalisé / durée ; `ScanInterrupted` propagée ; `run_process` rétrocompatible |
| `tests/test_dependencies.py` | `rc=0` + stdout → version ; `rc!=0` + stderr `GLIBCXX` → `None` ; stdout vide/stderr version-like → `None` ; `env` transmis ; OSError/timeout → `None` |

### 6.2 Tests d'intégration locaux (sans réseau)

- `run_process` / `run_process_raw` avec `sys.executable -c "..."` : succès, code non nul, timeout.
- `build_tool_env` avec un faux binaire dans `tmp_path` : le répertoire du faux binaire est en tête du `PATH`.
- Aucun appel à Nmap réel, aucun scan, aucun `sudo`, aucun `setcap`.

### 6.3 Tests avec mocks

- Mocks de `/proc/self/status`, `os.getxattr`, `subprocess.run`/`Popen`.
- Mocks Windows : `os.name`, `sys.platform`, absence de `geteuid`/`pwd`/`/proc`.
- **Ne jamais présenter un test mocké comme une validation réelle du comportement Nmap.**

### 6.4 Tests de régression L0

- `tests/test_storage_paths.py`, `tests/test_database_paths.py`, `tests/test_sentinel_lifecycle.py`.
- `tests/test_sentinel_stop_during_scan.py`, `tests/test_tcp_scan.py`, `tests/test_device_fingerprint.py`, `tests/test_udp_scan.py`.

### 6.5 Commandes exactes

```bash
# Tests ciblés L1
HOME=$(mktemp -d /tmp/sentinelx-l1-XXXXXX) \
  bash -c "umask 022 && cd /home/anonymous/sentinelX && \
  venv/bin/python -m pytest --tb=short -q \
  tests/test_platform_runtime.py tests/test_process_control.py \
  tests/test_dependencies.py tests/test_storage_paths.py \
  tests/test_database_paths.py tests/test_sentinel_stop_during_scan.py"

# Suite complète (référence L0 : 2495 passed, 1 échec environnemental)
HOME=$(mktemp -d /tmp/sentinelx-l1-full-XXXXXX) \
  SENTINEL_TEST_EXECUTABLE=/home/anonymous/sentinelX/venv/bin/sentinel \
  bash -c "umask 022 && cd /home/anonymous/sentinelX && \
  venv/bin/python -m pytest --tb=short -q"

git diff --check
git status --porcelain=v1 | grep -v '^??'
```

**Résultats attendus :** tests ciblés verts ; suite complète = 2495+ passed et **aucun nouvel échec** au-delà de `test_installed_standalone_command_exact_session` (environnemental connu). Le nombre exact doit être reporté, pas présumé.

### 6.6 Cas où l'environnement ne permet pas de conclure

- Windows réel (Npcap/Admin) : non testé en L1 (priorité Linux) → statut `[DEFERRED]`, aucun support annoncé.
- Caps réelles (D1) : non testées, aucun `setcap` → `[LAB]`.
- Comportement Nmap réel : non testé en L1 → `[LAB]`/L2-L3.

---

## 7. Critères d'acceptation

| # | Critère | Preuve attendue |
|---|---|---|
| C1 | Le helper plateforme existe, est typé, sans `print`, sans `sqlite3`, avec README court en français | `git status` + lecture du module |
| C2 | Snapshot Linux : `Uid`/`euid`, `CapEff/Prm/Bnd/Inh/Amb`, `NoNewPrivs`, `ping_group_range` lus ; champs absents = `None` ; valeurs présentées comme **indices de disponibilité**, jamais comme preuve de scan réel | `tests/test_platform_runtime.py` verts |
| C3 | File caps détectées en lecture seule ; aucun `setcap` ; présence = **indice**, pas preuve d'efficacité ; Windows sans appel POSIX | tests + `grep -R "setcap"` (aucune exécution) |
| C4 | Env Linux filtré (`LD_*`, `PYTHON*`, `SUDO_*`) ; chemins personnalisés préservés ; `HOME` résolu L0 **avant** filtrage `SUDO_*` ; aucun `NMAP_PRIVILEGED` défini automatiquement | tests d'env |
| C5 | Env Windows gardé (variables système) sans primitive POSIX | test Windows mocké |
| C6 | `RawNmapResult` distingue succès / code non nul / timeout / erreur de lancement / durée | `tests/test_process_control.py` |
| C7 | `run_process_raw` réutilise `run_process` (aucune duplication) ; `ScanInterrupted` préservée et propagée ; `run_process` rétrocompatible | tests existants + nouveaux |
| C8 | Sondes de version : `rc=0` + stdout uniquement ; stderr linker non parsé | `tests/test_dependencies.py` |
| C9 | Aucune modification de `Finding`, `scan_outcomes`, schéma, `EXTERNAL_TOOLS`, `check_netlab_dir` | `git diff` ciblé |
| C10 | L0 intact ; aucune régression des tests L0 | suite ciblée + `git status` |
| C11 | Aucun commit, aucun changement de branche, aucun fichier protégé modifié | `git status`, `git log` |
| C12 | Rapport de livraison L1 fourni avec commandes, PASS/FAIL, `git status` | rapport |

---

## 8. Risques et conditions d'arrêt

### Risques

1. **Régression de `run_process`** : ajout d'`env` mal placé ou conversion de `ScanInterrupted` → arrêt des scans Sentinel. *Mitigation : paramètre keyword-only, tests existants.*
2. **Fuite d'environnement** : `LD_PRELOAD`/`PYTHONPATH` non filtrés ou `HOME` non résolu → comportement non reproductible ou écriture dans `/root`. *Mitigation : tests d'env + L0.*
3. **Confusion détection/activation D1** : poser `NMAP_PRIVILEGED` ou exécuter `setcap`. *Interdit par D-09 → arrêt.*
4. **Chevauchement L2** : modifier `EXTERNAL_TOOLS`/`environment_ready` ou les statuts doctor. *Hors L1 → arrêt.*
5. **Faux positifs Windows** : promettre Npcap sans preuve. *Statut `INDÉTERMINÉ`/`[DEFERRED]`.*
6. **Conflit avec L0 non commité** : écraser `core/dependencies.py` ou `core/storage_paths.py`. *Préflight + préservation.*
7. **Tests dépendants de l'environnement** : versions Nmap/locale variables. *Mocks + `[LAB]` documenté.*

### Conditions d'arrêt immédiat (ne pas contourner)

- Nécessité de modifier `Finding`, `scan_outcomes`, le schéma SQLite, `EXTERNAL_TOOLS`/`environment_ready`, `check_netlab_dir`, `core/user_paths.py`, `cli.py` ou un scanner.
- Nécessité d'exécuter `sudo`, `setcap`, une commande réseau ou un scan réel.
- Nécessité de poser `NMAP_PRIVILEGED` automatiquement.
- Nécessité de committer, pousser, merger, rebaser, reset ou changer de branche.
- Conflit non résolvable avec les changements L0 préexistants.
- Nouvel échec de test non lié à L1 et non expliqué.

---

## 9. Prompt complet destiné à l'implémenteur

> **Contexte.** Tu travailles sur SentinelX, dépôt `/home/anonymous/sentinelX`, branche `a4-arena`, HEAD `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`. Le lot **L0 de TOOL-01 est livré et accepté mais non commité** ; tu dois préserver tous les changements existants. Le lot **L1 n'est pas commencé**. Tu ne dois **pas** committer et **pas** changer de branche.
>
> **Décisions propriétaire acquises (ne pas rouvrir).** D-01 tables append-only ; D-02 `scan_outcomes` à 4 colonnes ; D-03 refus root par défaut + doctor read-only ; D-04 DEC-05 ; D-05 doctor sans mkdir/probe ; D-06 `enum4linux-ng` SMB-only (L2, pas L1) ; D-07 VERIFY jamais automatique ; D-08 Windows V1 par fonction, priorité Linux ; D-09 D2 exclu, D1 externe jamais auto, Nmap/Scapy indépendants ; D-10 version Nmap hors comparabilité ; D-11 `--relearn` confirmé sans dégradation ; D-12 aucune purge auto.
>
> **Objectif L1.** Couche plateforme et exécution locale : helper `core/platform_runtime.py` (snapshot privilèges Linux, file caps read-only, env contrôlé), `RawNmapResult` + `run_process_raw` dans `core/process_control.py`, sondes de version `rc=0` + stdout dans `core/dependencies.py`. **Aucun scan réseau, aucun sudo, aucun setcap, aucun commit.**
>
> **Précisions obligatoires.** (a) `run_process_raw` **réutilise `run_process`** — aucune duplication de `Popen`/timeout/`_stop_child` — et **propage `ScanInterrupted`** sans la capturer. (b) `build_tool_env` résout `HOME` via L0 **avant** de filtrer `SUDO_*` de l'environnement enfant. (c) Les capacités Linux et file caps sont des **indices de disponibilité**, jamais une preuve du fonctionnement réel d'un scan. (d) `NMAP_PRIVILEGED` n'est **jamais** défini automatiquement.
>
> **Fichiers autorisés.** `core/platform_runtime.py` (nouveau), `core/platform_runtime_README.md` (nouveau), `core/process_control.py`, `core/dependencies.py` (en préservant L0), `tests/test_platform_runtime.py` (nouveau), `tests/test_process_control.py` (nouveau), `tests/test_dependencies.py` (extension ciblée).
>
> **Fichiers protégés.** `core/database.py`, `core/storage_paths.py`, `core/user_paths.py`, `core/finding.py`, `cli.py`, `sentinel/*`, `reports/*`, `cleanup/*`, `detect/*`, `recon/*`, `docs/*`, tous les autres tests.
>
> **Ordre.** (0) préflight Git + lecture V2.1 §12 L1/§10/§6.1/§13 T17-T20 ; (1) snapshot privilèges ; (2) file caps read-only ; (3) env contrôlé ; (4) `RawNmapResult`/`run_process_raw`/`env` optionnel ; (5) sondes de version ; (6) tests + rapport.
>
> **Interdits.** Modifier `Finding`, `scan_outcomes`, le schéma SQLite, `EXTERNAL_TOOLS`/`environment_ready`, les scanners, les documents canoniques ; exécuter `sudo`/`setcap`/scan réseau ; poser `NMAP_PRIVILEGED` ; committer/pusher/merger/rebaser/reset ; supprimer un fichier.
>
> **Tests obligatoires.** 
> `HOME=$(mktemp -d) bash -c "umask 022 && venv/bin/python -m pytest --tb=short -q tests/test_platform_runtime.py tests/test_process_control.py tests/test_dependencies.py tests/test_storage_paths.py tests/test_database_paths.py tests/test_sentinel_stop_during_scan.py"` puis suite complète. Référence L0 : 2495 passed / 1 échec environnemental connu (`test_installed_standalone_command_exact_session`). Ne jamais présenter un mock comme une validation Nmap réelle.
>
> **Rapport de livraison attendu.** Fichier `agent-exchange/tool-01/TOOL-01-L1-HANDOFF-DELIVERY.md` contenant : état Git initial/final ; fichiers modifiés ; description des étapes ; commandes exactes et résultats PASS/FAIL ; preuves des critères C1-C12 ; limites `[LAB]`/`[DEFERRED]` ; confirmation qu'aucun fichier protégé n'a changé ; confirmation d'absence de commit.
>
> **Conditions d'arrêt.** Si une modification de `Finding`, `scan_outcomes`, du schéma, de `EXTERNAL_TOOLS`, de `check_netlab_dir`, de `core/user_paths.py`, de `cli.py` ou d'un scanner devient nécessaire ; si un `sudo`/`setcap`/scan réel est requis ; si `NMAP_PRIVILEGED` doit être posé ; si un commit est demandé ; si un test échoue sans explication : **arrête-toi et signale-le au propriétaire**.

---

*Plan documentaire uniquement. Aucun code, test, schéma, document canonique, commit ou branche modifié par cette mission. L1 n'a pas été commencé.*
