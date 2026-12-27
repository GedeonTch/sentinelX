# SENTINELX-V1-DESIGN-FINAL-CORRECTIONS-01

## Rapport de corrections finales de conception

**Agent :** Kiro  
**Date :** 2026-12-27  
**Type :** Corrections documentaires finales — aucune implémentation  
**Branche / HEAD :** `a4-arena` / `1305b78` = `origin/a4.arena`  
**Source des corrections :** `agent-exchange/SENTINELX-V1-DESIGN-FINAL-ACCEPTABILITY-CHECK-01-REPORT.md` (Freebuff)  
**Documents mis à jour :**
- `agent-exchange/SENTINELX-V1-PACKAGING-AND-INTERACTIVE-CLI-RECON-01-REPORT.md` (rapport principal)
- `agent-exchange/SENTINELX-V1-PACKAGING-INTERACTIVE-CLI-RECON-IMPROVEMENT-01-REPORT.md` (journal de révision)

---

## 1. Rappel des réserves bloquantes de Freebuff

| ID Freebuff | Sujet | Gravité |
|---|---|---|
| B-1 | Bandeau storage : contredit la décision propriétaire ; `StorageMode` non défini | Bloquant |
| B-2 | Pager : aucune solution retenue ; option C non démontrée | Bloquant |
| B-3 | Rapport principal v2 avec extraits obsolètes contredisant le journal | Bloquant |
| P-A1 | `config.yaml` : emplacement non tranché, snippet invalide | Moyen |
| P-A2 | Contrainte Typer `<0.29` vs 0.29.4 déclaré / 0.27.2 observé | Faible/moyen |
| P-A3 | Hors-ligne Python 3.12 au lieu de 3.11 ; `pipx upgrade` local | Faible |
| P-A4 | Version affichée incohérente ; `pytest` dev | Faible |
| B-4 | Q7 Nmap encore `OWNER DECISION REQUIRED` ; critère manquant | Faible |
| B-5 | Historique : répertoire parent, atomicité, `UnicodeDecodeError` | Faible/moyen |
| B-6 | Complétion : `netlab <Tab>`, commentaire délimiteurs, options Typer | Faible |

---

## 2. Correction I-01 — Bandeau : Storage Mode, Storage Access, Data Directory

### 2.1. Vérifications effectuées

Vérification sur `1305b78` via `git show` :
- `StorageMode`, `_determine_storage_mode()`, `provisional_dir()` : **absents de `1305b78`**. Ils n'existent que dans les modifications non commitées du workspace (`sentinel/sentinel_manager.py`, `core/storage_paths.py`, `sentinel/baseline.py`).
- Fonctions disponibles à `1305b78` pour le bandeau : `netlab_home()`, `sessions_dir()`, `sentinel_dir()`, `is_effective_root()`, `inspect_path()`, `check_netlab_dir()`.

### 2.2. Spécification définitive du bandeau — Storage

La décision propriétaire est d'afficher trois lignes :

```text
  Storage Mode   : PERSISTENT
  Storage Access : AVAILABLE
  Data Directory : /home/user/.netlab/
```

#### Règles de résolution sans effet de bord

La résolution est fondée exclusivement sur les helpers disponibles à `1305b78` : `is_effective_root()`, `check_netlab_dir()`, `netlab_home()`. Aucune création de répertoire, aucune connexion SQLite, aucun `chmod`, aucune écriture.

| Situation | Storage Mode | Storage Access | Data Directory |
|---|---|---|---|
| UID ≠ 0, `check_netlab_dir().present == True` | `PERSISTENT` | `AVAILABLE` | `str(netlab_home())` absolu |
| UID ≠ 0, `check_netlab_dir().present == False` (répertoire créable mais absent) | `PERSISTENT` | `AVAILABLE` | `str(netlab_home())` absolu + `(not yet created)` |
| UID ≠ 0, `inspect_path()` révèle un problème (symlink, propriétaire étranger, non-répertoire) | `PERSISTENT` | `UNAVAILABLE` | `N/A — storage unavailable` |
| UID = 0 (`is_effective_root() == True`) | `VOLATILE` | `RESTRICTED` | `N/A — root (persistent ops refused)` |
| Exception dans la résolution | `VOLATILE` | `UNAVAILABLE` | `N/A — resolution error` |

**Note sur PROVISIONAL :** `StorageMode.PROVISIONAL` et `provisional_dir()` appartiennent au lot non commité `SENTINEL-NETID-PROVISIONAL-BASELINE-01` (workspace). Ce mode **ne peut pas être affiché au démarrage du REPL** tant que ce lot n'est pas intégré à `a4-arena`. Au démarrage du REPL sans réseau Sentinel actif, le mode est toujours `PERSISTENT` ou `VOLATILE`. Quand le lot sera intégré, la spécification s'étend naturellement :

```text
  Storage Mode   : PROVISIONAL
  Storage Access : AVAILABLE
  Data Directory : /home/user/.netlab/sentinel/provisional/
```

La règle : `provisional_dir()` disponible → mode `PROVISIONAL` si et seulement si un contexte Sentinel provisoire est actif au démarrage ; sinon `PERSISTENT`.

