# SENTINELX — TOOL-01 — Plan d'implémentation L2

**Destinataires :** propriétaire SentinelX, ChatGPT, modèle implémenteur
**Nature :** plan de transmission — **aucune implémentation L2 réalisée par cette mission**
**Date :** 2026-11-29
**Branche :** `a4-arena`
**Référence de définition :** `TOOL-01-ARCHITECTURE-PROPOSAL-V2.1.md`, SHA-256 `27105adbdfb782935a8d59cce91882f1b426620cbe5cb29ece1dfb02d29bda5a`, **§12 ligne 503** — « L2 — Doctor ».

> Les lots L1 des propositions V1/V2 (qui concernaient `ScanContext`) ne s'appliquent pas. Seule la définition V2.1 ci-dessus fait foi.

---

## 1. Décisions propriétaire acquises (D-01 à D-12)

Ces décisions sont **verrouillées** et ne sont pas rouvertes. Impact sur L2 :

| ID | Décision | Impact L2 |
|---|---|---|
| **D-01** | Tables append-only séparées | L2 ne touche à aucune table |
| **D-02** | `scan_outcomes` à 4 colonnes | L2 ne touche ni `scan_outcomes` ni son API |
| **D-03** | Opérations persistantes refusées sous root ; `doctor` read-only autorisé | L2 conserve `check_netlab_dir` read-only et n'écrit rien |
| **D-04** | DEC-05 : aucune commande `creds` sous root | L2 ne touche ni `core/user_paths.py` ni `creds` |
| **D-05** | `doctor` strictement read-only : aucun `mkdir`, sonde ou écriture automatique | L2 n'ajoute **ni** `--write-probe`, **ni** écriture |
| **D-06** | `enum4linux-ng` absent ⇒ SMB indisponible seulement | **Implémenté en L2** : `environment_ready` ne dépend plus d'enum4linux-ng |
| **D-07** | VERIFY CONNECT→SYN jamais automatiquement `VERIFIED` | L2 ne touche pas VERIFY |
| **D-08** | Windows V1 par fonctionnalité ; priorité Linux | L2 Linux-first ; Windows `INDÉTERMINÉ`/`INDISPONIBLE`, sans validation réelle |
| **D-09** | D2 exclu ; D1 facultatif, externe, jamais auto ; Nmap/Scapy indépendants | L2 affiche les indices de capacités, n'active jamais D1, ne privilégie pas Scapy |
| **D-10** | Version Nmap hors clé de comparabilité | L2 n'introduit aucune clé de comparabilité |
| **D-11** | `--relearn` confirmé, sans dégradation | L2 ne touche pas `--relearn` |
| **D-12** | Aucune purge automatique | L2 n'introduit aucune purge |

**Aucune contradiction** avec les décisions acquises. D-06 est la seule décision qui **modifie un comportement existant** ; elle est explicitement autorisée et implique la mise à jour du test `test_environment_not_ready_when_enum4linux_missing`.

---

## 2. État de référence après commits L0/L1

| Élément | Valeur |
|---|---|
| Branche | `a4-arena` |
| HEAD | `095f02358239bf627ddedb95a2b5a71460f88305` (L1) |
| Commit L0 | `43fea292ff4dd5429c92d1a3d2899d60b40f87f5` |
| Commit L1 | `095f02358239bf627ddedb95a2b5a71460f88305` |
| Parenté | `095f023` → `43fea29` → `163a73c` (D1) |
| Tests L1 | **2527 passed** (rapport L1 §4.2), ciblés L1 : 107 passed |
| Stash | `stash@{0}` intact |
| Reste non commité | `docs/IMPLEMENTATION-TRACKING.md`, `docs/MASTER-REFERENCE.md` (préexistants, hors TOOL-01) ; `agent-exchange/` non suivi |

