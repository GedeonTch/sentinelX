#!/usr/bin/env bash
# =============================================================================
# SXAG Lot 5 — C06 privileged validation wrapper
#
# Purpose
#   Prepare and run, only when the owner explicitly asks for it, the documented
#   privileged C06 scenario for the OpenCode Desktop 2.5.1 Lot 5 delivery.
#   The agent must never execute the privileged scenario; this script is for the
#   owner to review and run from the normal user account.
#
# Source of truth
#   - agent-exchange/SXAG-LOT5-BLOCKED-RECONCILIATION.md
#   - sxag/harness/c06_linux/README.md
#
# Usage
#   bash scripts/sxag-c06-privileged-validation.sh --plan
#       Default. Runs read-only/non-privileged preconditions and tests, prints
#       the exact privileged commands, and stops. No sudo is invoked.
#
#   bash scripts/sxag-c06-privileged-validation.sh --execute
#       Runs the full documented C06 sequence. Sudo is invoked only for the
#       four exact commands listed below; the sudo password is typed by the
#       owner in the terminal and is never captured or logged.
#
#   Options: --yes (skip the interactive confirmation), --skip-tests,
#            --evidence-root DIR, --help.
#
# Privileged commands (exact, documented)
#   1. sudo -- python3 -m sxag.harness.c06_linux.installer --check
#   2. sudo -- python3 -m sxag.harness.c06_linux.installer
#   3. sudo -- /usr/local/sbin/sxag-c06-run
#   4. sudo -- python3 -m sxag.harness.c06_linux.installer --uninstall
#
# Safety properties
#   - The script refuses to run as root or via `sudo bash script`.
#   - It does not launch OpenCode Desktop as root and does not use
#     `sudo opencode`, `sudo ai.opencode` or any equivalent.
#   - It does not invoke apt/dnf/pip itself and does not change global Desktop
#     configuration. The documented C06 installer does create root-owned C06
#     components and may use pip/PyPI for its isolated /opt/sxag-c06/venv;
#     this is disclosed before the confirmation prompt.
#   - It does not delete data, reboot, or change general system permissions.
#   - It never modifies the historical RunResult, the sealed evidence manifest
#     or the previous Lot 5 evidence; their SHA-256 values are recorded before
#     and after the run.
#   - It always attempts the documented uninstall after an install attempt,
#     including on failure. The upstream uninstall keeps /opt/sxag-c06/venv and
#     the lock file, as documented.
#
# Exit codes
#   0  PASS, or plan mode with all preconditions satisfied (NOT_EXECUTED)
#   1  FAIL (launcher/verifier functional verdict)
#   2  BLOCKED (precondition, install, verification, integrity or cleanup issue)
# =============================================================================

set -u -o pipefail

# ---------------------------------------------------------------------------
# Fixed mission constants
# ---------------------------------------------------------------------------
readonly SCRIPT_SCHEMA="sxag-c06-privileged-wrapper-v1"
readonly DEFAULT_EVIDENCE_REL="sxag/evidence/lot-5/desktop-2.5.1/c06-privileged"
readonly SEALED_MANIFEST_REL="sxag/evidence/lot-5/desktop-2.5.1/manifest.json"
readonly LAUNCHER_PATH="/usr/local/sbin/sxag-c06-run"
readonly SUDOERS_PATH="/etc/sudoers.d/sxag-c06"
readonly INSTALL_RECORD_PATH="/etc/sxag/c06-install.json"
readonly TRUSTED_DIR="/opt/sxag-c06/trusted"
readonly RUNTIME_VENV="/opt/sxag-c06/venv"
readonly LOCK_PATH="/run/lock/sxag-c06-run.lock"

readonly SUDO_INSTALL_CHECK=(python3 -m sxag.harness.c06_linux.installer --check)
readonly SUDO_INSTALL=(python3 -m sxag.harness.c06_linux.installer)
readonly SUDO_RUN=(/usr/local/sbin/sxag-c06-run)
readonly SUDO_UNINSTALL=(python3 -m sxag.harness.c06_linux.installer --uninstall)

readonly PROTECTED_PATHS=(
  "sxag/evidence/lot-5/desktop-2.5.1/manifest.json"
  "sxag/evidence/lot-5/desktop-2.5.1/functional/5645e0e6-8db7-44db-a892-32b768c7e850/run-result.json"
  "sxag/evidence/lot-5/desktop-2.5.1/operational-be20bd8d-8763-467d-ad9e-6bfb6d4acbbf/operational-evidence.json"
  "sxag/evidence/lot-5/desktop-2.5.1/c06/preflight.json"
  "sxag/evidence/lot-5/desktop-2.5.1/c06/pytest.txt"
  "sxag/evidence/lot-5/functional/run-result.json"
)

# ---------------------------------------------------------------------------
# Runtime state
# ---------------------------------------------------------------------------
MODE="plan"
MODE_SET=0
ASSUME_YES=0
SKIP_TESTS=0
EVIDENCE_ROOT_OVERRIDE=""

SCRIPT_PATH=""
SCRIPT_DIR=""
REPO_ROOT=""
CURRENT_USER=""
PYTHON_BIN=""
PYTHON_SOURCE=""
EVIDENCE_ROOT=""
EVIDENCE_DIR=""
TRANSCRIPT=""
COMMANDS_DIR=""
TOOLS_DIR=""
SUMMARY_JSON=""
SUMMARY_TXT=""
PLAN_TXT=""

CMD_INDEX=0
LAST_CMD_DIR=""
LAST_RC=0

GIT_HEAD="UNKNOWN"
GIT_BRANCH="UNKNOWN"
GIT_DIRTY="UNKNOWN"
SCRIPT_SHA256="UNKNOWN"
PYTHON_MODULE_PATH=""

PRECONDITIONS_STATUS="PENDING"
PRECONDITIONS_REASON="not evaluated"
TESTS_STATUS="NOT_RUN"
TESTS_RC=""
TESTS_SUMMARY=""
INSTALL_CHECK_STATUS="NOT_RUN"
INSTALL_CHECK_RC=""
INSTALL_STATUS="NOT_RUN"
INSTALL_RC=""
INSTALL_RULE_USER=""
INSTALL_REPO=""
INSTALL_RUNTIME_PYTHON=""
INSTALL_LAUNCHER_PATH=""
RUN_STATUS="NOT_RUN"
RUN_RC=""
RUN_VERDICT=""
RUN_CODE=""
RUN_ID=""
RUN_ERRORS_COUNT=""
NATIVE_BUNDLE=""
BUNDLE_COPY_STATUS="NOT_RUN"
BUNDLE_COPY_PATH=""
VERIFY_NATIVE_STATUS="NOT_RUN"
VERIFY_NATIVE_RC=""
VERIFY_NATIVE_FILES=""
VERIFY_COPY_STATUS="NOT_RUN"
VERIFY_COPY_RC=""
VERIFY_COPY_FILES=""
PROTECTED_STATUS="NOT_RUN"
PROTECTED_REASON="not evaluated"
CLEANUP_STATUS="NOT_REQUIRED"
CLEANUP_RC=""
CLEANUP_REASON="not required"
SCENARIO_STATUS="NOT_EXECUTED"
FINAL_STATUS="BLOCKED"
FINAL_REASON="not finalized"
FINAL_EXIT_CODE=2
FINALIZED=0
INSTALL_ATTEMPTED=0
CLEANUP_DONE=0

# ---------------------------------------------------------------------------
# Basic output helpers
# ---------------------------------------------------------------------------
usage() {
  cat <<'USAGE'
SXAG Lot 5 — C06 privileged validation wrapper

Usage:
  bash scripts/sxag-c06-privileged-validation.sh --plan
  bash scripts/sxag-c06-privileged-validation.sh --execute [--yes] [--skip-tests]

Modes:
  --plan       Default. Read-only/non-privileged preconditions and tests only.
               Prints the exact privileged commands. No sudo is invoked.
  --execute    Runs the documented C06 install/run/verify/uninstall sequence.

Options:
  --yes             Skip the interactive confirmation (not recommended).
  --skip-tests      Skip the two targeted C06 test files.
  --evidence-root   Override the timestamped evidence parent directory.
  --help            Show this help.

Evidence (default):
  sxag/evidence/lot-5/desktop-2.5.1/c06-privileged/<UTC timestamp>/
  Native launcher bundle: sxag/evidence/lot-4b/<run_id>/
  Dedicated copy:         <evidence>/bundle/

The sudo password is typed by the owner in the terminal. It is never read,
captured or logged by this script.

No C06 validation or lot acceptance is declared by this script. It reports the
launcher/verifier verdict for owner review.
USAGE
}

log() {
  local line
  line="$(date -u +%Y-%m-%dT%H:%M:%SZ) $*"
  if [[ -n "${TRANSCRIPT:-}" ]]; then
    printf '%s\n' "$line" >> "$TRANSCRIPT"
  fi
  printf '%s\n' "$line"
}

warn() {
  log "WARN: $*"
}

die() {
  FINAL_STATUS="BLOCKED"
  FINAL_REASON="$*"
  log "ERROR: $*"
  exit 2
}