#### Code de résolution (pseudo-code pour la spec)

```python
def _resolve_storage_info() -> tuple[str, str, str]:
    """
    Returns (storage_mode, storage_access, data_directory).
    Read-only: no mkdir, no sqlite, no chmod.
    """
    from core.storage_paths import is_effective_root, netlab_home, inspect_path
    from core.dependencies import check_netlab_dir

    if is_effective_root():
        return "VOLATILE", "RESTRICTED", "N/A — root (persistent ops refused)"

    try:
        home = netlab_home()
        chk = check_netlab_dir()
        if not chk.present:
            # Inspect directly to distinguish absent-but-creatable from broken
            state = inspect_path(home)
            if state.exists and state.problems:
                reason = "; ".join(state.problems[:1])
                return "PERSISTENT", "UNAVAILABLE", f"N/A — storage unavailable ({reason})"
            # Absent but no structural problem → creatable
            return "PERSISTENT", "AVAILABLE", f"{home} (not yet created)"
        return "PERSISTENT", "AVAILABLE", str(home)
    except Exception as exc:
        return "VOLATILE", "UNAVAILABLE", f"N/A — resolution error: {type(exc).__name__}"
```

#### Affichage dans la bannière

```python
mode, access, data_dir = _resolve_storage_info()
display(f"  Storage Mode   : {mode}")
display(f"  Storage Access : {access}")
display(f"  Data Directory : {data_dir}")
```

**Ce qui n'est jamais affiché :**
- `~/.netlab/lab_config.yaml` (configuration utilisateur, distincte des données).
- Un chemin d'un réseau Sentinel non actif.
- Un `~` non résolu.

### 2.3. Critères d'acceptation mis à jour (B-1)

Remplace les anciens B34/B35 :

| # | Critère | Vérification |
|---|---|---|
| B34 | Bannière affiche les trois lignes `Storage Mode`, `Storage Access`, `Data Directory` avec les valeurs correctes pour un utilisateur normal | Inspection visuelle |
| B35 | Sous UID 0 (`sudo sentinelx-netlab`), bannière affiche `VOLATILE / RESTRICTED / N/A — root` | Test avec `sudo` |
| B38 | Avec `~/.netlab/` absent, bannière affiche `PERSISTENT / AVAILABLE / ... (not yet created)` | Test avec home temporaire sans `.netlab` |
| B39 | Aucune création de répertoire, écriture SQLite, chmod pendant l'affichage du bandeau | Revue de code + test `strace -e openat,mkdir` |

---

## 3. Correction I-02 — Pager : solution unique retenue

### 3.1. Vérifications effectuées

Testé sur le workspace (Typer 0.29.4 / Rich 15.0.0) :

1. **`console_scope` fonctionne** : remplacer `logger._console` temporairement dans un `contextmanager` capture bien la sortie Rich avec ANSI (`force_terminal=True`), et restaure le console original dans `finally`. Testé avec `--version` et `doctor`.

2. **`pydoc.pipepager` utilise `shell=True`** (confirmé, Python 3.12 stdlib) : `Console.pager()` de Rich ne doit pas être utilisé.

3. **`less` présent** à `/usr/bin/less`, supporte `-R` (ANSI passthrough) et `LESSSECURE=1` (désactive `!`, `v`, les commandes shell depuis le pager).

4. **Option C (redirection de `sys.stdout`) exclue** : fragile avec le singleton Rich et readline ; non démontrée ; écartée conformément au rapport Freebuff.

### 3.2. Solution unique retenue : Option A encadrée

**Principe :** capturer via `console_scope` + transmettre à `less -R` en liste d'arguments, sans shell.

#### Extension de `core/logger.py`

Ajouter un gestionnaire de contexte `console_scope`. Aucune autre modification de `core/logger.py`.

```python
# core/logger.py — ajout uniquement (rien d'existant n'est modifié)

import contextlib
from typing import Generator

@contextlib.contextmanager
def console_scope(new_console: "Console") -> "Generator[Console, None, None]":
    """Temporarily replace the module-level console for the duration of the block.

    Restores the original console in ``finally``, even on exception or SystemExit.
    Callers must never store a reference to ``_console`` across this boundary.

    Args:
        new_console: Console instance to use inside the block.

    Yields:
        new_console
    """
    global _console
    previous = _console
    _console = new_console
    try:
        yield new_console
    finally:
        _console = previous
```

**Compatibilité avec les tests existants :** les tests qui remplacent `logger._console` directement continuent de fonctionner. `console_scope` est un helper additionnel ; il ne modifie pas l'API existante.

#### Implémentation dans `netlab_interactive.py`

