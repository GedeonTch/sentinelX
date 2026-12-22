"""
tests/test_dependencies.py — Unit tests for core/dependencies.py

Covers:
- Nominal: python + nmap usable; environment_ready aggregation
- Edge: one external tool missing; D-06 (enum4linux-ng absent => SMB INDISPONIBLE only)
- Error: version detection fails (OSError / timeout / rc != 0) without crashing
- Doctor: per-function statuses (DISPONIBLE / LIMITÉ / INDISPONIBLE / INDÉTERMINÉ)
- Doctor: Nmap --help option parsing (slash groups, rc=0, stdout only)
- Python below 3.11 is not ready
"""

from pathlib import Path
from unittest.mock import MagicMock, patch

import core.storage_paths as storage_paths
from core.dependencies import (
    DependencyCheck,
    Enum4linuxNgCommand,
    FunctionCheck,
    check_environment,
    check_external_tool,
    check_functions,
    check_netlab_dir,
    check_python,
    check_status,
    environment_ready,
    parse_help_options,
    probe_help_options,
    python_version_ok,
    resolve_enum4linux_ng,
    _resolve_tool_path,
)
from core.dependencies import (
    FUNCTION_STATUS_DISPONIBLE,
    FUNCTION_STATUS_INDETERMINE,
    FUNCTION_STATUS_INDISPONIBLE,
    FUNCTION_STATUS_LIMITE,
)


def _enum_command() -> Enum4linuxNgCommand:
    return Enum4linuxNgCommand(executable="/opt/enum4linux-ng/venv/bin/python",
                               leading_args=("/opt/enum4linux-ng/enum4linux-ng",),
                               source="override")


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
        assert [c.name for c in checks] == ["python", "nmap", ".netlab"]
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

    def test_environment_ready_without_enum4linux_missing(self):
        """TOOL-01 L2 / D-06: without enum4linux-ng the global environment is
        still ready as long as Nmap is present and not broken."""
        checks = [
            _python_ok(),
            _nmap_ok(),
            _netlab_ok(),
        ]
        assert environment_ready(checks) is True

    @patch("core.dependencies.check_netlab_dir", return_value=_netlab_ok())
    @patch("core.dependencies.check_external_tool")
    @patch("core.dependencies.check_python", return_value=_python_ok())
    def test_smb_enum_is_indisponible_when_enum4linux_missing(
        self, _mock_python: MagicMock, mock_external: MagicMock, _mock_netlab: MagicMock
    ):
        """TOOL-01 L2 / D-06: SMB is INDISPONIBLE when enum4linux-ng is absent,
        without blocking the rest of the environment."""
        mock_external.side_effect = [
            _nmap_ok(),
            DependencyCheck(name="enum4linux-ng", present=False, version=None),
            DependencyCheck(name="arp", present=True, version=None),
            DependencyCheck(name="ip", present=True, version=None),
        ]
        functions = check_functions()
        smb = [f for f in functions if f.name == "smb_enum"]
        assert len(smb) == 1
        assert smb[0].status == FUNCTION_STATUS_INDISPONIBLE
        assert "indisponible" in smb[0].reason.lower()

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
        assert check.probe_returncode is None
        assert check.version_error is not None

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
        assert check.probe_timed_out is True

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
        assert check.probe_returncode == 0
        assert check.version_error is None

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
        assert check.probe_returncode == 0
        assert check.version_error is not None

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
        assert check.probe_returncode == 127
        assert check.version_error is not None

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
    @patch("core.dependencies.resolve_enum4linux_ng", return_value=_enum_command())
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
        assert check.probe_returncode == 0

    @patch("core.dependencies.build_tool_env", return_value={"PATH": "/usr/bin"})
    @patch("core.dependencies.resolve_enum4linux_ng", return_value=_enum_command())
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
        assert check.probe_returncode == 1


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
# TOOL-01 L2 (Doctor) — per-function diagnostics, help option parsing, D-06
# ---------------------------------------------------------------------------