find_repo_root() {
  local dir="$1"
  while [[ -n "$dir" && "$dir" != "/" ]]; do
    if [[ -f "$dir/sxag/harness/c06_linux/installer.py" && \
          -f "$dir/sxag/harness/c06_linux/runner.py" ]]; then
      printf '%s\n' "$dir"
      return 0
    fi
    dir="$(dirname -- "$dir")"
  done
  return 1
}

json_get() {
  local file="$1"
  local key="$2"
  "$PYTHON_BIN" -c \
    'import json,sys; d=json.load(open(sys.argv[1], encoding="utf-8")); v=d.get(sys.argv[2]); print("" if v is None else v)' \
    "$file" "$key" 2>/dev/null
}

json_len() {
  local file="$1"
  local key="$2"
  "$PYTHON_BIN" -c \
    'import json,sys; d=json.load(open(sys.argv[1], encoding="utf-8")); v=d.get(sys.argv[2]); print(len(v) if isinstance(v, list) else 0)' \
    "$file" "$key" 2>/dev/null
}

json_valid() {
  local file="$1"
  "$PYTHON_BIN" -c 'import json,sys; json.load(open(sys.argv[1], encoding="utf-8"))' \
    "$file" >/dev/null 2>&1
}

# ---------------------------------------------------------------------------
# Command capture
#
# Every external command is executed from an explicit working directory and
# its stdout, stderr, exit code and timing are stored in a numbered directory
# under <evidence>/commands/. Output is also echoed (first 120 lines) so the
# owner can see what happened. The command's stdin is left attached to the
# terminal, which lets sudo prompt for its password on /dev/tty.
# ---------------------------------------------------------------------------
run_cmd() {
  local label="$1"
  local workdir="$2"
  local use_sudo="$3"
  shift 3
  local -a cmd=("$@")
  local -a full=()

  if [[ "$use_sudo" -eq 1 ]]; then
    full=(sudo -- "${cmd[@]}")
  else
    full=("${cmd[@]}")
  fi

  CMD_INDEX=$((CMD_INDEX + 1))
  local safe_label
  safe_label="$(printf '%02d-%s' "$CMD_INDEX" "$label" | tr -c 'A-Za-z0-9._-' '-')"
  local dir="$COMMANDS_DIR/$safe_label"
  mkdir -p -- "$dir"

  {
    printf 'label: %s\n' "$label"
    printf 'workdir: %s\n' "$workdir"
    printf 'sudo: %s\n' "$use_sudo"
    printf 'argv:'
    printf ' %q' "${full[@]}"
    printf '\n'
  } > "$dir/command.txt"

  local display
  display="$(printf '%q ' "${full[@]}")"
  log "RUN [$label] (cd $(printf '%q' "$workdir") && $display)"

  local start_epoch end_epoch rc
  start_epoch="$(date -u +%s)"
  ( cd -- "$workdir" && "${full[@]}" ) >"$dir/stdout.txt" 2>"$dir/stderr.txt"
  rc=$?
  end_epoch="$(date -u +%s)"

  printf '%s\n' "$rc" > "$dir/exit-code.txt"
  {
    printf 'start_epoch: %s\n' "$start_epoch"
    printf 'end_epoch: %s\n' "$end_epoch"
    printf 'duration_seconds: %s\n' "$((end_epoch - start_epoch))"
    printf 'exit_code: %s\n' "$rc"
  } > "$dir/meta.txt"
  printf '%s\t%s\t%s\n' "$safe_label" "$rc" "$dir" >> "$COMMANDS_DIR/index.tsv"

  log "RC [$label] = $rc (stdout: $dir/stdout.txt, stderr: $dir/stderr.txt)"

  if [[ -s "$dir/stdout.txt" ]]; then
    printf '%s\n' "--- stdout [$label] (first 120 lines) ---"
    sed -n '1,120p' "$dir/stdout.txt"
    if [[ "$(wc -l < "$dir/stdout.txt")" -gt 120 ]]; then
      printf '%s\n' "... full output: $dir/stdout.txt"
    fi
  fi
  if [[ -s "$dir/stderr.txt" ]]; then
    printf '%s\n' "--- stderr [$label] (first 120 lines) ---" >&2
    sed -n '1,120p' "$dir/stderr.txt" >&2
    if [[ "$(wc -l < "$dir/stderr.txt")" -gt 120 ]]; then
      printf '%s\n' "... full output: $dir/stderr.txt" >&2
    fi
  fi

  LAST_CMD_DIR="$dir"
  LAST_RC="$rc"
  return "$rc"
}

# ---------------------------------------------------------------------------
# Plan and confirmation
# ---------------------------------------------------------------------------
write_plan() {
  PLAN_TXT="$EVIDENCE_DIR/plan.txt"
  {
    printf 'SXAG Lot 5 — C06 privileged validation plan\n'
    printf 'Mode: %s\n' "$MODE"
    printf 'Repo: %s\n' "$REPO_ROOT"
    printf 'Evidence: %s\n' "$EVIDENCE_DIR"
    printf 'Python: %s (%s)\n' "$PYTHON_BIN" "$PYTHON_SOURCE"
    printf '\nNon-privileged commands:\n'
    printf '  %q -m sxag.harness.c06_linux.runner preflight\n' "$PYTHON_BIN"
    if [[ "$SKIP_TESTS" -eq 1 ]]; then
      printf '  [tests skipped by --skip-tests]\n'
    else
      printf '  %q -m pytest -q tests/test_sxag_c06_linux.py tests/test_sxag_c06_linux_integration.py\n' "$PYTHON_BIN"
    fi
    printf '  %q -m sxag.harness.c06_linux.runner verify-bundle --evidence-dir <native-bundle>\n' "$PYTHON_BIN"
    printf '  cp -a --no-preserve=ownership <native-bundle> %s/bundle\n' "$EVIDENCE_DIR"
    printf '  %q -m sxag.harness.c06_linux.runner verify-bundle --evidence-dir %s/bundle\n' "$PYTHON_BIN" "$EVIDENCE_DIR"
    printf '  sha256sum <protected-evidence-paths> (before and after)\n'
    printf '\nPrivileged commands (exact, documented):\n'
    printf '  sudo -- python3 -m sxag.harness.c06_linux.installer --check\n'
    printf '  sudo -- python3 -m sxag.harness.c06_linux.installer\n'
    printf '  sudo -- /usr/local/sbin/sxag-c06-run\n'
    printf '  sudo -- python3 -m sxag.harness.c06_linux.installer --uninstall\n'
    printf '\nNotes:\n'
    printf '  - --check is read-only; install and run are the privileged operations.\n'
    printf '  - The installer may use pip/PyPI for /opt/sxag-c06/venv and creates\n'
    printf '    root-owned C06 components; the uninstall removes them.\n'
    printf '  - The launcher creates and removes an ephemeral system account and scope.\n'
    printf '  - The sudo password is entered in the terminal and is never captured.\n'
    printf '  - No OpenCode Desktop process is launched as root.\n'
    printf '  - The upstream uninstall keeps /opt/sxag-c06/venv and %s.\n' "$LOCK_PATH"
  } > "$PLAN_TXT"
  printf '\n--- Planned privileged commands (exact) ---\n'
  printf '  sudo -- python3 -m sxag.harness.c06_linux.installer --check\n'
  printf '  sudo -- python3 -m sxag.harness.c06_linux.installer\n'
  printf '  sudo -- /usr/local/sbin/sxag-c06-run\n'
  printf '  sudo -- python3 -m sxag.harness.c06_linux.installer --uninstall\n'
  printf 'Plan written to: %s\n' "$PLAN_TXT"
}

confirm_execution() {
  if [[ "$ASSUME_YES" -eq 1 ]]; then
    log "Confirmation skipped by --yes."
    return 0
  fi
  printf '\n'
  printf 'The next steps will use sudo for the four documented C06 commands.\n'
  printf 'The installer creates root-owned C06 components and may use pip/PyPI\n'
  printf 'for its isolated runtime under %s.\n' "$RUNTIME_VENV"
  printf 'The launcher creates an ephemeral system account and a systemd scope,\n'
  printf 'then removes them. The script attempts the documented uninstall at the\n'
  printf 'end, including on failure. No OpenCode Desktop process is launched as\n'
  printf 'root and no global Desktop configuration is changed.\n'
  printf '\n'
  local answer=""
  if ! read -r -p "Type 'C06' to continue, anything else to abort: " answer; then
    answer=""
  fi
  if [[ "$answer" != "C06" ]]; then
    log "Owner declined the privileged execution."
    return 1
  fi
  log "Owner confirmed the privileged execution."
  return 0
}