```python
# Whitelist: read-only consultation commands that may benefit from paging
_PAGER_WHITELIST: frozenset[tuple[str, ...]] = frozenset({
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


def _normalized_command_path(args: list[str]) -> tuple[str, ...]:
    """Extract the command path from args, stripping 'netlab' prefix."""
    tokens = [a for a in args if not a.startswith("-")]
    if tokens and tokens[0] == "netlab":
        tokens = tokens[1:]
    return tuple(tokens[:3])  # up to 3 levels (e.g. ("sentinel", "findings", "list"))


def _dispatch(args: list[str]) -> None:
    """Dispatch args to the Typer app, with optional pager for read-only commands."""
    from core.process_control import ScanInterrupted
    from core.logger import display

    use_pager = _should_use_pager(args)

    if not use_pager:
        _dispatch_direct(args)
        return

    # Capture output via console_scope, then pipe to less -R
    _dispatch_with_pager(args)


def _dispatch_direct(args: list[str]) -> None:
    """Dispatch without pager — normal output to current console."""
    import cli as C
    from core.process_control import ScanInterrupted
    from core.logger import display, get_console
    from rich.markup import escape

    try:
        C.app(args=args, prog_name="netlab", standalone_mode=True)
    except SystemExit:
        pass   # absorbed in REPL — session continues
    except ScanInterrupted:
        display("[yellow]Commande interrompue.[/yellow]")
    except Exception as exc:
        # Never display str(exc) raw — may contain paths or sensitive data
        display(f"[red]Erreur inattendue :[/red] {type(exc).__name__}")


def _should_use_pager(args: list[str]) -> bool:
    """Return True if the command is a whitelisted read-only command and paging is feasible."""
    import shutil, sys
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        return False
    if not shutil.which("less"):
        return False
    path = _normalized_command_path(args)
    # Check all prefix lengths (3, 2, 1)
    for length in (3, 2, 1):
        if path[:length] in _PAGER_WHITELIST:
            return True
    return False


def _dispatch_with_pager(args: list[str]) -> None:
    """Capture Rich output and pipe to less -R. Falls back to direct display on any failure."""
    import shutil, subprocess, os, sys
    from io import StringIO
    from rich.console import Console
    import cli as C
    from core.process_control import ScanInterrupted
    from core.logger import display, get_console, console_scope

    real_console = get_console()
    terminal_height = shutil.get_terminal_size(fallback=(80, 24)).lines
    terminal_width = real_console.width or 80

    # Build a capture console that preserves color behavior
    color_system = None if real_console.no_color else real_console.color_system
    buf = StringIO()
    capture = Console(
        file=buf,
        force_terminal=True,
        width=terminal_width,
        color_system=color_system,
    )

    # Execute under console_scope — always restores original console
    captured_ok = False
    try:
        with console_scope(capture):
            try:
                C.app(args=args, prog_name="netlab", standalone_mode=True)
            except SystemExit:
                pass
            except ScanInterrupted:
                display("[yellow]Commande interrompue.[/yellow]")
                return
            except Exception as exc:
                display(f"[red]Erreur inattendue :[/red] {type(exc).__name__}")
                return
        captured_ok = True
    except Exception:
        # console_scope raised — extremely unlikely; fall back
        _dispatch_direct(args)
        return

    if not captured_ok:
        return

    content = buf.getvalue()
    lines = content.splitlines()

    # Only page if content exceeds terminal height
    if len(lines) <= terminal_height:
        # Print directly (no pager needed)
        real_console.print(content, end="")
        return

    # Pipe to less -R without shell
    less = shutil.which("less")
    if not less:
        real_console.print(content, end="")
        return

    env = dict(os.environ)
    env["LESSSECURE"] = "1"   # disable shell escapes in less (!, v, etc.)

    try:
        proc = subprocess.Popen(
            [less, "-R"],
            stdin=subprocess.PIPE,
            env=env,
        )
        try:
            proc.communicate(input=content.encode("utf-8", errors="replace"))
        except BrokenPipeError:
            pass   # user quit pager early — normal
        except KeyboardInterrupt:
            proc.terminate()
            proc.wait()
        finally:
            if proc.returncode is None:
                proc.wait()
    except OSError:
        # less failed to start — print directly
        real_console.print(content, end="")
```

#### Résumé des propriétés de cette solution

| Propriété | Valeur |
|---|---|
| `shell=False` | Oui — `subprocess.Popen(["less", "-R"], ...)` en liste |
| Injection de commande impossible | Oui — aucun `$PAGER`, aucune interpolation |
| `LESSSECURE=1` | Oui — désactive `!`, `v`, les commandes shell depuis less |
| Fallback si `less` absent | Affichage direct |
| Fallback si sortie non-TTY | Affichage direct (`_should_use_pager` → False) |
| Fallback si commande non whitelistée | Affichage direct |
| Fallback si Popen échoue | Affichage direct (`except OSError`) |
| Fallback si sortie ≤ hauteur terminal | Affichage direct (pas de pager inutile) |
| Pas de TUI | Oui |
| Couleurs ANSI préservées | Oui — `force_terminal=True` + `-R` |
| Retour propre au prompt | Oui — `proc.wait()` dans `finally` |
| `BrokenPipeError` (quit pager tôt) | Absorbé |
| `KeyboardInterrupt` pendant pager | `proc.terminate()` + `proc.wait()` |
| Fichiers temporaires | Aucun |
| Restauration du console | `finally` dans `console_scope` |
| Modification de `core/logger.py` | Oui — ajout de `console_scope` uniquement |

### 3.3. Liste blanche — justification

Les commandes exclues du pager sont celles qui posent des questions interactives, lancent des opérations longues, ou modifient des données :