**Contenu L1 disponible et protégé en lecture seule par L2 :**
`core/platform_runtime.py` (`CapabilitySnapshot`, `privilege_snapshot`, `detect_file_capabilities`, `build_tool_env`, `redact_argv`, `redact_diagnostic`), `core/process_control.py` (`RawNmapResult`, `run_process_raw`), sondes de version `rc=0` + stdout dans `core/dependencies.py`.

---

## 3. Définition et objectif de L2

**Formulation V2.1 §12 L2 :** « `core/dependencies.py`, `cli.py` ; `check_netlab_dir` strict read-only par défaut (pas mkdir/probe) ; versions rc=0 + stdout seulement ; parser groupes slashés `--help` ; Nmap, enum4linux-ng `-A/-oJ`, Scapy, default_creds, DNS, passive tools statut par fonction. »

**Objectif fonctionnel :** transformer le `doctor` actuel (présence/version globale) en un **diagnostic local par fonctionnalité**, read-only, qui distingue :

- disponibilité du binaire et de sa version ;
- options réellement utilisées ;
- indices de privilèges (sans preuve de scan réel) ;
- disponibilité des modules Python (Scapy, credentials, DNS) ;
- outils passifs ;
- persistance inspectée sans écriture.

Le `doctor` doit rester **non destructif** et **non bloquant** pour les fonctions indépendantes (D-06, O-04).

---

## 4. Périmètre exact de L2

### 4.1 Inclus

- Diagnostic Nmap : binaire, version (`rc=0`, stdout), options utilisées (`-sV`, `-sU`, `-O`, `-oX`, `-p`, `-sn`, `-A`, `-sT`, etc.) avec **parseur de groupes slashés** (`-sS/sT/sA/sW/sM`, `-oN/-oX/...`).
- Diagnostic `enum4linux-ng` : script + Python dédié, version, options `-A` et `-oJ` ; absence ⇒ **SMB `INDISPONIBLE` seulement** (D-06).
- Diagnostic Scapy : importabilité de `scapy.all` **sans trafic**, distinction module absent / permission / interface ; aucun probe réseau.
- Diagnostic `default_creds` : importabilité des dépendances par protocole (`ftplib`, `socket`, `paramiko`, `smbprotocol`) ; aucun test de credential.
- Diagnostic DNS : importabilité de `dns` (dnspython).
- Outils passifs : `arp`, `ip`, `avahi-browse` (comportement optionnel existant conservé).
- Persistance : `check_netlab_dir` read-only ; inspection `stat`/ownership/sidecars via L0 ; **aucun** `mkdir`, aucune ouverture SQLite, aucune sonde.
- Affichage CLI : tableau par fonction avec statut `DISPONIBLE` / `LIMITÉ` / `INDISPONIBLE` / `INDÉTERMINÉ` + raison ; conservation des messages de synthèse `Environment is ready.` / `Environment is not ready.` et des codes de sortie actuels.
- Windows : gardes plateforme, statuts `INDÉTERMINÉ`/`INDISPONIBLE` ; **aucune validation Windows réelle** (D-08, priorité Linux).

### 4.2 Exclu explicitement

- Toute activation D1/D2, `sudo`, `setcap`, `NMAP_PRIVILEGED`.
- `--write-probe` (non approuvé, D-05) et `--strict` (non approuvé à ce stade).
- Toute sonde réseau, tout scan, toute émission Scapy.
- Toute modification de `Finding`, `scan_outcomes`, du schéma SQLite, des scanners, de `core/platform_runtime.py`, `core/storage_paths.py`, `core/database.py`, `core/user_paths.py`.
- Toute modification des lots L3+ (contextes, comparabilité, VERIFY, persistance, baseline, rapports).
- Toute nouvelle commande CLI ou tout changement de contrat JSON.

### 4.3 Fichiers concernés

**Autorisés :**

