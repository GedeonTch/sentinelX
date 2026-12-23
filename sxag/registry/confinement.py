#!/usr/bin/env python3
"""sxag/registry/confinement.py — Lot 3 : controles D2 avant ecriture Registry.

C8 §8.2 exige huit points prouves avant toute ecriture des quatre categories
(implementation, Registry, manifest, preuve persistante). Ce module fournit un
controle automatise et non bloquant pour le code et les tests ; il ne leve pas
la reserve D2 et ne remplace pas la validation proprietaire.

D2-3 applique la decision proprietaire `OWNER/2026-12-10/D2` (Option A) et le
complement A1-3 : la presence d'un depot Git parent n'est pas un echec. Le
critere verifie est l'absence de pouvoir de capture par defaut :
- les donnees runtime effectivement selectionnees ne sont pas suivies ;
- leur chemin est explicitement exclu du suivi par defaut ;
- une simulation `git add -n` (non destructive) confirme le refus ;
- l'etat Git des depots concernes ne change pas pendant le controle.

D2-3 controle deux cibles : la racine runtime effective (resolution
`SXAG_RUNTIME_DIR`, puis `$XDG_DATA_HOME/sxag`, puis `~/.local/share/sxag`) et le
repertoire du code. Un chemin runtime capturable par un depot ancetre, sans
exclusion effective, rend `ready` faux.

Aucune valeur de chemin n'est codee en dur : tous les controles sont testables
avec des repertoires temporaires et des depots Git de test.
Aucune dependance hors bibliotheque standard. Python 3.11+.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from . import runtime
from .canonical import BlockedError

MUTATING_GIT = ("add", "commit", "push", "reset", "checkout", "stash", "clean", "merge", "rebase")


def _git(repo: Path, *args: str) -> tuple[int, str]:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
        text=True,
    )
    return proc.returncode, proc.stdout.strip()


def _check(checks: list, identifier: str, label: str, ok: bool | None, detail: str) -> None:
    checks.append({"id": identifier, "label": label, "ok": ok, "detail": detail})


def _resolved(path: Path) -> Path:
    """Chemin absolu, liens symboliques des ancetres existants resolus."""
    return Path(os.path.realpath(str(path)))


def containing_repositories(path: Path) -> list[Path]:
    """Depots Git dont l'arbre contient `path`, le plus proche d'abord.

    `path` lui-meme est inclus : une racine runtime placee a la racine d'un
    depot est dans l'arbre de ce depot.
    """
    found: list[Path] = []
    cursor = _resolved(Path(path))
    while True:
        if (cursor / ".git").exists():
            found.append(cursor)
        if cursor.parent == cursor:
            break
        cursor = cursor.parent
    return found


def parent_repositories(repo_root: Path) -> list[Path]:
    """Depots Git ancetres stricts de `repo_root`, hors `repo_root` lui-meme."""
    resolved = _resolved(Path(repo_root))
    return [repo for repo in containing_repositories(resolved) if repo != resolved]


def capture_evidence(parent: Path, target: Path) -> dict:
    """Mesure, sans rien modifier, le pouvoir de capture `parent` -> `target`."""
    rel = os.path.relpath(str(target), str(parent))
    rc_ignore, out_ignore = _git(parent, "check-ignore", "-v", "--", rel)
    rc_tracked, out_tracked = _git(parent, "ls-files", "--", rel)
    if not out_tracked.split() and os.sep in rel:
        # Un depot imbrique n'apparait dans l'index parent que par son gitlink :
        # le premier segment suffit alors a prouver la capture du sous-arbre.
        rc_top, out_top = _git(parent, "ls-files", "--", rel.split(os.sep)[0])
        if rc_top == 0 and out_top:
            tracked_rc, out_tracked = rc_top, out_top
    _, status_before = _git(parent, "status", "--porcelain", "--", rel)
    rc_add, out_add = _git(parent, "add", "-n", "--", rel)
    _, status_after = _git(parent, "status", "--porcelain", "--", rel)

    tracked = [line for line in out_tracked.splitlines() if line.strip()]
    explicitly_ignored = rc_ignore == 0 and bool(out_ignore)
    lowered = out_add.lower()
    refusal = rc_add != 0 or "ignor" in lowered
    unchanged = status_before == status_after == ""
    capture = bool(tracked) or not explicitly_ignored or not refusal or not unchanged
    return {
        "parent": str(parent),
        "relative_path": rel,
        "ignored": explicitly_ignored,
        "ignore_source": out_ignore if rc_ignore == 0 else None,
        "tracked_entries": tracked,
        "add_dry_run_rc": rc_add,
        "add_dry_run_refused": refusal,
        "add_dry_run_output": out_add,
        "status_unchanged": unchanged,
        "status": status_after,
        "capture_by_default": capture,
    }


def _d2_3_pairs(
    source_root: Path, repo_root: Path | None, runtime_root: Path | None
) -> list[tuple[str, Path, Path]]:
    """Couples (origine, depot, cible) a controler pour D2-3."""
    pairs: list[tuple[str, Path, Path]] = []
    if repo_root is not None:
        workspace = _resolved(Path(source_root))
        for repo in parent_repositories(repo_root):
            pairs.append(("workspace", repo, workspace))
    if runtime_root is not None:
        runtime_target = _resolved(Path(runtime_root))
        for repo in containing_repositories(runtime_target):
            pairs.append(("runtime", repo, runtime_target))
    seen: set[tuple[str, str]] = set()
    unique: list[tuple[str, Path, Path]] = []
    for label, repo, target in pairs:
        key = (str(repo), str(target))
        if key in seen:
            continue
        seen.add(key)
        unique.append((label, repo, target))
    return unique


def d2_3_report(
    source_root: Path,
    repo_root: Path | None,
    *,
    runtime_root: Path | None = None,
) -> tuple[bool, str]:
    """Evalue D2-3 sur le code et sur la racine runtime effective."""
    if repo_root is None and runtime_root is None:
        return False, "racine Git et racine runtime introuvables: D2-3 non evaluable"
    pairs = _d2_3_pairs(source_root, repo_root, runtime_root)
    if not pairs:
        return True, "aucun depot Git parent: code et runtime hors de tout arbre suivi"
    evidence = [
        dict(capture_evidence(repo, target), origin=label, target=str(target))
        for label, repo, target in pairs
    ]
    captured = [item for item in evidence if item["capture_by_default"]]
    if captured:
        describes = []
        for item in captured:
            reasons = []
            if not item["ignored"]:
                reasons.append("chemin non exclu du suivi par defaut")
            if item["tracked_entries"]:
                reasons.append("entrees suivies: %s" % item["tracked_entries"])
            if not item["add_dry_run_refused"]:
                reasons.append("git add -n accepte (rc=%d)" % item["add_dry_run_rc"])
            if not item["status_unchanged"]:
                reasons.append("git status a change")
            describes.append(
                "%s %s -> %s (%s)"
                % (
                    item["origin"],
                    item["parent"],
                    item["target"],
                    ", ".join(reasons) or "capture possible",
                )
            )
        return False, "depot ancetre avec pouvoir de capture: %s" % "; ".join(describes)
    details = []
    for item in evidence:
        details.append(
            "%s: exclu=%s source=%s suivis=%d add-n-rc=%d refus=%s status-inchange=%s"
            % (
                item["origin"],
                item["ignored"],
                item["ignore_source"],
                len(item["tracked_entries"]),
                item["add_dry_run_rc"],
                item["add_dry_run_refused"],
                item["status_unchanged"],
            )
        )
    return True, "aucune capture par defaut — " + " | ".join(details)


def d2_preconditions(
    root: Path,
    *,
    backup_ref: str | None = None,
    runtime_root: Path | None = None,
    environ: dict[str, str] | None = None,
) -> dict:
    """Evalue les huit points D2.

    `root` est le repertoire du code Registry dans le depot. Les donnees runtime
    sont resolues hors de l'arbre suivi (voir `runtime.py`). `ok` vaut True
    (prouve), False (defaut) ou None (a fournir manuellement). `ready` n'est vrai
    que si les huit points sont prouves. Aucun repertoire n'est cree.
    """
    root = Path(root)
    checks: list[dict] = []

    # 1. Racine Git exacte.
    rc, top = _git(root, "rev-parse", "--show-toplevel")
    repo_root = Path(top).resolve() if rc == 0 else None
    _check(
        checks,
        "D2-1",
        "racine Git exacte du workspace",
        rc == 0 and repo_root is not None and root.resolve().is_relative_to(repo_root),
        "git rev-parse --show-toplevel = %s" % top if rc == 0 else "racine Git introuvable",
    )

    # 2. Emplacement physique, liens resolus.
    _check(
        checks,
        "D2-2",
        "chemin physique resolu du code (liens symboliques)",
        root.resolve() == root.absolute() and not root.is_symlink(),
        "chemin code = %s | resolu = %s" % (root, root.resolve()),
    )

    # Resolution du chemin runtime effectif (aucune creation).
    try:
        paths = runtime.runtime_paths(root=runtime_root, environ=environ)
        resolution_error = None
    except BlockedError as exc:
        paths = None
        resolution_error = str(exc)

    # 3. Depots ancetres sans pouvoir de capture par defaut, code et runtime.
    try:
        ok_3, detail_3 = d2_3_report(
            root,
            repo_root,
            runtime_root=paths.root if paths is not None else None,
        )
    except OSError as exc:  # pragma: no cover - defense
        ok_3, detail_3 = False, "controle impossible: %s" % exc
    _check(checks, "D2-3", "depots ancetres sans capture par defaut", ok_3, detail_3)

    # 4-5. Donnees runtime hors arbre suivi, chemins enumeres.
    if paths is None:
        _check(checks, "D2-4", "separation du code et des donnees runtime", False,
               "racine runtime invalide: %s" % resolution_error)
        _check(checks, "D2-5", "chemins runtime autorises enumeres", False,
               "chemins non resolubles")
    else:
        resolved_root = paths.root.resolve()
        separated = repo_root is None or not resolved_root.is_relative_to(repo_root)
        _check(
            checks,
            "D2-4",
            "separation du code et des donnees runtime",
            resolved_root.is_absolute() and separated,
            "racine runtime = %s | hors arbre suivi %s = %s"
            % (resolved_root, repo_root, separated),
        )
        allowed = paths.allowed_paths()
        enumerated = all(path.parent == paths.root for path in allowed)
        _check(
            checks,
            "D2-5",
            "chemins runtime autorises enumeres",
            separated and enumerated,
            "chemins = %s" % [str(path) for path in allowed],
        )

    # 6. Sauvegarde prealable : reference fournie par le proprietaire.
    _check(
        checks,
        "D2-6",
        "sauvegarde prealable referencee",
        True if (isinstance(backup_ref, str) and backup_ref.strip()) else None,
        "backup_ref = %s" % (backup_ref or "A FOURNIR PAR LE PROPRIETAIRE"),
    )

    # 7. Ajout selectif : aucun usage de `git add -A`.
    source = repo_root if repo_root is not None else root.parent
    offenders = []
    for path in Path(source).rglob("*.py"):
        if any(part in {"venv", ".git", "__pycache__"} for part in path.parts):
            continue
        # Le controleur contient lui-meme les motifs recherches : ne pas s'auto-signaler.
        if path.name == "confinement.py":
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if "git add -A" in text or "git add --all" in text or "git add ." in text:
            offenders.append(str(path))
    _check(
        checks,
        "D2-7",
        "ajout selectif des fichiers (aucun git add -A)",
        not offenders,
        "fichiers fautifs = %s" % (offenders or "aucun"),
    )

    # 8. Absence d'operation Git mutatrice dans les procedures ECC.
    ecc_modules = list((Path(source) / "sxag").rglob("*.py"))
    mutating = []
    fixture_exceptions: list[str] = []
    _c04_exact = Path("sxag") / "harness" / "operational.py"
    for path in ecc_modules:
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        try:
            rel_path = path.relative_to(source)
        except ValueError:
            rel_path = None
        is_c04_fixture = rel_path == _c04_exact
        for lineno, line in enumerate(text.splitlines(), start=1):
            for token in MUTATING_GIT:
                if '"git", "%s"' % token in line or "'git', '%s'" % token in line:
                    if "# D2-8:C04-FIXTURE" in line and is_c04_fixture:
                        fixture_exceptions.append("%s:%d:%s" % (path.name, lineno, token))
                    else:
                        mutating.append("%s:%s" % (path.name, token))
    detail_parts = ["operations observees = %s" % (mutating or "aucune")]
    if fixture_exceptions:
        detail_parts.append(
            "fixture C04 autorisee (operational.py uniquement) = %s" % fixture_exceptions
        )
    _check(
        checks,
        "D2-8",
        "aucune operation Git mutatrice dans les procedures ECC",
        not mutating,
        " | ".join(detail_parts),
    )

    ready = all(item["ok"] is True for item in checks)
    return {
        "root": str(root),
        "runtime_root": str(paths.root) if paths is not None else None,
        "ready": ready,
        "checks": checks,
        "note": "controle automatise ; ne leve pas la reserve D2 properties owner",
    }


def require_d2_ready(
    root: Path,
    *,
    backup_ref: str | None = None,
    runtime_root: Path | None = None,
    environ: dict[str, str] | None = None,
) -> dict:
    """Leve `BlockedError` si un point D2 n'est pas prouve."""
    report = d2_preconditions(
        root, backup_ref=backup_ref, runtime_root=runtime_root, environ=environ
    )
    if not report["ready"]:
        failed = [item["id"] for item in report["checks"] if item["ok"] is not True]
        raise BlockedError("conditions D2 non prouvees: %s" % failed)
    return report