| Commande | Exclue du pager | Raison |
|---|---|---|
| `scan`, `auto_scan` | ✓ | Interactif, confirmations, sortie en cours |
| `sentinel start` | ✓ | Interactif, bloquant |
| `creds_check`, `creds list`, `creds show` | ✓ | Données sensibles, confirmations |
| `cleanup` | ✓ | Modifie des données |
| `doctor` | ✓ | Pas dans la whitelist — court, rarement long |
| `whois`, `passive-recon`, `smb_enum` | ✓ | Exécution réseau active |
| `findings list/show/explain` | Oui — dans la whitelist | Consultation pure |
| `sentinel findings list/show` | Oui | Consultation pure |
| `sentinel notifications list` | Oui | Consultation pure |
| `sentinel whitelist list` | Oui | Consultation pure |
| `sentinel status` | Oui | Consultation pure |
| `config show` | Oui | Consultation pure |

### 3.4. Critères d'acceptation mis à jour (B-2)

| # | Critère | Vérification |
|---|---|---|
| B30 | `findings list` sur TTY avec `less` disponible → pager activé si sortie dépasse la hauteur | Test lab TTY |
| B31 | `findings list` avec sortie redirigée (`> file`) → affichage direct, pas de blocage | Test redirection |
| B32 | `scan` dans le REPL n'active pas le pager | Test visuel |
| B33 | `Ctrl+C` pendant `findings list` via pager → retour propre au prompt | Test lab TTY |
| B40 | `findings list` avec `less` absent (PATH sans less) → affichage direct | Test avec `PATH=/usr/bin/true` |
| B41 | `findings list` avec sortie ≤ hauteur terminal → affichage direct sans pager | Test unitaire mock |

---

## 4. Correction I-03 — Cohérence du rapport principal

### 4.1. Sections obsolètes identifiées dans le rapport principal v2

| Section | Problème | Action |
|---|---|---|
| §6.2 — `_dispatch` | `except KeyboardInterrupt`, `escape(str(exc))` | Remplacé par la version corrigée |
| §6.4 — Historique | `mkdir`, `chmod` | Marqué remplacé, référence au journal |
| §6.5 — Complétion | Préfixe `netlab` non normalisé | Marqué remplacé, référence au journal |
| §6.6 — Pager | Affichage direct V1, stub `_run_with_pager` | Remplacé par la solution unique |
| §6.7 — Gestion de session | `stdin.isatty()` seul | Corrigé |
| §6.10 — Modes direct/interactif | `stdin.isatty()` seul | Corrigé |
| §12 — Questions | Q4 et Q7 encore `OWNER DECISION REQUIRED` | Mis à jour |

Les mises à jour sont appliquées directement dans le rapport principal (section 7 de ce rapport).

---

## 5. Correction P-01 — Configuration packagée : solution unique

### 5.1. Vérifications effectuées

- `knowledge/` est un package Python valide : `knowledge/__init__.py` présent, inclus par `packages.find` (`knowledge*`).
- `[tool.setuptools.package-data]` déclare déjà `knowledge = ["*.json"]`.
- `importlib.resources.files("knowledge").joinpath("vulnerabilities.json").read_text()` fonctionne — API vérifiée.
- `files("knowledge").joinpath("../config.yaml")` est **invalide** en wheel installé (chemin relatif hors package).

### 5.2. Solution unique sans arbitrage propriétaire

**Étape 1 :** Déplacer `config.yaml` dans `knowledge/config.yaml`.

**Étape 2 :** Mettre à jour `pyproject.toml` :

```toml
[tool.setuptools.package-data]
knowledge = ["*.json", "config.yaml"]
reports = ["templates/*.html", "assets/*.png"]
```

**Étape 3 :** Modifier les trois lecteurs pour utiliser `importlib.resources` :

```python
# core/risk_scorer.py — remplacer le chemin Path(__file__)
from importlib.resources import files as _res_files

def _load_config() -> dict:
    _DEFAULTS = { ... }  # unchanged
    try:
        import yaml
        config_text = _res_files("knowledge").joinpath("config.yaml").read_text(encoding="utf-8")
        data = yaml.safe_load(config_text)
        return data.get("scoring", _DEFAULTS)
    except Exception:
        return _DEFAULTS
```

```python
# sentinel/sentinel_manager.py — remplacer le chemin Path(__file__)
from importlib.resources import files as _res_files

def _read_sentinel_interval() -> int:
    try:
        import yaml
        config_text = _res_files("knowledge").joinpath("config.yaml").read_text(encoding="utf-8")
        data = yaml.safe_load(config_text) or {}
        return int(data.get("sentinel", {}).get("interval_seconds", DEFAULT_INTERVAL))
    except Exception:
        return DEFAULT_INTERVAL
```

**Étape 4 :** `cli.py` — `_read_config` / `_write_config` lisent et écrivent exclusivement `~/.netlab/lab_config.yaml` via `storage_paths.lab_config_path()`. Ils ne lisent plus `config.yaml` packagé (section `scoring` distincte de section `lab`).

**Étape 5 :** Vérification du wheel :