| Fichier | Nature |
|---|---|
| `core/dependencies.py` | Extension : statuts par fonction, parseur d'options, D-06, diagnostic modules |
| `cli.py` | Rendu `doctor` par fonction ; messages/codes existants conservés |
| `tests/test_dependencies.py` | Adaptation D-06 + nouveaux tests options/fonctions |
| `tests/test_cli_doctor.py` | Tests d'affichage/exit codes |
| `core/dependencies_README.md` | Mise à jour courte (documentation du module) |

**Protégés (lecture seule) :**

`core/platform_runtime.py`, `core/process_control.py`, `core/storage_paths.py`, `core/database.py`, `core/user_paths.py`, `core/finding.py`, `sentinel/*`, `reports/*`, `cleanup/*`, `detect/*`, `recon/*`, `docs/*`, tous les autres tests.

### 4.4 Dépendances

- **L0** : `check_netlab_dir` read-only, résolveur unique.
- **L1** : `privilege_snapshot`, `detect_file_capabilities`, `build_tool_env`, sondes `rc=0`/stdout, `VersionProbe`.
- **Aucune dépendance** à SCAN-01, SENTINEL-NETID-01, L3.
- **D-06** : seule décision dont l'implémentation modifie un test existant.

### 4.5 Contrats à préserver

- `DependencyCheck`, `check_environment`, `environment_ready`, `check_status` : signatures publiques conservées ; extensions additives avec valeurs par défaut.
- Messages CLI `Environment is ready.` / `Environment is not ready.` et codes 0/1 conservés.
- `check_netlab_dir` read-only (aucune écriture).
- `Finding`, `scan_outcomes`, schéma SQLite, `EXTERNAL_TOOLS` (voir D-06 ci-dessous) : aucun changement hors D-06.
- Aucun `print`, aucun `import sqlite3` hors `core/database.py`, typage complet.

### 4.6 Comportement attendu sous Linux

- `netlab doctor` affiche Nmap disponible/version/options, SMB disponible ou `INDISPONIBLE` sans faire échouer Nmap, Scapy importable ou non, credentials/DNS/passive par module, persistance read-only.
- Aucun répertoire ni fichier créé par `doctor` (`.netlab` absent reste absent).
- Un Nmap cassé (`rc != 0`) est signalé comme **indisponible/broken**, avec stderr en diagnostic, sans version inventée.
- Une option groupée (`-sS/sT/...`) est reconnue correctement ; `-sT` n'est pas déduit d'une sous-chaîne.
- Les capacités sont affichées comme **indices**, jamais comme preuve de scan.

---

## 5. Architecture et modèle de diagnostic

### 5.1 Conserver la compatibilité, ajouter une couche fonctionnelle

- **Conserver** `DependencyCheck` (name, present, version) et `check_environment()` pour la table de synthèse existante.
- **Ajouter** des champs optionnels à `DependencyCheck` (valeurs par défaut) : `probe_returncode: Optional[int] = None`, `probe_timed_out: bool = False`, `version_error: Optional[str] = None`. Aucun appelant existant n'est cassé.
- **Ajouter** `FunctionCheck` (dataclass) : `name`, `status` (`DISPONIBLE`/`LIMITÉ`/`INDISPONIBLE`/`INDÉTERMINÉ`), `reason: str`, `details: Tuple[str, ...]`.
- **Ajouter** `check_functions() -> List[FunctionCheck]` : diagnostic par fonction, sans effet de bord.
- `check_status()` : ajouter le cas « présent mais cassé » (`present=True`, `probe_returncode` non nul) → token `broken` ; conserver `ok`/`missing`/`failed`/`python_too_old`.

### 5.2 D-06 — `enum4linux-ng` non bloquant