class TestFunctionChecks:
    def test_check_functions_returns_coherent_function_statuses(self):
        functions = check_functions()
        names = [f.name for f in functions]
        for expected in (
            "nmap",
            "smb_enum",
            "scapy_arp",
            "default_creds",
            "dns_enum",
            "passive_recon",
            "persistence",
        ):
            assert expected in names
        for f in functions:
            assert f.status in (
                FUNCTION_STATUS_DISPONIBLE,
                FUNCTION_STATUS_LIMITE,
                FUNCTION_STATUS_INDISPONIBLE,
                FUNCTION_STATUS_INDETERMINE,
            )
            assert isinstance(f.reason, str)
            assert isinstance(f.details, tuple)

    @patch("core.dependencies.check_external_tool")
    def test_check_functions_nmap_absent_is_indisponible(self, mock_external: MagicMock):
        mock_external.side_effect = [
            DependencyCheck(name="nmap", present=False, version=None),
            DependencyCheck(name="enum4linux-ng", present=False, version=None),
            DependencyCheck(name="arp", present=True, version=None),
            DependencyCheck(name="ip", present=True, version=None),
        ]
        functions = check_functions()
        nmap = [f for f in functions if f.name == "nmap"][0]
        assert nmap.status == FUNCTION_STATUS_INDISPONIBLE

    @patch("core.dependencies.check_external_tool")
    def test_check_functions_nmap_broken_is_indisponible(self, mock_external: MagicMock):
        mock_external.side_effect = [
            DependencyCheck(
                name="nmap",
                present=True,
                version=None,
                probe_returncode=1,
                version_error="GLIBCXX_3.4.32 not found",
            ),
            DependencyCheck(name="enum4linux-ng", present=False, version=None),
            DependencyCheck(name="arp", present=True, version=None),
            DependencyCheck(name="ip", present=True, version=None),
        ]
        functions = check_functions()
        nmap = [f for f in functions if f.name == "nmap"][0]
        assert nmap.status == FUNCTION_STATUS_INDISPONIBLE

    @patch("core.dependencies.check_netlab_dir", return_value=_netlab_ok())
    @patch("core.dependencies.check_external_tool")
    @patch("core.dependencies.privilege_snapshot")
    @patch("core.dependencies.probe_help_options", return_value=({"-sV", "-sU", "-O"}, MagicMock(returncode=0)))
    @patch("core.dependencies._resolve_tool_path", return_value="/usr/bin/nmap")
    def test_check_functions_nmap_available_reports_capability_hints(
        self,
        mock_resolve: MagicMock,
        mock_probe: MagicMock,
        mock_priv: MagicMock,
        mock_external: MagicMock,
        mock_netlab: MagicMock,
    ):
        from core.platform_runtime import CapabilitySnapshot

        # T19: every hint is reported, and a file capability on the binary is
        # never promoted to an effective capability of this process.
        mock_priv.return_value = CapabilitySnapshot(
            platform="linux",
            uids=(1000, 1000, 1000, 1000),
            uid=1000,
            effective_uid=1000,
            cap_eff=0,
            cap_prm=0,
            cap_bnd=int("a80425fb", 16),
            cap_inh=0,
            cap_amb=0,
            no_new_privs=1,
            ping_group_range=(1, 0),
            nmap_file_capabilities=True,
        )
        mock_external.side_effect = [
            DependencyCheck(name="nmap", present=True, version="7.94", probe_returncode=0),
            DependencyCheck(name="enum4linux-ng", present=False, version=None),
            DependencyCheck(name="arp", present=True, version=None),
            DependencyCheck(name="ip", present=True, version=None),
        ]
        functions = check_functions()
        nmap = [f for f in functions if f.name == "nmap"][0]
        assert nmap.status == FUNCTION_STATUS_DISPONIBLE
        details = dict(
            detail.split("=", 1) for detail in nmap.details if "=" in detail
        )
        assert details["file_capabilities"] == "True"
        assert details["cap_eff"] == "0"  # not inferred from the file capability
        assert details["cap_bnd"] == str(int("a80425fb", 16))
        assert details["cap_inh"] == "0"
        assert details["cap_amb"] == "0"
        assert details["no_new_privs"] == "1"
        assert any(d.startswith("options=") for d in nmap.details)

    @patch("core.dependencies.check_netlab_dir", return_value=_netlab_ok())
    @patch("core.dependencies.check_external_tool")
    @patch("core.dependencies.importlib.import_module")
    def test_check_functions_scapy_importable_is_disponible(
        self, mock_import: MagicMock, mock_external: MagicMock, mock_netlab: MagicMock
    ):
        mock_external.side_effect = [
            DependencyCheck(name="nmap", present=True, version="7.94", probe_returncode=0),
            DependencyCheck(name="enum4linux-ng", present=False, version=None),
            DependencyCheck(name="arp", present=True, version=None),
            DependencyCheck(name="ip", present=True, version=None),
        ]
        mock_import.return_value = MagicMock()
        functions = check_functions()
        assert (
            [f for f in functions if f.name == "scapy_arp"][0].status
            == FUNCTION_STATUS_DISPONIBLE
        )

    @patch("core.dependencies.check_netlab_dir", return_value=_netlab_ok())
    @patch("core.dependencies.check_external_tool")
    @patch("core.dependencies.importlib.import_module")
    def test_check_functions_scapy_absent_is_indisponible(
        self, mock_import: MagicMock, mock_external: MagicMock, mock_netlab: MagicMock
    ):
        mock_external.side_effect = [
            DependencyCheck(name="nmap", present=True, version="7.94", probe_returncode=0),
            DependencyCheck(name="enum4linux-ng", present=False, version=None),
            DependencyCheck(name="arp", present=True, version=None),
            DependencyCheck(name="ip", present=True, version=None),
        ]

        def _import_side_effect(name):
            if str(name).startswith("scapy"):
                raise ModuleNotFoundError(f"No module named {name!r}")
            return MagicMock()

        mock_import.side_effect = _import_side_effect
        functions = check_functions()
        assert (
            [f for f in functions if f.name == "scapy_arp"][0].status
            == FUNCTION_STATUS_INDISPONIBLE
        )

    @patch("core.dependencies.check_netlab_dir", return_value=_netlab_ok())
    @patch("core.dependencies.check_external_tool")
    @patch("core.dependencies.importlib.import_module")
    def test_check_functions_dns_module_absent_is_indisponible(
        self, mock_import: MagicMock, mock_external: MagicMock, mock_netlab: MagicMock
    ):
        mock_external.side_effect = [
            DependencyCheck(name="nmap", present=True, version="7.94", probe_returncode=0),
            DependencyCheck(name="enum4linux-ng", present=False, version=None),
            DependencyCheck(name="arp", present=True, version=None),
            DependencyCheck(name="ip", present=True, version=None),
        ]

        def _import_side_effect(name):
            if name == "dns":
                raise ModuleNotFoundError(f"No module named {name!r}")
            return MagicMock()

        mock_import.side_effect = _import_side_effect
        functions = check_functions()
        assert (
            [f for f in functions if f.name == "dns_enum"][0].status
            == FUNCTION_STATUS_INDISPONIBLE
        )

    @patch("core.dependencies.check_netlab_dir", return_value=_netlab_ok())
    @patch("core.dependencies.check_external_tool")
    @patch("core.dependencies.importlib.import_module")
    def test_check_functions_default_creds_absent_is_indisponible(
        self, mock_import: MagicMock, mock_external: MagicMock, mock_netlab: MagicMock
    ):
        mock_external.side_effect = [
            DependencyCheck(name="nmap", present=True, version="7.94", probe_returncode=0),
            DependencyCheck(name="enum4linux-ng", present=False, version=None),
            DependencyCheck(name="arp", present=True, version=None),
            DependencyCheck(name="ip", present=True, version=None),
        ]

        def _import_side_effect(name):
            if name == "paramiko":
                raise ModuleNotFoundError(f"No module named {name!r}")
            return MagicMock()

        mock_import.side_effect = _import_side_effect
        functions = check_functions()
        assert (
            [f for f in functions if f.name == "default_creds"][0].status
            == FUNCTION_STATUS_INDISPONIBLE
        )

    @patch("core.dependencies.check_external_tool")
    def test_check_functions_passive_recon_indisponible_without_arp_or_ip(
        self, mock_external: MagicMock
    ):
        mock_external.side_effect = [
            DependencyCheck(name="nmap", present=True, version="7.94", probe_returncode=0),
            DependencyCheck(name="enum4linux-ng", present=False, version=None),
            DependencyCheck(name="arp", present=False, version=None),
            DependencyCheck(name="ip", present=False, version=None),
        ]
        functions = check_functions()
        assert (
            [f for f in functions if f.name == "passive_recon"][0].status
            == FUNCTION_STATUS_INDISPONIBLE
        )

    @patch("core.dependencies.check_netlab_dir", return_value=_netlab_ok())
    @patch("core.dependencies.check_external_tool")
    def test_check_functions_persistence_available_when_storage_inspectable(
        self, mock_external: MagicMock, mock_netlab: MagicMock
    ):
        mock_external.side_effect = [
            DependencyCheck(name="nmap", present=True, version="7.94", probe_returncode=0),
            DependencyCheck(name="enum4linux-ng", present=False, version=None),
            DependencyCheck(name="arp", present=True, version=None),
            DependencyCheck(name="ip", present=True, version=None),
        ]
        functions = check_functions()
        assert (
            [f for f in functions if f.name == "persistence"][0].status
            == FUNCTION_STATUS_DISPONIBLE
        )

    @patch("core.dependencies.sys")
    def test_check_functions_windows_reports_deferred_statuses(self, mock_sys: MagicMock):
        mock_sys.platform = "win32"
        functions = check_functions()
        by_name = {f.name: f for f in functions}
        assert by_name["nmap"].status == FUNCTION_STATUS_INDISPONIBLE
        assert by_name["smb_enum"].status == FUNCTION_STATUS_INDISPONIBLE
        assert by_name["scapy_arp"].status == FUNCTION_STATUS_INDETERMINE
        assert by_name["default_creds"].status == FUNCTION_STATUS_INDETERMINE
        assert by_name["dns_enum"].status == FUNCTION_STATUS_INDETERMINE
        assert by_name["passive_recon"].status == FUNCTION_STATUS_INDETERMINE
        assert by_name["persistence"].status == FUNCTION_STATUS_INDISPONIBLE