```bash
python -m build --wheel --no-isolation
unzip -l dist/sentinelx-*.whl | grep -E "config\.yaml|netlab_command|netlab_interactive"
# Doit afficher :
# knowledge/config.yaml
# netlab_command.py
# netlab_interactive.py
```

**Étape 6 :** Test hors dépôt :

```bash
python -m venv /tmp/sx-test
/tmp/sx-test/bin/pip install dist/sentinelx-*.whl
/tmp/sx-test/bin/python -c "
from importlib.resources import files
txt = files('knowledge').joinpath('config.yaml').read_text()
print('config.yaml readable, len:', len(txt))
"
# Vérifier que config.yaml n'est pas dans site-packages racine
ls /tmp/sx-test/lib/*/site-packages/config.yaml 2>/dev/null && echo "FAIL: in site-packages" || echo "OK: not in site-packages"
```

### 5.3. Critères d'acceptation mis à jour (P-A1)

| # | Critère | Vérification |
|---|---|---|
| A3 | Le wheel contient `knowledge/config.yaml` | `unzip -l dist/*.whl` |
| A6 | `netlab config set lab.scope 192.168.1.0/24` écrit dans `~/.netlab/lab_config.yaml`, jamais dans `site-packages` | Vérification chemin après commande |
| A7 | `netlab config show` lit `~/.netlab/lab_config.yaml` ; les coefficients de scoring lisent `knowledge/config.yaml` | Vérification + test `risk_scorer` |
| A16 | `knowledge/config.yaml` lisible via `importlib.resources` depuis un venv propre hors dépôt | Test A5 étendu |

---

## 6. Corrections mineures — Packaging

### 6.1. P-A2 — Contrainte Typer

**Situation :** `requirements.txt` déclare `typer>=0.12,<0.29`. Typer 0.29.4 est installé dans l'environnement courant (hors contrainte). Freebuff a testé 0.27.2 / Click 8.1.6.

**Comportements critiques vérifiés sur les deux versions :**
- `KeyboardInterrupt` → `SystemExit(130)` ✓ (0.27.2 et 0.29.4)
- `app(args=..., prog_name=..., standalone_mode=True)` ✓
- Commande inconnue → `SystemExit(2)` ✓
- `app(args=[], standalone_mode=True)` → `SystemExit(2)` (groupe multi-commande) ✓

**Correction :** mettre à jour la contrainte pour inclure 0.29.x :

```
typer>=0.12,<0.30
```

Documenter les versions réellement testées :
- Typer 0.27.2 / Click 8.1.6 (Freebuff)
- Typer 0.29.4 / Click 8.5.0 (environnement courant)

Les tests d'intégration du REPL doivent être exécutés sur la version retenue pour la release. Ne pas déclarer une version testée sans preuve d'exécution réelle.

### 6.2. P-A3 — Procédures d'installation corrigées

**Hors ligne :** l'exemple précédent téléchargeait pour Python 3.12 alors que la cible Ubuntu 22.04 nécessite Python 3.11.

**Procédure hors ligne corrigée :**

Sur la machine connectée (qui a Python 3.11) :

```bash
# Construire le wheel du projet
python3.11 -m pip install build
python3.11 -m build --wheel --no-isolation
# Télécharger toutes les dépendances pour Python 3.11 / manylinux x86_64
python3.11 -m pip download \
    -r requirements.txt \
    --only-binary=:all: \
    --platform manylinux_2_17_x86_64 \
    --python-version 3.11 \
    -d ./offline-wheels/
```

Sur la machine cible :

```bash
pip install \
    --no-index \
    --find-links ./offline-wheels/ \
    ./dist/sentinelx-*.whl
# OU avec pipx :
pipx install ./dist/sentinelx-*.whl \
    --python python3.11 \
    --pip-args="--no-index --find-links ./offline-wheels/"
```

**Mise à jour pipx d'une installation depuis wheel local :**

```bash
# pipx upgrade ne fonctionne pas pour une installation depuis une source locale
# Utiliser à la place :
pipx install ./dist/sentinelx-*.whl --python python3.11 --force
# OU :
pipx reinstall sentinelx --python python3.11
# Après la réinstallation, ~/.netlab/ est préservé.
```

**Installation depuis PyPI (quand publié) :**

```bash
pipx upgrade sentinelx   # fonctionne normalement depuis un index
```

### 6.3. P-A4 — Version et `pytest`

**VERSION :** utiliser `importlib.metadata` avec `PackageNotFoundError` (non `Exception`) :

```python
# cli.py
from importlib.metadata import version as _pkg_version, PackageNotFoundError

try:
    VERSION: str = _pkg_version("sentinelx")
except PackageNotFoundError:
    VERSION = "0.1.0-dev"
```

Même constante `VERSION` pour `--version` et la bannière. Maquette bannière corrigée : `v{VERSION}` (ex. `v0.1.0` installé, `v0.1.0-dev` source).

**`pytest` en extra dev :** retirer `pytest>=8.0` de `requirements.txt`, ajouter :

```toml
[project.optional-dependencies]
dev = ["pytest>=8.0"]
```

Mettre à jour les instructions CI/dev : `pip install -e ".[dev]" && pytest`.

---