- `EXTERNAL_TOOLS` devient `("nmap",)` pour la disponibilité **globale**.
- `enum4linux-ng` reste vérifié par `check_external_tool()` et par `check_functions()` (fonction `smb_enum`), mais **n'entre plus** dans `environment_ready()`.
- `environment_ready()` exige : Python ≥ 3.11, Nmap présent et non cassé, `.netlab` inspectable (read-only).
- `test_environment_not_ready_when_enum4linux_missing` est **remplacé** par un test vérifiant : environnement prêt sans enum4linux, `smb_enum` = `INDISPONIBLE`.
- Le `doctor` sort `0` si Nmap/Python/persistance sont disponibles, même si SMB est `INDISPONIBLE`.

### 5.3 Parseur d'options `--help`

- `parse_help_options(text: str) -> Set[str]` : tokenise les options, **sépare les groupes slashés** (`-sS/sT/sA/sW/sM` → `-sS`, `-sT`, …), normalise les préfixes.
- `probe_help_options(executable: str, args: List[str]) -> Tuple[Optional[Set[str]], VersionProbe]` : exécute `--help` via `build_tool_env`, exige `rc=0`, lit **stdout uniquement** ; stderr conservé en diagnostic.
- Options Nmap vérifiées : celles réellement utilisées par les scanners (`-sV`, `-sU`, `-O`, `-oX`, `-p`, `-sn`, `-A`, `-sT`…). Options `enum4linux-ng` : `-A`, `-oJ`.
- Aucune option ne doit être déclarée disponible par simple recherche de sous-chaîne.

### 5.4 Privilèges et Scapy

- Utiliser `privilege_snapshot(nmap_path)` de L1 ; afficher `CapEff/Prm/Bnd/Inh/Amb`, `NoNewPrivs`, `ping_group_range`, file caps.
- **Ne jamais** transformer ces indices en « disponible prouvé » : un test labo reste nécessaire (`[LAB]`).
- Scapy : `importlib.import_module("scapy.all")` uniquement ; module absent = `INDISPONIBLE` ; permission/interface inconnue = `INDÉTERMINÉ` ; aucun paquet envoyé. D1 Nmap ne rend pas Scapy disponible.

### 5.5 CLI `doctor`

- Conserver `_render_doctor_report` (compatibilité) et ajouter `_render_function_report` (tableau par fonction).
- Conserver `_render_optional_tools` pour `arp`/`ip`/`avahi-browse`.
- Conserver les messages de synthèse et les codes 0/1.
- **Ne pas** ajouter `--strict` ni `--write-probe`.

---

## 6. Étapes d'implémentation

### Étape 0 — Préflight

- Lire `docs/MASTER-REFERENCE.md` §5, V2.1 §10.2-10.6 et §12 L2, §13 T17-T21.
- Relever `git status` ; vérifier HEAD `095f023` et l'absence de modifications en cours.
- Ne rien committer ; préserver `docs/` et `agent-exchange/`.

### Étape 1 — Modèle de diagnostic

- **Fichier :** `core/dependencies.py`.
- Ajouter `FunctionCheck`, les champs optionnels de `DependencyCheck`, `check_functions()`.
- **Tests :** `tests/test_dependencies.py` (structure, valeurs par défaut).
- **Validation :** aucun appelant existant cassé ; `check_environment()` inchangé pour Nmap/Python/.netlab.

### Étape 2 — D-06 : SMB non bloquant

- Modifier `EXTERNAL_TOOLS`, `environment_ready()`, `check_status()` (token `broken`).
- Adapter `test_environment_not_ready_when_enum4linux_missing`.
- **Validation :** sans enum4linux, `environment_ready` = True, `smb_enum` = `INDISPONIBLE`, doctor exit 0.

### Étape 3 — Options `--help`

- Ajouter `parse_help_options` et `probe_help_options`.
- **Tests :** fixtures de help Nmap avec groupes `-sS/sT/...`, options absentes, rc≠0, stderr version-like.
- **Validation :** `-sT` reconnu uniquement comme membre exact du groupe.

### Étape 4 — Diagnostic par fonction

