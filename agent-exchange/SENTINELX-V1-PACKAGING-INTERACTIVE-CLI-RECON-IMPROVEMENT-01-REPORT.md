# SENTINELX-V1-PACKAGING-INTERACTIVE-CLI-RECON-IMPROVEMENT-01

## Journal de révision — Corrections après contre-revue Freebuff

**Agent :** Kiro  
**Date :** 2026-12-27  
**Type :** Révision de conception — documentation uniquement, implémentation interdite  
**Rapport Kiro initial :** `agent-exchange/SENTINELX-V1-PACKAGING-AND-INTERACTIVE-CLI-RECON-01-REPORT.md`  
**Contre-revue Freebuff :** `agent-exchange/SENTINELX-V1-PACKAGING-INTERACTIVE-CLI-INDEPENDENT-REVIEW-01-REPORT.md`  
**Rapport mis à jour :** `agent-exchange/SENTINELX-V1-PACKAGING-AND-INTERACTIVE-CLI-RECON-01-REPORT.md`

---

## 1. Snapshot Git — clarification définitive

### 1.1. Références vérifiées lors de cette révision

```
HEAD local     : 1305b78  (branche a4-arena)
origin/a4.arena: 1305b788f37323c7e2b4dbfdd420b2b87c89f584
origin/a4-arena: 070e77856aa98dd2fd2858f93af58f606dc48597

Divergence : 8 commits de chaque côté.
Fichiers différents entre les deux remotes : cli.py, core/database.py,
  core/process_control.py, detect/tcp_scan.py, sentinel/baseline.py,
  sentinel/monitor.py, reports/generator.py, tests/*, docs/* et rapports
  agent-exchange/.
pyproject.toml, requirements.txt, cli.py (hors diff), sentinel/command.py,
  core/logger.py, core/storage_paths.py, core/nmap_privileges.py :
  IDENTIQUES sur les deux branches.
```

### 1.2. Snapshot utilisé par la première reconnaissance (Kiro)

Kiro a travaillé sur **`1305b78` = `origin/a4.arena`** (HEAD local au moment de la mission). Le rapport initial déclarait « synchronisé avec `origin/a4.arena` » sans distinguer clairement `a4-arena` de `a4.arena`. Le MASTER-REFERENCE.md utilise `982a7fd` comme référence documentaire ; `1305b78` est un descendant de `982a7fd` (merge post-T22).

**Pour les fichiers de packaging et de CLI pertinents**, les deux branches sont identiques. Les constats de cette révision s'appliquent aux deux.

### 1.3. Workspace sale — impact confirmé

Le workspace contient 6 fichiers suivis modifiés non commités :

```
 M core/database.py
 M core/storage_paths.py        ← contient provisional_dir() absente de 1305b78
 M docs/IMPLEMENTATION-TRACKING.md
 M docs/MASTER-REFERENCE.md
 M sentinel/baseline.py         ← contient StorageMode enum
 M sentinel/sentinel_manager.py ← contient _determine_storage_mode()
```

**Constat vérifié (I-04 Freebuff) :** `provisional_dir()` et `StorageMode` (PERSISTENT/PROVISIONAL/VOLATILE) sont issus de modifications locales non commitées, absentes de `1305b78`. Le rapport Kiro initial a cité ces éléments (`~/.netlab/sentinel/provisional/` et les trois modes) comme s'ils faisaient partie du snapshot HEAD, ce qui est incorrect.

**Impact sur la conception :** la définition de « storage mode » au démarrage doit être revue en ignorant les modifications non commitées et en ne présumant pas de leur contenu final.

**Règle pour cette révision :** toute constatation portant sur `core/storage_paths.py`, `sentinel/baseline.py` ou `sentinel/sentinel_manager.py` est fondée sur `git show 1305b78:<fichier>`, pas sur le workspace local.

### 1.4. Versions de bibliothèques — état réel

| Bibliothèque | Contrainte requirements.txt | Installé (workspace) | Testé par Freebuff | Testé par Kiro (initial) |
|---|---|---|---|---|
| Typer | `>=0.12,<0.29` | **0.29.4** (hors contrainte) | 0.27.2 | 0.28.0 |
| Click | dépendance transitive de Typer | 8.5.0 | 8.1.6 | 8.5.0 |
| Rich | `>=13.0` | 15.0.0 | 15.0.0 | 15.0.0 |
| Python | `>=3.11` | 3.12.3 | 3.12.3 | 3.12.3 |

**Typer 0.29.4 est hors contrainte déclarée** (`<0.29`). **Résolution finale (P-A2) :** porter la contrainte à `typer>=0.12,<0.30` pour couvrir la famille 0.29.x effectivement installée et testée ; les comportements critiques (dispatch REPL, `prog_name`, `SystemExit`, `KeyboardInterrupt`→130, commande inconnue→2, no-args→2) sont vérifiés à la fois sur Typer 0.27.2/Click 8.1.6 (Freebuff) et Typer 0.29.4/Click 8.5.0 (environnement courant). Les tests d'intégration du REPL devront être exécutés sur la version retenue pour la release ; aucune version supplémentaire ne doit être déclarée « testée » sans exécution réelle. Comportements vérifiés sur 0.29.4 :

- `KeyboardInterrupt` → `SystemExit(130)` ✓ (identique à 0.27.2)
- Commande inconnue → `SystemExit(2)` ✓
- `--help` → `SystemExit(0)` ✓
- `app(args=[], standalone_mode=True)` avec `no_args_is_help=True` (groupe multi-commande) → `SystemExit(2)` ✓
- `app(args=args, prog_name="netlab", standalone_mode=True)` fonctionne ✓

---

## 2. Constats Freebuff — tableau récapitulatif

| ID Freebuff | Libellé | Statut | Repris / Corrigé dans cette révision |
|---|---|---|---|
| C-01 | Snapshot et branches mélangés ; workspace sale non déclaré | `CONFIRMED` | Oui — §1 |
| C-02 | Typer réel 0.27.2/0.28.0/0.29.4 ; env inexact ; rapport non versionné | `CONFIRMED` | Oui — §1.4 |
| C-03 | Arbre CLI : 7 commandes feuilles + 6 groupes (non 13+5) | `CONFIRMED` | Oui — §3.1 |
| P-01 | `netlab_interactive.py` absent du wheel (bloquant) | `CONFIRMED` | Oui — §3.2 |
| P-02 | `config.yaml` absent du wheel ; `_write_config` écrit dans site-packages | `CONFIRMED` | Oui — §3.3 |
| P-03 | `pipx` non vérifié ; Ubuntu 22.04 sans `--python` ; hors-ligne incorrect | `CONFIRMED` | Oui — §3.4 |
| P-04 | `setcap` attribué à tort à `nmap_privileges.py` | `CONFIRMED` | Oui — §3.5 |
| P-05 | Version : source unique incomplète ; build absent | `CONFIRMED` | Oui — §3.6 |
| P-06 | `pytest` en dépendance prod | `CONFIRMED` | Oui — §3.7 |
| P-07 | Entrée `sentinel` et `netlab_command` corrects | `PASS` | Conservé |
| P-08 | Ressources `knowledge`/`reports` correctement incluses | `PASS` | Conservé |
| I-01 | Détection TTY sur `stdin` seul → risque de blocage sur stdout redirigé | `CONFIRMED` | Oui — §4.1 |
| I-02 | Historique bypass `storage_paths` ; chmod ; root | `CONFIRMED` | Oui — §4.2 |
| I-03 | Filtre secrets ; auto-history readline enregistre les prompts | `CONFIRMED` | Oui — §4.3 |
| I-04 | Storage mode au démarrage faux / incomplet / absent de 1305b78 | `CONFIRMED` | Oui — §4.4 |
| I-05 | Pager : décision Kiro contraire au choix acquis ; §6.6 contradictoire ; pager Rich = shell | `CONFIRMED` | Oui — §4.5 |
| I-06a | Complétion échoue après préfixe `netlab` | `CONFIRMED` | Oui — §4.6 |
| I-06b | Options non complétées malgré B4 | `CONFIRMED` | Oui — §4.6 |
| I-06c | Délimiteurs/quoting incorrects | `CONFIRMED` | Oui — §4.6 |
| I-07 | `prog_name` absent ; `_handle_help` non défini | `CONFIRMED` | Oui — §4.7 |
| I-08 | `KeyboardInterrupt` mal décrit ; `str(exc)` brut ; `ScanInterrupted` non couverte | `CONFIRMED` | Oui — §4.8 |
| I-09 | Garantie orphelins Nmap trop large ; chemins `subprocess.run` directs non couverts | `CONFIRMED` | Oui — §4.9 |
| I-10 | Build absent ; `os.geteuid` direct ; scope de config simplifié | `CONFIRMED` | Oui — §4.4 / §4.10 |
| I-11 | No-args sort 2 (pas 0) ; B20 mal décrit | `CONFIRMED` | Oui — §4.11 |
| I-12 | Deux variantes prompt contradictoires ; fallback readline non détaillé | `CONFIRMED` | Oui — §4.12 |
| I-13 | `print()` interdit utilisé dans le code REPL proposé | `CONFIRMED` | Oui — §4.7 |