## 7. Corrections mineures — Interactive CLI

### 7.1. B-4 — Nmap absent : décision propriétaire intégrée

**Décision :** Q7 est tranchée. Le propriétaire a confirmé : ouvrir le REPL avec un avertissement visible, laisser les commandes locales accessibles, ne jamais bloquer le démarrage.

**Comportement spécifié :**

```python
# netlab_command.py::main() — NE PAS appeler environment_ready() pour refuser le démarrage
# La vérification Nmap alimente uniquement le bandeau

def _banner_nmap_status() -> str:
    from core.dependencies import check_external_tool
    chk = check_external_tool("nmap")
    if chk.present and chk.version:
        return f"{chk.version}  ✓"
    return "[red]absent — scan indisponible[/red]"
```

Critère d'acceptation ajouté :

| # | Critère | Vérification |
|---|---|---|
| B42 | Avec un `PATH` sans nmap, `sentinelx-netlab` sur TTY complet ouvre le REPL et affiche l'avertissement Nmap absent | Test avec `PATH` modifié |
| B43 | Avec Nmap absent, `netlab doctor`, `netlab whois`, `netlab config show` restent accessibles ; `netlab scan` échoue avec le message existant de Typer/CLI | Test fonctionnel |
| B44 | `main()` n'appelle pas `environment_ready()` ni aucune vérification bloquante avant d'ouvrir le REPL | Revue de code |

### 7.2. B-5 — Historique : précisions sur les cas limites

La spécification du journal §4.2–4.3 est complétée par les précisions suivantes :

**Création du répertoire parent avant la sauvegarde :**

```python
def _save_history() -> None:
    from core.storage_paths import cli_history_path, is_effective_root, ensure_directory, netlab_home
    import os, readline

    if is_effective_root():
        return

    path = cli_history_path()
    # Ensure parent directory exists before writing history
    try:
        ensure_directory(netlab_home(), "history parent")
    except Exception:
        return   # storage unavailable — history not persisted

    # Create or open the file with private mode from the start (no after-the-fact chmod)
    # O_NOFOLLOW refuses symlink targets
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
    if hasattr(os, 'O_NOFOLLOW'):
        flags |= os.O_NOFOLLOW
    try:
        fd = os.open(str(path), flags, 0o600)
        os.close(fd)
        readline.write_history_file(str(path))
    except OSError:
        pass   # silently skip — session is not interrupted
```

**Lecture avec gestion de `UnicodeDecodeError` :**

```python
def _setup_history() -> None:
    from core.storage_paths import cli_history_path, is_effective_root, inspect_path, effective_uid
    import readline

    readline.set_history_length(500)
    readline.set_auto_history(False)

    if is_effective_root():
        return

    path = cli_history_path()
    state = inspect_path(path)
    if state.exists:
        if state.is_symlink or not state.is_file:
            return
        if state.uid is not None and state.uid != effective_uid():
            return

    try:
        readline.read_history_file(str(path))
    except (OSError, UnicodeDecodeError):
        pass   # unreadable or corrupt — start with empty history
```

**Ajout à l'historique — sur la ligne brute, avant strip :**

```python
# Dans la boucle REPL, l'ajout à l'historique précède strip() :
raw_line = input(_prompt())       # ligne brute
_add_to_history(raw_line)        # filtre best-effort sur raw_line
line = raw_line.strip()          # puis strip pour le dispatch
```

### 7.3. B-6 — Complétion : cas limites

**`netlab <Tab>` (préfixe seul + espace final) :** le cas `parts = ["netlab"]` avec espace final donne `prefix = ("netlab",)`. Cette clé est absente de `_COMPLETIONS`. Correction : après normalisation du préfixe `netlab`, si `parts` est vide, traiter comme racine `()`.

```python
# Dans _completer, après normalisation du préfixe :
if parts and parts[0] == "netlab":
    parts = parts[1:]
# Si parts est vide après normalisation, utiliser la clé racine ()
```

**Commentaire délimiteurs :** le commentaire `# Keep default delimiters` contredit `set_completer_delims(' \t\n')`. Le comportement correct est de retenir les délimiteurs par défaut de readline sauf pour les caractères qui seraient confondus avec des séparateurs d'options. Aligner le commentaire sur l'intent réel.

**Options `--install-completion` / `--show-completion` :** ces options sont injectées par Typer dans le groupe racine. Elles peuvent être filtrées lors de la construction de `_COMPLETIONS` si leur présence dans l'autocomplétion du REPL est indésirable, ou documentées comme acceptables. La décision est déléguée à l'implémenteur. Critère B45 ajouté.

| # | Critère | Vérification |
|---|---|---|
| B45 | `netlab <Tab>` (avec espace après `netlab`) propose les commandes top-level | Test terminal |

---

## 8. Décisions propriétaires conservées — récapitulatif complet

