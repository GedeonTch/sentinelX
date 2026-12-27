# SENTINELX-V1-PACKAGING-AND-INTERACTIVE-CLI-RECON-01

## Rapport de reconnaissance technique

> **⚠️ RÉVISION v3 — 2026-12-27**  
> Ce rapport a fait l'objet d'une contre-revue indépendante par Freebuff  
> (`agent-exchange/SENTINELX-V1-PACKAGING-INTERACTIVE-CLI-INDEPENDENT-REVIEW-01-REPORT.md`),  
> d'une révision par Kiro  
> (`agent-exchange/SENTINELX-V1-PACKAGING-INTERACTIVE-CLI-RECON-IMPROVEMENT-01-REPORT.md`),  
> d'une vérification finale d'acceptabilité par Freebuff  
> (`agent-exchange/SENTINELX-V1-DESIGN-FINAL-ACCEPTABILITY-CHECK-01-REPORT.md`)  
> et de corrections finales par Kiro  
> (`agent-exchange/SENTINELX-V1-DESIGN-FINAL-CORRECTIONS-01-REPORT.md`).  
>  
> **Pour l'implémentation : le rapport de corrections finales est la source normative unique.**  
> Il contient la spécification définitive (bandeau storage §2, pager §3, config packagée §5,  
> `main()` final §7.3/§6.10 ci-dessous) et les critères d'acceptation définitifs (§10).  
> Les sections historiques de ce rapport sont conservées pour traçabilité ; celles marquées  
> `[REMPLACÉ v3]` ou `[CORRIGÉ]` sont supersédées et ne doivent pas être implémentées telles quelles.

**Mission :** SENTINELX-V1-PACKAGING-AND-INTERACTIVE-CLI-RECON-01  
**Agent :** Kiro  
**Date initiale :** 2026-12-27 | **Révision :** 2026-12-27  
**Type :** Étude uniquement — aucune implémentation  
**Branche étudiée :** `a4-arena` (HEAD local = `1305b78` = `origin/a4.arena`)  
**Clarification snapshot :** `1305b78` est synchronisé avec `origin/a4.arena` (`1305b78`), **pas** avec `origin/a4-arena` (`070e778`). Pour les fichiers de packaging (pyproject.toml, requirements.txt, cli.py, sentinel/command.py), les deux branches sont identiques.  
**Workspace sale :** 6 fichiers suivis modifiés non commités au moment de la reconnaissance (core/storage_paths.py, sentinel/baseline.py, sentinel/sentinel_manager.py, etc.). Certaines références à `StorageMode` et `provisional_dir()` dans les sections 3 et 6 proviennent de ces modifications, absentes de `1305b78`.  
**Référence HEAD documentaire :** `982a7fd` (réconciliation MASTER-REFERENCE.md 2026-12-26)

---

## 1. État initial du repository et HEAD étudié

### Branche et HEAD

```
Branche  : a4-arena
HEAD     : 1305b78 — Integrate origin/a4.arena updates (T22 credentials V1) before pushing SUDO validation
HEAD doc : 982a7fd (référence de réconciliation MASTER-REFERENCE.md)
```

Le workspace local présente des fichiers non suivis préexistants (répertoires de missions en cours dans `agent-exchange/`, `.vscode/`, `opencode.json`). Ces fichiers ne font pas partie de cette mission.

> **[CORRIGÉ — C-01]** Le workspace contient aussi 6 fichiers **suivis modifiés non commités** non mentionnés dans la reconnaissance initiale : `core/storage_paths.py` (contient `provisional_dir()` absente de `1305b78`), `sentinel/baseline.py` (contient `StorageMode` absent de `1305b78`), `sentinel/sentinel_manager.py`, `core/database.py`, `docs/IMPLEMENTATION-TRACKING.md`, `docs/MASTER-REFERENCE.md`. Les constats portant sur `StorageMode` et `provisional_dir()` dans §§3 et 6 sont fondés sur du code non commité, pas sur `1305b78`.

### Structure du dépôt

```
sentinelX/
├── cli.py                    # 4100+ lignes — point d'entrée Typer principal
├── config.yaml               # coefficients de scoring
├── pyproject.toml            # packaging setuptools
├── requirements.txt          # dépendances Python
├── core/                     # modules fondamentaux (finding, database, risk_scorer…)
├── detect/                   # modules de détection
├── recon/                    # modules de reconnaissance
├── sentinel/                 # modules Sentinel Monitor
│   └── command.py            # entry point standalone `sentinel`
├── reports/                  # générateur de rapports
├── cleanup/                  # nettoyage du lab
├── knowledge/                # bases de connaissance JSON
├── scripts/                  # scripts bash système
├── tests/                    # suite de tests
├── sentinelx.egg-info/       # métadonnées d'installation
└── venv/                     # environnement virtuel (non suivi)
```

---

## 2. État actuel du packaging

### Configuration pyproject.toml

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "sentinelx"
version = "0.1.0"
requires-python = ">=3.11"

[project.scripts]
sentinel = "sentinel.command:main"

[tool.setuptools]
py-modules = ["cli"]                    # cli.py comme module top-level

[tool.setuptools.packages.find]
include = ["core*", "sentinel*", "detect*", "recon*", "reports*", "knowledge*", "cleanup*"]
```

### Observations critiques

**1. Absence de point d'entrée `netlab` ou `sentinelx-netlab`.**  
Le seul `[project.scripts]` défini est `sentinel = "sentinel.command:main"`. Il n'existe pas d'entrée `netlab` ni `sentinelx-netlab`. La commande publique souhaitée (`sentinelx-netlab`) n'est pas encore déclarée dans le packaging.

**2. `cli.py` déclaré comme `py-modules`.**  
`cli.py` est un module top-level non packagé dans un dossier. Il est listé dans `py-modules = ["cli"]`, ce qui permet son import comme module Python, mais il n'est pas exposé directement comme package installable. Le module `sentinel.command` importe `cli` pour en réexporter le `sentinel_app`.

**3. Installation actuelle.**  
Le package est installé en mode éditable dans un venv externe (`.venvs/yt-dlp`) :
```
sentinelx 0.1.0 — editable install
Location: /home/anonymous/.venvs/yt-dlp/lib/python3.12/site-packages
```
Le venv local (`venv/`) expose le binaire `venv/bin/sentinel` via le seul entry point existant.

**4. Pas de point d'entrée `netlab` installé.**  
Pour lancer les commandes, l'utilisateur utilise actuellement soit :
- `python3 cli.py <commandes>` (depuis le répertoire du projet)
- `python3 -m cli <commandes>` (idem)
- `venv/bin/python3 cli.py <commandes>`

**5. `cli.py` n'a pas de fonction `main()` explicite.**  
L'entrée CLI est `app = typer.Typer(name="netlab", ...)`. Pour créer un entry point, il faudra une fonction `main()` ou équivalent qui appelle `app()`.

### Dépendances Python déclarées (requirements.txt)

| Package | Contrainte | Rôle |
|---|---|---|
| `typer` | `>=0.12,<0.29` | CLI (version installée : 0.28.0) |
| `rich` | `>=13.0` | Affichage (version installée : 15.0.0) |
| `pyyaml` | `>=6.0` | Lecture config.yaml |
| `dnspython` | `>=2.4` | dns_enum |
| `python-whois` | `>=0.9.6` | WHOIS/RDAP |
| `jinja2` | `>=3.1` | Rapports HTML |
| `packaging` | `>=21.0` | Utilitaires packaging |
| `scapy` | `>=2.5,<3` | ARP / passive recon |
| `cryptography` | `>=44,<47` | Coffre credentials |
| `paramiko` | `>=5.1,<6` | SSH credentials |
| `portalocker` | `>=3,<4` | Verrous fichiers |
| `smbprotocol` | `==1.17.0` | SMB credentials (épinglé) |
| `pytest` | `>=8.0` | Tests (dev dependency) |
| `pywin32` | `>=308; win32` | Windows seulement |

**Remarque :** `pytest` est listé comme dépendance de production alors que c'est une dépendance de développement. Aucun package REPL (`prompt_toolkit`, `readline` extra) n'est déclaré. `readline` est disponible via la stdlib Python standard sur Linux.

### Dépendances système requises

| Outil | Obligatoire | Détectée par |
|---|---|---|
| `nmap` | Oui (bloque `scan`) | `netlab doctor` |
| `enum4linux-ng` | Non (désactive SMB) | `netlab doctor` |
| `arp` ou `ip` | Non (passive-recon) | `netlab doctor` |
| `avahi-browse` | Non (mDNS) | `netlab doctor` |
| Python 3.11+ | Oui | `netlab doctor` |

---

## 3. État actuel de la CLI

### Architecture Typer

```python
app = typer.Typer(name="netlab", ...)
findings_app = typer.Typer(...)
sentinel_app = typer.Typer(...)
report_app   = typer.Typer(...)
cleanup_app  = typer.Typer(...)
config_app   = typer.Typer(...)
```

Le `app` principal expose 13 commandes top-level et 5 groupes de sous-commandes :

```
netlab
├── doctor
├── whois
├── passive-recon
├── smb_enum
├── creds_check            (legacy — préfère 'creds')
├── scan
├── auto_scan
├── creds/
│   ├── list
│   └── show
├── findings/
│   ├── list
│   ├── show
│   ├── explain
│   └── rescan
├── sentinel/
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
│       ├── add-host
│       ├── remove-host
│       ├── add-mac
│       ├── remove-mac
│       ├── add-port
│       └── remove-port
├── report/
│   └── generate
├── cleanup
└── config/
    ├── set
    └── show