# ---------------------------------------------------------------------------
# Final status and summary
# ---------------------------------------------------------------------------
finalize_status() {
  if [[ "$MODE" == "plan" ]]; then
    if [[ "$PRECONDITIONS_STATUS" == "PASS" && \
          ( "$TESTS_STATUS" == "PASS" || "$TESTS_STATUS" == "SKIPPED" ) && \
          "$PROTECTED_STATUS" == "PASS" ]]; then
      SCENARIO_STATUS="NOT_EXECUTED"
      FINAL_STATUS="NOT_EXECUTED"
      FINAL_REASON="plan mode only; no privileged command was executed"
    else
      SCENARIO_STATUS="BLOCKED"
      FINAL_STATUS="BLOCKED"
      FINAL_REASON="plan preconditions failed: $PRECONDITIONS_REASON"
    fi
    return 0
  fi

  if [[ "$RUN_STATUS" == "PASS" || "$RUN_STATUS" == "FAIL" ]]; then
    SCENARIO_STATUS="$RUN_STATUS"
  else
    SCENARIO_STATUS="NOT_EXECUTED"
  fi

  if [[ "$PRECONDITIONS_STATUS" != "PASS" ]]; then
    FINAL_STATUS="BLOCKED"
    FINAL_REASON="preconditions: $PRECONDITIONS_REASON"
  elif [[ "$INSTALL_CHECK_STATUS" != "PASS" ]]; then
    FINAL_STATUS="BLOCKED"
    FINAL_REASON="installer --check did not pass"
  elif [[ "$INSTALL_STATUS" != "PASS" ]]; then
    FINAL_STATUS="BLOCKED"
    FINAL_REASON="installer did not report install=ok"
  elif [[ "$RUN_STATUS" != "PASS" && "$RUN_STATUS" != "FAIL" ]]; then
    FINAL_STATUS="BLOCKED"
    FINAL_REASON="launcher did not produce a PASS or FAIL verdict"
  elif [[ "$VERIFY_NATIVE_STATUS" != "PASS" ]]; then
    FINAL_STATUS="BLOCKED"
    FINAL_REASON="verify-bundle failed on the native launcher bundle"
  elif [[ "$BUNDLE_COPY_STATUS" != "PASS" ]]; then
    FINAL_STATUS="BLOCKED"
    FINAL_REASON="the dedicated evidence copy could not be created"
  elif [[ "$VERIFY_COPY_STATUS" != "PASS" ]]; then
    FINAL_STATUS="BLOCKED"
    FINAL_REASON="verify-bundle failed on the dedicated evidence copy"
  elif [[ "$PROTECTED_STATUS" != "PASS" ]]; then
    FINAL_STATUS="BLOCKED"
    FINAL_REASON="protected evidence changed or could not be verified"
  elif [[ "$CLEANUP_STATUS" != "PASS" && "$CLEANUP_STATUS" != "NOT_REQUIRED" ]]; then
    FINAL_STATUS="BLOCKED"
    FINAL_REASON="cleanup/uninstall failed; system C06 components may remain"
  else
    FINAL_STATUS="$RUN_STATUS"
    FINAL_REASON="launcher verdict $RUN_STATUS; owner review of the bundle is required"
  fi
  return 0
}

write_summary_json() {
  if [[ -z "${PYTHON_BIN:-}" ]]; then
    return 1
  fi
  export C06_SCHEMA="$SCRIPT_SCHEMA"
  export C06_MODE="$MODE"
  export C06_REPO_ROOT="$REPO_ROOT"
  export C06_EVIDENCE_DIR="$EVIDENCE_DIR"
  export C06_TRANSCRIPT="$TRANSCRIPT"
  export C06_COMMANDS_DIR="$COMMANDS_DIR"
  export C06_PLAN_TXT="$PLAN_TXT"
  export C06_SCRIPT_PATH="$SCRIPT_PATH"
  export C06_SCRIPT_SHA256="$SCRIPT_SHA256"
  export C06_CURRENT_USER="$CURRENT_USER"
  export C06_GIT_HEAD="$GIT_HEAD"
  export C06_GIT_BRANCH="$GIT_BRANCH"
  export C06_GIT_DIRTY="$GIT_DIRTY"
  export C06_PYTHON_BIN="$PYTHON_BIN"
  export C06_PYTHON_SOURCE="$PYTHON_SOURCE"
  export C06_PYTHON_MODULE_PATH="$PYTHON_MODULE_PATH"
  export C06_PRECONDITIONS_STATUS="$PRECONDITIONS_STATUS"
  export C06_PRECONDITIONS_REASON="$PRECONDITIONS_REASON"
  export C06_TESTS_STATUS="$TESTS_STATUS"
  export C06_TESTS_RC="$TESTS_RC"
  export C06_TESTS_SUMMARY="$TESTS_SUMMARY"
  export C06_INSTALL_CHECK_STATUS="$INSTALL_CHECK_STATUS"
  export C06_INSTALL_CHECK_RC="$INSTALL_CHECK_RC"
  export C06_INSTALL_STATUS="$INSTALL_STATUS"
  export C06_INSTALL_RC="$INSTALL_RC"
  export C06_INSTALL_RULE_USER="$INSTALL_RULE_USER"
  export C06_INSTALL_REPO="$INSTALL_REPO"
  export C06_INSTALL_RUNTIME_PYTHON="$INSTALL_RUNTIME_PYTHON"
  export C06_INSTALL_LAUNCHER_PATH="$INSTALL_LAUNCHER_PATH"
  export C06_RUN_STATUS="$RUN_STATUS"
  export C06_RUN_RC="$RUN_RC"
  export C06_RUN_VERDICT="$RUN_VERDICT"
  export C06_RUN_CODE="$RUN_CODE"
  export C06_RUN_ID="$RUN_ID"
  export C06_RUN_ERRORS_COUNT="$RUN_ERRORS_COUNT"
  export C06_NATIVE_BUNDLE="$NATIVE_BUNDLE"
  export C06_BUNDLE_COPY_STATUS="$BUNDLE_COPY_STATUS"
  export C06_BUNDLE_COPY_PATH="$BUNDLE_COPY_PATH"
  export C06_VERIFY_NATIVE_STATUS="$VERIFY_NATIVE_STATUS"
  export C06_VERIFY_NATIVE_RC="$VERIFY_NATIVE_RC"
  export C06_VERIFY_NATIVE_FILES="$VERIFY_NATIVE_FILES"
  export C06_VERIFY_COPY_STATUS="$VERIFY_COPY_STATUS"
  export C06_VERIFY_COPY_RC="$VERIFY_COPY_RC"
  export C06_VERIFY_COPY_FILES="$VERIFY_COPY_FILES"
  export C06_PROTECTED_STATUS="$PROTECTED_STATUS"
  export C06_PROTECTED_REASON="$PROTECTED_REASON"
  export C06_CLEANUP_STATUS="$CLEANUP_STATUS"
  export C06_CLEANUP_RC="$CLEANUP_RC"
  export C06_CLEANUP_REASON="$CLEANUP_REASON"
  export C06_SCENARIO_STATUS="$SCENARIO_STATUS"
  export C06_FINAL_STATUS="$FINAL_STATUS"
  export C06_FINAL_REASON="$FINAL_REASON"
  export C06_FINAL_EXIT_CODE="$FINAL_EXIT_CODE"
  export C06_INSTALL_ATTEMPTED="$INSTALL_ATTEMPTED"
  export C06_CLEANUP_DONE="$CLEANUP_DONE"
  export C06_ASSUME_YES="$ASSUME_YES"
  export C06_SKIP_TESTS="$SKIP_TESTS"

  "$PYTHON_BIN" - "$SUMMARY_JSON" <<'PY'
import json
import os
import socket
import sys

def env(name, default=""):
    return os.environ.get(name, default)

def as_int(value):
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return value

commands = []
index_path = os.path.join(env("C06_COMMANDS_DIR"), "index.tsv")
try:
    with open(index_path, encoding="utf-8") as handle:
        next(handle, None)
        for line in handle:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 3:
                commands.append({
                    "label": parts[0],
                    "exit_code": as_int(parts[1]),
                    "directory": parts[2],
                })
except OSError:
    commands = []

final_status = env("C06_FINAL_STATUS")
limitations = [
    "This wrapper does not declare C06 validated, does not accept Lot 5 and does not activate anything.",
    "The documented C06 installer creates root-owned components and may use pip/PyPI for /opt/sxag-c06/venv.",
    "The upstream uninstall keeps /opt/sxag-c06/venv and /run/lock/sxag-c06-run.lock.",
    "No OpenCode Desktop process is launched as root; no global Desktop configuration is changed.",
    "The launcher/verifier verdict is reported for owner review; a FAIL may be the expected case-C detection.",
]
if env("C06_SKIP_TESTS") == "1":
    limitations.append("The two targeted C06 test files were skipped by --skip-tests.")
if env("C06_GIT_DIRTY") not in ("clean", "UNKNOWN"):
    limitations.append("The repository was dirty at run time; the launcher records repo_dirty.")

next_steps = []
if final_status == "NOT_EXECUTED":
    next_steps = [
        "Review plan.txt and the static review report.",
        "Run the same script with --execute from the normal user account when ready.",
    ]
elif final_status == "PASS":
    next_steps = [
        "Review bundle/verdict.json, bundle/c06-linux-proof.json and the nine proofs.",
        "Do not treat the launcher PASS as lot acceptance or activation.",
    ]
elif final_status == "FAIL":
    next_steps = [
        "Review bundle/verdict.json and the case classifications; case C is expected to fail by design.",
        "Do not convert FAIL to PASS without an explicit owner decision.",
    ]
else:
    next_steps = [
        "Read final_reason and the commands/ logs.",
        "If cleanup failed, run: sudo -- python3 -m sxag.harness.c06_linux.installer --uninstall",
        "Fix the precondition or environment issue before retrying.",
    ]
    if "pre-existing C06 component" in env("C06_FINAL_REASON"):
        next_steps.insert(
            1,
            "Pre-existing components were found; the owner must run the documented "
            "uninstall before a new attempt: sudo -- python3 -m sxag.harness.c06_linux.installer --uninstall",
        )

doc = {
    "schema": env("C06_SCHEMA"),
    "mode": env("C06_MODE"),
    "repo_root": env("C06_REPO_ROOT"),
    "evidence_dir": env("C06_EVIDENCE_DIR"),
    "transcript": env("C06_TRANSCRIPT"),
    "commands_dir": env("C06_COMMANDS_DIR"),
    "commands_index": index_path,
    "commands": commands,
    "plan": env("C06_PLAN_TXT"),
    "script": {
        "path": env("C06_SCRIPT_PATH"),
        "sha256": env("C06_SCRIPT_SHA256"),
    },
    "user": env("C06_CURRENT_USER"),
    "hostname": socket.gethostname(),
    "platform": os.uname().sysname + " " + os.uname().release,
    "python": {
        "path": env("C06_PYTHON_BIN"),
        "source": env("C06_PYTHON_SOURCE"),
        "module_path": env("C06_PYTHON_MODULE_PATH"),
    },
    "git": {
        "head": env("C06_GIT_HEAD"),
        "branch": env("C06_GIT_BRANCH"),
        "dirty": env("C06_GIT_DIRTY"),
    },
    "preconditions": {
        "status": env("C06_PRECONDITIONS_STATUS"),
        "reason": env("C06_PRECONDITIONS_REASON"),
    },
    "tests": {
        "status": env("C06_TESTS_STATUS"),
        "exit_code": as_int(env("C06_TESTS_RC")),
        "summary": env("C06_TESTS_SUMMARY"),
    },
    "installer_check": {
        "status": env("C06_INSTALL_CHECK_STATUS"),
        "exit_code": as_int(env("C06_INSTALL_CHECK_RC")),
    },
    "install": {
        "status": env("C06_INSTALL_STATUS"),
        "exit_code": as_int(env("C06_INSTALL_RC")),
        "rule_user": env("C06_INSTALL_RULE_USER"),
        "repo": env("C06_INSTALL_REPO"),
        "runtime_python": env("C06_INSTALL_RUNTIME_PYTHON"),
        "launcher_path": env("C06_INSTALL_LAUNCHER_PATH"),
    },
    "run": {
        "status": env("C06_RUN_STATUS"),
        "exit_code": as_int(env("C06_RUN_RC")),
        "verdict": env("C06_RUN_VERDICT"),
        "code": as_int(env("C06_RUN_CODE")),
        "run_id": env("C06_RUN_ID"),
        "errors_count": as_int(env("C06_RUN_ERRORS_COUNT")),
        "native_bundle": env("C06_NATIVE_BUNDLE"),
    },
    "bundle_copy": {
        "status": env("C06_BUNDLE_COPY_STATUS"),
        "path": env("C06_BUNDLE_COPY_PATH"),
    },
    "verify_native": {
        "status": env("C06_VERIFY_NATIVE_STATUS"),
        "exit_code": as_int(env("C06_VERIFY_NATIVE_RC")),
        "files_checked": as_int(env("C06_VERIFY_NATIVE_FILES")),
    },
    "verify_copy": {
        "status": env("C06_VERIFY_COPY_STATUS"),
        "exit_code": as_int(env("C06_VERIFY_COPY_RC")),
        "files_checked": as_int(env("C06_VERIFY_COPY_FILES")),
    },
    "protected_evidence": {
        "status": env("C06_PROTECTED_STATUS"),
        "reason": env("C06_PROTECTED_REASON"),
    },
    "cleanup": {
        "status": env("C06_CLEANUP_STATUS"),
        "exit_code": as_int(env("C06_CLEANUP_RC")),
        "reason": env("C06_CLEANUP_REASON"),
        "install_attempted": env("C06_INSTALL_ATTEMPTED") == "1",
        "cleanup_done": env("C06_CLEANUP_DONE") == "1",
    },
    "scenario_status": env("C06_SCENARIO_STATUS"),
    "final_status": final_status,
    "final_reason": env("C06_FINAL_REASON"),
    "exit_code": as_int(env("C06_FINAL_EXIT_CODE")),
    "owner_review_required": True,
    "c06_validation_declared": False,
    "activation": "none",
    "merge": "none",
    "sudo_password_handled_by_script": False,
    "root_desktop_launch": False,
    "package_manager_invoked_directly": False,
    "documented_installer_may_use_pip": True,
    "limitations": limitations,
    "next_steps": next_steps,
}

with open(sys.argv[1], "w", encoding="utf-8") as handle:
    json.dump(doc, handle, indent=2, ensure_ascii=False)
    handle.write("\n")
PY
}