class TestHelpOptionParsing:
    def test_parse_help_options_splits_slash_groups(self):
        options = parse_help_options("-sS/sT/sA/sW/sM -sV -O -oX -p -sn -A -sT -sU")
        assert options == {
            "-sS", "-sT", "-sA", "-sW", "-sM",
            "-sV", "-O", "-oX", "-p", "-sn", "-A", "-sU",
        }

    def test_parse_help_options_ignores_non_options_and_help(self):
        assert parse_help_options("") == set()
        assert parse_help_options("--help") == set()
        assert parse_help_options("Usage: nmap [-sS] ...") == set()

    def test_parse_help_options_handles_nmap_output_groups(self):
        options = parse_help_options(
            "-sS/sT/sA/sW/sM -sV -O -oN -oX -p -sn -A -sU -sW -sM -sA -sS"
        )
        assert options == {
            "-sS", "-sT", "-sA", "-sW", "-sM",
            "-sV", "-O", "-oN", "-oX", "-p", "-sn", "-A", "-sU", "-sW",
        }

    def test_parse_help_options_reports_absent_options(self):
        assert parse_help_options("-sS -sV") == {"-sS", "-sV"}
        assert parse_help_options("") == set()

    def test_probe_help_options_requires_rc0_and_parses_stdout(self):
        probe = MagicMock()
        probe.returncode = 0
        probe.timed_out = False
        probe.stdout = "-sS/sT/sA/sW/sM -sV -O -sn"
        probe.stderr = ""
        with patch("core.dependencies._probe_version", return_value=probe) as mock_probe:
            options, result = probe_help_options("nmap", ["--help"])
        mock_probe.assert_called_once()
        assert options == {"-sS", "-sT", "-sA", "-sW", "-sM", "-sV", "-O", "-sn"}
        assert result is probe

    def test_probe_help_options_timeout_yields_no_options(self):
        probe = MagicMock()
        probe.returncode = None
        probe.timed_out = True
        probe.stdout = ""
        probe.stderr = ""
        with patch("core.dependencies._probe_version", return_value=probe):
            options, result = probe_help_options("nmap", [])
        assert options is None
        assert result is probe