```

> **[CORRIGÉ — C-02]** Version Typer réellement installée : **0.29.4** (hors contrainte `<0.29`). Comportements sur 0.29.4 identiques aux comportements décrits. La contrainte `requirements.txt` doit être mise à jour. Voir journal de révision §1.4.

> **[CORRIGÉ — C-03]** L'arbre CLI contient **7 commandes feuilles + 6 groupes** à la racine, non 13+5. Voir journal de révision §3.1 pour l'arbre corrigé.

### Mécanisme d'affichage

Toute sortie passe par `core/logger.py::display()` → `Console.print()` de Rich. Le `Console` est un singleton. Rich détecte automatiquement TTY, NO_COLOR, TERM, COLORTERM.

### VERSION

```python
VERSION = "0.1.0-dev"  # constante dans cli.py
```

### Invocation programmatique (confirmée)

Typer 0.28 supporte `app(args=[...], standalone_mode=True/False)` :
- `standalone_mode=True` (défaut) : lève `SystemExit(code)` à la fin — comportement normal en CLI.
- `standalone_mode=False` : retourne le résultat de la commande sans lever `SystemExit` — utile pour le REPL.

Cette confirmation est **la clé architecturale du REPL** : il n'est pas nécessaire de dupliquer la logique de commande.

---

## 4. Architecture cible recommandée

### Sujet A — Packaging

**Recommandation : `setuptools` avec `pipx` pour l'installation Linux.**

Ajouter un entry point `sentinelx-netlab` dans `pyproject.toml`, créer une fonction `main()` dans `cli.py` (ou un module `netlab/command.py` sur le même modèle que `sentinel/command.py`), et documenter l'installation via `pipx install .` ou `pip install -e .`.

### Sujet B — CLI interactive

**Recommandation : REPL `readline`-natif, dispatch via `app(args=[...], standalone_mode=True)`.**

Le REPL est un fichier unique, léger, sans dépendance nouvelle obligatoire. Il réutilise intégralement l'`app` Typer existant. Aucun second moteur de commandes.

---

## 5. Proposition détaillée — Sujet A : Packaging et installation

### 5.1. Solution recommandée : setuptools + pipx

**Choix :** `setuptools` (déjà utilisé) avec exposition d'un entry point `sentinelx-netlab`, installé via `pipx install .` pour l'isolation, ou `pip install -e .` pour le développement.

**Justification :**
- Aucun outil lourd à introduire.
- `setuptools` est déjà le build backend.
- `pipx` isole le venv automatiquement et place `sentinelx-netlab` dans `~/.local/bin/`.
- Pas de changement d'architecture ni de pipeline.

**Comparaison des alternatives :**

| Solution | Avantages | Inconvénients |
|---|---|---|
| `pipx` + setuptools | Isolation automatique, entrée système propre | Nécessite pipx installé |
| `pip install -e .` | Simple, rapide pour le dev | Pas d'isolation, polluons l'env système |
| `hatch` / `flit` | Build moderne | Changement de build backend, risque de régression |
| Script bash wrapper | Zéro dépendance build | Fragile, chemins hardcodés, non portable |
| PyInstaller/Nuitka | Binaire autonome | Build lourd, incompatible avec l'esprit éducatif |

**Verdict :** `setuptools` + `pipx` est la solution la plus légère et la plus cohérente avec l'existant.

### 5.2. Modifications du pyproject.toml — `[CORRIGÉ v2]`

> **P-01 :** `netlab_interactive.py` doit être ajouté à `py-modules` pour figurer dans le wheel.  
> **P-02 :** `config.yaml` doit être inclus comme ressource packagée. Voir journal de révision §3.2–3.3.  
> **P-05 :** VERSION via `importlib.metadata` + `PackageNotFoundError`. Voir §3.6.

```toml
[project]
name = "sentinelx"
version = "0.1.0"
description = "SentinelX NetLab V1 — audit réseau pédagogique"
requires-python = ">=3.11"
dynamic = ["dependencies"]

[project.scripts]
sentinelx-netlab = "netlab_command:main"
sentinel          = "sentinel.command:main"

[project.optional-dependencies]
dev = ["pytest>=8.0"]
```

**Note :** retirer `pytest` des dépendances de production et le déplacer dans `[project.optional-dependencies]` dev. Cette modification est **nécessaire mais doit être validée** par le propriétaire avant implémentation.

### 5.3. Nouveau module `netlab_command.py`

```python
# netlab_command.py — Entry point for the sentinelx-netlab command

def main() -> None:
    from cli import app
    app()


if __name__ == "__main__":
    main()
