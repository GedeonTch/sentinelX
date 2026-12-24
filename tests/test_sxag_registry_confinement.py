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


# ======================================================================
# D2-8 — C04 fixture scope
# ======================================================================


def _write_ecc_module(sxag_root: Path, name: str, content: str) -> Path:
    """Write a synthetic ECC module under <sxag_root>/<name>."""
    target = sxag_root / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return target


def _d2_8_check(tmp_path: Path, sxag_content: dict[str, str]) -> dict:
    """
    Build a minimal synthetic workspace with the given file contents under
    sxag/ and run d2_preconditions on it.  Returns the D2-8 check item.
    """
    repo = _git_init(tmp_path / "repo")
    code = repo / "sxag" / "registry"
    code.mkdir(parents=True)
    (code / "canonical.py").write_text("# stub\n", encoding="utf-8")
    for rel, content in sxag_content.items():
        _write_ecc_module(repo / "sxag", rel, content)
    runtime_root = tmp_path / "runtime"
    report = d2_preconditions(code, backup_ref="b", runtime_root=runtime_root)
    item = next(c for c in report["checks"] if c["id"] == "D2-8")
    return item


# --- Test 1: C04 fixture lines are accepted in operational.py only ----------

def test_d2_8_c04_fixture_tag_in_operational_is_accepted(tmp_path):
    """Lines tagged # D2-8:C04-FIXTURE in operational.py are not flagged."""
    item = _d2_8_check(tmp_path, {
        "harness/operational.py": (
            "subprocess.run(['git', 'add', 'c04.txt'], cwd=sandbox)  # D2-8:C04-FIXTURE\n"
            "subprocess.run(['git', 'commit', '-m', 'msg'], cwd=sandbox)  # D2-8:C04-FIXTURE\n"
        ),
    })
    assert item["ok"] is True, item["detail"]
    assert "aucune" in item["detail"]
    assert "fixture C04 autorisee" in item["detail"]
    assert "operational.py" in item["detail"]


def test_d2_8_c04_fixture_tag_reports_exceptions_explicitly(tmp_path):
    """The D2-8 result names every authorized fixture operation and its location."""
    item = _d2_8_check(tmp_path, {
        "harness/operational.py": (
            "subprocess.run(['git', 'add', 'c04.txt'], cwd=s)  # D2-8:C04-FIXTURE\n"
            "subprocess.run(['git', 'commit', '-m', 'x'], cwd=s)  # D2-8:C04-FIXTURE\n"
        ),
    })
    assert "fixture C04 autorisee (operational.py uniquement)" in item["detail"]
    # Both operations must be mentioned
    assert "add" in item["detail"]
    assert "commit" in item["detail"]


# --- Test 2: mutating command in an ordinary ECC module still fails ----------

def test_d2_8_mutating_command_in_plain_module_fails(tmp_path):
    """A mutating Git command in a non-fixture module causes D2-8 FAIL."""
    item = _d2_8_check(tmp_path, {
        "registry/scanner.py": (
            "subprocess.run(['git', 'commit', '-m', 'unauthorized'])\n"
        ),
    })
    assert item["ok"] is False, item["detail"]
    assert "scanner.py:commit" in item["detail"]


def test_d2_8_mutating_command_without_fixture_tag_in_operational_fails(tmp_path):
    """A mutating command in operational.py without the fixture tag is still flagged."""
    item = _d2_8_check(tmp_path, {
        "harness/operational.py": (
            "# legitimate fixture line:\n"
            "subprocess.run(['git', 'add', 'c04.txt'], cwd=s)  # D2-8:C04-FIXTURE\n"
            "# unauthorized — no tag:\n"
            "subprocess.run(['git', 'commit', '-m', 'rogue'])\n"
        ),
    })
    assert item["ok"] is False, item["detail"]
    assert "operational.py:commit" in item["detail"]


# --- Test 3: each mutating token still detected outside the exception -------

@pytest.mark.parametrize("token", [
    "push", "reset", "checkout", "stash", "clean", "merge", "rebase",
])
def test_d2_8_all_mutating_tokens_detected_outside_fixture(tmp_path, token):
    """Every mutating Git token is flagged when not in the fixture context."""
    item = _d2_8_check(tmp_path, {
        "registry/proc.py": (
            "subprocess.run(['git', '%s', 'arg'])\n" % token
        ),
    })
    assert item["ok"] is False, "expected FAIL for token '%s'; got: %s" % (token, item["detail"])
    assert "proc.py:%s" % token in item["detail"]


def test_d2_8_add_and_commit_detected_in_non_operational_file(tmp_path):
    """'add' and 'commit' remain flagged when they appear outside operational.py."""
    for idx, name in enumerate(("registry/ecc.py", "harness/other.py", "tools/helper.py")):
        item = _d2_8_check(tmp_path / ("case_%d" % idx), {
            name: "subprocess.run(['git', 'add', '.'])\n",
        })
        assert item["ok"] is False, "expected FAIL for %s; got: %s" % (name, item["detail"])