| Décision | Statut |
|---|---|
| Entry point `sentinelx-netlab` | Conservée |
| Packaging et CLI en deux tickets distincts | Conservée |
| REPL automatique sans argument sur TTY complet | Conservée |
| Prompt `sentinelX >`, X rouge | Conservée |
| Syntaxe `netlab <commande>` | Conservée |
| Command history inclus | Conservée |
| Tab completion inclus (commandes + options) | Conservée |
| Pagination des résultats longs incluse en V1 | **Résolue — solution `console_scope + less -R`** |
| CLI classique, sans TUI | Conservée |
| Réutilisation de l'architecture CLI existante | Conservée |
| Nmap absent → REPL avec avertissement, jamais blocage | **Résolue — Q7 décidée** |
| Aucun scan réseau automatique | Conservée |
| Aucun sudo automatique | Conservée |
| Storage Mode + Data Directory dans la bannière | **Résolue — spécification §2** |
| `pytest` en dépendance dev | Recommandation technique — appliquée |

---

## 9. Réserves restantes après corrections

| ID | Sujet | Gravité | Statut |
|---|---|---|---|
| B-7 | Tests lab interruptions Nmap/sudo (B36 `pgrep nmap`) | Faible | Non exécutable en conception — requis après implémentation |
| P-A2 | Contrainte Typer `<0.30` — tests CI sur version cible à exécuter | Faible | Documentée ; test requis à l'implémentation |
| — | `PROVISIONAL` dans la bannière non activable tant que `SENTINEL-NETID-PROVISIONAL-BASELINE-01` n'est pas intégré à `a4-arena` | Informatif | Spécification présente, dépendance documentée |

Toutes les réserves bloquantes (B-1, B-2, B-3, P-A1) sont résolues. Les réserves restantes ne bloquent pas l'implémentation.

---

## 10. Critères d'acceptation définitifs

### Ticket A — `SENTINELX-V1-PACKAGING-INSTALLATION-01`

| # | Critère | Vérification |
|---|---|---|
| A1 | `python -m build --wheel --no-isolation` produit un wheel sans erreur | Build CI |
| A2 | Wheel contient `netlab_command.py` et `netlab_interactive.py` | `unzip -l dist/*.whl` |
| A3 | Wheel contient `knowledge/config.yaml` | `unzip -l dist/*.whl` |
| A4 | `sentinelx-netlab --help` fonctionne depuis venv propre hors dépôt | Test install isolée |
| A5 | `import netlab_interactive` depuis le venv installé | Test python -c |
| A6 | `netlab config set lab.scope 192.168.1.0/24` écrit dans `~/.netlab/lab_config.yaml` | Vérification chemin |
| A7 | `netlab config show` lit `~/.netlab/lab_config.yaml` ; coefficients de scoring via `importlib.resources` | Test fonctionnel |
| A8 | Comportement identique entre mode direct et REPL pour `doctor`, `scan`, `findings` | Comparaison sortie |
| A9 | `pipx install . --python python3.11` sur Ubuntu 22.04 | Test lab |
| A10 | `pipx uninstall sentinelx` → `~/.netlab/` préservé | Test manuel |
| A11 | `--version` et bannière affichent la même `VERSION` (`0.1.0` installé, `0.1.0-dev` source) | Comparaison |
| A12 | Installation hors ligne depuis wheel + wheels de dépendances Python 3.11 | Test lab |
| A13 | `pytest` absent d'un `pip install dist/*.whl` propre (sans extra dev) | `pip show pytest` |
| A14 | `nmap_privileges.py` ne pose aucune capability — grep `setcap` absent | Revue + grep |
| A15 | Tests existants passent après toutes les modifications | `pytest` |
| A16 | `knowledge/config.yaml` lisible via `importlib.resources` depuis venv propre | Test python -c |

### Ticket B — `SENTINELX-V1-INTERACTIVE-CLI-01`