print_summary() {
  printf '\n'
  printf '============================================================\n'
  printf 'SXAG C06 — privileged validation wrapper\n'
  printf '============================================================\n'
  printf 'Mode: %s\n' "$MODE"
  printf 'Repo: %s\n' "$REPO_ROOT"
  printf 'Evidence: %s\n' "${EVIDENCE_DIR:-none}"
  printf 'Preconditions: %s (%s)\n' "$PRECONDITIONS_STATUS" "$PRECONDITIONS_REASON"
  printf 'Tests: %s' "$TESTS_STATUS"
  if [[ -n "$TESTS_SUMMARY" ]]; then
    printf ' (%s)' "$TESTS_SUMMARY"
  fi
  printf '\n'
  printf 'Installer check: %s\n' "$INSTALL_CHECK_STATUS"
  printf 'Install: %s\n' "$INSTALL_STATUS"
  printf 'Launcher: %s' "$RUN_STATUS"
  if [[ -n "$RUN_VERDICT" ]]; then
    printf ' (verdict=%s, rc=%s, run_id=%s)' "$RUN_VERDICT" "$RUN_RC" "$RUN_ID"
  fi
  printf '\n'
  printf 'Verify native: %s' "$VERIFY_NATIVE_STATUS"
  if [[ -n "$VERIFY_NATIVE_FILES" ]]; then
    printf ' (%s files)' "$VERIFY_NATIVE_FILES"
  fi
  printf '\n'
  printf 'Bundle copy: %s\n' "$BUNDLE_COPY_STATUS"
  printf 'Verify copy: %s' "$VERIFY_COPY_STATUS"
  if [[ -n "$VERIFY_COPY_FILES" ]]; then
    printf ' (%s files)' "$VERIFY_COPY_FILES"
  fi
  printf '\n'
  printf 'Protected evidence: %s (%s)\n' "$PROTECTED_STATUS" "$PROTECTED_REASON"
  printf 'Cleanup: %s (%s)\n' "$CLEANUP_STATUS" "$CLEANUP_REASON"
  printf '%s\n' '------------------------------------------------------------'
  printf 'C06 SCENARIO STATUS: %s\n' "$SCENARIO_STATUS"
  printf 'FINAL STATUS: %s\n' "$FINAL_STATUS"
  printf 'Reason: %s\n' "$FINAL_REASON"
  printf 'Owner review required: yes\n'
  printf 'C06 validation declared: no\n'
  printf 'Activation: none\n'
  printf 'Merge: none\n'
  printf '%s\n' '------------------------------------------------------------'
  printf 'Native bundle: %s\n' "${NATIVE_BUNDLE:-none}"
  printf 'Dedicated copy: %s\n' "${BUNDLE_COPY_PATH:-none}"
  printf 'Commands log: %s\n' "${COMMANDS_DIR:-none}"
  printf 'Summary JSON: %s\n' "${SUMMARY_JSON:-none}"
  printf 'Evidence: %s\n' "${EVIDENCE_DIR:-none}"
  printf '============================================================\n'

  if [[ "$FINAL_STATUS" == "FAIL" ]]; then
    printf 'Note: FAIL is the launcher/verifier functional verdict. If case C is\n'
    printf 'present, this is the expected detection, not an infrastructure error.\n'
  elif [[ "$FINAL_STATUS" == "PASS" ]]; then
    printf 'Note: PASS is the launcher/verifier verdict, not lot acceptance.\n'
  elif [[ "$FINAL_STATUS" == "BLOCKED" ]]; then
    printf 'Note: no C06 validation is declared. Inspect final_reason and commands/.\n'
    if [[ "$CLEANUP_STATUS" == "BLOCKED" ]]; then
      printf 'If cleanup failed, run manually:\n'
      printf '  sudo -- python3 -m sxag.harness.c06_linux.installer --uninstall\n'
    fi
  elif [[ "$FINAL_STATUS" == "NOT_EXECUTED" ]]; then
    printf 'Note: plan mode only. No privileged command was executed.\n'
  fi
}