- Nmap TCP/SYN/UDP/OS/discovery : binaire, version, options, indices de privilèges.
- `smb_enum`, `scapy_arp`, `default_creds`, `dns_enum`, `passive_recon`, `persistence`.
- **Tests :** mocks d'import, mocks Windows, absence de chaque dépendance, caps/NoNewPrivs.
- **Validation :** statuts cohérents ; aucun probe réseau ; aucune écriture.

### Étape 5 — CLI

- `cli.py` : `_render_function_report`, intégration dans `doctor`, messages/codes conservés.
- **Tests :** `tests/test_cli_doctor.py` (ready sans enum4linux, SMB indisponible, Nmap cassé, absence de création `.netlab`).
- **Validation :** `doctor` ne crée aucun fichier ; sortie lisible ; exit codes corrects.

### Étape 6 — Tests et rapport

- Tests ciblés + suite complète (HOME isolé, `umask 022`).
- Vérifier `git status`, `git diff --check`, absence de fichier protégé modifié.
- Rédiger `agent-exchange/tool-01/TOOL-01-L2-HANDOFF-DELIVERY.md`.
- **Ne pas committer** (le propriétaire autorise les commits séparément).

---

## 7. Stratégie de tests

### 7.1 Unitaires

| Fichier | Cas |
|---|---|
| `tests/test_dependencies.py` | D-06 (prêt sans enum4linux, SMB `INDISPONIBLE`) ; token `broken` (rc≠0) ; parseur groupes slashés (`-sS/sT/...`, `-oN/-oX/...`) ; options absentes ; Scapy import absent/OK ; credentials/DNS par module ; `check_functions()` ; `check_netlab_dir` sans écriture |
| `tests/test_cli_doctor.py` | Exit 0 sans enum4linux ; SMB `INDISPONIBLE` affiché ; Nmap cassé → exit 1 ; `.netlab` absent non créé ; messages `Environment is ready/not ready` conservés ; tableau par fonction |

### 7.2 Intégration locale (sans réseau)

- `doctor` avec un faux `PATH` (fake nmap) et un faux répertoire `.netlab` : vérifier qu'aucun fichier n'est créé.
- Import Scapy réel (si installé) **sans** émission de paquet ; sinon mock.
- Aucun `sudo`, `setcap`, scan ou sonde réseau.

### 7.3 Mocks et limites

- Mocks de `subprocess.run`/`Popen`, `importlib.import_module`, `os.getxattr`, `/proc`.
- Windows mocké (`os.name='nt'`, `sys.platform='win32'`) : aucun appel POSIX.
- **Ne jamais présenter un mock comme une validation réelle** de Nmap, Scapy ou Npcap.

### 7.4 Commandes exactes

```bash
HOME=$(mktemp -d /tmp/sentinelx-l2-XXXXXX) \
  bash -c "umask 022 && cd /home/anonymous/sentinelX && \
  venv/bin/python -m pytest --tb=short -q \
  tests/test_dependencies.py tests/test_cli_doctor.py \
  tests/test_platform_runtime.py tests/test_process_control.py \
  tests/test_storage_paths.py tests/test_database_paths.py"

HOME=$(mktemp -d /tmp/sentinelx-l2-full-XXXXXX) \
  SENTINEL_TEST_EXECUTABLE=/home/anonymous/sentinelX/venv/bin/sentinel \
  bash -c "umask 022 && cd /home/anonymous/sentinelX && \
  venv/bin/python -m pytest --tb=short -q"

git diff --check
git status --porcelain=v1 | grep -v '^??'
```

**Référence :** L1 = **2527 passed**. L2 doit rester à **0 échec** et ne peut ajouter que des tests nouveaux/adaptés à D-06.

---

## 8. Critères d'acceptation

