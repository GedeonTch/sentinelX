"""
tests/test_dependencies.py — Unit tests for core/dependencies.py

Covers:
- Nominal: python + nmap + enum4linux-ng all usable
- Edge: one external tool missing
- Error: version detection fails (OSError / timeout) without crashing
- Python below 3.11 is not ready
"""

from pathlib import Path
from unittest.mock import MagicMock, patch

import core.storage_paths as storage_paths
from core.dependencies import (
    DependencyCheck,
    check_environment,
    check_external_tool,
    check_netlab_dir,
    check_python,
    check_status,
    environment_ready,
    python_version_ok,
)


def _nmap_ok() -> DependencyCheck:
    return DependencyCheck(name="nmap", present=True, version="7.94")


def _enum_ok() -> DependencyCheck:
    return DependencyCheck(name="enum4linux-ng", present=True, version="0.8.9")


def _python_ok() -> DependencyCheck:
    return DependencyCheck(name="python", present=True, version="3.12.3")


def _netlab_ok() -> DependencyCheck:
    return DependencyCheck(name=".netlab", present=True, version="/tmp/home/.netlab")


# ---------------------------------------------------------------------------
# Nominal
# ---------------------------------------------------------------------------

class TestNominalEnvironment:
    def test_check_python_reports_running_interpreter(self):
        check = check_python()
        assert check.name == "python"
        assert check.present is True
        assert check.version is not None
        assert python_version_ok(check.version) is True

    @patch("core.dependencies.check_netlab_dir")
    @patch("core.dependencies.check_external_tool")
    @patch("core.dependencies.check_python")
    def test_check_environment_returns_one_entry_per_tool(
        self,
        mock_python: MagicMock,
        mock_external: MagicMock,
        mock_netlab: MagicMock,
    ):
        mock_python.return_value = _python_ok()
        mock_external.side_effect = [_nmap_ok(), _enum_ok()]
        mock_netlab.return_value = _netlab_ok()
        checks = check_environment()
        assert [c.name for c in checks] == ["python", "nmap", "enum4linux-ng", ".netlab"]
        assert all(isinstance(c, DependencyCheck) for c in checks)
        assert environment_ready(checks) is True

    def test_environment_ready_is_not_the_primary_result_shape(self):
        checks = [_python_ok(), _nmap_ok(), _enum_ok(), _netlab_ok()]
        assert isinstance(checks, list)
        assert environment_ready(checks) is True


# ---------------------------------------------------------------------------
# Edge — one tool missing
# ---------------------------------------------------------------------------

class TestMissingTool:
    @patch("core.dependencies.shutil.which", return_value=None)
    def test_missing_nmap_does_not_raise(self, _mock_which: MagicMock):
        check = check_external_tool("nmap")
        assert check.name == "nmap"
        assert check.present is False
        assert check.version is None
        assert check_status(check) == "missing"

    def test_environment_not_ready_when_enum4linux_missing(self):
        checks = [
            _python_ok(),
            _nmap_ok(),
            DependencyCheck(name="enum4linux-ng", present=False, version=None),
        ]
        assert environment_ready(checks) is False

    @patch("core.dependencies.check_netlab_dir", return_value=_netlab_ok())
    @patch("core.dependencies.check_external_tool")
    @patch("core.dependencies.check_python", return_value=_python_ok())
    def test_check_environment_survives_one_missing_tool(
        self,
        _mock_python: MagicMock,
        mock_external: MagicMock,
        _mock_netlab: MagicMock,
    ):
        mock_external.side_effect = [
            DependencyCheck(name="nmap", present=False, version=None),
            _enum_ok(),
        ]
        checks = check_environment()
        assert checks[1].present is False
        assert environment_ready(checks) is False


# ---------------------------------------------------------------------------
# Error — version probe fails, must not crash
# ---------------------------------------------------------------------------