| # | Critère | Vérification |
|---|---|---|
| B1 | `sentinelx-netlab` sur TTY complet → REPL + bannière | Test terminal |
| B2 | `sentinelx-netlab > out.txt` → pas de REPL, pas de blocage | Test redirection |
| B3 | `echo "x" \| sentinelx-netlab` → pas de REPL, pas de blocage | Test pipe |
| B4 | `sentinelx-netlab scan --target X` → mode direct, pas de REPL | Test CLI direct |
| B5 | Prompt `sentinelX > ` avec X rouge sur terminal couleur | Inspection visuelle |
| B6 | `NO_COLOR=1` → prompt et bannière sans ANSI | Test `NO_COLOR=1` |
| B7 | `netlab doctor` dans REPL → sortie identique au mode direct | Comparaison |
| B8 | `doctor` sans préfixe → identique à `netlab doctor` | Test |
| B9 | `exit` / `quit` → sortie propre + historique sauvegardé | Test manuel |
| B10 | Ctrl+D → sortie propre + historique sauvegardé | Test manuel |
| B11 | Ctrl+C sur prompt → nouvelle invite, session continue | Test manuel |
| B12 | Ctrl+C pendant `netlab doctor` → session continue | Test manuel |
| B13 | Aide et erreurs affichent `Usage: netlab ...` | Test `--help` + commande inconnue |
| B14 | `help` → aide principale | Test manuel |
| B15 | `help scan` → aide de `scan` | Test manuel |
| B16 | Commande inconnue → message Typer + session continue | Test `foobar<Enter>` |
| B17 | `ScanInterrupted` interceptée → message propre, session continue | Test unitaire mock |
| B18 | Aucun `str(exc)` brut en cas d'exception | Revue + test |
| B19 | Flèches haut/bas dans le REPL | Test manuel |
| B20 | Historique persiste entre deux sessions | Relance + flèche haut |
| B21 | `~/.netlab/cli_history` permissions `0o600` | `stat ~/.netlab/cli_history` |
| B22 | Historique absent sous root | `sudo sentinelx-netlab` + vérification |
| B23 | Ligne avec `--password` non enregistrée | Test unitaire |
| B24 | Réponses aux prompts non enregistrées | Test unitaire |
| B25 | `doc<Tab>` → `doctor` | Test terminal |
| B26 | `findings l<Tab>` → `list` | Test terminal |
| B27 | `netlab doc<Tab>` → `doctor` (préfixe normalisé) | Test terminal |
| B28 | `scan --t<Tab>` → `--target` | Test terminal |
| B29 | `netlab sentinel whitelist add-h<Tab>` → `add-host` | Test terminal |
| B30 | `findings list` sur TTY + `less` disponible → pager si sortie > hauteur terminal | Test lab TTY |
| B31 | `findings list` avec sortie redirigée → affichage direct | Test redirection |
| B32 | `scan` dans REPL n'active pas le pager | Test visuel |
| B33 | Ctrl+C pendant pager → retour propre au prompt | Test lab TTY |
| B34 | Bannière affiche `Storage Mode / Storage Access / Data Directory` corrects | Inspection visuelle |
| B35 | Sous UID 0, bannière affiche `VOLATILE / RESTRICTED / N/A — root` | Test sudo |
| B36 | Ctrl+C pendant `netlab scan` → `pgrep nmap` vide après retour | Test lab |
| B37 | Tests existants passent | `pytest` |
| B38 | Avec `~/.netlab/` absent, bannière affiche `PERSISTENT / AVAILABLE / ... (not yet created)` | Test home temporaire |
| B39 | Aucune création répertoire/écriture SQLite/chmod pendant bannière | Revue + strace |
| B40 | `findings list` avec `less` absent → affichage direct | Test PATH modifié |
| B41 | Sortie ≤ hauteur terminal → affichage direct sans pager | Test unitaire mock |
| B42 | Nmap absent → REPL démarre avec avertissement visible | Test PATH modifié |
| B43 | Nmap absent → `doctor`, `whois`, `config show` accessibles | Test fonctionnel |
| B44 | `main()` n'appelle pas `environment_ready()` pour bloquer le démarrage | Revue de code |
| B45 | `netlab <Tab>` propose les commandes top-level | Test terminal |

---

## 11. Verdict documentaire

### Ticket A — `SENTINELX-V1-PACKAGING-INSTALLATION-01`

**Verdict : `ACCEPTABLE — prêt pour implémentation`**

Toutes les réserves documentaires bloquantes sont résolues :
- Modules top-level complets dans `py-modules` (A2, A5).
- `config.yaml` dans `knowledge/` via `importlib.resources` (A3, A16).
- `_write_config` vers `~/.netlab/lab_config.yaml` via `storage_paths` (A6, A7).
- Procédures d'installation, hors-ligne et mise à jour corrigées (A9, A12).
- Contrainte Typer mise à jour `<0.30` (P-A2).
- `pytest` en extra dev (A13).
- VERSION unique via `importlib.metadata` (A11).
- Nmap : `setcap` externe, documentation uniquement (A14).

Réserve non bloquante : vérification de l'installation sur TTY réel et tests sur version Typer cible (à exécuter à l'implémentation).

### Ticket B — `SENTINELX-V1-INTERACTIVE-CLI-01`

**Verdict : `ACCEPTABLE — prêt pour implémentation`**

Les trois points bloquants de Freebuff sont résolus :
- **B-1 :** bannière avec Storage Mode / Storage Access / Data Directory, règles de résolution sans effet de bord, dépendance à `provisional_dir()` documentée (§2).
- **B-2 :** pager retenu — `console_scope` + `less -R` argv, sans shell, `LESSSECURE=1`, liste blanche TTY, repli direct, `core/logger.py` modifié par ajout uniquement (§3).
- **B-3 :** sections obsolètes du rapport principal corrigées (§4 + mises à jour dans les documents).

Les réserves non bloquantes (tests lab B36, complétion B45, historique cas limites B-5) sont documentées et applicables à l'implémentation.

L'architecture REPL est validée : délégation par `app(args=args, prog_name="netlab", standalone_mode=True)`, `console_scope` pour le pager, readline stdlib, `storage_paths` pour l'historique, aucun second moteur, aucune TUI, aucune exécution shell arbitraire.

---

*Rapport de corrections finales — Kiro — Mission SENTINELX-V1-DESIGN-FINAL-CORRECTIONS-01*  
*Conception uniquement — aucune implémentation — aucun fichier source modifié*  
*Vérifications ponctuelles effectuées : `console_scope` sur `core/logger.py` + `cli.app`, `importlib.resources` sur `knowledge/`, `1305b78` via `git show`, versions Typer/Click/Rich, `less LESSSECURE`, fonctions disponibles en 1305b78*