| # | Critère | Preuve |
|---|---|---|
| C1 | D-06 : sans `enum4linux-ng`, `environment_ready` = True et `smb_enum` = `INDISPONIBLE` | test + `doctor` |
| C2 | Version Nmap : `rc=0` + stdout seulement ; `rc≠0`/stderr linker ⇒ aucune version et statut `broken` | tests |
| C3 | Parseur d'options : groupes slashés reconnus exactement (`-sT` membre de `-sS/sT/...`) | tests fixtures |
| C4 | `enum4linux-ng` : options `-A` et `-oJ` vérifiées ; statut SMB distinct | tests |
| C5 | Statuts par fonction `DISPONIBLE`/`LIMITÉ`/`INDISPONIBLE`/`INDÉTERMINÉ` | `check_functions()` + CLI |
| C6 | Scapy : import seulement, aucun paquet ; module absent/permission/interface distincts | tests mocks |
| C7 | `default_creds`, DNS, passive tools : statut par module, sans test réseau | tests |
| C8 | Persistance : `doctor` ne crée ni `.netlab` ni fichier ; `check_netlab_dir` read-only | test filesystem |
| C9 | CLI : messages `Environment is ready/not ready` et codes 0/1 conservés ; pas de `--strict`/`--write-probe` | tests CLI |
| C10 | Windows : gardes plateforme, statuts `INDÉTERMINÉ`/`INDISPONIBLE`, aucun appel POSIX non gardé | tests mockés |
| C11 | Aucune modification de `Finding`, `scan_outcomes`, schéma, scanners, `platform_runtime.py`, `storage_paths.py` | `git diff` |
| C12 | L0/L1 sans régression ; suite complète ≥ 2527 passed, 0 échec | commande + rapport |
| C13 | Aucun commit ; `git status` préserve docs/ et `agent-exchange/` | `git status`, `git log` |

---

## 9. Risques et conditions d'arrêt

### Risques

1. **D-06 mal appliquée** : `environment_ready` reste bloqué par enum4linux → `doctor` échoue à tort. *Mitigation : test dédié.*
2. **Faux positifs d'options** : recherche de sous-chaîne (`-sT` dans `-sS/sT/...`) → disponibilité inventée. *Mitigation : parseur exact.*
3. **Écriture cachée** : `doctor` crée `.netlab` ou une sonde. *Interdit (D-05) → test filesystem.*
4. **Surpromesse de privilèges** : file caps présentées comme preuve de scan. *Indices uniquement (D-09).*
5. **Scapy** : un import réussi ne prouve pas l'émission ; aucun probe réseau autorisé. *Statut `INDÉTERMINÉ`.*
6. **Windows** : ne pas promettre Npcap/Admin ; `INDÉTERMINÉ`/`INDISPONIBLE`. *Mocks + `[DEFERRED]`.*
7. **Régression CLI** : messages/codes utilisés par d'autres tests. *Conserver les contrats.*
8. **Débordement L3** : ne pas introduire de contextes/comparabilité/VERIFY. *Hors L2 → arrêt.*

### Conditions d'arrêt immédiat

- Nécessité de modifier `Finding`, `scan_outcomes`, le schéma SQLite, les scanners, `core/platform_runtime.py`, `core/storage_paths.py`, `core/database.py` ou `core/user_paths.py`.
- Nécessité d'ajouter `--write-probe`, `--strict`, une commande CLI ou un contrat non prévu.
- Nécessité d'exécuter `sudo`, `setcap`, un scan, une sonde Scapy ou une requête réseau.
- Nécessité de poser `NMAP_PRIVILEGED`.
- Nécessité de committer/pusher/merger/rebaser/reset.
- Nouvel échec de test non lié à L2.

---

## 10. Prompt complet destiné à l'implémenteur