class TestEnvironmentReadyBroken:
    @patch("core.dependencies.check_netlab_dir", return_value=_netlab_ok())
    @patch("core.dependencies.check_external_tool")
    @patch("core.dependencies.check_python", return_value=_python_ok())
    def test_environment_not_ready_when_nmap_broken(
        self, _mock_python: MagicMock, mock_external: MagicMock, _mock_netlab: MagicMock
    ):
        mock_external.return_value = DependencyCheck(
            name="nmap",
            present=True,
            version=None,
            probe_returncode=1,
            version_error="GLIBCXX_3.4.32 not found",
        )
        checks = check_environment()
        assert environment_ready(checks) is False
        assert check_status(checks[1]) == "broken"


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



# ---------------------------------------------------------------------------
# TOOL-01 — Portabilité enum4linux-ng : aucun chemin personnel codé en dur
# ---------------------------------------------------------------------------

class TestEnum4linuxNgResolution:
    """The single resolver shared by `netlab doctor` and detect/smb_enum.py."""

    def test_path_installation_is_found_with_shutil_which(self, monkeypatch):
        """A pipx/venv wrapper entrypoint on PATH is the resolved command."""
        monkeypatch.delenv("ENUM4LINUX_NG_PYTHON", raising=False)
        monkeypatch.delenv("ENUM4LINUX_NG_SCRIPT", raising=False)
        monkeypatch.setattr(
            "core.dependencies.shutil.which",
            lambda name: "/home/user/.local/bin/enum4linux-ng" if name == "enum4linux-ng" else None,
        )
        command = resolve_enum4linux_ng()
        assert command is not None
        assert command.executable == "/home/user/.local/bin/enum4linux-ng"
        assert command.leading_args == ()
        assert command.source == "path"
        assert command.argv == ("/home/user/.local/bin/enum4linux-ng",)

    def test_custom_installation_uses_explicit_overrides(self, tmp_path: Path, monkeypatch):
        """ENUM4LINUX_NG_PYTHON + ENUM4LINUX_NG_SCRIPT remain explicit overrides."""
        interpreter = tmp_path / "venv" / "bin" / "python"
        interpreter.parent.mkdir(parents=True)
        interpreter.write_text("#!/bin/sh\n")
        interpreter.chmod(0o755)
        script = tmp_path / "enum4linux-ng"
        script.write_text("# enum4linux-ng\n")

        monkeypatch.setenv("ENUM4LINUX_NG_PYTHON", str(interpreter))
        monkeypatch.setenv("ENUM4LINUX_NG_SCRIPT", str(script))
        monkeypatch.setattr(
            "core.dependencies.shutil.which",
            lambda name: "/usr/bin/enum4linux-ng",
        )

        command = resolve_enum4linux_ng()
        assert command is not None
        assert command.source == "override"
        assert command.executable == str(interpreter)
        assert command.leading_args == (str(script),)
        assert command.argv == (str(interpreter), str(script))

    def test_partial_override_is_unusable_and_not_silently_ignored(self, monkeypatch):
        """A half-configured override never falls back to an unexpected binary."""
        monkeypatch.setenv("ENUM4LINUX_NG_PYTHON", "/usr/bin/python3")
        monkeypatch.delenv("ENUM4LINUX_NG_SCRIPT", raising=False)
        monkeypatch.setattr(
            "core.dependencies.shutil.which",
            lambda name: "/usr/bin/enum4linux-ng",
        )
        assert resolve_enum4linux_ng() is None

    def test_missing_override_paths_are_unusable(self, tmp_path: Path, monkeypatch):
        monkeypatch.setenv("ENUM4LINUX_NG_PYTHON", str(tmp_path / "absent-python"))
        monkeypatch.setenv("ENUM4LINUX_NG_SCRIPT", str(tmp_path / "absent-script"))
        assert resolve_enum4linux_ng() is None

    def test_absent_tool_is_reported_absent(self, monkeypatch):
        monkeypatch.delenv("ENUM4LINUX_NG_PYTHON", raising=False)
        monkeypatch.delenv("ENUM4LINUX_NG_SCRIPT", raising=False)
        monkeypatch.setattr("core.dependencies.shutil.which", lambda name: None)
        assert resolve_enum4linux_ng() is None
        check = check_external_tool("enum4linux-ng")
        assert check.present is False

    def test_no_personal_path_is_hardcoded_in_the_module(self):
        """Regression guard: the module must not embed a personal home path."""
        source = Path(__file__).resolve().parents[1] / "core" / "dependencies.py"
        text = source.read_text(encoding="utf-8")
        assert "/home/anonymous" not in text
        assert "/home/" not in text.replace("/home/user", "")