```

Ce module suit exactement le même pattern que `sentinel/command.py` existant. Il n'y a **aucune logique métier** dans ce fichier.

**Alternative :** ajouter une fonction `main()` directement dans `cli.py` et pointer l'entry point vers `cli:main`. C'est plus direct mais mélange le module applicatif avec le packaging. Le module séparé est préférable pour la clarté.

### 5.4. Mise à jour pyproject.toml — py-modules `[CORRIGÉ v2]`

> **[CORRIGÉ — P-01]** Inclure tous les modules top-level créés :

```toml
[tool.setuptools]
py-modules = ["cli", "netlab_command", "netlab_interactive"]
```

### 5.5. Procédure d'installation Linux `[CORRIGÉ v2]`

> **[CORRIGÉ — P-03]** La procédure hors ligne initiale était incorrecte (ne prenait pas les deps de build, utilisait `-e .` hors dépôt). Voir journal de révision §3.4 pour la procédure complète corrigée incluant la construction du wheel et l'installation hors ligne via `pipx install ./dist/*.whl --pip-args="--no-index --find-links ./offline-wheels/"`.

> Ubuntu 22.04 nécessite `--python python3.11` car Python 3.10 est le défaut.

```bash
cd sentinelX/
python3 -m venv venv
source venv/bin/activate
pip install -e .
sentinelx-netlab --help
```

#### Installation utilisateur (pipx)

```bash
# Installer pipx si absent
sudo apt install pipx   # ou: pip install --user pipx
pipx install .          # depuis le répertoire sentinelX/
sentinelx-netlab --help
```

#### Installation hors ligne

Possible si les dépendances Python sont préalablement téléchargées :

```bash
pip download -r requirements.txt -d ./offline-deps/
# Sur la machine cible :
pip install --no-index --find-links ./offline-deps/ -e .
```

**Contrainte :** les dépendances système (`nmap`, `enum4linux-ng`) ne sont pas gérables par pip et nécessitent un package manager système ou une installation manuelle.

### 5.6. Gestion des chemins — données utilisateur `[PARTIELLEMENT CORRIGÉ v2]`

> **[CORRIGÉ — P-02]** Ajouter `cli_history_path()` ET `lab_config_path()` dans `core/storage_paths.py`. `_write_config` dans `cli.py` doit utiliser `lab_config_path()` et non `Path(__file__).parent / "config.yaml"`. Voir journal de révision §3.3.

Tous les chemins de données sont déjà gérés par `core/storage_paths.py` :

```
~/.netlab/sessions/<session_id>.db       sessions d'audit
~/.netlab/sentinel/<network_id>.db        bases Sentinel
~/.netlab/sentinel/provisional/           baselines provisoires
~/.netlab/reports/                        rapports HTML/JSON
~/.netlab/baseline_whitelist.yaml         whitelist Sentinel
```

**L'historique de commandes du REPL** sera stocké dans `~/.netlab/cli_history` (voir §6.4). Ce chemin doit passer par `core/storage_paths` via un helper dédié.

**Désinstallation sans perte de données :**

```bash
pipx uninstall sentinelx
# Les données dans ~/.netlab/ ne sont PAS supprimées
# La désinstallation ne touche que le venv et le binaire
```

Documenter explicitement dans le README que `~/.netlab/` est préservé lors de la désinstallation.

### 5.7. Comportement sans privilèges root `[CORRIGÉ v2]`

> **[CORRIGÉ — P-04]** La formulation « `nmap` utilise le mécanisme `setcap` ou `sudo` via `core/nmap_privileges.py` » est inexacte. `core/nmap_privileges.py` gère uniquement `sudo` pour les commandes Nmap privilégiées. `setcap` est une opération administrative manuelle et externe — jamais automatique. Voir journal de révision §3.5.

Déjà géré par `core/storage_paths.py` (politique DEC-05, `RootOperationRefused`). Aucune modification nécessaire pour le packaging. L'entry point `sentinelx-netlab` s'exécute sous l'UID de l'utilisateur courant.

### 5.8. Gestion de la version

La version est actuellement une constante `VERSION = "0.1.0-dev"` dans `cli.py`. Pour l'aligner avec le packaging :

```python
# Dans cli.py — option recommandée
try:
    from importlib.metadata import version as _pkg_version
    VERSION: str = _pkg_version("sentinelx")
except Exception:
    VERSION = "0.1.0-dev"  # fallback for uninstalled development
```

Cette approche est standard et ne modifie pas la logique de `--version`.

### 5.9. Distributions Linux compatibles

Le projet nécessite Python 3.11+. Compatibilité vérifiée :

| Distribution | Python disponible | Nmap | Statut |
|---|---|---|---|
| Ubuntu 22.04 LTS | 3.10 (3.11+ via PPA/pyenv) | 7.80+ | Fonctionne avec venv 3.11 |
| Ubuntu 24.04 LTS | 3.12 natif | 7.94+ | Compatible native |
| Debian 12 (Bookworm) | 3.11 natif | 7.80+ | Compatible native |
| Kali Linux 2024+ | 3.11+ natif | 7.94+ | Compatible native |
| Arch Linux | 3.12+ rolling | Dernière | Compatible |
| Fedora 39+ | 3.12+ | Disponible | Compatible |

**Contrainte principale :** Python < 3.11 nécessite une installation via `pyenv` ou PPA. Ubuntu 22.04 est à la limite (Python 3.10 natif). La documentation doit indiquer `python3.11` ou `python3.12` explicitement.

### 5.10. Risques de régression — packaging

| Risque | Impact | Mitigation |
|---|---|---|
| Conflit de nom avec un autre package `sentinelx` sur PyPI | Faible (OSS éducatif, non publié) | Nom distinctif suffisant |
| Chemin `cli.py` non trouvé à l'import | Moyen | Tester `pip install -e .` propre |
| `pytest` retiré des deps prod casse les imports | Faible | Vérifier que `tests/` n'importe pas pytest hors dev |
| venv Python < 3.11 silencieux | Moyen | `python3.11 -m venv venv` explicite dans la doc |
| Résidu `venv/bin/sentinel` crée une confusion | Faible | Documenter les deux commandes |

---

## 6. Proposition détaillée — Sujet B : Console interactive professionnelle

### 6.1. Architecture du REPL

#### Principe central

Le REPL est un **thin shell** au-dessus du `app` Typer existant. Il ne réimplémente rien.

```
Utilisateur tape : "netlab scan --target 192.168.1.1"
                            ↓
              REPL parse l'entrée (shlex)
                            ↓
        Normalise vers : ["scan", "--target", "192.168.1.1"]
                            ↓
       app(args=[...], standalone_mode=True) → SystemExit(code)
                            ↓
          REPL intercepte SystemExit, continue la boucle
```

#### Confirmation technique

Testé sur le repo HEAD :
- `app(args=['doctor'], standalone_mode=True)` → exécute `doctor`, lève `SystemExit(0)`
- `app(args=['doctor'], standalone_mode=False)` → exécute `doctor`, retourne sans lever

Les deux modes fonctionnent. Pour le REPL, `standalone_mode=True` est **préférable** : il conserve le comportement exact des handlers existants (codes de sortie, gestion d'erreur), il suffit d'intercepter le `SystemExit`.

#### Structure du fichier REPL

```
netlab_interactive.py    # nouveau fichier — REPL complet
```

Ou alternativement, intégré dans `netlab_command.py` avec détection automatique du mode (voir §6.10).

### 6.2. Algorithme REPL `[PARTIELLEMENT CORRIGÉ v2]`

> **[CORRIGÉ — I-01]** La détection `sys.stdin.isatty()` seule est insuffisante. Utiliser `sys.stdin.isatty() and sys.stdout.isatty()`. Voir journal de révision §4.1.  
> **[CORRIGÉ — I-13]** Utiliser `display("")` (non `print()`) pour respecter la règle ZERO print().  
> **[CORRIGÉ — I-07]** Passer `prog_name="netlab"` dans l'appel à `app()`. Voir §4.7.

```python
def run_interactive() -> None:
    from core.logger import display

    _setup_history()
    _setup_completion()
    _print_banner()

    try:
        while True:
            try:
                raw_line = input(_prompt())   # readline active → arrows, history
            except EOFError:                   # Ctrl+D
                break
            except KeyboardInterrupt:          # Ctrl+C on the prompt line
                display("")                    # new line, loop resumes
                continue

            _add_to_history(raw_line)          # filter BEFORE strip (space-prefix rule)
            line = raw_line.strip()
            if not line:
                continue

            cmd, args = _parse_input(line)

            if cmd in ("exit", "quit"):
                break
            if cmd == "help":
                _handle_help(args)
                continue
            if cmd is None:                    # invalid input (shlex failed)
                continue

            _dispatch(args)                    # direct or paged (whitelist)
    finally:
        _save_history()                        # always saved, even on interrupt
```

#### `_parse_input(line)` — normalisation

```python
def _parse_input(line: str) -> tuple[str, list[str]]:
    try:
        parts = shlex.split(line)
    except ValueError:
        display("[red]Syntaxe invalide.[/red]")
        return (None, [])
    
    if not parts:
        return (None, [])
    
    # Accepte "netlab scan ..." et "scan ..." comme équivalents
    if parts[0] == "netlab":
        parts = parts[1:]
    
    if not parts:
        return (None, [])
    
    return (parts[0], parts)   # (command, full_args)
```

#### `_dispatch(args)` — délégation à l'app Typer `[REMPLACÉ v3]`

> **[REMPLACÉ — corrections finales §3]** L'implémentation complète et définitive est dans le rapport de corrections finales §3.2. Points clés : `prog_name="netlab"`, `standalone_mode=True`, `ScanInterrupted` capturée explicitement, `type(exc).__name__` uniquement (jamais `str(exc)`). Pour les commandes whitelistées, utiliser `_dispatch_with_pager()` via `console_scope + less -R`.

```python
def _dispatch_direct(args: list[str]) -> None:
    import cli as C
    from core.process_control import ScanInterrupted
    from core.logger import display

    try:
        C.app(args=args, prog_name="netlab", standalone_mode=True)
    except SystemExit:
        pass   # 0/1/2/130 absorbed — session continues, prompt returns
    except ScanInterrupted:
        display("[yellow]Commande interrompue.[/yellow]")
    except Exception as exc:
        # Never display str(exc) raw — only the exception type.
        display(f"[red]Erreur inattendue :[/red] {type(exc).__name__}")
```

> **[REMPLACÉ — I-08, final]** La branche `except KeyboardInterrupt` est inatteignable en `standalone_mode=True` : Click/Typer convertit `KeyboardInterrupt` en `SystemExit(130)` (vérifié sur Typer 0.27.2 et 0.29.4). `escape(str(exc))` est supprimé : seule `type(exc).__name__` est affichée.

**Comportement Ctrl+C et sous-processus `[REMPLACÉ v3]` :**  
Les chemins Sentinel Monitor avec prédicat `should_stop` terminent leur groupe de processus via `killpg` (`core/process_control.py`). Les chemins de scan direct (`run_process` sans prédicat, `subprocess.run` dans `udp_scan.py`, `smb_enum.py`, `passive_recon.py`, `baseline.py`) ne sont **pas couverts par `killpg`** ; le comportement réel de `sudo nmap` sous Ctrl+C n'est pas prouvé. La garantie « aucun processus orphelin » est retirée ; le critère B36 (`pgrep nmap` vide après Ctrl+C) doit être exécuté en lab après implémentation.

### 6.3. Écran d'accueil (startup screen) `[REMPLACÉ v3]`

> **[REMPLACÉ — corrections finales §2]** La spécification du bandeau est entièrement réécrite dans le rapport de corrections finales §2. Format final :
>
> ```
>   Storage Mode   : PERSISTENT
>   Storage Access : AVAILABLE
>   Data Directory : /home/user/.netlab/
> ```
>
> Résolution via `is_effective_root()`, `check_netlab_dir()`, `netlab_home()`, `inspect_path()`. Aucun `StorageMode` Sentinel dans la bannière tant que `SENTINEL-NETID-PROVISIONAL-BASELINE-01` n'est pas intégré. Règles complètes dans le rapport de corrections finales §2.2.

**Principe :** informations provenant uniquement de l'environnement local réel. Aucun état fictif. Checks non intrusifs et rapides.

#### Informations collectées au démarrage `[REMPLACÉ v3]`

```
1. VERSION          → importlib.metadata.version("sentinelx") | fallback "0.1.0-dev"
2. OS + arch        → platform.system(), platform.machine(), platform.release()
3. Niveau de privil → core/storage_paths.is_effective_root() / effective_uid()
4. Nmap disponible  → check_external_tool("nmap").present + version (jamais bloquant)
5. Netlab home      → check_netlab_dir().present (lecture seule)
6. Storage Mode     → PERSISTENT | VOLATILE — spécification §2 du rapport de corrections finales
7. Session type     → constante "INTERACTIVE"
8. Scope            → _read_config().get("lab.scope") ou "NOT SELECTED"
```

**Collecte du storage mode `[REMPLACÉ v3]` :** l'heuristique historique « `PERSISTENT` si `~/.netlab/sessions/` existe » est obsolète. La résolution définitive (`_resolve_storage_info()` : Storage Mode / Storage Access / Data Directory, lecture seule, refus root) est spécifiée dans le rapport de corrections finales §2.2.

**Collecte du niveau de privilèges :**  
```python
import os
priv = "root" if os.geteuid() == 0 else "standard user"
```

#### Maquette de l'écran d'accueil

```
╔══════════════════════════════════════════════════════╗
║           SentinelX NetLab  v0.1.0-dev               ║
║     Audit réseau pédagogique — Linux-first CLI        ║
╚══════════════════════════════════════════════════════╝

  Session type    : INTERACTIVE
  Platform        : Linux x86_64 (6.5.0-generic)
  Privileges      : standard user (uid=1000)
  Storage         : PERSISTENT (~/.netlab/)
  Nmap            : 7.94  ✓
  Scope           : NOT SELECTED

  Type 'help' or 'netlab --help' for commands.
  Type 'exit' or Ctrl+D to quit.
```

**Règles d'affichage :**
- Si Nmap absent → `[red]✗ absent — scan indisponible[/red]`
- Si storage non accessible → `VOLATILE — les données ne seront pas persistées`
- Si root → `[red]root — opérations persistantes refusées[/red]`
- Scope : `NOT SELECTED` jusqu'à ce que l'utilisateur lance un scan sur une cible
- Pas de panel d'état de sécurité, pas de déclaration "système sécurisé"

**Durée des checks :** les checks au démarrage (`check_external_tool`, `inspect_path`) sont locaux, sans réseau, et s'exécutent en < 100 ms.

### 6.4. Command history `[REMPLACÉ v3]`

> **[REMPLACÉ — corrections finales §7.2]** L'implémentation définitive est dans le rapport de corrections finales §7.2 : `cli_history_path()`, `O_NOFOLLOW`, refus root, `ensure_directory` via `storage_paths` avant sauvegarde, `UnicodeDecodeError` attrapée à la lecture, ajout à l'historique sur la ligne brute avant `strip()`, `readline.set_auto_history(False)` + filtre best-effort.

#### Implémentation

```python
import readline, os
from core.storage_paths import netlab_home

HISTORY_FILE: Path = netlab_home() / "cli_history"
HISTORY_MAX_ENTRIES: int = 500
```

```python
def _setup_history() -> None:
    readline.set_history_length(HISTORY_MAX_ENTRIES)
    if HISTORY_FILE.exists():
        try:
            readline.read_history_file(str(HISTORY_FILE))
        except OSError:
            pass   # fichier illisible → historique vide, session continue

def _save_history() -> None:
    try:
        HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
        readline.write_history_file(str(HISTORY_FILE))
        HISTORY_FILE.chmod(0o600)   # restrictif après écriture
    except OSError:
        pass   # échec silencieux — l'historique non sauvegardé n'est pas bloquant
```

#### Permissions du fichier

Le fichier `cli_history` doit avoir les permissions `0o600` (lecture/écriture pour l'utilisateur uniquement). Appliquer `chmod(0o600)` immédiatement après chaque écriture.

#### Politique de confidentialité — credentials dans l'historique

**Risque identifié :** les commandes contenant des mots de passe passés en argument (ex. hypothétique `--password secret`) seraient stockées en clair dans l'historique.

**Analyse du CLI actuel :** aucune commande V1 n'accepte de mot de passe en argument sur la ligne de commande. `creds_check` demande les credentials de manière interactive via des prompts. Ce risque est **théoriquement nul en V1** pour les commandes actuelles.

**Politique préventive :**
- Ne jamais passer de credentials sur la ligne de commande dans les futures commandes.
- Documenter explicitement dans la README du REPL que l'historique est en clair.
- Fournir une commande `clear-history` ou `history clear` si ce besoin est exprimé.
- En V2+, si des arguments sensibles sont introduits, envisager un filtre pré-stockage basé sur une liste de patterns (`--password`, `--token`).

#### Persistance inter-sessions

L'historique persiste entre les sessions via `readline.read_history_file` / `write_history_file`. Les 500 dernières entrées sont conservées.

### 6.5. Tab completion `[REMPLACÉ v3]`

> **[REMPLACÉ — corrections finales §7.3 + journal §4.6]** Le compléteur définitif combine le journal §4.6 et les précisions du rapport de corrections finales §7.3 : normalisation du préfixe `netlab`, cas `netlab <Tab>` (espace final) traité comme racine, options dérivées de l'introspection Click/Typer (`p.opts`), parsing cohérent `shlex`, délimiteurs alignés sur le commentaire.

#### Approche recommandée : `readline.set_completer`

`readline` stdlib fournit une API de complétion via `readline.set_completer(completer_fn)` et `readline.parse_and_bind("tab: complete")`. Aucune dépendance supplémentaire.

#### Données de complétion

Les commandes et sous-commandes sont extraites statiquement de l'arbre Typer :

```python
from typer.main import get_command
from cli import app

def _build_completions() -> dict[str, list[str]]:
    """Extract command tree from the Typer app — no dynamic generation."""
    cmd = get_command(app)
    completions = {}
    
    # Top-level commands
    top_cmds = list(cmd.commands.keys())
    completions[""] = top_cmds + ["netlab", "help", "exit", "quit"]
    
    # Subcommands
    for name, sub in cmd.commands.items():
        if hasattr(sub, "commands"):
            completions[name] = list(sub.commands.keys())
            for sub_name, sub_sub in sub.commands.items():
                if hasattr(sub_sub, "commands"):
                    completions[f"{name} {sub_name}"] = list(sub_sub.commands.keys())
    
    return completions
```

#### Compléteur readline

```python
_COMPLETIONS: dict[str, list[str]] = {}

def _completer(text: str, state: int) -> str | None:
    line = readline.get_line_buffer()
    parts = line.split()
    
    # Determine context
    if not parts or (len(parts) == 1 and not line.endswith(" ")):
        prefix = parts[0] if parts else ""
        candidates = [c for c in _COMPLETIONS.get("", []) if c.startswith(prefix)]
    else:
        # Normalize 'netlab scan' → lookup 'scan' subcommands
        cmd_parts = [p for p in parts if not p.startswith("-")]
        key = " ".join(cmd_parts[:2]) if len(cmd_parts) >= 2 else cmd_parts[0] if cmd_parts else ""
        candidates = _COMPLETIONS.get(key, [])
        candidates = [c for c in candidates if c.startswith(text)]
    
    return candidates[state] if state < len(candidates) else None
```

**Périmètre de la complétion :**
- Commandes top-level ✓
- Sous-commandes directes ✓ (ex. `findings list`, `sentinel start`)
- Sous-sous-commandes ✓ (ex. `sentinel whitelist add-host`)
- Préfixe `netlab` accepté ✓
- Options (`--target`, `--session`, etc.) : **non complétées en V1** — les options varient par commande et nécessitent l'introspection Click, ce qui est faisable mais alourdit l'implémentation initiale. À déférer en V1+.
- Valeurs d'arguments (IPs, session IDs) : **non complétées** — dynamiques, impossibles à compléter proprement sans accès base.

**Activation :**
```python
def _setup_completion() -> None:
    readline.set_completer(_completer)
    readline.parse_and_bind("tab: complete")
    readline.set_completer_delims(" \t\n")
```

### 6.6. Affichage des résultats longs `[REMPLACÉ v3]`

> **[REMPLACÉ — corrections finales §3]** Solution unique retenue : `console_scope` (ajout à `core/logger.py`) + `less -R` invoqué en liste d'arguments sans shell, `LESSSECURE=1`, liste blanche de commandes de consultation, TTY stdin+stdout requis, repli direct dans tous les autres cas. L'implémentation complète (`_dispatch_with_pager`, `_should_use_pager`, whitelist) est dans le rapport de corrections finales §3.2. L'option C (redirection `sys.stdout`) est écartée. Aucune décision propriétaire ouverte.

#### Solution recommandée : pager optionnel via Rich

Rich 15.0.0 (installé) supporte `Console.pager()` :

```python
from rich.console import Console
from core.logger import get_console

console = get_console()

# Exemple d'usage dans le REPL pour une commande verbose
with console.pager(styles=True):
    app(args=args, standalone_mode=True)
```

**Problème :** le pager wrapping de Rich capture toute la sortie dans un buffer avant de la pager, ce qui est problématique pour les commandes longues (Sentinel Monitor, scan réseau). Cette approche ne convient pas pour toutes les commandes.

#### Solution recommandée : délégation au pager externe `less`

```python
import os, shutil, subprocess, sys

def _run_with_pager_if_needed(args: list[str]) -> None:
    """Run command, pipe to less only if output exceeds terminal height."""
    less = shutil.which("less")
    is_tty = sys.stdout.isatty()
    
    if not less or not is_tty:
        # Pas de pager : affichage direct
        _dispatch(args)
        return
    
    # Pour les commandes 'list', 'show' (non-interactives)
    _dispatch(args)   # pour V1 : affichage direct, pager explicite uniquement
```

**Décision architecturale pour V1 :** ne pas implémenter de pagination automatique. Le pager automatique introduit une complexité disproportionnée (buffer, capture Rich, detection de longueur) pour un gain limité.

**Solution V1 retenue :** affichage direct. L'utilisateur peut utiliser `less` ou `more` en dehors du REPL pour les longues sorties. Une commande `netlab findings list ... | less` fonctionne déjà dans le mode non-interactif.

**Solution V1+ optionnelle :** ajouter une variable d'environnement `NETLAB_PAGER=less` qui active la pagination uniquement pour les commandes de type `list`/`show`, via le context manager `Console.pager(styles=True)` pour les sorties entièrement Rich.

**Comportement pipe/redirection :** `Console` Rich détecte automatiquement `is_tty`. Quand la sortie est redirigée, Rich désactive les couleurs et les styles. Pas de modification nécessaire.

### 6.7. Gestion de session `[PARTIELLEMENT CORRIGÉ v2]`

> **[CORRIGÉ — I-01]** Détecter `stdin AND stdout` TTY avant d'entrer dans le REPL.  
> **[CORRIGÉ — I-11]** `app(args=[], standalone_mode=True)` sort avec le code **2** (non 0) sur Typer 0.29.4 avec un groupe multi-commande. B20 (pipe) : `echo "x" | sentinelx-netlab` affiche l'aide et sort 2, sans exécuter la commande du pipe.  
> **[CORRIGÉ — I-13]** Toute la gestion de session utilise `display()` de `core/logger.py`, jamais `print()`.

#### Comportement précis par événement

| Événement | Comportement attendu | Implémentation |
|---|---|---|
| `exit` / `quit` | Sortie propre, sauvegarde historique | `break` dans la boucle + `_save_history()` |
| `Ctrl+D` (EOF) | Sortie propre | `EOFError` → `break` |
| `Ctrl+C` sur prompt vide | Annulation de la ligne, nouvelle invite | `KeyboardInterrupt` → `continue` |
| `Ctrl+C` pendant commande | Interrompt la commande, reprend le prompt | `KeyboardInterrupt` propagé à `_dispatch` |
| `Ctrl+C` pendant nmap | Nmap terminé proprement (process_control) | Délégué à `core/process_control.py` |
| Commande inconnue | Message d'erreur Typer, reprend le prompt | `SystemExit(2)` intercepté |
| Commande invalide (shlex) | Message d'erreur, reprend le prompt | `ValueError` → continue |
| `help` | Affiche l'aide principale | Délégué à `app(args=['--help'])` |
| `help <cmd>` | Affiche l'aide de la commande | Délégué à `app(args=[cmd, '--help'])` |
| Commande vide | Silencieux, nouvelle invite | `continue` |
| Redimensionnement terminal | Automatique (Rich et readline gèrent) | Aucune action requise |
| Terminal sans couleur | Rich détecte NO_COLOR / non-TTY | `NO_COLOR` respecté automatiquement |
| Terminal sans TTY | Pas de REPL (mode direct) | Détecté avant l'entrée dans la boucle |

#### Vérification TTY avant entrée en mode interactif `[REMPLACÉ v3]`

```python
import sys

def launch() -> None:
    """Open the REPL only on a fully interactive terminal (stdin AND stdout)."""
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        # Redirection, pipe or script: never wait for interactive input.
        from cli import app
        app()   # no-args help path — exits with code 2 (documented)
        return
    from netlab_interactive import run_interactive
    run_interactive()
```

> **[CORRIGÉ — I-01, final]** La condition historique `stdin.isatty()` seule est remplacée partout par `stdin.isatty() AND stdout.isatty()`.

#### Gestion des commandes inconnues

Typer génère une erreur et lève `SystemExit(2)` pour une commande inconnue. Le REPL l'intercepte et reprend le prompt. L'utilisateur voit le message d'erreur Typer, qui est suffisant.

### 6.8. Identité visuelle `[CORRIGÉ v2]`

> **[CORRIGÉ — I-12]** Retenir la variante avec marqueurs readline `\001`/`\002` uniquement. Voir journal de révision §4.12 pour le prompt final et la détection de couleur alignée avec `NO_COLOR`/Rich.

#### Prompt `[REMPLACÉ v3]`

> **[REMPLACÉ — I-12, final]** Variante unique retenue, avec marqueurs readline `\001`/`\002` :

```python
import os, sys

_ANSI_RED   = "\001\033[31m\002"
_ANSI_RESET = "\001\033[0m\002"
_PROMPT_NOCOLOR = "sentinelX > "

def _prompt() -> str:
    """Return the REPL prompt. 'X' is red when colors are supported."""
    if (
        os.environ.get("NO_COLOR") is not None
        or os.environ.get("TERM") in ("dumb", "")
        or not sys.stdout.isatty()
    ):
        return _PROMPT_NOCOLOR
    return f"sentinel{_ANSI_RED}X{_ANSI_RESET} > "
```

L'ancienne variante sans marqueurs readline est obsolète : elle fausse le calcul de largeur de ligne sous readline et ne doit plus être utilisée.

**Note :** les séquences ANSI dans les prompts `input()` doivent être wrappées avec `\001` / `\002` pour que readline calcule correctement la largeur :

```python
RED = "\001\033[31m\002"
RESET = "\001\033[0m\002"

def _prompt() -> str:
    if _supports_color():
        return f"sentinel{RED}X{RESET} > "
    return "sentinelX > "

def _supports_color() -> bool:
    import os, sys
    return (
        sys.stdout.isatty()
        and os.environ.get("NO_COLOR") is None
        and os.environ.get("TERM") not in ("dumb", "")
    )
```

#### Bannière

La bannière doit être sobre, sans ASCII art lourd. Un simple `Panel` Rich ou une règle horizontale :

```python
from rich.panel import Panel
from rich.rule import Rule

def _print_banner() -> None:
    console = get_console()
    console.print(Rule("[bold]SentinelX NetLab[/bold]", style="dim"))
    console.print(Panel(
        f"[dim]v{VERSION}  •  Audit réseau pédagogique  •  Linux-first CLI[/dim]",
        expand=False,
        padding=(0, 2),
    ))
```

#### Couleurs des niveaux de gravité

Les niveaux de gravité sont déjà colorés par `cli.py` via Rich. Aucune modification nécessaire.

#### Support NO_COLOR

Rich respecte `NO_COLOR` automatiquement via `Console(no_color=True)` lorsque la variable est définie. Le prompt ANSI doit aussi respecter `NO_COLOR` via `_supports_color()`.

### 6.9. Périmètre réseau (scope)

Le `NOT SELECTED` dans la bannière est une indication statique. Aucune logique n'est nécessaire pour V1. En V1+, il pourrait être mis à jour via `config set lab.scope` si cette fonctionnalité est implémentée.

### 6.10. Modes interactif et commande directe `[REMPLACÉ v3]`

#### `main()` définitif de `netlab_command.py`

```python
# netlab_command.py — entry point `sentinelx-netlab`
# ZERO business logic: routing only.

def main() -> None:
    import sys
    from cli import app

    # Mode direct : any argument runs the existing CLI unchanged.
    if len(sys.argv) > 1:
        app()   # exit codes 0/1/2/130 preserved for scripts
        return

    # REPL only on a fully interactive terminal: stdin AND stdout are TTYs.
    # Never call environment_ready() here: a missing Nmap must not block
    # startup (owner decision). The banner only warns.
    if sys.stdin.isatty() and sys.stdout.isatty():
        from netlab_interactive import run_interactive
        run_interactive()
    else:
        # Redirection, pipe or script: never wait for interactive input.
        app()   # no-args help path — exits with code 2 (documented)
```

**Mode commande directe :**

```bash
sentinelx-netlab scan --target 192.168.1.1   # exécute directement
sentinelx-netlab --help                       # affiche l'aide
```

**Mode interactif :**

```bash
sentinelx-netlab   # ouvre le REPL uniquement si stdin ET stdout sont des TTY
```

**Compatibilité avec les scripts bash :**

```bash
#!/bin/bash
sentinelx-netlab scan --target 192.168.1.1 --yes
# code de sortie préservé via SystemExit
```

**Pas de régression :** le mode commande directe appelle `app()` exactement comme avant. Les scripts existants qui utiliseraient `python3 cli.py <args>` continuent de fonctionner.

---

## 7. Fichiers concernés

### Fichiers à créer (nouveaux)

| Fichier | Rôle |
|---|---|
| `netlab_command.py` | Entry point `sentinelx-netlab` — dispatcher mode direct / interactif |
| `netlab_interactive.py` | REPL complet — boucle, prompt, historique, complétion |

### Fichiers à modifier

| Fichier | Modification |
|---|---|
| `pyproject.toml` | Ajouter entry point `sentinelx-netlab`, déplacer `pytest` en dev dep |
| `cli.py` | Ajouter `main()` function (si entry point pointe vers `cli:main`) OU ajouter `VERSION` via `importlib.metadata` |
| `core/storage_paths.py` | Ajouter helper `cli_history_path() -> Path` |

### Fichiers non modifiés (architecture préservée)

Tous les modules de `core/`, `detect/`, `recon/`, `sentinel/`, `reports/`, `cleanup/`, `knowledge/`, `scripts/`, `tests/` restent **strictement inchangés**. Le REPL n'introduit aucune modification dans le pipeline DISCOVER → DETECT → ASSESS → EXPLAIN → LEARN → REMEDIATE → VERIFY.

---

## 8. Dépendances envisagées

### Dépendances nouvelles obligatoires

**Aucune.** `readline` est disponible dans la stdlib Python standard sur toutes les distributions Linux.

### Dépendances nouvelles optionnelles (non recommandées pour V1)

| Package | Avantage | Inconvénient | Recommandation |
|---|---|---|---|
| `prompt_toolkit` | Complétion avancée, multiline, syntaxe colorée | Dépendance lourde (~50KB), absent du venv | Non — V1+ |
| `click-repl` | REPL Click/Typer natif | Peu maintenu, complexité inutile | Non |
| `cmd2` | Framework REPL complet | Incompatible avec Typer existant | Non |

**Verdict :** `readline` stdlib est suffisant pour V1. `prompt_toolkit` peut être évalué pour V2 si l'expérience utilisateur doit être enrichie.

### Dépendances système

`pipx` est nécessaire pour l'installation utilisateur. Il est disponible sur toutes les distributions Linux supportées (`sudo apt install pipx`).

---

## 9. Risques et compatibilité

### Risques de régression

| Risque | Probabilité | Impact | Mitigation |
|---|---|---|---|
| `SystemExit` non intercepté interrompt le REPL | Moyen | Faible | Test exhaustif de toutes les commandes via le REPL |
| `KeyboardInterrupt` pendant Sentinel Monitor laisse un subprocess orphelin | Faible | Moyen | Délégué à `core/process_control.py` existant — vérifier en test lab |
| `readline` indisponible (VM sans lib) | Très faible | Faible | Fallback `input()` nu sans readline activé |
| Conflit entre le `Console` Rich créé à l'import et le pager | Faible | Faible | Console singleton dans `logger.py` — pas de second Console |
| `app(args=[], standalone_mode=True)` affiche l'aide et sort 0 | Connu | Nul | `args=["--help"]` → aide, `args=[]` → aide aussi — comportement Typer normal |
| `shlex.split` sur input avec guillemets mal formés | Faible | Faible | `ValueError` intercepté avec message propre |
| Historique world-readable si chmod non appliqué | Faible | Moyen | `chmod(0o600)` immédiatement après write |
| Confusion entre `sentinelx-netlab` et `sentinel` (binaire existant) | Faible | Faible | Documenter les deux commandes dans le README |

### Compatibilité avec les tests existants

Le REPL étant un wrapper au-dessus de l'`app` Typer, **aucun test existant n'est cassé**. Les tests existants appellent `app()` via `CliRunner` de Typer, ce qui est indépendant du REPL.

### Points d'attention spécifiques

**`core/logger.py` singleton :** le `_console` est créé à l'import de `core/logger.py`. Dans le REPL, ce même singleton est utilisé pour toutes les commandes. C'est correct — aucune issue.

**`core/session_lock.py` :** certaines commandes acquièrent des verrous de session. Si l'utilisateur fait Ctrl+C pendant une commande, les verrous doivent être libérés. `process_control.py` gère la terminaison des sous-processus ; les verrous Python sont libérés via les context managers existants. À vérifier en test.

**Rich et readline coexistence :** Rich utilise ANSI sur stdout ; readline écoute sur stdin. Pas d'interférence connue. Si la console Rich écrit en cours de saisie (cas du Sentinel Monitor en mode interactif), la coexistence peut produire des artefacts visuels. Ce cas (Sentinel Monitor pendant une autre commande) n'est pas un scénario V1 — Sentinel Monitor est bloquant.

---

## 10. Stratégie de tests

### Tests unitaires

| Composant | Test |
|---|---|
| `_parse_input()` | Table de cas : entrée vide, `netlab cmd`, `cmd` bare, `exit`, commande inconnue, shlex invalide |
| `_supports_color()` | Mocking de `os.environ`, `sys.stdout.isatty()` |
| `_build_completions()` | Vérifie que toutes les commandes top-level et sous-commandes sont présentes |
| `_completer()` | Table de complétion : `"doc"` → `["doctor"]`, `"fin"` → `["findings"]`, `"findings l"` → `["list"]` |
| `_setup_history` / `_save_history` | Mocking de `readline` et `Path` — vérifie la gestion d'erreur |
| `cli_history_path()` | Vérifie le chemin relatif à `netlab_home()` |

### Tests d'intégration

| Scénario | Vérification |
|---|---|
| `sentinelx-netlab --help` | Exit 0, aide affichée |
| `sentinelx-netlab doctor` | Exit 0, tableau Rich affiché |
| `sentinelx-netlab scan --target X` | Comportement identique à `python3 -m cli scan --target X` |
| Entrée `netlab doctor` dans le REPL | Délégué correctement, prompt repris |
| Entrée `doctor` dans le REPL | Idem |
| Entrée `exit` | REPL termine proprement |
| Ctrl+D (simulation EOF) | REPL termine proprement |

### Tests négatifs

| Cas | Comportement attendu |
|---|---|
| Commande inconnue dans le REPL | Message d'erreur Typer, prompt reprend |
| Shlex invalide (`"entrée non fermée`) | Message d'erreur propre, prompt reprend |
| Historique non créable (permissions) | Log silencieux, session continue |

### Tests lab (non automatisables)

| Test | Vérification |
|---|---|
| Ctrl+C pendant `netlab scan` dans le REPL | Pas de processus nmap orphelin (`ps aux | grep nmap`) |
| `pipx install .` sur Ubuntu 24.04 propre | `sentinelx-netlab` disponible dans PATH |
| `sentinelx-netlab` sans TTY (pipe) | Mode CLI direct, pas de REPL |
| Terminal sans couleur (`TERM=dumb`) | Pas d'artefacts ANSI |
| `NO_COLOR=1 sentinelx-netlab` | Bannière et prompt sans couleur |

---

## 11. Critères d'acceptation

> **[REMPLACÉ v2]** Les critères d'acceptation ci-dessous sont remplacés par ceux du journal de révision §8, qui intègre toutes les corrections Freebuff. Les critères A1–A9 et B1–B22 initiaux sont préservés ici pour traçabilité historique mais ne doivent pas être utilisés pour l'implémentation.

### Critères historiques (traçabilité uniquement — utiliser le journal de révision §8)

### Ticket A : SENTINELX-V1-PACKAGING-INSTALLATION-01

| # | Critère | Vérifiable par |
|---|---|---|
| A1 | `pip install -e .` depuis le répertoire du projet n'échoue pas | `pip install -e . && sentinelx-netlab --version` |
| A2 | `sentinelx-netlab --help` affiche l'aide Typer de `netlab` | Sortie visuelle |
| A3 | `sentinelx-netlab doctor` s'exécute et produit les mêmes résultats que `python3 -m cli doctor` | Comparaison de sortie |
| A4 | `sentinelx-netlab scan --target X` délègue correctement à la commande scan | Comportement identique |
| A5 | La désinstallation (`pip uninstall sentinelx` ou `pipx uninstall sentinelx`) ne supprime pas `~/.netlab/` | Vérification manuelle post-désinstallation |
| A6 | `sentinelx-netlab --version` affiche la version correcte | Sortie = `0.1.0-dev` ou version du package |
| A7 | Le code de sortie est préservé (exit 1 sur erreur, exit 0 sur succès) | `echo $?` après chaque commande |
| A8 | Aucun test existant n'est cassé après l'ajout du module | `pytest` |
| A9 | `pytest` n'est plus une dépendance de production (`pip install .` sans dev n'installe pas pytest) | `pip show pytest` dans venv propre |

### Ticket B : SENTINELX-V1-INTERACTIVE-CLI-01

| # | Critère | Vérifiable par |
|---|---|---|
| B1 | `sentinelx-netlab` sans arguments ouvre le REPL si stdin est un TTY | Lancement manuel |
| B2 | Le prompt affiché est `sentinelX > ` avec X rouge sur terminal couleur | Inspection visuelle |
| B3 | Le prompt n'affiche pas de couleur si `NO_COLOR=1` | `NO_COLOR=1 sentinelx-netlab` |
| B4 | `netlab doctor` dans le REPL produit la même sortie que `sentinelx-netlab doctor` | Comparaison visuelle |
| B5 | `doctor` (sans préfixe) dans le REPL est équivalent à `netlab doctor` | Vérification fonctionnelle |
| B6 | `exit` et `quit` terminent le REPL proprement | Test manuel |
| B7 | Ctrl+D termine le REPL proprement | Test manuel |
| B8 | Ctrl+C sur le prompt reprend le prompt sans quitter | Test manuel |
| B9 | Ctrl+C pendant `netlab doctor` reprend le prompt sans crash | Test manuel |
| B10 | Tab complète les commandes top-level (`doc<Tab>` → `doctor`) | Test manuel |
| B11 | Tab complète les sous-commandes (`findings l<Tab>` → `list`) | Test manuel |
| B12 | Commande inconnue affiche un message d'erreur et reprend le prompt | `foobar<Enter>` → message, puis prompt |
| B13 | L'historique est disponible avec flèche haut/bas | Test manuel |
| B14 | L'historique persiste après relance du REPL | Relance et flèche haut |
| B15 | Le fichier `~/.netlab/cli_history` a les permissions `0o600` | `ls -la ~/.netlab/cli_history` |
| B16 | La bannière de démarrage affiche la version, l'OS, les privilèges, Nmap et le storage mode | Inspection visuelle |
| B17 | La bannière indique `NOT SELECTED` pour le scope | Inspection visuelle |
| B18 | La bannière n'affiche aucun état de sécurité fictif | Revue de code |
| B19 | `sentinelx-netlab scan --target X` (mode direct) ne passe pas par le REPL | `ps aux` ou `strace` |
| B20 | `echo "doctor" | sentinelx-netlab` s'exécute sans ouvrir le REPL | Test pipe |
| B21 | Aucun test existant n'est cassé | `pytest` |
| B22 | Ctrl+C pendant nmap ne laisse pas de processus nmap orphelin | `ps aux | grep nmap` après interruption |

---

## 12. Questions et décisions nécessitant l'arbitrage du propriétaire `[MISE À JOUR v2]`

> Les sept questions ont été répondues dans le journal de révision §5. Résumé final :

| Question | Statut final |
|---|---|
| Q1 — Module d'entrée séparé | Décision acquise — implémenter |
| Q2 — `pytest` dev dep | Décision technique appliquée — extra `dev`, CI mise à jour |
| Q3 — REPL automatique | Décision acquise — condition TTY stdin+stdout corrigée |
| Q4 — Pagination V1 | Décision acquise — **résolue** : solution unique `console_scope + less -R` (corrections finales §3) |
| Q5 — Complétion options | Décision acquise — incluse en V1 |
| Q6 — Chemin historique | Décision acquise — `~/.netlab/cli_history` via storage_paths |
| Q7 — Nmap absent | **Décision propriétaire prononcée** — REPL avec avertissement, jamais de blocage (critères B42–B44) |

**Décisions propriétaires résolues dans les corrections finales — aucune décision ouverte restante :**
- Sémantique du storage mode dans la bannière : spécifiée (corrections finales §2).
- Emplacement de `config.yaml` dans le package : `knowledge/config.yaml` (corrections finales §5).
- Approche technique du pager V1 : retenue — Option A encadrée `console_scope + less -R` (corrections finales §3). Options C et D écartées.



### Q1 — Nom du fichier de l'entry point

**Question :** L'entry point `sentinelx-netlab` doit-il pointer vers un module séparé `netlab_command.py` (comme le fait `sentinel/command.py`) ou directement vers une fonction `main()` dans `cli.py` ?

**Recommandation :** Module séparé `netlab_command.py` pour la clarté de responsabilité. Mais `cli:main` est plus direct si on veut minimiser les fichiers.

**Impact :** un seul fichier supplémentaire vs une fonction de plus dans `cli.py`.

---

### Q2 — Retrait de `pytest` des dépendances de production

**Question :** Peut-on déplacer `pytest>=8.0` de `requirements.txt` vers `[project.optional-dependencies]` dev dans `pyproject.toml` ?

**Impact :** un `pip install sentinelx` propre n'installe plus pytest. Les scripts CI qui font `pip install -e . && pytest` devront faire `pip install -e ".[dev]" && pytest`. **Risque faible mais modification de la procédure de CI.**

---

### Q3 — Mode interactif automatique vs commande explicite

**Question :** `sentinelx-netlab` sans arguments ouvre-t-il automatiquement le REPL (si stdin est TTY), ou faut-il une sous-commande explicite comme `sentinelx-netlab shell` ?

**Recommandation :** automatique si TTY — c'est l'expérience souhaitée dans la mission. La commande `sentinelx-netlab shell` est une alternative plus explicite mais moins fluide.

---

### Q4 — Pagination automatique des résultats longs

**Question :** Doit-on implémenter une pagination automatique pour les commandes `list`/`show` en V1, ou se limiter à l'affichage direct ?

**Recommandation :** affichage direct en V1. La pagination automatique est complexe et peu urgente.

---

### Q5 — Complétion des options (`--target`, `--session`, etc.)

**Question :** La complétion des options de commande est-elle dans le périmètre de V1 ?

**Recommandation :** non pour V1. La complétion des commandes et sous-commandes est suffisante. Les options sont documentées par `--help`.

---

### Q6 — Chemin de l'historique CLI

**Question :** `~/.netlab/cli_history` ou `~/.local/state/sentinelx/cli_history` (XDG_STATE_HOME) ?

**Recommandation :** `~/.netlab/cli_history` — cohérent avec l'arborescence existante de SentinelX, géré par `core/storage_paths.py`. Le chemin XDG est une alternative si on veut suivre les standards XDG, mais introduit un nouveau répertoire hors de l'arborescence `.netlab`.

---

### Q7 — Comportement de `sentinelx-netlab` si l'environnement n'est pas prêt (nmap absent)

**Question :** Si `nmap` est absent, le REPL doit-il s'ouvrir avec un avertissement, ou refuser de démarrer ?

**Recommandation :** s'ouvrir avec un avertissement visible dans la bannière. Le REPL reste utilisable pour `doctor`, `whois`, `passive-recon`, `creds`, etc. Seules les commandes réseau actives (`scan`) échoueront avec le message habituel.

---

## 13. Fonctionnalités indispensables vs différables

### Ticket A — Indispensable pour V1

- Entry point `sentinelx-netlab` dans `pyproject.toml`
- Module `netlab_command.py`
- VERSION via `importlib.metadata`

### Ticket A — Différable (V1+)

- Retrait de `pytest` des deps prod (amélioration packaging)
- Support `pipx` documenté (peut être fait en V1 doc seulement)

### Ticket B — Indispensable pour V1

- Boucle REPL avec `readline`
- Dispatch via `app(args=[], standalone_mode=True)`
- Prompt `sentinelX >` avec X rouge
- Gestion Ctrl+C et Ctrl+D
- Bannière de démarrage
- Historique de commandes
- Complétion des commandes et sous-commandes
- Normalisation du préfixe `netlab`

### Ticket B — Différable (V1+)

- Complétion des options (`--target`, etc.)
- Pagination automatique
- Commande `history clear` / `clear-history`
- Filtre credential dans l'historique (non nécessaire en V1 — aucune commande V1 n'accepte de credential en argument)
- Mise à jour dynamique du scope dans la bannière

---

## Annexe — Ticket A : SENTINELX-V1-PACKAGING-INSTALLATION-01

```
Ticket : SENTINELX-V1-PACKAGING-INSTALLATION-01
─────────────────────────────────────────────────────────────────
Objectif     : Exposer SentinelX comme commande système `sentinelx-netlab`
               installable via `pip install -e .` ou `pipx install .`
               sans modifier l'architecture ni le pipeline existants.

Périmètre    : Linux uniquement (Windows hors scope V1)
               Python 3.11+

Fichiers concernés :
  Créer   : netlab_command.py
  Modifier: pyproject.toml
  Modifier: cli.py (ajout VERSION depuis importlib.metadata)
  Modifier: core/storage_paths.py (ajout cli_history_path())

Input        : néant (entrée utilisateur via le shell système)
Output       : binaire `sentinelx-netlab` sur PATH après installation

Contraintes :
  - Aucun nouveau moteur de commandes
  - Aucun changement de pipeline DISCOVER → VERIFY
  - Aucune modification de core/risk_scorer.py, core/database.py, etc.
  - `netlab_command.py` : ZERO business logic
  - Désinstallation ne touche pas ~/.netlab/

Tests nominaux :
  pip install -e . && sentinelx-netlab --version → affiche la version
  sentinelx-netlab doctor → même sortie que python3 -m cli doctor
  sentinelx-netlab scan --target X → délégation correcte

Tests edge :
  sentinelx-netlab <commande_inconnue> → exit 2, message Typer
  python3 cli.py doctor → toujours fonctionnel (rétrocompatibilité)
  pip uninstall sentinelx → ~/.netlab/ préservé

Critères d'acceptation : A1 à A9 (§11)

README (concepts à couvrir) :
  - Entry points Python et setuptools
  - pipx vs pip install
  - Chemin des données utilisateur et désinstallation propre
  - Installation hors ligne
  - Distributions Linux supportées
```

---

## Annexe — Ticket B : SENTINELX-V1-INTERACTIVE-CLI-01

```
Ticket : SENTINELX-V1-INTERACTIVE-CLI-01
─────────────────────────────────────────────────────────────────
Objectif     : Implémenter un REPL professionnel `sentinelX >` qui ouvre
               une session interactive au lancement de `sentinelx-netlab`
               sans argument sur un terminal TTY.

Dépend de    : SENTINELX-V1-PACKAGING-INSTALLATION-01

Fichiers concernés :
  Créer   : netlab_interactive.py
  Modifier: netlab_command.py (détection TTY, dispatch mode)
  Modifier: core/storage_paths.py (cli_history_path())

Input        : entrée readline (stdin TTY)
Output       : sortie Rich via console existante

Contraintes :
  - Aucune dépendance externe nouvelle (readline stdlib uniquement)
  - Aucun second moteur de commandes : délégation intégrale à app()
  - ZERO business logic dans netlab_interactive.py
  - ZERO import sqlite3 dans netlab_interactive.py
  - ZERO print() direct — uniquement display() de core/logger.py
  - Aucun scan réseau au démarrage
  - Aucune élévation sudo automatique
  - Pas de modification de ~/.netlab/ au démarrage (sauf création de cli_history)

REPL core :
  Entrée : readline + shlex.split
  Dispatch : app(args=[...], standalone_mode=True)
  Interruption : SystemExit intercepté, KeyboardInterrupt intercepté
  Exit : exit / quit / Ctrl+D → save_history + break

Historique :
  Chemin    : ~/.netlab/cli_history (via storage_paths.cli_history_path())
  Taille max: 500 entrées
  Permissions: 0o600

Complétion :
  Niveau 1  : commandes top-level (13 commandes)
  Niveau 2  : sous-commandes directes
  Niveau 3  : sous-sous-commandes (sentinel whitelist, etc.)
  Options   : NON (différé V1+)

Bannière :
  VERSION, OS/arch, privilèges, nmap, storage mode, NOT SELECTED scope
  Checks locaux uniquement, < 100ms

Prompt : "sentinelX > " avec X en rouge ANSI si couleurs supportées
         Wrapping readline (\001...\002) pour calcul correct de la largeur

Tests nominaux :
  sentinelx-netlab → ouvre REPL, prompt visible
  netlab doctor dans REPL → sortie identique au mode direct
  doctor (sans préfixe) → idem
  Tab sur "doc" → "doctor"
  flèche haut → commande précédente

Tests edge :
  Ctrl+C sur prompt → nouvelle invite, pas de sortie
  Ctrl+C pendant scan → pas de nmap orphelin
  Ctrl+D → sortie propre
  NO_COLOR=1 → prompt et bannière sans couleur
  stdin non TTY (pipe) → mode direct, pas de REPL
  cli_history permissions → 0o600

Critères d'acceptation : B1 à B22 (§11)

README (concepts à couvrir) :
  - REPL vs CLI : architecture et différences
  - readline et l'historique de commandes sous Linux
  - Sécurité de l'historique (fichiers en clair, permissions)
  - Signal handling : SIGINT, EOF, Ctrl+C dans les sous-processus
  - Conventions NO_COLOR et TERM
  - Comment le REPL délègue à Typer sans dupliquer la logique
```

---

*Rapport produit par Kiro — Mission SENTINELX-V1-PACKAGING-AND-INTERACTIVE-CLI-RECON-01*  
*Étude uniquement — aucune implémentation effectuée — aucun fichier source modifié*