class TestVersionDetectionErrors:
    @patch("core.dependencies.subprocess.run", side_effect=OSError("broken pipe"))
    @patch("core.dependencies.shutil.which", return_value="/usr/bin/nmap")
    def test_oserror_on_version_keeps_present_true(
        self,
        _mock_which: MagicMock,
        _mock_run: MagicMock,
    ):
        check = check_external_tool("nmap")
        assert check.present is True
        assert check.version is None

    @patch(
        "core.dependencies.subprocess.run",
        side_effect=__import__("subprocess").TimeoutExpired(cmd="nmap", timeout=5),
    )
    @patch("core.dependencies.shutil.which", return_value="/usr/bin/nmap")
    def test_timeout_on_version_keeps_present_true(
        self,
        _mock_which: MagicMock,
        _mock_run: MagicMock,
    ):
        check = check_external_tool("nmap")
        assert check.present is True
        assert check.version is None

    @patch("core.dependencies.build_tool_env", return_value={"PATH": "/usr/bin"})
    @patch("core.dependencies.shutil.which", return_value="/usr/bin/nmap")
    def test_nmap_banner_extracts_dotted_version(self, _mock_which: MagicMock, _env: MagicMock):
        completed = MagicMock()
        completed.returncode = 0
        completed.stdout = "Nmap version 7.94 ( https://nmap.org )\nPlatform: x86_64\n"
        completed.stderr = ""
        with patch("core.dependencies.subprocess.run", return_value=completed):
            check = check_external_tool("nmap")
        assert check.present is True
        assert check.version == "7.94"

    @patch("core.dependencies.build_tool_env", return_value={"PATH": "/usr/bin"})
    @patch("core.dependencies.shutil.which", return_value="/usr/bin/nmap")
    def test_unparseable_stdout_yields_no_version(self, _mock_which: MagicMock, _env: MagicMock):
        completed = MagicMock()
        completed.returncode = 0
        completed.stdout = "not a version banner\n"
        completed.stderr = ""
        with patch("core.dependencies.subprocess.run", return_value=completed):
            check = check_external_tool("nmap")
        assert check.present is True
        assert check.version is None

    @patch("core.dependencies.build_tool_env", return_value={"PATH": "/usr/bin"})
    @patch("core.dependencies.shutil.which", return_value="/usr/bin/nmap")
    def test_nonzero_returncode_never_yields_a_version(
        self, _mock_which: MagicMock, _env: MagicMock
    ):
        completed = MagicMock()
        completed.returncode = 127
        completed.stdout = ""
        completed.stderr = "nmap: error while loading shared libraries: GLIBCXX_3.4.32 not found"
        with patch("core.dependencies.subprocess.run", return_value=completed):
            check = check_external_tool("nmap")
        assert check.present is True
        assert check.version is None

    @patch("core.dependencies.build_tool_env", return_value={"PATH": "/usr/bin"})
    @patch("core.dependencies.shutil.which", return_value="/usr/bin/nmap")
    def test_stderr_version_is_never_parsed(
        self, _mock_which: MagicMock, _env: MagicMock
    ):
        completed = MagicMock()
        completed.returncode = 0
        completed.stdout = ""
        completed.stderr = "Nmap version 7.94\n"
        with patch("core.dependencies.subprocess.run", return_value=completed):
            check = check_external_tool("nmap")
        assert check.version is None

    @patch("core.dependencies.build_tool_env", return_value={"PATH": "/usr/bin"})
    @patch("core.dependencies.shutil.which", return_value="/usr/bin/nmap")
    def test_version_probe_receives_the_controlled_environment(
        self, _mock_which: MagicMock, _env: MagicMock
    ):
        completed = MagicMock()
        completed.returncode = 0
        completed.stdout = "Nmap version 7.94\n"
        completed.stderr = ""
        with patch("core.dependencies.subprocess.run", return_value=completed) as run:
            check_external_tool("nmap")
        assert run.call_args.kwargs["env"] == {"PATH": "/usr/bin"}

    @patch("core.dependencies.build_tool_env", return_value={"PATH": "/usr/bin"})
    @patch("core.dependencies._resolve_tool_path", return_value="/opt/enum4linux-ng")
    def test_enum4linux_ng_version_from_stdout(
        self, _mock_path: MagicMock, _env: MagicMock
    ):
        completed = MagicMock()
        completed.returncode = 0
        completed.stdout = "ENUM4LINUX - next generation (v1.3.10)\n"
        completed.stderr = ""
        with patch("core.dependencies.subprocess.run", return_value=completed):
            check = check_external_tool("enum4linux-ng")
        assert check.present is True
        assert check.version == "1.3.10"

    @patch("core.dependencies.build_tool_env", return_value={"PATH": "/usr/bin"})
    @patch("core.dependencies._resolve_tool_path", return_value="/opt/enum4linux-ng")
    def test_enum4linux_ng_failure_after_startup_is_not_a_version(
        self, _mock_path: MagicMock, _env: MagicMock
    ):
        completed = MagicMock()
        completed.returncode = 1
        completed.stdout = ""
        completed.stderr = "ENUM4LINUX - next generation (v1.3.10)\nImportError: missing"
        with patch("core.dependencies.subprocess.run", return_value=completed):
            check = check_external_tool("enum4linux-ng")
        assert check.present is True
        assert check.version is None