finalize() {
  if [[ "$FINALIZED" -eq 1 ]]; then
    return 0
  fi
  FINALIZED=1
  case "$FINAL_STATUS" in
    PASS) FINAL_EXIT_CODE=0 ;;
    FAIL) FINAL_EXIT_CODE=1 ;;
    BLOCKED) FINAL_EXIT_CODE=2 ;;
    NOT_EXECUTED) FINAL_EXIT_CODE=0 ;;
    *) FINAL_EXIT_CODE=2 ;;
  esac
  if [[ -n "${EVIDENCE_DIR:-}" ]]; then
    write_summary_json || warn "summary.json could not be written"
    print_summary | tee -- "$SUMMARY_TXT"
  else
    print_summary
  fi
}

# shellcheck disable=SC2317  # invoked indirectly by the EXIT/INT/TERM trap
cleanup_on_exit() {
  local exit_code=$?
  trap - EXIT INT TERM

  if [[ "$INSTALL_ATTEMPTED" -eq 1 && "$CLEANUP_DONE" -eq 0 ]]; then
    log "Cleanup: attempting the documented uninstall after an incomplete or failed run."
    if run_cmd "uninstall-emergency" "$REPO_ROOT" 1 "${SUDO_UNINSTALL[@]}"; then
      CLEANUP_STATUS="PASS"
      CLEANUP_REASON="emergency uninstall completed"
    else
      CLEANUP_STATUS="BLOCKED"
      CLEANUP_REASON="emergency uninstall failed; run the documented uninstall manually"
    fi
    CLEANUP_RC="$LAST_RC"
    CLEANUP_DONE=1
  fi

  if [[ "$FINALIZED" -eq 0 ]]; then
    FINAL_STATUS="BLOCKED"
    if [[ -z "$FINAL_REASON" || "$FINAL_REASON" == "not finalized" ]]; then
      FINAL_REASON="script interrupted or exited before completion"
    fi
    finalize
  fi

  exit "${FINAL_EXIT_CODE:-$exit_code}"
}

# ---------------------------------------------------------------------------
# Environment, evidence layout and preconditions
# ---------------------------------------------------------------------------
select_python() {
  if [[ -x "$REPO_ROOT/venv/bin/python" ]]; then
    PYTHON_BIN="$REPO_ROOT/venv/bin/python"
    PYTHON_SOURCE="repo-venv"
  else
    PYTHON_BIN="$(command -v python3 || true)"
    PYTHON_SOURCE="PATH"
  fi
  if [[ -z "$PYTHON_BIN" ]]; then
    die "no Python 3.11+ interpreter found (repo venv or python3)"
  fi
  if ! "$PYTHON_BIN" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3,11) else 1)' >/dev/null 2>&1; then
    die "$PYTHON_BIN is not Python 3.11+"
  fi
  log "Python interpreter: $PYTHON_BIN ($PYTHON_SOURCE)"
}