> **Contexte.** SentinelX, dépôt `/home/anonymous/sentinelX`, branche `a4-arena`, HEAD `095f02358239bf627ddedb95a2b5a71460f88305`. Les lots **L0** (`43fea29`) et **L1** (`095f023`) sont commités et acceptés. L2 n'est pas commencé. Tu ne dois **pas** committer et **pas** changer de branche. Préserve `docs/` et `agent-exchange/`.
>
> **Décisions acquises (ne pas rouvrir).** D-01 tables append-only ; D-02 `scan_outcomes` 4 colonnes ; D-03 refus root + doctor read-only ; D-04 DEC-05 ; D-05 doctor sans mkdir/probe/écriture ; D-06 enum4linux-ng SMB-only ; D-07 VERIFY jamais auto ; D-08 Windows V1 par fonction, priorité Linux ; D-09 D2 exclu, D1 externe jamais auto, Nmap/Scapy indépendants ; D-10 version Nmap hors comparabilité ; D-11 `--relearn` confirmé sans dégradation ; D-12 aucune purge.
>
> **Objectif L2.** Diagnostic `doctor` par fonctionnalité, read-only : Nmap (version rc=0/stdout, options avec groupes slashés), `enum4linux-ng` (`-A`/`-oJ`, non bloquant — D-06), Scapy (import seulement), default_creds, DNS, outils passifs, persistance inspectée. Conserver les messages `Environment is ready/not ready` et les codes 0/1.
>
> **Fichiers autorisés.** `core/dependencies.py`, `cli.py`, `tests/test_dependencies.py`, `tests/test_cli_doctor.py`, `core/dependencies_README.md`.
>
> **Fichiers protégés (lecture seule).** `core/platform_runtime.py`, `core/process_control.py`, `core/storage_paths.py`, `core/database.py`, `core/user_paths.py`, `core/finding.py`, `sentinel/*`, `reports/*`, `cleanup/*`, `detect/*`, `recon/*`, `docs/*`, autres tests.
>
> **Ordre.** (0) préflight + lecture V2.1 §10.2-10.6/§12 L2/§13 T17-T21 ; (1) modèle `FunctionCheck` + champs optionnels ; (2) D-06 et `broken` ; (3) parseur d'options `--help` ; (4) diagnostic par fonction ; (5) CLI ; (6) tests + rapport.
>
> **Interdits.** Modifier `Finding`, `scan_outcomes`, le schéma, les scanners, `platform_runtime.py`, `storage_paths.py` ; ajouter `--write-probe`/`--strict`/commande ; exécuter `sudo`/`setcap`/scan/probe Scapy ; poser `NMAP_PRIVILEGED` ; committer/pusher/merger/rebaser/reset ; supprimer un fichier.
>
> **Tests obligatoires.** `HOME=$(mktemp -d) bash -c "umask 022 && venv/bin/python -m pytest --tb=short -q tests/test_dependencies.py tests/test_cli_doctor.py tests/test_platform_runtime.py tests/test_process_control.py tests/test_storage_paths.py tests/test_database_paths.py"` puis suite complète. Référence L1 : **2527 passed**, 0 échec. Ne jamais présenter un mock comme une validation réelle de Nmap/Scapy/Npcap.
>
> **Rapport de livraison.** `agent-exchange/tool-01/TOOL-01-L2-HANDOFF-DELIVERY.md` : état Git initial/final, fichiers modifiés, étapes, commandes et résultats PASS/FAIL, preuves C1-C13, limites `[LAB]`/`[DEFERRED]`, confirmation qu'aucun fichier protégé n'a changé, absence de commit.
>
> **Conditions d'arrêt.** Si une modification de `Finding`, `scan_outcomes`, du schéma, des scanners, de `platform_runtime.py`, de `storage_paths.py`, de `database.py` ou de `user_paths.py` est nécessaire ; si `sudo`/`setcap`/scan/probe réseau est requis ; si `NMAP_PRIVILEGED` doit être posé ; si un commit est demandé ; si un test échoue sans explication : **arrête-toi et signale-le au propriétaire**.

---

*Plan documentaire uniquement. Aucune implémentation L2, aucun commit supplémentaire, aucun document canonique modifié. Aucun fichier source touché par cette mission au-delà des commits L0/L1 autorisés.*
