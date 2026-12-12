"""tests/test_sxag_registry_confinement.py — Lot 3 : controle D2-3 (decision proprietaire).

Le contrat verifie est `OWNER/2026-12-10/D2` (Option A) : un depot Git parent
est accepte s'il n'a pas de pouvoir de capture par defaut. Les scenarios
utilisent des depots Git temporaires ; aucun chemin reel n'est code en dur.
"""

import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from sxag.registry.confinement import (  # noqa: E402
    containing_repositories,
    d2_preconditions,
    parent_repositories,
)


def _git_init(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(["git", "init", "-q", str(path)], capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        pytest.skip("git init indisponible: %s" % proc.stderr)
    return path


def _workspace(tmp_path, *, excluded: bool):
    """Depot parent `outer` + workspace imbrique `outer/sentinelX`."""
    outer = _git_init(tmp_path / "outer")
    workspace = outer / "sentinelX"
    code = workspace / "sxag" / "registry"
    code.mkdir(parents=True)
    (code / "canonical.py").write_text("# module de test\n", encoding="utf-8")
    _git_init(workspace)
    if excluded:
        exclude = outer / ".git" / "info" / "exclude"
        text = exclude.read_text(encoding="utf-8") if exclude.exists() else ""
        exclude.write_text(text.rstrip("\n") + "\nsentinelX/\n", encoding="utf-8")
    return outer, workspace, code


def _deepest(repo: Path) -> Path:
    found = parent_repositories(repo)
    return found[0]


# --------------------------------------------------------- parent accepte
def test_parent_repository_with_exclusion_is_accepted(tmp_path):
    outer, workspace, code = _workspace(tmp_path, excluded=True)
    report = d2_preconditions(
        code, backup_ref="backup/verifie", runtime_root=tmp_path / "runtime"
    )
    check = report["checks"][2]
    assert check["id"] == "D2-3"
    assert check["ok"] is True, check["detail"]
    assert "exclu=True" in check["detail"]
    assert "refus=True" in check["detail"]
    assert report["ready"] is True


def test_exclusion_of_the_workspace_path_is_detected(tmp_path):
    outer, workspace, code = _workspace(tmp_path, excluded=True)
    assert parent_repositories(workspace) == [outer]


def test_absence_of_parent_repository_is_accepted(tmp_path):
    solo = _git_init(tmp_path / "solo")
    code = solo / "sxag" / "registry"
    code.mkdir(parents=True)
    report = d2_preconditions(code, backup_ref="b", runtime_root=tmp_path / "runtime")
    check = report["checks"][2]
    assert check["ok"] is True
    assert "aucun depot Git parent" in check["detail"]


# ------------------------------------------------------- parent refuse
def test_parent_repository_without_exclusion_is_rejected(tmp_path):
    outer, workspace, code = _workspace(tmp_path, excluded=False)
    report = d2_preconditions(code, backup_ref="b", runtime_root=tmp_path / "runtime")
    check = report["checks"][2]
    assert check["ok"] is False
    assert "pouvoir de capture" in check["detail"]
    assert "non exclu du suivi par defaut" in check["detail"]
    assert report["ready"] is False


def test_parent_repository_tracking_the_workspace_is_rejected(tmp_path):
    outer, workspace, code = _workspace(tmp_path, excluded=False)
    # Un depot imbrique avec un commit peut etre capte par le parent (gitlink).
    subprocess.run(
        ["git", "-C", str(workspace), "-c", "user.email=t@example.invalid",
         "-c", "user.name=test", "commit", "-q", "--allow-empty", "-m", "init"],
        capture_output=True, text=True, check=False,
    )
    subprocess.run(
        ["git", "-C", str(outer), "add", "-f", "sentinelX"],
        capture_output=True, text=True, check=False,
    )
    tracked = subprocess.run(
        ["git", "-C", str(outer), "ls-files", "--", "sentinelX"],
        capture_output=True, text=True, check=False,
    ).stdout
    assert tracked.strip(), "le test doit capturer un fichier du workspace"
    report = d2_preconditions(code, backup_ref="b", runtime_root=tmp_path / "runtime")
    check = report["checks"][2]
    assert check["ok"] is False
    assert "entrees suivies" in check["detail"]


# ------------------------------------------------- non destructive
def test_control_does_not_modify_the_parent_repository(tmp_path):
    outer, workspace, code = _workspace(tmp_path, excluded=True)
    exclude = outer / ".git" / "info" / "exclude"
    before_exclude = exclude.read_bytes()
    before_status = subprocess.run(
        ["git", "-C", str(outer), "status", "--porcelain"],
        capture_output=True, text=True, check=False,
    ).stdout
    index_path = outer / ".git" / "index"
    before_index = index_path.read_bytes() if index_path.exists() else None

    d2_preconditions(code, backup_ref="b", runtime_root=tmp_path / "runtime")

    assert exclude.read_bytes() == before_exclude
    after_index = index_path.read_bytes() if index_path.exists() else None
    assert after_index == before_index
    after_status = subprocess.run(
        ["git", "-C", str(outer), "status", "--porcelain"],
        capture_output=True, text=True, check=False,
    ).stdout
    assert after_status == before_status


def test_control_does_not_create_the_runtime_directory(tmp_path):
    outer, workspace, code = _workspace(tmp_path, excluded=True)
    runtime_root = tmp_path / "runtime"
    d2_preconditions(code, backup_ref="b", runtime_root=runtime_root)
    assert not runtime_root.exists()


# --------------------------------------------------- separation code / donnees
def test_runtime_root_inside_the_repository_is_rejected(tmp_path):
    outer, workspace, code = _workspace(tmp_path, excluded=True)
    report = d2_preconditions(
        code, backup_ref="b", runtime_root=workspace / "runtime"
    )
    assert report["checks"][3]["ok"] is False
    assert report["checks"][4]["ok"] is False
    assert report["ready"] is False


def test_runtime_root_outside_the_repository_is_accepted(tmp_path):
    outer, workspace, code = _workspace(tmp_path, excluded=True)
    report = d2_preconditions(code, backup_ref="b", runtime_root=tmp_path / "data")
    assert report["checks"][3]["ok"] is True
    assert report["checks"][4]["ok"] is True


# ------------------------------------------- D2-3 sur le runtime effectif
def test_containing_repositories_includes_the_repository_root(tmp_path):
    outer = _git_init(tmp_path / "outer")
    assert containing_repositories(outer) == [outer]
    assert containing_repositories(outer / "data" / "sxag") == [outer]


def test_capturable_runtime_path_is_rejected(tmp_path):
    """Cas de l'environnement actuel : runtime sous le depot parent, non exclu."""
    outer, workspace, code = _workspace(tmp_path, excluded=True)
    runtime_root = outer / "data" / "sxag"
    report = d2_preconditions(code, backup_ref="b", runtime_root=runtime_root)
    check = report["checks"][2]
    assert check["ok"] is False
    assert "runtime" in check["detail"]
    assert "non exclu du suivi par defaut" in check["detail"]
    assert report["ready"] is False


def test_excluded_runtime_path_is_accepted(tmp_path):
    outer, workspace, code = _workspace(tmp_path, excluded=True)
    exclude = outer / ".git" / "info" / "exclude"
    exclude.write_text(
        exclude.read_text(encoding="utf-8").rstrip("\n") + "\ndata/\n", encoding="utf-8"
    )
    report = d2_preconditions(code, backup_ref="b", runtime_root=outer / "data" / "sxag")
    assert report["checks"][2]["ok"] is True, report["checks"][2]["detail"]
    assert report["ready"] is True


def test_runtime_path_outside_every_repository_is_accepted(tmp_path):
    outer, workspace, code = _workspace(tmp_path, excluded=True)
    runtime_root = tmp_path / "external-runtime"
    report = d2_preconditions(code, backup_ref="b", runtime_root=runtime_root)
    check = report["checks"][2]
    assert check["ok"] is True, check["detail"]
    assert "runtime" not in check["detail"]


def test_effective_runtime_path_comes_from_the_environment(tmp_path):
    outer, workspace, code = _workspace(tmp_path, excluded=True)
    runtime_root = outer / "data" / "sxag"
    report = d2_preconditions(
        code, backup_ref="b", environ={"SXAG_RUNTIME_DIR": str(runtime_root)}
    )
    assert report["runtime_root"] == str(runtime_root)
    assert report["checks"][2]["ok"] is False
    assert report["ready"] is False


def test_runtime_control_does_not_create_or_modify_anything(tmp_path):
    outer, workspace, code = _workspace(tmp_path, excluded=False)
    runtime_root = outer / "data" / "sxag"
    exclude = outer / ".git" / "info" / "exclude"
    before_exclude = exclude.read_bytes()
    before_status = subprocess.run(
        ["git", "-C", str(outer), "status", "--porcelain"],
        capture_output=True, text=True, check=False,
    ).stdout

    d2_preconditions(code, backup_ref="b", runtime_root=runtime_root)

    assert not runtime_root.exists()
    assert exclude.read_bytes() == before_exclude
    after_status = subprocess.run(
        ["git", "-C", str(outer), "status", "--porcelain"],
        capture_output=True, text=True, check=False,
    ).stdout
    assert after_status == before_status