class TestPythonVersionGate:
    def test_python_3_9_is_not_ok(self):
        assert python_version_ok("3.9.18") is False
        check = DependencyCheck(name="python", present=True, version="3.9.18")
        assert check_status(check) == "python_too_old"
        assert environment_ready([check, _nmap_ok(), _enum_ok(), _netlab_ok()]) is False

    def test_python_3_10_is_refused(self):
        for version in ("3.10.0", "3.10.22", "3.10"):
            assert python_version_ok(version) is False, version
        check = DependencyCheck(name="python", present=True, version="3.10.22")
        assert check_status(check) == "python_too_old"
        assert environment_ready([check, _nmap_ok(), _enum_ok(), _netlab_ok()]) is False

    def test_python_3_11_is_accepted(self):
        for version in ("3.11", "3.11.0", "3.11.17", "3.12.3", "3.13.1"):
            assert python_version_ok(version) is True, version
        check = DependencyCheck(name="python", present=True, version="3.11.17")
        assert check_status(check) == "ok"
        assert environment_ready([check, _nmap_ok(), _enum_ok(), _netlab_ok()]) is True

    def test_none_version_is_not_ok(self):
        assert python_version_ok(None) is False

    def test_garbage_version_is_not_ok(self):
        assert python_version_ok("abc") is False

    def test_incomplete_check_list_is_not_ready(self):
        assert environment_ready([_python_ok(), _nmap_ok()]) is False

    def test_missing_netlab_dir_is_not_ready(self):
        checks = [
            _python_ok(),
            _nmap_ok(),
            _enum_ok(),
            DependencyCheck(
                name=".netlab",
                present=False,
                version="/tmp/home/.netlab is not writable: Permission denied",
            ),
        ]
        assert environment_ready(checks) is False
        assert check_status(checks[-1]) == "failed"


# ---------------------------------------------------------------------------
# ~/.netlab/ — ticket #003b
# ---------------------------------------------------------------------------

class TestNetlabDir:
    """TOOL-01 L0: doctor is strictly read-only (no mkdir, no probe)."""

    def test_existing_directory_is_ok(self, tmp_path: Path, monkeypatch):
        monkeypatch.setattr("core.dependencies.Path.home", lambda: tmp_path)
        netlab = tmp_path / ".netlab"
        netlab.mkdir()
        check = check_netlab_dir()
        assert check.name == ".netlab"
        assert check.present is True
        assert check.version is not None
        assert str(netlab) in check.version
        assert not (netlab / "sessions").exists()

    def test_missing_directory_is_not_created(self, tmp_path: Path, monkeypatch):
        monkeypatch.setattr("core.dependencies.Path.home", lambda: tmp_path)
        netlab = tmp_path / ".netlab"
        assert not netlab.exists()
        check = check_netlab_dir()
        assert check.present is True
        assert not netlab.exists()
        assert "absent" in (check.version or "")

    def test_no_probe_file_is_ever_written(self, tmp_path: Path, monkeypatch):
        monkeypatch.setattr("core.dependencies.Path.home", lambda: tmp_path)
        netlab = tmp_path / ".netlab"
        netlab.mkdir()
        before = set(netlab.iterdir())
        check_netlab_dir()
        assert set(netlab.iterdir()) == before

    def test_foreign_owned_directory_is_explicit_failure(self, tmp_path: Path, monkeypatch):
        monkeypatch.setattr("core.dependencies.Path.home", lambda: tmp_path)
        netlab = tmp_path / ".netlab"
        netlab.mkdir()

        real = storage_paths.inspect_path

        def fake_inspect(path):
            state = real(path)
            if state.path == netlab and state.exists:
                return storage_paths.StoragePathState(
                    state.path, True, False, True, False, 0, 0, state.mode, state.problems,
                )
            return state

        monkeypatch.setattr(storage_paths, "inspect_path", fake_inspect)
        monkeypatch.setattr(storage_paths, "effective_uid", lambda: 1000)
        check = check_netlab_dir()
        assert check.present is False
        assert "propriétaire" in (check.version or "")

    def test_symlinked_directory_is_explicit_failure(self, tmp_path: Path, monkeypatch):
        monkeypatch.setattr("core.dependencies.Path.home", lambda: tmp_path)
        real = tmp_path / "elsewhere"
        real.mkdir()
        (tmp_path / ".netlab").symlink_to(real)

        check = check_netlab_dir()
        assert check.present is False
        assert "répertoire sûr" in (check.version or "")

