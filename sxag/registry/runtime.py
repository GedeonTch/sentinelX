#!/usr/bin/env python3
"""sxag/registry/runtime.py — Lot 3 : separation code / donnees runtime (A1-3).

Le code, le schema et les tests restent dans le depot. Les donnees runtime
(`registry.toml`, `events.jsonl`, `registry.lock`) vivent hors de l'arbre suivi,
sous `~/.local/share/sxag` par defaut.

Ordre de resolution de la racine runtime :
1. `SXAG_RUNTIME_DIR` — chemin absolu explicite ;
2. `$XDG_DATA_HOME/sxag` ;
3. `~/.local/share/sxag`.

Refus : chemin relatif, composant `..`, octet nul, lien symbolique, fichier a la
place d'un repertoire, proprietaire different. Aucune dependance hors
bibliotheque standard. Python 3.11+.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from .canonical import BlockedError

RUNTIME_DIR_ENV = "SXAG_RUNTIME_DIR"
XDG_DATA_HOME_ENV = "XDG_DATA_HOME"
RUNTIME_DIR_NAME = "sxag"
CATALOG_FILENAME = "registry.toml"
JOURNAL_FILENAME = "events.jsonl"
LOCK_FILENAME = "registry.lock"
DIR_MODE = 0o700
FILE_MODE = 0o600


def _validated(path: Path, label: str) -> Path:
    """Refuse un chemin relatif, traversant ou contenant un octet nul."""
    if not path.is_absolute():
        raise BlockedError("%s doit etre un chemin absolu: %r" % (label, str(path)))
    if any(part == ".." for part in path.parts):
        raise BlockedError("%s refuse un composant '..': %r" % (label, str(path)))
    if "\x00" in str(path):
        raise BlockedError("%s contient un octet nul" % label)
    return path


def runtime_root(environ: dict[str, str] | None = None) -> Path:
    """Retourne la racine runtime des donnees, sans la creer."""
    env = dict(os.environ) if environ is None else dict(environ)
    explicit = str(env.get(RUNTIME_DIR_ENV, "")).strip()
    if explicit:
        root = _validated(Path(explicit).expanduser(), RUNTIME_DIR_ENV)
    else:
        xdg = str(env.get(XDG_DATA_HOME_ENV, "")).strip()
        home = str(env.get("HOME", "")).strip() or str(Path.home())
        base = Path(xdg).expanduser() if xdg else Path(home) / ".local" / "share"
        root = _validated(base / RUNTIME_DIR_NAME, "racine runtime")
    if root.resolve() != root:
        raise BlockedError("racine runtime traversant un lien symbolique: %s" % root)
    return root


def _create_private_tree(root: Path) -> None:
    """Cree les niveaux manquants un par un, chacun en 0700 des sa creation.

    Sous un `umask` restrictif (par exemple 0777), `mkdir(parents=True)` cree des
    repertoires sans droit d'acces et l'ecriture suivante echoue. Chaque niveau
    nouvellement cree recoit donc son mode explicitement, avant le suivant.
    Un niveau existant n'est jamais modifie ici.
    """
    missing: list[Path] = []
    cursor = root
    while True:
        if cursor.is_symlink() or cursor.exists():
            break
        missing.append(cursor)
        if cursor.parent == cursor:
            break
        cursor = cursor.parent
    for path in reversed(missing):
        path.mkdir(mode=DIR_MODE, exist_ok=True)
        os.chmod(path, DIR_MODE)


def ensure_runtime_dir(root: Path) -> Path:
    """Cree la racine runtime (0700) en refusant les liens symboliques."""
    root = _validated(Path(root), "racine runtime")
    if root.is_symlink():
        raise BlockedError("racine runtime est un lien symbolique: %s" % root)
    if root.exists() and not root.is_dir():
        raise BlockedError("racine runtime existe mais n'est pas un repertoire: %s" % root)
    if root.exists() and root.stat().st_uid != os.getuid():
        raise BlockedError("racine runtime appartient a un autre utilisateur: %s" % root)
    _create_private_tree(root)
    if root.is_symlink() or not root.is_dir():
        raise BlockedError("racine runtime invalide apres creation: %s" % root)
    # Mode applique explicitement : un `umask` restrictif ne doit pas le reduire.
    os.chmod(root, DIR_MODE)
    if root.stat().st_uid != os.getuid():
        raise BlockedError("racine runtime appartient a un autre utilisateur: %s" % root)
    if root.resolve() != root:
        raise BlockedError("racine runtime resolue differemment (lien symbolique): %s" % root)
    return root


def open_private(path: Path, flags: int) -> int:
    """Ouvre un fichier runtime en imposant le mode 0600 apres creation."""
    no_follow = getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(str(path), flags | no_follow, FILE_MODE)
    try:
        os.fchmod(fd, FILE_MODE)
    except OSError:
        os.close(fd)
        raise
    return fd


@dataclass(frozen=True)
class RuntimePaths:
    """Chemins autorises des donnees runtime, tous sous `root`."""

    root: Path

    @property
    def journal_path(self) -> Path:
        return self.root / JOURNAL_FILENAME

    @property
    def catalog_path(self) -> Path:
        return self.root / CATALOG_FILENAME

    @property
    def lock_path(self) -> Path:
        return self.root / LOCK_FILENAME

    def allowed_paths(self) -> list[Path]:
        return [self.journal_path, self.catalog_path, self.lock_path]

    def ensure(self) -> "RuntimePaths":
        ensure_runtime_dir(self.root)
        return self

    def as_report(self) -> dict:
        return {
            "runtime_root": str(self.root),
            "journal": str(self.journal_path),
            "catalog": str(self.catalog_path),
            "lock": str(self.lock_path),
        }


def runtime_paths(root: Path | None = None, environ: dict[str, str] | None = None) -> RuntimePaths:
    """Construit les chemins runtime, sans creer de repertoire."""
    base = Path(root) if root is not None else runtime_root(environ)
    base = _validated(base, "racine runtime")
    paths = RuntimePaths(root=base)
    for path in paths.allowed_paths():
        if path.parent != base:
            raise BlockedError("chemin runtime hors de la racine: %s" % path)
    return paths