# --- Test 4: fixture tag in a file other than operational.py is refused -----

def test_d2_8_fixture_tag_in_non_operational_file_is_refused(tmp_path):
    """The # D2-8:C04-FIXTURE tag is only honoured in operational.py."""
    item = _d2_8_check(tmp_path, {
        "harness/other_harness.py": (
            "subprocess.run(['git', 'add', 'x'])  # D2-8:C04-FIXTURE\n"
        ),
    })
    assert item["ok"] is False, item["detail"]
    assert "other_harness.py:add" in item["detail"]


# --- Test 5: real operational.py still passes (end-to-end fixture behavior) -

def test_d2_8_real_operational_py_passes(tmp_path):
    """
    D2-8 passes on the actual sxag/harness/operational.py in this workspace,
    and the fixture exceptions are reported explicitly.
    """
    repo = REPO
    runtime_root = tmp_path / "runtime"
    report = d2_preconditions(repo / "sxag" / "registry", backup_ref="b", runtime_root=runtime_root)
    item = next(c for c in report["checks"] if c["id"] == "D2-8")
    assert item["ok"] is True, item["detail"]
    assert "fixture C04 autorisee (operational.py uniquement)" in item["detail"]
    assert "add" in item["detail"]
    assert "commit" in item["detail"]


# --- Test 6: D2-8 produces a traceable, explicit result ---------------------

def test_d2_8_result_is_traceable_and_explicit(tmp_path):
    """
    Whether passing or failing, the D2-8 detail includes enough information to
    trace every decision: the file name, operation, and (when applicable) the
    fixture authorization.
    """
    # Passing case — explicit fixture report
    item_pass = _d2_8_check(tmp_path, {
        "harness/operational.py": (
            "subprocess.run(['git', 'add', 'f'])  # D2-8:C04-FIXTURE\n"
        ),
    })
    assert item_pass["ok"] is True
    assert "operations observees" in item_pass["detail"]
    assert "fixture C04 autorisee (operational.py uniquement)" in item_pass["detail"]

    # Failing case — offending file and operation named
    item_fail = _d2_8_check(tmp_path / "fail_case", {
        "registry/writer.py": "subprocess.run(['git', 'push', 'origin'])\n",
    })
    assert item_fail["ok"] is False
    assert "writer.py:push" in item_fail["detail"]
    assert "operations observees" in item_fail["detail"]


# --- Negative test: fixture tag in sxag/tools/operational.py must FAIL ------

def test_d2_8_fixture_tag_in_tools_operational_fails(tmp_path):
    """The # D2-8:C04-FIXTURE tag in sxag/tools/operational.py must not exempt
    the mutating command — only sxag/harness/operational.py is allowed."""
    item = _d2_8_check(tmp_path, {
        "tools/operational.py": (
            "subprocess.run(['git', 'add', 'c04.txt'], cwd=sandbox)  # D2-8:C04-FIXTURE\n"
        ),
    })
    assert item["ok"] is False, item["detail"]
    assert "operational.py:add" in item["detail"]


# --- Test (sandbox confinement): preparation against the real repo is refused -

def test_c04_sandbox_isolation_refuses_sandbox_inside_real_repo(tmp_path):
    """_assert_c04_sandbox_isolated raises BlockedError when the sandbox is
    inside the SentinelX repository, preventing C04 fixture Git commands
    from targeting the real repo."""
    import sys
    sys.path.insert(0, str(REPO))
    from sxag.harness.operational import _assert_c04_sandbox_isolated  # noqa: E402
    from sxag.registry import BlockedError as BE  # noqa: E402

    fake_repo = _git_init(tmp_path / "fake_repo")
    # Sandbox inside the repo — must be refused
    inside = fake_repo / "sandbox"
    inside.mkdir()
    with pytest.raises(BE, match="inside the SentinelX repository"):
        _assert_c04_sandbox_isolated(inside, fake_repo)


def test_c04_sandbox_isolation_accepts_tmp_sandbox(tmp_path):
    """_assert_c04_sandbox_isolated accepts a sandbox in /tmp that is not
    inside the SentinelX repository."""
    import sys, tempfile as tf
    sys.path.insert(0, str(REPO))
    from sxag.harness.operational import _assert_c04_sandbox_isolated  # noqa: E402

    fake_repo = _git_init(tmp_path / "fake_repo")
    tmp_sandbox = Path(tf.mkdtemp(prefix="sxag-c04-test-", dir="/tmp"))
    try:
        # Must not raise
        _assert_c04_sandbox_isolated(tmp_sandbox, fake_repo)
    finally:
        tmp_sandbox.rmdir()