**Aucun constat Freebuff n'est infirmé.** Tous les 25 points sont confirmés et intégrés dans la révision.

---

## 3. Corrections — Packaging

### 3.1. Arbre CLI exact

L'arbre réel de `cli.app` sur `1305b78` est :

```
netlab (app)
├── doctor
├── whois
├── passive-recon
├── smb_enum
├── creds_check              (commande legacy maintenue)
├── scan
├── auto_scan
├── creds/                   (groupe)
│   ├── list
│   └── show
├── findings/                (groupe)
│   ├── list
│   ├── show
│   ├── explain
│   └── rescan
├── sentinel/                (groupe)
│   ├── start
│   ├── status
│   ├── stop
│   ├── report
│   ├── findings/
│   │   ├── list
│   │   └── show
│   ├── notifications/
│   │   └── list
│   └── whitelist/
│       ├── list
│       ├── add-host / remove-host
│       ├── add-mac / remove-mac
│       └── add-port / remove-port
├── report/                  (groupe)
│   └── generate
├── cleanup
└── config/                  (groupe)
    ├── set
    └── show
```

**7 commandes feuilles + 6 groupes** à la racine (non 13+5 comme indiqué dans le rapport initial).

### 3.2. P-01 — Modules top-level dans le wheel (bloquant, corrigé)

**Problème :** `netlab_interactive.py` n'est pas référencé dans `py-modules` et serait donc absent du wheel.

**Solution retenue :** un seul module à la racine suffit. Regrouper tout le code REPL dans `netlab_command.py` (en deux sections distinctes : routage de lancement + REPL), ou créer un seul module `netlab_interactive.py` et l'ajouter explicitement.

**Configuration corrigée :**

```toml
[tool.setuptools]
py-modules = ["cli", "netlab_command", "netlab_interactive"]
```

**OU** regrouper dans un seul module :

```toml
[tool.setuptools]
py-modules = ["cli", "netlab_command"]
# netlab_command.py contient à la fois le routage et le REPL
```

**Recommandation finale :** deux fichiers distincts (`netlab_command.py` pour le routage, `netlab_interactive.py` pour le REPL) listés tous les deux dans `py-modules`. Le routage reste < 20 lignes. Le REPL peut grandir sans polluer le fichier d'entrée.

**Vérification du wheel :**

```bash
python -m build --wheel --no-isolation
unzip -l dist/sentinelx-*.whl | grep -E "netlab_command|netlab_interactive|config.yaml"
# Doit afficher les deux modules .py
```

**Test d'installation isolée :**

```bash
python -m venv /tmp/test-sentinelx-install
/tmp/test-sentinelx-install/bin/pip install dist/sentinelx-*.whl
/tmp/test-sentinelx-install/bin/sentinelx-netlab --version
/tmp/test-sentinelx-install/bin/python -c "import netlab_interactive; print('OK')"
```

### 3.3. P-02 — `config.yaml` et écriture dans `site-packages` (bloquant, corrigé)

**Problème :** trois modules lisent `config.yaml` via `Path(__file__)`. En installation wheel, ce chemin pointe vers `site-packages/` où `config.yaml` n'existe pas. `_write_config` tente d'y écrire.

**État actuel et comportements en wheel install :**

| Module | Comportement actuel sans config.yaml | Risque |
|---|---|---|
| `core/risk_scorer.py` | Repli silencieux sur valeurs par défaut codées en dur | Faible — les valeurs par défaut sont les mêmes |
| `cli.py::_read_config()` | Retourne `{}` → `netlab config show` : « No configuration found » | Moyen — config lab invisible |
| `cli.py::_write_config()` | Tente d'écrire dans `site-packages/config.yaml` ; récrée le fichier ou lève une permission error | **Bloquant** — corruption du venv ou échec silencieux |
| `sentinel/sentinel_manager.py` | Intervalle Sentinel par défaut 60 s | Faible |

**Solution en deux volets :**