class TestEnum4linuxNgSharedResolver:
    """doctor and the SMB scanner must resolve the tool identically."""

    def test_doctor_and_scanner_use_the_same_resolver(self, monkeypatch):
        monkeypatch.delenv("ENUM4LINUX_NG_PYTHON", raising=False)
        monkeypatch.delenv("ENUM4LINUX_NG_SCRIPT", raising=False)
        monkeypatch.setattr(
            "core.dependencies.shutil.which",
            lambda name: "/opt/bin/enum4linux-ng" if name == "enum4linux-ng" else None,
        )
        import detect.smb_enum as smb_enum

        doctor_path = _resolve_tool_path("enum4linux-ng")
        scanner_command = smb_enum._enum4linux_command()
        assert doctor_path == "/opt/bin/enum4linux-ng"
        assert scanner_command is not None
        assert scanner_command.executable == doctor_path
        assert smb_enum.resolve_enum4linux_ng is resolve_enum4linux_ng

    def test_doctor_status_does_not_depend_on_nmap_or_global_readiness(self, monkeypatch):
        """D-06: an absent enum4linux-ng keeps SMB INDISPONIBLE only."""
        monkeypatch.setattr(
            "core.dependencies.check_external_tool",
            lambda name: DependencyCheck(name=name, present=False),
        )
        monkeypatch.setattr("core.dependencies.resolve_enum4linux_ng", lambda: None)
        functions = check_functions()
        smb = next(item for item in functions if item.name == "smb_enum")
        assert smb.status == FUNCTION_STATUS_INDISPONIBLE