resolve_evidence_root() {
  if [[ -n "$EVIDENCE_ROOT_OVERRIDE" ]]; then
    if [[ "$EVIDENCE_ROOT_OVERRIDE" == /* ]]; then
      EVIDENCE_ROOT="$(readlink -m -- "$EVIDENCE_ROOT_OVERRIDE")"
    else
      EVIDENCE_ROOT="$(readlink -m -- "$REPO_ROOT/$EVIDENCE_ROOT_OVERRIDE")"
    fi
  else
    EVIDENCE_ROOT="$REPO_ROOT/$DEFAULT_EVIDENCE_REL"
  fi

  if [[ -z "$EVIDENCE_ROOT" ]]; then
    die "evidence root is empty"
  fi

  # Never write into the immutable/previous evidence trees.
  case "$EVIDENCE_ROOT" in
    "$REPO_ROOT/sxag/evidence/lot-5/desktop-2.5.1/functional"|"$REPO_ROOT/sxag/evidence/lot-5/desktop-2.5.1/functional/"*|\
    "$REPO_ROOT/sxag/evidence/lot-5/desktop-2.5.1/operational-"*|\
    "$REPO_ROOT/sxag/evidence/lot-5/desktop-2.5.1/c06"|"$REPO_ROOT/sxag/evidence/lot-5/desktop-2.5.1/c06/"*|\
    "$REPO_ROOT/sxag/evidence"|"$REPO_ROOT/sxag/evidence/lot-5"|"$REPO_ROOT/sxag/evidence/lot-5/desktop-2.5.1"|\
    "$REPO_ROOT/sxag/evidence/lot-5/functional"|"$REPO_ROOT/sxag/evidence/lot-5/functional/"*|\
    "$REPO_ROOT/sxag/evidence/lot-4b"|"$REPO_ROOT/sxag/evidence/lot-4b/"*)
      die "refusing to use a protected evidence path: $EVIDENCE_ROOT"
      ;;
  esac
}

create_evidence_dir() {
  mkdir -p -- "$EVIDENCE_ROOT" || die "cannot create evidence root: $EVIDENCE_ROOT"
  if [[ ! -w "$EVIDENCE_ROOT" ]]; then
    die "evidence root is not writable: $EVIDENCE_ROOT"
  fi

  local stamp base candidate i
  stamp="$(date -u +%Y%m%dT%H%M%SZ)"
  base="$EVIDENCE_ROOT/$stamp"
  if [[ -e "$base" ]]; then
    for i in $(seq -w 1 99); do
      candidate="$EVIDENCE_ROOT/${stamp}-${i}"
      if [[ ! -e "$candidate" ]]; then
        base="$candidate"
        break
      fi
    done
  fi
  if [[ -e "$base" ]]; then
    die "cannot allocate a unique evidence directory under $EVIDENCE_ROOT"
  fi
  mkdir -- "$base" || die "cannot create evidence directory: $base"
  chmod 700 -- "$base"

  EVIDENCE_DIR="$base"
  TRANSCRIPT="$EVIDENCE_DIR/transcript.log"
  COMMANDS_DIR="$EVIDENCE_DIR/commands"
  TOOLS_DIR="$EVIDENCE_DIR/tools"
  SUMMARY_JSON="$EVIDENCE_DIR/summary.json"
  SUMMARY_TXT="$EVIDENCE_DIR/summary.txt"
  PLAN_TXT="$EVIDENCE_DIR/plan.txt"

  mkdir -p -- "$COMMANDS_DIR" "$TOOLS_DIR"
  chmod 700 -- "$COMMANDS_DIR" "$TOOLS_DIR"
  : > "$TRANSCRIPT"
  printf 'label\texit_code\tdirectory\n' > "$COMMANDS_DIR/index.tsv"

  cat > "$EVIDENCE_DIR/README.txt" <<EOF
SXAG Lot 5 — C06 privileged validation evidence
================================================

This directory is timestamped and owned by the invoking user.
It is never overwritten by a later run.

Layout:
  plan.txt                  exact commands and safety notes
  transcript.log            timestamped command log
  commands/                 one numbered directory per command:
                              command.txt, stdout.txt, stderr.txt,
                              exit-code.txt, meta.txt
  tools/verify_manifest.py  read-only verifier for the sealed 16-file manifest
  protected-hashes-*.txt    SHA-256 of the protected Lot 5 evidence
  sealed-manifest-*.json    result of the sealed manifest verification
  preflight.json            non-privileged C06 preflight output
  installer-check.json      root preflight output (--check, read-only)
  installer-install.json    installer output
  launcher-summary.json     launcher summary (run_id, verdict, evidence path)
  verify-native.json        verify-bundle on the native launcher bundle
  verify-copy.json          verify-bundle on the dedicated copy
  uninstall.json            documented uninstall output
  bundle/                   dedicated copy of the native launcher bundle
  summary.json              structured final summary
  summary.txt               human-readable final summary

No C06 validation or lot acceptance is declared here. The launcher/verifier
verdict is evidence for owner review.
EOF

  log "Evidence directory: $EVIDENCE_DIR"
}

write_manifest_helper() {
  cat > "$TOOLS_DIR/verify_manifest.py" <<'PY'
#!/usr/bin/env python3
"""Read-only verifier for the sealed SXAG Lot 5 evidence manifest."""
import hashlib
import json
import sys
from pathlib import Path

manifest_path = Path(sys.argv[1]).resolve()
root = manifest_path.parent
doc = json.loads(manifest_path.read_text(encoding="utf-8"))
files = doc.get("files", {})
errors = []
checked = 0
for relative, expected in sorted(files.items()):
    path = root / relative
    if not path.is_file():
        errors.append("missing: %s" % relative)
        continue
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    checked += 1
    if actual != expected:
        errors.append("digest mismatch: %s" % relative)
print(json.dumps({"ok": not errors, "checked": checked, "errors": errors}, indent=2))
raise SystemExit(0 if not errors else 3)
PY
  chmod 700 -- "$TOOLS_DIR/verify_manifest.py"
}

write_metadata() {
  if run_cmd "git-head" "$REPO_ROOT" 0 git rev-parse HEAD; then
    GIT_HEAD="$(head -n 1 "$LAST_CMD_DIR/stdout.txt")"
  else
    GIT_HEAD="UNKNOWN"
  fi
  if run_cmd "git-branch" "$REPO_ROOT" 0 git branch --show-current; then
    GIT_BRANCH="$(head -n 1 "$LAST_CMD_DIR/stdout.txt")"
    [[ -n "$GIT_BRANCH" ]] || GIT_BRANCH="DETACHED"
  else
    GIT_BRANCH="UNKNOWN"
  fi
  if run_cmd "git-status" "$REPO_ROOT" 0 git status --porcelain=v1; then
    if [[ -s "$LAST_CMD_DIR/stdout.txt" ]]; then
      GIT_DIRTY="dirty"
    else
      GIT_DIRTY="clean"
    fi
  else
    GIT_DIRTY="UNKNOWN"
  fi
  if run_cmd "script-sha256" "$REPO_ROOT" 0 sha256sum -- "$SCRIPT_PATH"; then
    SCRIPT_SHA256="$(awk '{print $1}' "$LAST_CMD_DIR/stdout.txt")"
  else
    SCRIPT_SHA256="UNKNOWN"
  fi
  run_cmd "identity" "$REPO_ROOT" 0 id >/dev/null 2>&1 || true
  run_cmd "kernel" "$REPO_ROOT" 0 uname -a >/dev/null 2>&1 || true
  run_cmd "python-version" "$REPO_ROOT" 0 "$PYTHON_BIN" --version >/dev/null 2>&1 || true
  if ! run_cmd "sudo-available" "$REPO_ROOT" 0 bash -c 'command -v sudo'; then
    PRECONDITIONS_STATUS="BLOCKED"
    PRECONDITIONS_REASON="sudo is not available"
    return 1
  fi
  if ! run_cmd "python-module" "$REPO_ROOT" 0 "$PYTHON_BIN" -c \
      'import sxag.harness.c06_linux.installer as m; print(m.__file__)'; then
    PRECONDITIONS_STATUS="BLOCKED"
    PRECONDITIONS_REASON="cannot import sxag.harness.c06_linux.installer with $PYTHON_BIN"
    return 1
  fi
  PYTHON_MODULE_PATH="$(head -n 1 "$LAST_CMD_DIR/stdout.txt")"
  case "$PYTHON_MODULE_PATH" in
    "$REPO_ROOT/"*) ;;
    *)
      PRECONDITIONS_STATUS="BLOCKED"
      PRECONDITIONS_REASON="Python imported the module from outside the repo: $PYTHON_MODULE_PATH"
      return 1
      ;;
  esac

  {
    printf 'schema: %s\n' "$SCRIPT_SCHEMA"
    printf 'mode: %s\n' "$MODE"
    printf 'repo_root: %s\n' "$REPO_ROOT"
    printf 'current_user: %s\n' "$CURRENT_USER"
    printf 'script_path: %s\n' "$SCRIPT_PATH"
    printf 'script_sha256: %s\n' "$SCRIPT_SHA256"
    printf 'python: %s (%s)\n' "$PYTHON_BIN" "$PYTHON_SOURCE"
    printf 'python_module: %s\n' "$PYTHON_MODULE_PATH"
    printf 'git_head: %s\n' "$GIT_HEAD"
    printf 'git_branch: %s\n' "$GIT_BRANCH"
    printf 'git_dirty: %s\n' "$GIT_DIRTY"
    printf 'evidence_dir: %s\n' "$EVIDENCE_DIR"
  } > "$EVIDENCE_DIR/metadata.txt"
  return 0
}

check_protected_before() {
  local rc mrc ok
  run_cmd "protected-hashes-before" "$REPO_ROOT" 0 sha256sum -- "${PROTECTED_PATHS[@]}"
  rc=$?
  cp -- "$LAST_CMD_DIR/stdout.txt" "$EVIDENCE_DIR/protected-hashes-before.txt" 2>/dev/null || true
  if [[ "$rc" -ne 0 ]]; then
    PROTECTED_STATUS="BLOCKED"
    PROTECTED_REASON="protected evidence files are missing or unreadable (sha256sum rc=$rc)"
    return 1
  fi

  run_cmd "sealed-manifest-before" "$REPO_ROOT" 0 \
    "$PYTHON_BIN" "$TOOLS_DIR/verify_manifest.py" "$REPO_ROOT/$SEALED_MANIFEST_REL"
  mrc=$?
  cp -- "$LAST_CMD_DIR/stdout.txt" "$EVIDENCE_DIR/sealed-manifest-before.json" 2>/dev/null || true
  if [[ "$mrc" -ne 0 ]]; then
    PROTECTED_STATUS="BLOCKED"
    PROTECTED_REASON="sealed manifest verification failed before the run"
    return 1
  fi
  ok="$(json_get "$LAST_CMD_DIR/stdout.txt" ok)"
  if [[ "$ok" != "True" ]]; then
    PROTECTED_STATUS="BLOCKED"
    PROTECTED_REASON="sealed manifest verification did not return ok=true"
    return 1
  fi

  PROTECTED_STATUS="PASS"
  PROTECTED_REASON="protected evidence verified before the run"
  return 0
}

check_protected_after() {
  local before_status="$PROTECTED_STATUS"
  local rc mrc ok diff_rc
  run_cmd "protected-hashes-after" "$REPO_ROOT" 0 sha256sum -- "${PROTECTED_PATHS[@]}"
  rc=$?
  cp -- "$LAST_CMD_DIR/stdout.txt" "$EVIDENCE_DIR/protected-hashes-after.txt" 2>/dev/null || true
  if [[ "$rc" -ne 0 ]]; then
    PROTECTED_STATUS="BLOCKED"
    PROTECTED_REASON="protected evidence files are missing or unreadable after the run"
    return 1
  fi

  run_cmd "sealed-manifest-after" "$REPO_ROOT" 0 \
    "$PYTHON_BIN" "$TOOLS_DIR/verify_manifest.py" "$REPO_ROOT/$SEALED_MANIFEST_REL"
  mrc=$?
  cp -- "$LAST_CMD_DIR/stdout.txt" "$EVIDENCE_DIR/sealed-manifest-after.json" 2>/dev/null || true
  if [[ "$mrc" -ne 0 ]]; then
    PROTECTED_STATUS="BLOCKED"
    PROTECTED_REASON="sealed manifest verification failed after the run"
    return 1
  fi
  ok="$(json_get "$LAST_CMD_DIR/stdout.txt" ok)"
  if [[ "$ok" != "True" ]]; then
    PROTECTED_STATUS="BLOCKED"
    PROTECTED_REASON="sealed manifest verification did not return ok=true after the run"
    return 1
  fi

  run_cmd "protected-hashes-diff" "$REPO_ROOT" 0 diff -u -- \
    "$EVIDENCE_DIR/protected-hashes-before.txt" "$EVIDENCE_DIR/protected-hashes-after.txt"
  diff_rc=$?
  if [[ "$diff_rc" -ne 0 ]]; then
    PROTECTED_STATUS="BLOCKED"
    PROTECTED_REASON="protected evidence hashes changed during the run (diff rc=$diff_rc)"
    return 1
  fi
  if [[ "$before_status" != "PASS" ]]; then
    PROTECTED_STATUS="BLOCKED"
    PROTECTED_REASON="protected evidence was not verified before the run"
    return 1
  fi

  PROTECTED_STATUS="PASS"
  PROTECTED_REASON="protected evidence unchanged and sealed manifest verified"
  return 0
}

check_preexisting_components() {
  local -a found=()
  local path
  {
    printf 'path\tpresent\n'
    for path in "$LAUNCHER_PATH" "$SUDOERS_PATH" "$INSTALL_RECORD_PATH" "$TRUSTED_DIR"; do
      if [[ -e "$path" || -L "$path" ]]; then
        printf '%s\tyes\n' "$path"
        found+=("$path")
      else
        printf '%s\tno-or-unreadable\n' "$path"
      fi
    done
    printf 'allowed-residual\t%s\n' "$RUNTIME_VENV"
    printf 'allowed-residual\t%s\n' "$LOCK_PATH"
  } > "$EVIDENCE_DIR/preexisting-components.txt"

  # Metadata only: never read the root-only install record contents.
  for path in "$LAUNCHER_PATH" "$SUDOERS_PATH" "$INSTALL_RECORD_PATH" "$TRUSTED_DIR"; do
    if [[ -e "$path" || -L "$path" ]]; then
      stat -c '%n|mode=%a|owner=%U:%G|mtime=%y' -- "$path" 2>/dev/null || true
    fi
  done > "$EVIDENCE_DIR/preexisting-components-stat.txt"

  if ((${#found[@]} > 0)); then
    PRECONDITIONS_STATUS="BLOCKED"
    PRECONDITIONS_REASON="pre-existing C06 component(s): ${found[*]}; run the documented uninstall manually before retrying"
    log "Pre-existing C06 components detected. Cleanup command (owner, documented):"
    log "  sudo -- python3 -m sxag.harness.c06_linux.installer --uninstall"
    log "This script did not create, modify or remove them."
    return 1
  fi
  return 0
}

run_preflight() {
  run_cmd "preflight" "$REPO_ROOT" 0 \
    "$PYTHON_BIN" -m sxag.harness.c06_linux.runner preflight
  local rc=$?
  cp -- "$LAST_CMD_DIR/stdout.txt" "$EVIDENCE_DIR/preflight.json" 2>/dev/null || true
  if [[ "$rc" -ne 0 ]]; then
    PRECONDITIONS_STATUS="BLOCKED"
    PRECONDITIONS_REASON="non-privileged C06 preflight failed (rc=$rc)"
    return 1
  fi
  if ! json_valid "$LAST_CMD_DIR/stdout.txt"; then
    PRECONDITIONS_STATUS="BLOCKED"
    PRECONDITIONS_REASON="C06 preflight did not return valid JSON"
    return 1
  fi
  local check failed
  check="$(json_get "$LAST_CMD_DIR/stdout.txt" check)"
  failed="$(json_len "$LAST_CMD_DIR/stdout.txt" failed)"
  if [[ "$check" != "ok" || "$failed" != "0" ]]; then
    PRECONDITIONS_STATUS="BLOCKED"
    PRECONDITIONS_REASON="C06 preflight check=$check failed=$failed"
    return 1
  fi
  PRECONDITIONS_STATUS="PASS"
  PRECONDITIONS_REASON="C06 preflight ok"
  return 0
}

run_tests() {
  if [[ "$SKIP_TESTS" -eq 1 ]]; then
    TESTS_STATUS="SKIPPED"
    TESTS_RC="0"
    TESTS_SUMMARY="skipped by --skip-tests"
    PRECONDITIONS_REASON="preflight ok; targeted tests skipped"
    return 0
  fi

  run_cmd "pytest-c06" "$REPO_ROOT" 0 \
    "$PYTHON_BIN" -m pytest -q tests/test_sxag_c06_linux.py tests/test_sxag_c06_linux_integration.py
  TESTS_RC="$LAST_RC"
  TESTS_SUMMARY="$(grep -E '(passed|failed|error|no tests ran)' "$LAST_CMD_DIR/stdout.txt" | tail -n 1 || true)"
  if [[ -z "$TESTS_SUMMARY" ]]; then
    TESTS_SUMMARY="see commands output"
  fi
  if [[ "$TESTS_RC" -ne 0 ]]; then
    TESTS_STATUS="BLOCKED"
    PRECONDITIONS_STATUS="BLOCKED"
    PRECONDITIONS_REASON="targeted C06 tests failed (rc=$TESTS_RC)"
    return 1
  fi
  TESTS_STATUS="PASS"
  PRECONDITIONS_REASON="C06 preflight ok; targeted tests passed"
  return 0
}

# ---------------------------------------------------------------------------
# Privileged steps (only reached with --execute after confirmation)
# ---------------------------------------------------------------------------
run_installer_check() {
  run_cmd "installer-check" "$REPO_ROOT" 1 "${SUDO_INSTALL_CHECK[@]}"
  INSTALL_CHECK_RC="$LAST_RC"
  cp -- "$LAST_CMD_DIR/stdout.txt" "$EVIDENCE_DIR/installer-check.json" 2>/dev/null || true

  if [[ "$INSTALL_CHECK_RC" -ne 0 ]]; then
    INSTALL_CHECK_STATUS="BLOCKED"
    return 1
  fi
  if ! json_valid "$LAST_CMD_DIR/stdout.txt"; then
    INSTALL_CHECK_STATUS="BLOCKED"
    return 1
  fi
  local check
  check="$(json_get "$LAST_CMD_DIR/stdout.txt" check)"
  if [[ "$check" != "ok" ]]; then
    INSTALL_CHECK_STATUS="BLOCKED"
    return 1
  fi

  local repo_driver
  repo_driver="$("$PYTHON_BIN" -c '
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
for item in d.get("results", []):
    if item.get("name") == "fichier dépôt driver.py":
        print(item.get("detail", ""))
        break
' "$LAST_CMD_DIR/stdout.txt" 2>/dev/null)"
  if [[ "$repo_driver" != "$REPO_ROOT/sxag/harness/c06_linux/driver.py" ]]; then
    INSTALL_CHECK_STATUS="BLOCKED"
    return 1
  fi

  INSTALL_CHECK_STATUS="PASS"
  return 0
}

run_install() {
  INSTALL_ATTEMPTED=1
  run_cmd "installer-install" "$REPO_ROOT" 1 "${SUDO_INSTALL[@]}"
  INSTALL_RC="$LAST_RC"
  cp -- "$LAST_CMD_DIR/stdout.txt" "$EVIDENCE_DIR/installer-install.json" 2>/dev/null || true

  if [[ "$INSTALL_RC" -ne 0 ]]; then
    INSTALL_STATUS="BLOCKED"
    return 1
  fi
  if ! json_valid "$LAST_CMD_DIR/stdout.txt"; then
    INSTALL_STATUS="BLOCKED"
    return 1
  fi
  local install_ok
  install_ok="$(json_get "$LAST_CMD_DIR/stdout.txt" install)"
  if [[ "$install_ok" != "ok" ]]; then
    INSTALL_STATUS="BLOCKED"
    return 1
  fi

  INSTALL_RULE_USER="$(json_get "$LAST_CMD_DIR/stdout.txt" rule_user)"
  INSTALL_REPO="$(json_get "$LAST_CMD_DIR/stdout.txt" repo)"
  INSTALL_RUNTIME_PYTHON="$(json_get "$LAST_CMD_DIR/stdout.txt" runtime_python)"
  INSTALL_LAUNCHER_PATH="$("$PYTHON_BIN" -c '
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
print((d.get("launcher") or {}).get("path", ""))
' "$LAST_CMD_DIR/stdout.txt" 2>/dev/null)"

  if [[ "$INSTALL_RULE_USER" != "$CURRENT_USER" ]]; then
    INSTALL_STATUS="BLOCKED"
    return 1
  fi
  if [[ "$INSTALL_REPO" != "$REPO_ROOT" ]]; then
    INSTALL_STATUS="BLOCKED"
    return 1
  fi
  case "$INSTALL_RUNTIME_PYTHON" in
    "$RUNTIME_VENV/"*) ;;
    *)
      INSTALL_STATUS="BLOCKED"
      return 1
      ;;
  esac
  if [[ "$INSTALL_LAUNCHER_PATH" != "$LAUNCHER_PATH" ]]; then
    INSTALL_STATUS="BLOCKED"
    return 1
  fi

  INSTALL_STATUS="PASS"
  return 0
}

run_launcher() {
  run_cmd "launcher" "$REPO_ROOT" 1 "${SUDO_RUN[@]}"
  RUN_RC="$LAST_RC"
  cp -- "$LAST_CMD_DIR/stdout.txt" "$EVIDENCE_DIR/launcher-summary.json" 2>/dev/null || true

  if ! json_valid "$LAST_CMD_DIR/stdout.txt"; then
    RUN_STATUS="BLOCKED"
    return 1
  fi

  RUN_VERDICT="$(json_get "$LAST_CMD_DIR/stdout.txt" verdict)"
  RUN_CODE="$(json_get "$LAST_CMD_DIR/stdout.txt" code)"
  RUN_ID="$(json_get "$LAST_CMD_DIR/stdout.txt" run_id)"
  RUN_ERRORS_COUNT="$(json_len "$LAST_CMD_DIR/stdout.txt" errors)"

  local evidence_path evidence_rel expected
  evidence_path="$(json_get "$LAST_CMD_DIR/stdout.txt" evidence_path)"
  evidence_rel="$(json_get "$LAST_CMD_DIR/stdout.txt" evidence_dir)"
  if [[ -z "$evidence_path" && -n "$evidence_rel" ]]; then
    evidence_path="$REPO_ROOT/$evidence_rel"
  fi
  if [[ -n "$evidence_path" ]]; then
    NATIVE_BUNDLE="$(readlink -f -- "$evidence_path" 2>/dev/null || printf '%s' "$evidence_path")"
  fi

  case "$RUN_RC" in
    0) expected="PASS" ;;
    1) expected="FAIL" ;;
    2) expected="BLOCKED" ;;
    *) expected="UNKNOWN" ;;
  esac
  if [[ "$RUN_VERDICT" != "$expected" ]]; then
    RUN_STATUS="BLOCKED"
    return 1
  fi
  case "$RUN_VERDICT" in
    PASS|FAIL|BLOCKED) RUN_STATUS="$RUN_VERDICT" ;;
    *) RUN_STATUS="BLOCKED"; return 1 ;;
  esac

  if [[ -z "$NATIVE_BUNDLE" || ! -d "$NATIVE_BUNDLE" ]]; then
    RUN_STATUS="BLOCKED"
    return 1
  fi
  return 0
}

verify_bundle() {
  local phase="$1"
  local dir="$2"
  local rc verify verdict files
  run_cmd "verify-bundle-$phase" "$REPO_ROOT" 0 \
    "$PYTHON_BIN" -m sxag.harness.c06_linux.runner verify-bundle --evidence-dir "$dir"
  rc=$?
  cp -- "$LAST_CMD_DIR/stdout.txt" "$EVIDENCE_DIR/verify-$phase.json" 2>/dev/null || true

  if [[ "$phase" == "native" ]]; then
    VERIFY_NATIVE_RC="$rc"
  else
    VERIFY_COPY_RC="$rc"
  fi

  if [[ "$rc" -ne 0 ]]; then
    if [[ "$phase" == "native" ]]; then VERIFY_NATIVE_STATUS="BLOCKED"; else VERIFY_COPY_STATUS="BLOCKED"; fi
    return 1
  fi
  if ! json_valid "$LAST_CMD_DIR/stdout.txt"; then
    if [[ "$phase" == "native" ]]; then VERIFY_NATIVE_STATUS="BLOCKED"; else VERIFY_COPY_STATUS="BLOCKED"; fi
    return 1
  fi

  verify="$(json_get "$LAST_CMD_DIR/stdout.txt" verify)"
  verdict="$(json_get "$LAST_CMD_DIR/stdout.txt" verdict)"
  files="$(json_get "$LAST_CMD_DIR/stdout.txt" files_checked)"
  if [[ "$verify" != "ok" || "$verdict" != "$RUN_VERDICT" ]]; then
    if [[ "$phase" == "native" ]]; then VERIFY_NATIVE_STATUS="BLOCKED"; else VERIFY_COPY_STATUS="BLOCKED"; fi
    return 1
  fi
  if [[ ! "$files" =~ ^[0-9]+$ || "$files" -le 0 ]]; then
    if [[ "$phase" == "native" ]]; then VERIFY_NATIVE_STATUS="BLOCKED"; else VERIFY_COPY_STATUS="BLOCKED"; fi
    return 1
  fi

  if [[ "$phase" == "native" ]]; then
    VERIFY_NATIVE_STATUS="PASS"
    VERIFY_NATIVE_FILES="$files"
  else
    VERIFY_COPY_STATUS="PASS"
    VERIFY_COPY_FILES="$files"
  fi
  return 0
}

copy_bundle() {
  if [[ -z "$NATIVE_BUNDLE" || ! -d "$NATIVE_BUNDLE" ]]; then
    BUNDLE_COPY_STATUS="BLOCKED"
    return 1
  fi
  if [[ -e "$EVIDENCE_DIR/bundle" ]]; then
    BUNDLE_COPY_STATUS="BLOCKED"
    return 1
  fi

  run_cmd "copy-bundle" "$REPO_ROOT" 0 \
    cp -a --no-preserve=ownership -- "$NATIVE_BUNDLE" "$EVIDENCE_DIR/bundle"
  local rc=$?
  if [[ "$rc" -ne 0 ]]; then
    BUNDLE_COPY_STATUS="BLOCKED"
    return 1
  fi
  BUNDLE_COPY_STATUS="PASS"
  BUNDLE_COPY_PATH="$EVIDENCE_DIR/bundle"
  return 0
}

run_cleanup() {
  if [[ "$INSTALL_ATTEMPTED" -eq 0 ]]; then
    CLEANUP_STATUS="NOT_REQUIRED"
    CLEANUP_REASON="no install was attempted"
    return 0
  fi
  if [[ "$CLEANUP_DONE" -eq 1 ]]; then
    return 0
  fi

  run_cmd "uninstall" "$REPO_ROOT" 1 "${SUDO_UNINSTALL[@]}"
  CLEANUP_RC="$LAST_RC"
  CLEANUP_DONE=1
  cp -- "$LAST_CMD_DIR/stdout.txt" "$EVIDENCE_DIR/uninstall.json" 2>/dev/null || true

  if [[ "$CLEANUP_RC" -ne 0 ]]; then
    CLEANUP_STATUS="BLOCKED"
    CLEANUP_REASON="documented uninstall failed (rc=$CLEANUP_RC)"
    return 1
  fi
  if ! json_valid "$LAST_CMD_DIR/stdout.txt"; then
    CLEANUP_STATUS="BLOCKED"
    CLEANUP_REASON="documented uninstall did not return valid JSON"
    return 1
  fi
  local uninstall_ok
  uninstall_ok="$(json_get "$LAST_CMD_DIR/stdout.txt" uninstall)"
  if [[ "$uninstall_ok" != "ok" ]]; then
    CLEANUP_STATUS="BLOCKED"
    CLEANUP_REASON="documented uninstall did not report uninstall=ok"
    return 1
  fi

  CLEANUP_STATUS="PASS"
  CLEANUP_REASON="documented uninstall completed; venv and lock are kept upstream"
  return 0
}

# ---------------------------------------------------------------------------
# Argument parsing and entry point
# ---------------------------------------------------------------------------
parse_args() {
  while (($#)); do
    case "$1" in
      --plan)
        if [[ "$MODE_SET" -eq 1 && "$MODE" != "plan" ]]; then
          printf 'ERROR: --plan and --execute are mutually exclusive.\n' >&2
          exit 2
        fi
        MODE="plan"
        MODE_SET=1
        ;;
      --execute)
        if [[ "$MODE_SET" -eq 1 && "$MODE" != "execute" ]]; then
          printf 'ERROR: --plan and --execute are mutually exclusive.\n' >&2
          exit 2
        fi
        MODE="execute"
        MODE_SET=1
        ;;
      --yes)
        ASSUME_YES=1
        ;;
      --skip-tests)
        SKIP_TESTS=1
        ;;
      --evidence-root)
        shift
        if (($# == 0)); then
          printf 'ERROR: --evidence-root requires a directory.\n' >&2
          exit 2
        fi
        EVIDENCE_ROOT_OVERRIDE="$1"
        ;;
      --help|-h)
        usage
        exit 0
        ;;
      *)
        printf 'ERROR: unknown option: %s\n' "$1" >&2
        usage >&2
        exit 2
        ;;
    esac
    shift
  done
}

main() {
  parse_args "$@"

  if [[ "$EUID" -eq 0 ]]; then
    printf 'ERROR: do not run this script as root or via sudo bash.\n' >&2
    printf 'Run it as the normal user; it invokes sudo only for the four documented C06 commands.\n' >&2
    exit 2
  fi

  SCRIPT_PATH="$(readlink -f -- "${BASH_SOURCE[0]}" 2>/dev/null || printf '%s' "${BASH_SOURCE[0]}")"
  SCRIPT_DIR="$(cd -- "$(dirname -- "$SCRIPT_PATH")" && pwd -P)"
  REPO_ROOT="$(find_repo_root "$SCRIPT_DIR")" || {
    printf 'ERROR: cannot locate the sentinelX repository from %s\n' "$SCRIPT_DIR" >&2
    exit 2
  }
  CURRENT_USER="$(id -un)"

  resolve_evidence_root
  create_evidence_dir
  trap cleanup_on_exit EXIT INT TERM

  select_python
  write_manifest_helper
  write_plan

  if ! write_metadata; then
    finalize_status
    finalize
    exit "$FINAL_EXIT_CODE"
  fi
  if ! check_protected_before; then
    PRECONDITIONS_STATUS="BLOCKED"
    PRECONDITIONS_REASON="$PROTECTED_REASON"
    finalize_status
    finalize
    exit "$FINAL_EXIT_CODE"
  fi
  if ! check_preexisting_components; then
    check_protected_after || true
    finalize_status
    finalize
    exit "$FINAL_EXIT_CODE"
  fi
  if ! run_preflight; then
    check_protected_after || true
    finalize_status
    finalize
    exit "$FINAL_EXIT_CODE"
  fi
  if ! run_tests; then
    check_protected_after || true
    finalize_status
    finalize
    exit "$FINAL_EXIT_CODE"
  fi

  if [[ "$MODE" == "plan" ]]; then
    check_protected_after || true
    finalize_status
    finalize
    exit "$FINAL_EXIT_CODE"
  fi

  if ! confirm_execution; then
    SCENARIO_STATUS="NOT_EXECUTED"
    FINAL_STATUS="BLOCKED"
    FINAL_REASON="owner declined the privileged execution; no sudo command was run"
    finalize
    exit "$FINAL_EXIT_CODE"
  fi

  if ! run_installer_check; then
    run_cleanup || true
    check_protected_after || true
    finalize_status
    finalize
    exit "$FINAL_EXIT_CODE"
  fi

  if ! run_install; then
    run_cleanup || true
    check_protected_after || true
    finalize_status
    finalize
    exit "$FINAL_EXIT_CODE"
  fi

  run_launcher || true
  if [[ -n "$NATIVE_BUNDLE" && -d "$NATIVE_BUNDLE" ]]; then
    verify_bundle "native" "$NATIVE_BUNDLE" || true
    copy_bundle || true
    if [[ "$BUNDLE_COPY_STATUS" == "PASS" ]]; then
      verify_bundle "copy" "$BUNDLE_COPY_PATH" || true
    else
      VERIFY_COPY_STATUS="BLOCKED"
    fi
  else
    VERIFY_NATIVE_STATUS="BLOCKED"
    BUNDLE_COPY_STATUS="BLOCKED"
    VERIFY_COPY_STATUS="BLOCKED"
  fi

  run_cleanup || true
  check_protected_after || true
  finalize_status
  finalize
  exit "$FINAL_EXIT_CODE"
}

main "$@"