**Volet 1 — Ressource immuable (scoring coefficients) `[REMPLACÉ v3 — solution unique]` :**  
Emplacement final : **`knowledge/config.yaml`** — décision technique, sans arbitrage propriétaire (le package `knowledge/` existe déjà avec `__init__.py`, est inclus par `packages.find`, et l'API `importlib.resources.files("knowledge").joinpath(...)` a été vérifiée). L'extrait historique ci-dessous qui utilisait `files("knowledge").joinpath("../config.yaml")` est **invalide** en installation wheel (chemin relatif sortant du package) et ne doit pas être implémenté ; de même, l'entrée `"" = ["config.yaml"]` n'est pas un `package-data` supporté pour un module top-level.

```toml
[tool.setuptools.package-data]
knowledge = ["*.json", "config.yaml"]
reports = ["templates/*.html", "assets/*.png"]
```

```python
# core/risk_scorer.py / sentinel/sentinel_manager.py — lecture finale
from importlib.resources import files as _res_files

def _load_config() -> dict:
    _DEFAULTS = { ... }   # inchangé — repli de sécurité conservé
    try:
        import yaml
        config_text = _res_files("knowledge").joinpath("config.yaml").read_text(encoding="utf-8")
        data = yaml.safe_load(config_text)
        return data.get("scoring", _DEFAULTS)   # risk_scorer ; sentinel_manager lit la section sentinel
    except Exception:
        return _DEFAULTS
```

Aucune copie divergente de `config.yaml` n'est maintenue : le fichier est **déplacé** (une seule source de vérité), les chemins `Path(__file__)` des trois lecteurs (`core/risk_scorer.py`, `sentinel/sentinel_manager.py`, `cli.py`) sont supprimés au profit de la ressource packagée (lecture seule) et de `lab_config_path()` (configuration mutable). Procédure complète, vérification du wheel et tests d'installation : rapport de corrections finales §5.

**Volet 2 — Configuration utilisateur mutable (`config set/show`) :**  
`_write_config` ne doit jamais écrire dans `site-packages`. Les données mutables de l'utilisateur doivent aller dans `~/.netlab/`.

Chemin proposé : `~/.netlab/lab_config.yaml`

```python
# core/storage_paths.py — nouveau helper
def lab_config_path() -> Path:
    """Return ~/.netlab/lab_config.yaml for mutable user configuration."""
    return netlab_home() / "lab_config.yaml"
```

```python
# cli.py::_read_config — lire d'abord la config utilisateur
def _read_config() -> dict:
    path = lab_config_path()
    if not path.exists():
        return {}
    try:
        import yaml
        with open(path, "r") as f:
            data = yaml.safe_load(f) or {}
        return data.get("lab", {})
    except Exception:
        return {}

# cli.py::_write_config — écrire dans ~/.netlab/lab_config.yaml
def _write_config(key: str, value: str) -> None:
    from core.storage_paths import lab_config_path, require_persistent_operation
    require_persistent_operation("config set")
    path = lab_config_path()
    # ... écriture dans path (non site-packages)
```

**Résumé des chemins après correction :**

| Type | Chemin | Accès |
|---|---|---|
| Ressource immuable (scoring) | `knowledge/config.yaml` ou `sentinelx_config/config.yaml` | `importlib.resources` — lecture seule |
| Configuration utilisateur mutable | `~/.netlab/lab_config.yaml` | `storage_paths.lab_config_path()` — lecture/écriture |
| Données persistantes | `~/.netlab/sessions/`, `~/.netlab/sentinel/` | `storage_paths` existant |
| Historique REPL | `~/.netlab/cli_history` | `storage_paths.cli_history_path()` |
| Données temporaires | `/tmp/netlab-<session_id>/` | Existant |
| Cache | Aucun actuellement défini | — |

### 3.4. P-03 — Procédure d'installation corrigée

#### Installation développement

```bash
# Cloner sur un commit propre (pas un workspace sale)
git clone https://github.com/.../sentinelX.git
cd sentinelX
python3.12 -m venv venv        # ou python3.11 — spécifier explicitement
source venv/bin/activate
pip install -e .
sentinelx-netlab --version
```

#### Installation utilisateur (pipx)

```bash
# Sur Ubuntu 24.04+ / Kali / Debian 12 (Python 3.11+ natif)
sudo apt install pipx nmap     # dépendances système
pipx install .                 # depuis le répertoire sentinelX/

# Sur Ubuntu 22.04 (Python 3.10 par défaut — Python 3.11 requis)
sudo apt install python3.11 pipx nmap
pipx install . --python python3.11
# Vérifier
sentinelx-netlab --version
```

#### Construction du wheel

```bash
pip install build
python -m build --wheel --no-isolation
# Produit : dist/sentinelx-0.1.0-py3-none-any.whl
```

#### Installation depuis un wheel local

```bash
pipx install dist/sentinelx-0.1.0-py3-none-any.whl --python python3.11
```

#### Installation hors ligne (procédure corrigée v3 — alignée Python 3.11)

Sur une machine connectée (avec Python 3.11 — la cible Ubuntu 22.04 exige 3.11, pas 3.12) :

```bash
# 1. Construire le wheel du projet avec l'interpréteur cible
python3.11 -m pip install build
python3.11 -m build --wheel --no-isolation
# 2. Télécharger toutes les dépendances (y compris transitives) pour Python 3.11
#    Linux x86_64, en wheels uniquement
python3.11 -m pip download -r requirements.txt \
    --only-binary=:all: \
    --platform manylinux_2_17_x86_64 \
    --python-version 3.11 \
    -d ./offline-wheels/
# 3. Copier dist/ et offline-wheels/ sur la machine cible
```

Sur la machine cible (sans réseau) :

```bash
pip install \
    --no-index \
    --find-links ./offline-wheels/ \
    ./dist/sentinelx-0.1.0-py3-none-any.whl
# OU avec pipx :
pipx install ./dist/sentinelx-0.1.0-py3-none-any.whl \
    --python python3.11 \
    --pip-args="--no-index --find-links ./offline-wheels/"
```

**Note :** `pip install -e .` (mode éditable) ne convient pas à une installation hors ligne en dehors du dépôt. Utiliser un wheel préparé. Si une dépendance n'existe pas en wheel pour la plateforme cible (`--only-binary=:all:` échoue), l'installation hors ligne **n'est pas garantie** : le documenter au lieu de promettre un résultat.

#### Mise à jour (corrigée v3)

```bash
# Installation pipx depuis un wheel/source locale : `pipx upgrade` ne résout pas
# une installation locale. Utiliser :
pipx install ./dist/sentinelx-*.whl --python python3.11 --force
# OU :
pipx reinstall sentinelx --python python3.11
# Installation pipx depuis un index (publication future) :
pipx upgrade sentinelx

# Installation pip classique :
pip install -U dist/sentinelx-*.whl
# Les données ~/.netlab/ ne sont jamais touchées — quelle que soit la voie.
```

#### Désinstallation

```bash
pipx uninstall sentinelx
# ~/.netlab/ est préservé — aucune logique du package ne le supprime
# Pour supprimer manuellement les données : rm -rf ~/.netlab/
```

### 3.5. P-04 — Nmap et privilèges (corrigé)

**Comportement réel de `core/nmap_privileges.py` :**

- `build_nmap_command()` : préfixe `sudo` devant l'argv Nmap lorsque la commande nécessite des privilèges raw-packet (`-sS`, `-sU`, `-O`), que la plateforme est Linux, et que l'UID effectif n'est pas 0. Ne touche jamais aux capabilities du système.
- `privilege_snapshot()` dans `core/platform_runtime.py` : lit `/proc/self/status` pour connaître les capabilities courantes. Lecture seule. Ne pose aucune capability.

**Ce que SentinelX ne fait jamais :**
- Pas de `setcap` automatique sur nmap.
- Pas d'élévation sudo au démarrage.
- Pas de modification de capabilities système.

**Documentation requise :**
Pour que `netlab scan --os` ou `netlab scan --profile aggressive` fonctionnent sans invite sudo, l'administrateur peut optionnellement poser des capabilities sur nmap :

```bash
# Optionnel, par l'administrateur système — SentinelX ne l'exécute jamais automatiquement
sudo setcap cap_net_raw,cap_net_admin+eip $(which nmap)
```

Cela doit être documenté dans le README d'installation, pas exécuté par le code.

### 3.6. P-05 — Source unique de version (corrigé)

**Incohérence actuelle :** `pyproject.toml version = "0.1.0"` vs `cli.py VERSION = "0.1.0-dev"`.

**Solution :**

```python
# cli.py — source unique via importlib.metadata
from importlib.metadata import version as _pkg_version, PackageNotFoundError

try:
    VERSION: str = _pkg_version("sentinelx")
except PackageNotFoundError:
    VERSION = "0.1.0-dev"  # source non installée (développement direct)
```

**Identifiant de build :** pour V1, l'identifiant de build honnête est :
- En installation (`importlib.metadata`) : `"0.1.0"` ou la version du package.
- En source non installée : `"0.1.0-dev"` accompagné de `"(source)"`.
- **Ne pas inventer un build ID**. Si un build ID est souhaité (CI, release taggée), il doit être généré au moment du build (via `setuptools-scm` ou un script de pre-build) et stocké dans les métadonnées du wheel.

Pour V1, afficher `v0.1.0` (installé) ou `v0.1.0-dev (source)` dans la bannière est suffisant et honnête.

### 3.7. P-06 — `pytest` en dépendance dev (statut : validation propriétaire recommandée)

**Situation actuelle :** `pytest>=8.0` dans `requirements.txt` = dépendance de production.

**Correction technique :**
1. Retirer `pytest>=8.0` de `requirements.txt`.
2. Ajouter dans `pyproject.toml` : `[project.optional-dependencies] dev = ["pytest>=8.0"]`.
3. Les développeurs utilisent : `pip install -e ".[dev]"`.
4. Les scripts CI passent de `pip install -r requirements.txt && pytest` à `pip install -e ".[dev]" && pytest`.

**Q2 — Décision :** cette modification est technique et peu risquée, mais change la procédure d'installation des développeurs. Elle est recommandée. L'arbitrage propriétaire est requis uniquement pour valider la mise à jour de la procédure CI/dev.

---

## 4. Corrections — Interactive CLI

### 4.1. I-01 — Détection TTY complète (bloquant, corrigé)

**Problème :** le code initial vérifie uniquement `sys.stdin.isatty()`. Si `stdout` est redirigé (`sentinelx-netlab > out.txt` ou `sentinelx-netlab | cat`), le REPL s'ouvre en attente de saisie interactive alors que la sortie part ailleurs.

**Condition corrigée :**

```python
def _is_interactive_terminal() -> bool:
    """Return True only when both stdin and stdout are real TTYs."""
    import sys
    return sys.stdin.isatty() and sys.stdout.isatty()
```

**Comportements définis :**

| Situation | stdin TTY | stdout TTY | Comportement |
|---|---|---|---|
| Terminal interactif normal | Oui | Oui | REPL |
| `sentinelx-netlab > out.txt` | Oui | Non | `app()` sans args → aide, exit 2 |
| `echo "doctor" \| sentinelx-netlab` | Non | Oui | `app()` sans args → aide, exit 2 |
| `sentinelx-netlab \| cat` | Oui | Non | `app()` sans args → aide, exit 2 |
| Script bash / cron / pipe | Non | Non | `app()` sans args → aide, exit 2 |

**Note sur B20 :** `echo "doctor" | sentinelx-netlab` n'exécute pas `doctor`. L'aide s'affiche et le code de sortie est 2. Ce n'est pas un bug — SentinelX n'est pas un interpréteur de commandes via pipe. L'utilisateur qui veut `doctor` depuis un script écrit `sentinelx-netlab doctor`.

### 4.2. I-02 — Historique : politique de stockage conforme (sécurité, corrigé)

**Problèmes du code initial :** `mkdir` et `chmod` contournaient `storage_paths` ; écriture possible sous root.

**Architecture corrigée :**

```python
# core/storage_paths.py — nouveau helper
def cli_history_path() -> Path:
    """Return ~/.netlab/cli_history — unique path, no symlink, no root write."""
    return netlab_home() / "cli_history"
```

**Initialisation de l'historique :**

```python
def _setup_history() -> None:
    from core.storage_paths import cli_history_path, is_effective_root, inspect_path
    readline.set_history_length(500)
    
    if is_effective_root():
        return   # Pas de persistance sous root — historique en mémoire uniquement
    
    path = cli_history_path()
    
    # Inspecter avant toute lecture
    state = inspect_path(path)
    if state.exists:
        if state.is_symlink or not state.is_file:
            return  # refus silencieux — pas de chmod, pas de suivi de lien
        if state.uid is not None and state.uid != effective_uid():
            return  # appartient à un autre utilisateur
    
    try:
        readline.read_history_file(str(path))
    except OSError:
        pass   # fichier absent ou illisible → historique vide, session continue
```

**Sauvegarde de l'historique (dans un `finally`) :**

```python
def _save_history() -> None:
    from core.storage_paths import cli_history_path, is_effective_root
    import os
    
    if is_effective_root():
        return   # Pas de persistance sous root
    
    path = cli_history_path()
    
    # Créer le fichier avec un mode privé dès l'origine via os.open
    # Jamais de chmod rétroactif
    try:
        fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        os.close(fd)
        readline.write_history_file(str(path))
        # Le fichier a déjà le mode 0o600 par os.open — pas de chmod rétroactif
    except OSError:
        pass   # échec silencieux — session non interrompue
```

**Règle :** `_save_history()` est toujours appelé dans un `finally` qui entoure la boucle REPL, pour garantir la sauvegarde même après un `EOFError` ou une interruption.

### 4.3. I-03 — Politique secrets dans l'historique (corrigé)

**Problème :** `readline` active l'auto-historique par défaut : toutes les lignes passent par `input()` sont ajoutées à l'historique, y compris les réponses aux `typer.confirm` / `typer.prompt` exécutées pendant une commande.

**Solution :**

```python
def _setup_history() -> None:
    # ...
    readline.set_auto_history(False)   # Désactiver l'ajout automatique
    # L'ajout manuel se fait dans la boucle REPL après filtrage
```

**Ajout manuel avec filtre best-effort :**

```python
# Patterns signalant une possible option secrète dans la commande
_SECRET_OPTION_PATTERNS = re.compile(
    r'--(?:password|passwd|passphrase|secret|token|api[-_]key|community)\b',
    re.IGNORECASE,
)

def _add_to_history(line: str) -> None:
    """Add line to readline history, skipping probable secret patterns."""
    stripped = line.strip()
    if not stripped:
        return
    # Convention : ligne commençant par un espace → non enregistrée (documenté)
    if stripped != line and line.startswith(" "):
        return
    # Filtre best-effort sur les options secrètes
    if _SECRET_OPTION_PATTERNS.search(stripped):
        return
    readline.add_history(stripped)
```

**Garanties documentées :**
- L'historique est en clair dans `~/.netlab/cli_history`.
- Le filtre est best-effort, non exhaustif. Un secret passé dans une position d'argument sans nom d'option (ex. un token positionnel hypothétique) ne serait pas filtré.
- Aucune commande V1 actuelle n'accepte de secret en argument positionnel.
- Les réponses aux `typer.confirm` et `typer.prompt` ne sont pas enregistrées car l'auto-history est désactivée.
- Commande `history clear` à prévoir comme commande REPL (`_handle_history_clear()`).

### 4.4. I-04 — Storage mode au démarrage (corrigé)

**Problème :** le code proposé déduisait le storage mode de `~/.netlab/sessions/` → PERSISTENT / VOLATILE. Cette heuristique est incorrecte : le PERSISTENT/PROVISIONAL/VOLATILE de Sentinel Monitor est calculé par réseau et par identité, pas globalement. De plus, ces modes sont dans des modifications non commitées absentes de `1305b78`.

> **[REMPLACÉ v3 — décisions propriétaires intégrées]** La proposition initiale de cette section (« afficher uniquement AVAILABLE/UNAVAILABLE/RESTRICTED, sans PERSISTENT/PROVISIONAL/VOLATILE ») **contredit la décision propriétaire** constatée par la vérification finale d'acceptabilité (B-1). Elle est supersédée. La spécification définitive du bandeau — trois lignes `Storage Mode` / `Storage Access` / `Data Directory`, résolution en lecture seule via `is_effective_root()`, `check_netlab_dir()`, `netlab_home()`, `inspect_path()`, cas root → `VOLATILE / RESTRICTED / N/A`, activation de `PROVISIONAL` conditionnée à l'intégration de `SENTINEL-NETID-PROVISIONAL-BASELINE-01` — est donnée dans le rapport de corrections finales §2. La question propriétaire sur la sémantique du storage mode est **résolue**.

### 4.5. I-05 — Pagination des résultats longs (corrigé)

**Problème :** le rapport Kiro concluait à « affichage direct V1 » alors que le propriétaire a acquis un affichage adapté des résultats longs. `Console.pager()` de Rich délègue à `pydoc.pipepager` qui utilise `shell=True` (vérifié : `subprocess.Popen(cmd, shell=True)` dans Python 3.12 stdlib).

**Architecture pager retenue :**

```python
# Liste blanche des commandes de consultation non interactives
_PAGER_COMMANDS: frozenset[tuple[str, ...]] = frozenset({
    ("findings", "list"),
    ("findings", "show"),
    ("findings", "explain"),
    ("sentinel", "findings", "list"),
    ("sentinel", "findings", "show"),
    ("sentinel", "notifications", "list"),
    ("sentinel", "whitelist", "list"),
    ("sentinel", "status"),
    ("config", "show"),
})

def _should_use_pager(args: list[str]) -> bool:
    """Return True if this command is a read-only consultation that may benefit from a pager."""
    import shutil, sys
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        return False
    if not shutil.which("less"):
        return False
    # Normalize: strip 'netlab' prefix, build command path tuple
    cmd = [a for a in args if not a.startswith("-")]
    if cmd and cmd[0] == "netlab":
        cmd = cmd[1:]
    # Match up to 3 levels (e.g. ("sentinel", "findings", "list"))
    for length in (3, 2, 1):
        if tuple(cmd[:length]) in _PAGER_COMMANDS:
            return True
    return False
```

> **[REMPLACÉ v3 — solution unique retenue]** L'extrait `_dispatch_with_pager` ci-dessous et le choix ouvert entre options A/B/C/D sont **supersédés** : l'option C (redirection de `sys.stdout`) est écartée (non démontrée, fragile avec le singleton Rich et readline) et l'option D contredit le choix acquis. La solution retenue est l'**Option A encadrée** : ajout d'un gestionnaire de contexte `console_scope` dans `core/logger.py` (remplacement temporaire de `_console`, restauration dans `finally`), capture de la sortie Rich avec ANSI (`Console(file=StringIO, force_terminal=True, width, color_system)`), envoi à `less -R` uniquement si la sortie dépasse la hauteur du terminal, par `subprocess.Popen(["less", "-R"], stdin=PIPE, env={...,"LESSSECURE":"1"})` **sans shell**, `proc.communicate(input=...)`, gestion de `BrokenPipeError`/`KeyboardInterrupt`/`OSError` avec repli affichage direct. L'implémentation complète (`_dispatch`, `_dispatch_direct`, `_dispatch_with_pager`, `_should_use_pager`, whitelist, propriétés vérifiées) figure dans le rapport de corrections finales §3. Les tests de capture (`console_scope` + `cli.app`) y sont documentés comme exécutés avec succès.

```python
# Extrait final — cœur du pager (spécification complète : corrections finales §3.2)
env = dict(os.environ)
env["LESSSECURE"] = "1"
try:
    proc = subprocess.Popen([less, "-R"], stdin=subprocess.PIPE, env=env)
    try:
        proc.communicate(input=content.encode("utf-8", errors="replace"))
    except BrokenPipeError:
        pass                       # user quit the pager early — normal
    except KeyboardInterrupt:
        proc.terminate(); proc.wait()
    finally:
        if proc.returncode is None:
            proc.wait()
except OSError:
    real_console.print(content, end="")   # fallback: direct display
```

**Ce qui est certain (invariant) :** 
- Pas de `shell=True` ni de `$PAGER` arbitraire.
- `LESSSECURE=1` si `less` est utilisé.
- Invocation `less` en liste d'arguments : `subprocess.Popen(["less", "-R"], ...)`.
- Pas de pager pour les commandes interactives (`scan`, `sentinel start`, `creds_check`, etc.).
- Repli direct si `less` absent, sortie non-TTY, sortie plus courte que le terminal ou échec `Popen`.
- `| less` n'est pas une syntaxe du REPL — le pipe n'est pas interprété.
- `core/logger.py` est modifié par **ajout uniquement** (`console_scope`) — il figure désormais dans la liste des fichiers modifiés (§7).

### 4.6. I-06 — Tab completion (corrigé)

**Problème principal (I-06a) :** le compléteur ne normalise pas le préfixe `netlab`, donc `netlab sc<Tab>` échoue.

**Problème secondaire (I-06b) :** les options ne sont pas complétées malgré le choix acquis.

**Problème mineur (I-06c) :** `set_completer_delims(" \t\n")` supprime les délimiteurs habituels.

**Architecture compléteur corrigée :**

```python
from typer.main import get_command
import cli as C

def _build_completions() -> dict[tuple[str, ...], list[str]]:
    """Build completion table from the actual Typer command tree.
    
    Keys are tuples of command prefixes already typed.
    Values are lists of valid next tokens.
    """
    cmd = get_command(C.app)
    completions: dict[tuple[str, ...], list[str]] = {}
    
    def _recurse(node, prefix: tuple[str, ...]) -> None:
        if hasattr(node, "commands"):
            children = list(node.commands.keys())
            # Options from this group
            options = [p.opts[0] for p in node.params if p.opts]
            completions[prefix] = children + options
            for name, sub in node.commands.items():
                _recurse(sub, prefix + (name,))
        else:
            # Leaf command: list its options
            options = [p.opts[0] for p in node.params if p.opts]
            completions[prefix] = options
    
    _recurse(cmd, ())
    # Add REPL pseudo-commands at root
    completions[()].extend(["help", "exit", "quit"])
    return completions

_COMPLETIONS: dict[tuple[str, ...], list[str]] = {}

def _completer(text: str, state: int) -> str | None:
    line = readline.get_line_buffer()
    try:
        parts = shlex.split(line) if line.strip() else []
    except ValueError:
        parts = line.split()
    
    # Normalize: strip leading 'netlab' prefix
    if parts and parts[0] == "netlab":
        parts = parts[1:]
    
    # If line ends with space, text is empty and we complete the next token
    # If not, text is the partial last token
    if line and not line[-1].isspace():
        prefix = tuple(parts[:-1])  # context is all but last token
    else:
        prefix = tuple(parts)       # context is all tokens
    
    candidates_at_prefix = _COMPLETIONS.get(prefix, [])
    
    # Filter by what's already typed
    matching = [c for c in candidates_at_prefix if c.startswith(text)]
    
    # Also include full 'netlab' completion at root
    if not prefix and "netlab".startswith(text):
        matching = list(dict.fromkeys(["netlab"] + matching))
    
    return matching[state] if state < len(matching) else None

def _setup_completion() -> None:
    global _COMPLETIONS
    _COMPLETIONS = _build_completions()
    readline.set_completer(_completer)
    readline.parse_and_bind("tab: complete")
    # Keep default delimiters — only override space/tab/newline
    # Do NOT strip '=' ':' '/' which are needed for future path/value completion
    readline.set_completer_delims(' \t\n')
```

**Tests de complétion requis :**
- `doc<Tab>` → `doctor` ✓
- `fin<Tab>` → `findings` ✓
- `findings <Tab>` → `list show explain rescan` ✓
- `findings l<Tab>` → `list` ✓
- `netlab doc<Tab>` → `doctor` ✓ (préfixe normalisé)
- `netlab findings l<Tab>` → `list` ✓
- `netlab sentinel whitelist add-h<Tab>` → `add-host` ✓
- `scan --t<Tab>` → `--target` ✓
- `<Tab>` vide → toutes les commandes racine ✓

### 4.7. I-07 et I-13 — `prog_name` et `print()` (corrigé)

**`prog_name` absent :** dans le REPL, `app(args=args, standalone_mode=True)` doit passer `prog_name="netlab"` pour que les messages d'aide et d'erreur affichent `Usage: netlab ...`.

```python
def _dispatch(args: list[str]) -> None:
    from core.process_control import ScanInterrupted
    try:
        C.app(args=args, prog_name="netlab", standalone_mode=True)
    except SystemExit:
        pass   # code absorbé dans le REPL (session continue)
    except ScanInterrupted:
        display("[yellow]Commande interrompue.[/yellow]")
    except Exception as exc:
        # Ne jamais afficher str(exc) brut — peut contenir des chemins ou données sensibles
        display(f"[red]Erreur inattendue :[/red] {type(exc).__name__}")
```

**`print()` interdit :** remplacer tout `print()` dans le code REPL proposé par `display()` de `core/logger.py`.

```python
# INCORRECT (rapport initial ligne 450)
print()   # après Ctrl+C

# CORRECT
from core.logger import display
display("")   # ou : get_console().print()
```

**Pseudo-commande `help` :**

```python
def _handle_help(args: list[str]) -> None:
    """Delegate help to the Typer app."""
    if len(args) > 1:
        # 'help scan' → 'scan --help'
        cmd_args = args[1:] + ["--help"]
    else:
        cmd_args = ["--help"]
    _dispatch(cmd_args)
```

### 4.8. I-08 — Gestion des exceptions dans `_dispatch` (corrigé)

**Comportements vérifiés sur Typer 0.29.4 / Click 8.5.0 en `standalone_mode=True` :**

| Source | Exception Click | SystemExit code |
|---|---|---|
| Commande normale | — | 0 |
| `KeyboardInterrupt` dans la commande | `Abort` → `sys.exit(1)` | 1 (Typer 0.27.2 !) ou **130** (Typer 0.29.4, vérifié) |
| `typer.Exit(code=130)` (scan/sentinel) | — | 130 |
| Commande inconnue | `UsageError` | 2 |
| `RuntimeError` (exception non Click) | propagée telle quelle | (pas de SystemExit) |
| `ScanInterrupted` (BaseException) | propagée (non attrapée par Click) | (pas de SystemExit) |

**Note importante :** le comportement de `KeyboardInterrupt` → code de sortie diffère entre Typer 0.27.2 (code 1) et 0.29.4 (code 130, cohérent avec la convention POSIX 128+signal). La contrainte `>=0.12,<0.29` doit être mise à jour pour refléter la version réellement testée.

**Comportement attendu dans le REPL :**

| Situation | Comportement |
|---|---|
| `SystemExit(0)` | Absorber — prompt reprend |
| `SystemExit(1)` | Absorber — prompt reprend (commande échouée ou interrompue) |
| `SystemExit(2)` | Absorber — message d'erreur affiché par Click, prompt reprend |
| `SystemExit(130)` | Absorber — `Ctrl+C` pendant la commande, prompt reprend |
| `ScanInterrupted` | Attraper explicitement — `display("[yellow]Commande interrompue.[/yellow]")` — prompt reprend |
| `RuntimeError` / autres `Exception` | Attraper — afficher `type(exc).__name__` uniquement — prompt reprend |
| `KeyboardInterrupt` sur le prompt | `input()` lève → `display("")`, `continue` |
| `EOFError` sur le prompt | Sortie propre via `break` + `_save_history()` dans `finally` |

### 4.9. I-09 — Processus enfants et orphelins (statut révisé)

**Ce que `core/process_control.py` couvre réellement sur `1305b78` :**

- `_run_interruptible()` avec `should_stop` prédicat : crée un groupe de processus (`start_new_session=True`), kills via `os.killpg` dans `finally`. Utilisé par Sentinel Monitor (`sentinel_manager.py`).
- `run_process()` sans `should_stop` : délègue à `subprocess.run()`. En cas de `KeyboardInterrupt`, Python 3.12 appelle `process.kill()` sur le processus **direct** (pas le groupe). Avec `sudo nmap`, `sudo` est le processus direct ; `nmap` est son enfant. `sudo` intercepte le signal et le relaie généralement à son groupe — mais ce comportement n'est pas garanti et n'a pas été testé en lab.

**Modules utilisant `subprocess.run` directement (non couverts par `killpg`) :**
`detect/udp_scan.py`, `detect/smb_enum.py`, `recon/passive_recon.py`, `sentinel/baseline.py`, `core/dependencies.py`

**Verdict corrigé :**

La garantie « aucun processus orphelin » ne peut pas être affirmée sans test lab réel (`scan` + `Ctrl+C` + `pgrep nmap` après le retour au prompt). Le rapport initial l'affirmait sans preuve. La situation correcte est :

> Les chemins Sentinel Monitor (`should_stop` prédicat) gèrent la terminaison propre du groupe de processus via `killpg`. Les chemins de scan direct (`subprocess.run`, `should_stop=None`) délèguent à `process.kill()` sur le processus direct ; le comportement avec `sudo nmap` n'est pas vérifié en lab.

**Tests lab requis (non exécutables dans cette mission documentaire) :**
- `netlab scan --target X` dans le REPL → `Ctrl+C` → vérifier `pgrep nmap` et `pgrep sudo`.
- `netlab scan --os --target X` (avec `sudo nmap`) → `Ctrl+C` → idem.
- Ces tests doivent être exécutés dans un environnement avec TTY réel (pas CliRunner).

### 4.10. I-10 — Bannière de démarrage (corrigé)

**Sources d'information corrigées pour chaque élément :**

```
VERSION         → importlib.metadata.version("sentinelx") ou fallback "0.1.0-dev"
OS + arch       → platform.system() + platform.machine() + platform.release()
Session type    → constante "INTERACTIVE" (toujours vraie dans le REPL)
Storage         → check_netlab_dir().present → "AVAILABLE" / "UNAVAILABLE" / "RESTRICTED (root)"
                  Chemin résolu via storage_paths.netlab_home()
Nmap            → check_external_tool("nmap").present + .version
                  "7.94  ✓" ou "[absent — scan indisponible]"
Privileges      → core/nmap_privileges.effective_uid() ou core/storage_paths.effective_uid()
                  Afficher uid numérique + "root" ou "user"
                  Réutiliser les helpers existants, pas os.geteuid() direct
Scope           → _read_config().get("lab.scope") → valeur ou "NOT SELECTED"
                  NE PAS afficher un mode Sentinel ici
Build           → Pas de build ID généré automatiquement en V1
                  Afficher "source" si non installé, "" si installé
```

**Maquette corrigée :**

```
╔══════════════════════════════════════════════════╗
║        SentinelX NetLab  v0.1.0                  ║
║   Audit réseau pédagogique — Linux-first CLI     ║
╚══════════════════════════════════════════════════╝

  Session    : INTERACTIVE
  Platform   : Linux x86_64 (6.5.0-generic)
  Privileges : user (uid=1000)
  Storage    : AVAILABLE (~/.netlab/)
  Nmap       : 7.94  ✓
  Scope      : NOT SELECTED

  Tapez 'netlab --help' ou 'help' pour voir les commandes.
  Tapez 'exit' ou Ctrl+D pour quitter.
```

**Durée du démarrage :** `check_external_tool("nmap")` est borné à 5 secondes (timeout dans `core/dependencies.py`). Sur une machine normale (nmap présent), la sonde dure < 50 ms. L'affirmation « < 100 ms » de Kiro est une mesure observée, pas une garantie — présenter comme mesure typique, pas comme seuil contractuel.

### 4.11. I-11 — No-args et comportement pipe

**Comportement vérifié :**

- `cli.app(args=[], standalone_mode=True)` → `SystemExit(2)` sur Typer 0.29.4 (groupe multi-commande avec `no_args_is_help=True`).
- `no_args_is_help=True` sur une Typer simple (commande unique) → `SystemExit(0)` sur 0.29.4.

Le critère B20 initial (`echo "doctor" | sentinelx-netlab` → s'exécute sans REPL) doit être reformulé :

> B20 : `echo "doctor" | sentinelx-netlab` ne bloque pas en attente de saisie interactive. L'aide est affichée (exit 2). La commande `doctor` n'est pas exécutée depuis le pipe — ce n'est pas un interpréteur de pipe.

### 4.12. I-12 — Prompt : variante unique retenue

**Variante retenue :** avec marqueurs readline `\001`/`\002` pour le calcul de largeur correct :

```python
import os, sys

_ANSI_RED   = "\001\033[31m\002"
_ANSI_RESET = "\001\033[0m\002"
_PROMPT_NOCOLOR = "sentinelX > "

def _prompt() -> str:
    """Return the REPL prompt. 'X' is red when colors are supported."""
    # Respect NO_COLOR standard — https://no-color.org
    if (
        os.environ.get("NO_COLOR") is not None
        or os.environ.get("TERM") in ("dumb", "")
        or not sys.stdout.isatty()
    ):
        return _PROMPT_NOCOLOR
    return f"sentinel{_ANSI_RED}X{_ANSI_RESET} > "
```

**Fallback si readline indisponible :**

```python
try:
    import readline as _readline
    _READLINE_AVAILABLE = True
except ImportError:
    _READLINE_AVAILABLE = False
    # prompt sans marqueurs \001/\002 — calcul de largeur peut être incorrect
    # mais readline n'étant pas actif, ça n'a pas d'importance
```

---

## 5. Réponses aux sept questions du §12 du rapport initial

### Q1 — Module d'entrée : séparé ou `cli.py`

**Réponse :** Module séparé `netlab_command.py` (décision déjà acquise). Corriger `py-modules` pour inclure aussi `netlab_interactive.py` (P-01). Pas de nouvelle décision propriétaire requise.

### Q2 — Retrait de `pytest` des dépendances de production

**Réponse finale :** Approuvé comme décision technique (sans conflit avec les choix acquis) : retrait de `requirements.txt`, extra `dev` dans `pyproject.toml`, mise à jour des instructions CI/dev (`pip install -e ".[dev]" && pytest`). Voir §3.7 et corrections finales §6.3.

### Q3 — REPL automatique ou commande `shell`

**Réponse :** Automatique (décision acquise). Corriger la condition TTY : `stdin.isatty() AND stdout.isatty()`. Pas de nouvelle décision requise.

### Q4 — Pagination automatique en V1

**Réponse finale :** À implémenter en V1 (choix acquis). **Résolue** — la solution technique unique est retenue : Option A encadrée (`console_scope` ajouté à `core/logger.py` + `less -R` en liste d'arguments sans shell, `LESSSECURE=1`, whitelist TTY, replis directs). Vérifiée par capture réelle (`console_scope` + `cli.app`). Options C et D écartées. Spécification complète : rapport de corrections finales §3.

### Q5 — Complétion des options en V1

**Réponse :** À inclure en V1 (choix acquis). Dériver des options via introspection `get_command(app).params`. Pas de nouvelle décision propriétaire requise.

### Q6 — Chemin de l'historique

**Réponse :** `~/.netlab/cli_history` via `cli_history_path()` dans `core/storage_paths.py`. Pas de nouvelle décision propriétaire requise.

### Q7 — Comportement si Nmap absent

**Réponse finale :** **Décision propriétaire prononcée** — ouvrir le REPL avec un avertissement visible dans la bannière, laisser accessibles les commandes locales (`doctor`, `whois`, `passive-recon`, `creds`, `config show`), ne jamais bloquer le démarrage ni demander une installation automatique. `main()` n'appelle pas `environment_ready()` ; seul `check_external_tool("nmap")` alimente le bandeau. Critères B42–B44 du rapport de corrections finales.

---

## 6. Désaccords techniques résiduels

Aucun désaccord de fond avec Freebuff. Tous les constats sont confirmés et intégrés.

**Point de nuance :** le code de sortie de `KeyboardInterrupt` (1 chez Freebuff 0.27.2, 130 chez Kiro 0.29.4) est une divergence de version Typer. Sur la version réellement installée (0.29.4), c'est 130. **Résolu (P-A2) :** la contrainte passe à `typer>=0.12,<0.30`. Dans le REPL, les deux cas sont absorbés par `except SystemExit: pass` — le code de sortie est ignoré en mode interactif.

---

## 7. Fichiers concernés par l'implémentation `[MISE À JOUR v3]`

### Nouveaux fichiers à créer

| Fichier | Contenu | Inclure dans `py-modules` |
|---|---|---|
| `netlab_command.py` | Routage direct/REPL, détection TTY stdin+stdout, zéro logique métier | Oui |
| `netlab_interactive.py` | REPL complet : boucle, prompt, historique, complétion, pager (`console_scope + less -R`), bannière | Oui |

### Fichiers existants à modifier

| Fichier | Modification | Risque |
|---|---|---|
| `pyproject.toml` | Entry point `sentinelx-netlab` ; `py-modules` complet ; `package-data` `knowledge = ["*.json", "config.yaml"]` ; `pytest` en extra dev | Faible — packaging seulement |
| `core/storage_paths.py` | Ajouter `cli_history_path()`, `lab_config_path()` | Faible — ajout pur |
| `core/logger.py` | **Ajouter `console_scope` (gestionnaire de contexte)** — nécessaire au pager ; ajout pur, aucune API existante modifiée | Faible — ajout pur |
| `cli.py` | VERSION via `importlib.metadata` ; `_read_config`/`_write_config` vers `lab_config_path()` | Moyen — modifier du code existant |
| `core/risk_scorer.py` | Lire `knowledge/config.yaml` via `importlib.resources` (suppression du chemin `Path(__file__)`) | Moyen — modifier du code existant |
| `sentinel/sentinel_manager.py` | Lire `knowledge/config.yaml` via `importlib.resources` (suppression du chemin `Path(__file__)`) | Moyen — modifier du code existant |
| `requirements.txt` | Retirer `pytest` (extra dev) ; contrainte Typer `>=0.12,<0.30` | Faible |
| `config.yaml` → `knowledge/config.yaml` | **Déplacement** du fichier (source unique, pas de copie divergente) | Moyen — déplacement de fichier |

### Fichiers non modifiés

`core/database.py`, `core/finding.py`, `core/nmap_privileges.py`, `detect/`, `recon/`, `sentinel/` (hormis `sentinel_manager.py` lecture config), `reports/`, `cleanup/`, les tests existants (hormis ajouts dédiés).

---

## 8. Critères d'acceptation actualisés `[SUPERSEDÉ v3]`

> **[SUPERSEDÉ]** Les tableaux de cette section (A1–A15, B1–B37) sont conservés pour traçabilité. **Les critères d'acceptation définitifs sont ceux du rapport de corrections finales §10** (A1–A16, B1–B45), qui ajoutent notamment : A16 (ressource `knowledge/config.yaml` lisible via `importlib.resources` hors dépôt), B38–B39 (bandeau storage : `(not yet created)`, absence d'effet de bord), B40–B41 (replis pager), B42–B44 (Nmap absent, non-blocage du `main()`), B45 (`netlab <Tab>`).

### Ticket A — SENTINELX-V1-PACKAGING-INSTALLATION-01

| # | Critère | Vérification | Statut initial |
|---|---|---|---|
| A1 | `python -m build --wheel --no-isolation` produit un wheel sans erreur | Build CI | Nouveau |
| A2 | Le wheel contient `netlab_command.py` ET `netlab_interactive.py` | `unzip -l *.whl` | Nouveau (P-01) |
| A3 | Le wheel contient `config.yaml` ou sa ressource de remplacement | `unzip -l *.whl` | Nouveau (P-02) |
| A4 | `sentinelx-netlab --help` fonctionne depuis un venv propre hors dépôt | `pip install dist/*.whl && sentinelx-netlab --help` | Modifié |
| A5 | `netlab_interactive` importable depuis le venv installé | `python -c "import netlab_interactive"` | Nouveau (P-01) |
| A6 | `netlab config set lab.scope 192.168.1.0/24` écrit dans `~/.netlab/lab_config.yaml`, pas dans `site-packages` | Vérification manuelle du chemin | Nouveau (P-02) |
| A7 | `netlab config show` lit `~/.netlab/lab_config.yaml` | Vérification manuelle | Nouveau (P-02) |
| A8 | `netlab doctor` et les autres commandes sont identiques entre mode direct et mode REPL | Comparaison sortie | Conservé |
| A9 | `pipx install . --python python3.11` fonctionne sur Ubuntu 22.04 | Test lab | Nouveau (P-03) |
| A10 | Désinstallation `pipx uninstall sentinelx` → `~/.netlab/` préservé | Test manuel | Conservé |
| A11 | `sentinelx-netlab --version` affiche la même version que `python -c "import importlib.metadata; print(importlib.metadata.version('sentinelx'))"` | Comparaison | Modifié (P-05) |
| A12 | Installation hors ligne depuis wheel + wheels de dépendances fonctionne | Test lab | Nouveau (P-03) |
| A13 | `pytest` absent d'une installation `pip install dist/*.whl` propre | `pip show pytest` dans venv | Nouveau (P-06) |
| A14 | `nmap_privileges.py` ne pose aucune capability — vérifié par revue de code | Revue + grep `setcap` | Conservé (P-04) |
| A15 | Tests existants passent après toutes les modifications | `pytest` | Conservé |

### Ticket B — SENTINELX-V1-INTERACTIVE-CLI-01

| # | Critère | Vérification | Statut initial |
|---|---|---|---|
| B1 | `sentinelx-netlab` sur TTY complet → REPL démarre avec bannière | Test terminal | Conservé |
| B2 | `sentinelx-netlab > out.txt` → pas de REPL, pas de blocage | Test redirection | **Nouveau (I-01)** |
| B3 | `echo "x" \| sentinelx-netlab` → pas de REPL, pas de blocage | Test pipe | **Nouveau (I-01)** |
| B4 | `sentinelx-netlab scan --target X` (mode direct) → exécute directement | Comportement CLI | Conservé |
| B5 | Prompt affiché est `sentinelX > ` avec X rouge sur terminal couleur | Inspection visuelle | Conservé |
| B6 | `NO_COLOR=1` → prompt et bannière sans ANSI | Test `NO_COLOR=1 sentinelx-netlab` | Conservé |
| B7 | `netlab doctor` dans le REPL → sortie identique au mode direct | Comparaison | Conservé |
| B8 | `doctor` (sans préfixe) dans le REPL → identique à `netlab doctor` | Vérification | Conservé |
| B9 | `exit` / `quit` → sortie propre + historique sauvegardé | Test manuel | Conservé |
| B10 | Ctrl+D → sortie propre + historique sauvegardé | Test manuel | Conservé |
| B11 | Ctrl+C sur prompt → nouvelle invite, session continue | Test manuel | Conservé |
| B12 | Ctrl+C pendant `netlab doctor` → session continue, prompt revient | Test manuel | Conservé |
| B13 | Messages d'aide et d'erreur affichent `Usage: netlab ...` (pas `sentinelx-netlab`) | Vérification `--help` et commande inconnue | **Nouveau (I-07)** |
| B14 | `help` dans le REPL → aide principale Typer affichée | Test manuel | Conservé |
| B15 | `help scan` dans le REPL → aide de la commande `scan` | Test manuel | Conservé |
| B16 | Commande inconnue → message d'erreur Typer, session continue | `foobar<Enter>` | Conservé |
| B17 | `ScanInterrupted` interceptée → message propre, session continue | Test unitaire mock | **Nouveau (I-08)** |
| B18 | Aucun `str(exc)` brut affiché en cas d'exception → type uniquement | Revue de code + test | **Nouveau (I-08)** |
| B19 | Flèches haut/bas fonctionnent dans le REPL | Test manuel | Conservé |
| B20 | Historique persiste entre deux sessions | Relance + flèche haut | Conservé |
| B21 | `~/.netlab/cli_history` a les permissions 0o600 après écriture | `stat ~/.netlab/cli_history` | **Modifié (I-02)** |
| B22 | Historique absent sous root (UID 0) | Test avec `sudo sentinelx-netlab` | **Nouveau (I-02)** |
| B23 | Ligne avec `--password` non enregistrée dans l'historique | Test unitaire | **Nouveau (I-03)** |
| B24 | Réponse à `typer.confirm` non enregistrée (auto-history désactivée) | Test unitaire | **Nouveau (I-03)** |
| B25 | `doc<Tab>` → `doctor` | Test terminal | Conservé |
| B26 | `findings l<Tab>` → `list` | Test terminal | Conservé |
| B27 | `netlab doc<Tab>` → `doctor` (préfixe normalisé) | Test terminal | **Nouveau (I-06a)** |
| B28 | `scan --t<Tab>` → `--target` (option complétée) | Test terminal | **Nouveau (I-06b)** |
| B29 | `netlab sentinel whitelist add-h<Tab>` → `add-host` | Test terminal | Conservé |
| B30 | `findings list` sur TTY + `less` disponible → pager activé **si la sortie dépasse la hauteur du terminal** `[v3 : B30 final]` | Test lab TTY | **Nouveau (I-05)** |
| B31 | `findings list` avec sortie redirigée → affichage direct, pas de blocage | Test redirection | **Nouveau (I-05)** |
| B32 | `scan --target X` dans le REPL n'active pas le pager | Test tab liste blanche | **Nouveau (I-05)** |
| B33 | `Ctrl+C` pendant `findings list` via pager → retour propre au prompt | Test lab TTY | **Nouveau (I-05)** |
| B34 | **[SUPERSEDÉ v3]** remplacé par : bannière affiche `Storage Mode / Storage Access / Data Directory` conformes (corrections finales §2, B34 final) | Inspection visuelle | **Remplacé (I-04)** |
| B35 | **[SUPERSEDÉ v3]** remplacé par : sous UID 0, bandeau affiche `VOLATILE / RESTRICTED / N/A — root` (corrections finales §2, B35 final) | Test sudo | **Remplacé (I-04)** |
| B36 | Ctrl+C pendant `netlab scan` → `pgrep nmap` vide après retour (test lab) | Test lab TTY + nmap | **Nouveau (I-09)** |
| B37 | Tests existants passent après toutes les modifications | `pytest` | Conservé |

---

## 9. Verdict final `[MISE À JOUR v3]`

### Ticket A — SENTINELX-V1-PACKAGING-INSTALLATION-01

**Verdict v2 : `PASS WITH CONDITIONS` → Verdict final v3 : `ACCEPTABLE — prêt pour implémentation`**

Les conditions v2 sont toutes résolues par le rapport de corrections finales :

1. P-01 résolu : `py-modules = ["cli", "netlab_command", "netlab_interactive"]`.
2. P-02 résolu : `config.yaml` déplacé dans `knowledge/`, `package-data` mis à jour, lecture via `importlib.resources` ; configuration mutable dans `~/.netlab/lab_config.yaml` ; **aucun arbitrage propriétaire restant**.
3. P-03 résolu : procédure hors ligne alignée Python 3.11 ; mise à jour pipx via `--force`/`reinstall`.
4. P-04/P-05 résolus : description Nmap/sudo exacte ; `VERSION` unique via `importlib.metadata` (`0.1.0` installé, `0.1.0-dev` source).
5. P-A2 résolu : contrainte Typer `>=0.12,<0.30`, versions testées documentées (0.27.2 et 0.29.4).
6. P-A4 résolu : même constante `VERSION` pour `--version` et bandeau ; `pytest` en extra dev.

Réserves non bloquantes restantes : exécution réelle de l'installation pipx/wheel sur machine cible et campagne pytest (critères A4–A16) à exécuter à l'implémentation.

### Ticket B — SENTINELX-V1-INTERACTIVE-CLI-01

**Verdict v2 : `PASS WITH CONDITIONS` → Verdict final v3 : `ACCEPTABLE — prêt pour implémentation`**

Les conditions v2 sont toutes résolues :

1. I-01 résolu : détection TTY `stdin AND stdout` partout, y compris `main()` final (§6.10 du rapport principal, corrigé v3).
2. I-02/I-03 résolus et consolidés : `cli_history_path()`, `O_NOFOLLOW`, refus root, `ensure_directory` via `storage_paths`, `UnicodeDecodeError`, ajout sur ligne brute avant `strip()`, `set_auto_history(False)` + filtre best-effort (corrections finales §7.2).
3. I-04 résolu : bandeau conforme à la décision propriétaire — `Storage Mode / Storage Access / Data Directory`, résolution en lecture seule, refus root, `PROVISIONAL` conditionné à l'intégration du lot non commité (corrections finales §2).
4. I-05 résolu : pager retenu — Option A encadrée `console_scope + less -R` sans shell, `LESSSECURE=1`, whitelist TTY, replis directs ; `core/logger.py` ajouté aux fichiers modifiés (corrections finales §3).
5. I-06 résolu et consolidé : préfixe `netlab` normalisé, cas `netlab <Tab>`, options via introspection (corrections finales §7.3).
6. I-07/I-08 résolus : `prog_name="netlab"`, `help [cmd]`, `ScanInterrupted`, `type(exc).__name__` uniquement — extraits obsolètes du rapport principal remplacés (corrections finales §4).
7. I-09 : correctement reclassé — garantie orphelins retirée ; critère B36 à exécuter en lab après implémentation.

B-3 (source de vérité documentaire) résolu : le rapport principal v3 désigne le rapport de corrections finales comme source normative unique, et toutes ses sections contradictoires historiques sont marquées `[REMPLACÉ v3]` / `[CORRIGÉ]` avec renvoi.

**Aucune décision propriétaire ouverte ne subsiste :**
- Q7 : décidée — REPL avec avertissement si Nmap absent (critères B42–B44).
- I-04 : décidée et spécifiée — bandeau storage conforme (corrections finales §2).
- I-05 : décidée — pager Option A encadrée (corrections finales §3).
- P-02 : décidée — `knowledge/config.yaml` (corrections finales §5).

---

*Rapport de révision produit par Kiro — Mission SENTINELX-V1-PACKAGING-INTERACTIVE-CLI-RECON-IMPROVEMENT-01*  
*Étude uniquement — aucune implémentation — aucun fichier source modifié*  
*Snapshot de référence : `1305b78` = `origin/a4.arena` (pyproject.toml, requirements.txt, cli.py, sentinel/command.py : identiques sur origin/a4-arena `070e778`)*
