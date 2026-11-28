"""Local subprocess tests for process_control L1 adapter; never invoke Nmap/network."""
from __future__ import annotations

import sys
import time
from unittest.mock import patch

import pytest

import core.process_control as control


PYTHON = sys.executable


def test_run_process_raw_success():
    result = control.run_process_raw(
        [PYTHON, "-c", "print('ok')"], 3
    )
    assert result.returncode == 0
    assert result.stdout.strip() == "ok"
    assert result.timed_out is False
    assert result.cancelled is False
    assert result.launch_error is None
    assert result.duration >= 0


def test_run_process_raw_nonzero_exit():
    result = control.run_process_raw(
        [PYTHON, "-c", "import sys; print('bad'); sys.exit(7)"], 3
    )
    assert result.returncode == 7
    assert result.stdout.strip() == "bad"
    assert result.timed_out is False
    assert result.launch_error is None


def test_run_process_raw_timeout_is_structured():
    result = control.run_process_raw(
        [PYTHON, "-c", "import time; time.sleep(2)"], 0.1
    )
    assert result.returncode is None
    assert result.timed_out is True
    assert result.cancelled is False
    assert result.launch_error is None


def test_run_process_raw_missing_executable_is_structured():
    result = control.run_process_raw(["/path/that/does/not/exist"], 1)
    assert result.returncode is None
    assert result.timed_out is False
    assert result.launch_error == "FileNotFoundError"


def test_run_process_raw_passes_environment():
    result = control.run_process_raw(
        [PYTHON, "-c", "import os; print(os.environ['L1_CANARY'])"], 3,
        env={"PATH": "/usr/bin:/bin", "L1_CANARY": "works"},
    )
    assert result.returncode == 0
    assert result.stdout.strip() == "works"


def test_run_process_raw_reuses_run_process(monkeypatch):
    completed = __import__("subprocess").CompletedProcess(
        ["tool"], 0, "stdout", "password=secret"
    )
    run = __import__("unittest.mock", fromlist=["Mock"]).Mock(return_value=completed)
    monkeypatch.setattr(control, "run_process", run)
    result = control.run_process_raw(["tool"], 2)
    run.assert_called_once_with(["tool"], 2, None, env=None)
    assert result.stdout == "stdout"
    assert "secret" not in result.stderr_redacted


def test_run_process_raw_propagates_scan_interrupted(monkeypatch):
    def interrupt(*args, **kwargs):
        raise control.ScanInterrupted("requested")
    monkeypatch.setattr(control, "run_process", interrupt)
    with pytest.raises(control.ScanInterrupted, match="requested"):
        control.run_process_raw(["tool"], 2, should_stop=lambda: True)


def test_run_process_legacy_no_predicate_preserves_call_shape():
    completed = __import__("subprocess").CompletedProcess(["tool"], 0, "", "")
    with patch("core.process_control.subprocess.run", return_value=completed) as run:
        assert control.run_process(["tool"], 2) is completed
    run.assert_called_once_with(["tool"], capture_output=True, text=True, timeout=2)


def test_run_process_environment_override_is_keyword_only():
    completed = __import__("subprocess").CompletedProcess(["tool"], 0, "", "")
    with patch("core.process_control.subprocess.run", return_value=completed) as run:
        control.run_process(["tool"], 2, env={"PATH": "/bin"})
    assert run.call_args.kwargs["env"] == {"PATH": "/bin"}
