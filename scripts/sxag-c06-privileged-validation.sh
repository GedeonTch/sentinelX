#!/usr/bin/env bash
# =============================================================================
# SXAG Lot 5 — C06 privileged validation wrapper
#
# Purpose
#   Prepare and run, only when the owner explicitly asks for it, the documented
#   privileged C06 scenario for the OpenCode Desktop Lot 5 delivery
#   (version-neutral D3 contract, runtime_id opencode-desktop) by verifying and
#   reusing the conforming pre-existing Lot 4B C06 installation. The agent must
#   never execute the privileged scenario; this script is for the owner to
#   review and run from the normal user account.
#
# Source of truth
#   - agent-exchange/SXAG-LOT5-BLOCKED-RECONCILIATION.md
#   - sxag/harness/c06_linux/README.md
#   - agent-exchange/SXAG-LOT5-C06-PREEXISTING-COMPONENTS-INVESTIGATION.md
#
# Usage
#   bash scripts/sxag-c06-privileged-validation.sh --plan
#       Default. Runs read-only/non-privileged preconditions and tests, prints
#       the exact privileged commands, and stops. No sudo is invoked.
#
#   bash scripts/sxag-c06-privileged-validation.sh --execute
#       Verifies the pre-existing installation (read-only root-only file reads,
#       metadata/hash checks), runs the documented installer --check, launches
#       the real C06 scenario and collects the results and bundle. Sudo is
#       invoked only for the four exact commands listed below; the sudo password
#       is typed by the owner in the terminal and is never captured or logged.
#
#   Options: --yes (skip the interactive confirmation), --skip-tests,
#            --evidence-root DIR, --help.
#
# Privileged commands (exact: read-only verification, then the documented run)
#   1. sudo -- /usr/bin/cat -- /etc/sudoers.d/sxag-c06
#   2. sudo -- /usr/bin/cat -- /etc/sxag/c06-install.json
#   3. sudo -- python3 -m sxag.harness.c06_linux.installer --check
#   4. sudo -- /usr/local/sbin/sxag-c06-run
#
# Safety properties
#   - The script refuses to run as root or via `sudo bash script`.
#   - It reuses the existing Lot 4B installation; it never installs, reinstalls,
#     rebuilds the venv, uninstalls, or deletes residual c06-* accounts/HOMEs.
#   - It does not launch OpenCode Desktop as root and does not use
#     `sudo opencode`, `sudo ai.opencode` or any equivalent.
#   - It does not invoke apt/dnf/pip itself and does not change global Desktop
#     configuration. The documented launcher creates and removes an ephemeral
#     system account and systemd scope per its own fail-closed behavior.
#   - It does not delete data, reboot, change system permissions, or perform
#     automatic repair when a verification fails.
#   - It never modifies the historical RunResult, the sealed evidence manifest
#     or the previous Lot 5 evidence; their SHA-256 values and the sealed
#     historical manifest are verified before and after the run. New evidence
#     is written under sxag/evidence/lot-5/opencode-desktop/ without touching
#     sxag/evidence/lot-5/desktop-2.5.1/.
#
# Exit codes
#   0  PASS, or plan mode with all non-privileged preconditions satisfied
#   1  FAIL (launcher/verifier functional verdict)
#   2  BLOCKED (precondition, existing installation, verification, integrity issue)
# =============================================================================

set -u -o pipefail

# ---------------------------------------------------------------------------
# Fixed mission constants
# ---------------------------------------------------------------------------
readonly SCRIPT_SCHEMA="sxag-c06-privileged-wrapper-v2"
readonly DEFAULT_EVIDENCE_REL="sxag/evidence/lot-5/opencode-desktop/c06-privileged"
readonly SEALED_MANIFEST_REL="sxag/evidence/lot-5/desktop-2.5.1/manifest.json"
readonly SUDOERS_PATH="/etc/sudoers.d/sxag-c06"
readonly INSTALL_RECORD_PATH="/etc/sxag/c06-install.json"

readonly SUDO_READ_SUDOERS=(/usr/bin/cat -- /etc/sudoers.d/sxag-c06)
readonly SUDO_READ_RECORD=(/usr/bin/cat -- /etc/sxag/c06-install.json)
readonly SUDO_INSTALL_CHECK=(python3 -m sxag.harness.c06_linux.installer --check)
readonly SUDO_RUN=(/usr/local/sbin/sxag-c06-run)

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
EXISTING_STATUS="NOT_RUN"
EXISTING_REASON="not checked"
EXISTING_PHASE=""
EXISTING_REPORT=""
EXISTING_REPO_PATH=""
EXISTING_LAUNCHER_SHA256=""
EXISTING_SUDOERS_SHA256=""
EXISTING_RECORD_SHA256=""
ROOT_ONLY_STATUS="NOT_RUN"
ROOT_ONLY_REASON="not read"
SUDOERS_READ_RC=""
RECORD_READ_RC=""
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
SCENARIO_STATUS="NOT_EXECUTED"
FINAL_STATUS="BLOCKED"
FINAL_REASON="not finalized"
FINAL_EXIT_CODE=2
FINALIZED=0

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
  --plan       Default. Read-only/non-privileged preconditions, metadata check
               and tests only. Prints the exact privileged commands. No sudo is
               invoked; root-only file contents are not read.
  --execute    Verifies the conforming pre-existing Lot 4B installation
               (including the two root-only files read with sudo cat, read-only),
               runs installer --check and the real C06 launcher, then collects
               the launcher results and a copy of the native bundle.
               Never installs, reinstalls, rebuilds, uninstalls or deletes
               residual accounts.

Options:
  --yes             Skip the interactive confirmation (not recommended).
  --skip-tests      Skip the two targeted C06 test files.
  --evidence-root   Override the timestamped evidence parent directory.
  --help            Show this help.

Evidence (default, architecture version-neutre):
  sxag/evidence/lot-5/opencode-desktop/c06-privileged/<UTC timestamp>/
  Native launcher bundle: <record repo_path>/sxag/evidence/lot-4b/<run_id>/
                          (for the Lot 4B install: /home/anonymous/sentinelX-lot4b/...)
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
    printf 'Existing installation mode: verify and reuse only (no install/uninstall)\n'
    printf '\nNon-privileged commands:\n'
    printf '  %q -m sxag.harness.c06_linux.runner preflight\n' "$PYTHON_BIN"
    if [[ "$SKIP_TESTS" -eq 1 ]]; then
      printf '  [tests skipped by --skip-tests]\n'
    else
      printf '  %q -m pytest -q tests/test_sxag_c06_linux.py tests/test_sxag_c06_linux_integration.py\n' "$PYTHON_BIN"
    fi
    printf '  %q %s --phase metadata --user %s --repo-root %s\n' "$PYTHON_BIN" "$TOOLS_DIR/verify_existing_install.py" "$CURRENT_USER" "$REPO_ROOT"
    printf '  %q %s --phase full ... (after read-only root-only file capture)\n' "$PYTHON_BIN" "$TOOLS_DIR/verify_existing_install.py"
    printf '  %q -m sxag.harness.c06_linux.runner verify-bundle --evidence-dir <native-bundle>\n' "$PYTHON_BIN"
    printf '  cp -a --no-preserve=ownership <native-bundle> %s/bundle\n' "$EVIDENCE_DIR"
    printf '  %q -m sxag.harness.c06_linux.runner verify-bundle --evidence-dir %s/bundle\n' "$PYTHON_BIN" "$EVIDENCE_DIR"
    printf '  sha256sum <protected-evidence-paths> (before and after)\n'
    printf '\nPrivileged commands (exact, read-only verification then documented run):\n'
    printf '  sudo -- /usr/bin/cat -- /etc/sudoers.d/sxag-c06\n'
    printf '  sudo -- /usr/bin/cat -- /etc/sxag/c06-install.json\n'
    printf '  sudo -- python3 -m sxag.harness.c06_linux.installer --check\n'
    printf '  sudo -- /usr/local/sbin/sxag-c06-run\n'
    printf '\nNotes:\n'
    printf '  - The existing Lot 4B installation is verified and reused; this script\n'
    printf '    never runs installer, --uninstall or --rebuild-venv, and never deletes\n'
    printf '    residual c06-* accounts or HOMEs.\n'
    printf '  - The two sudo cat commands only read the root-only sudoers fragment and\n'
    printf '    installation record so they can be validated read-only; nothing is modified.\n'
    printf '  - installer --check is read-only root preflight.\n'
    printf '  - The launcher creates and removes an ephemeral system account and scope\n'
    printf '    per its documented fail-closed behavior; no OpenCode Desktop root launch.\n'
    printf '  - --plan does not invoke sudo; root-only file verification happens only\n'
    printf '    after owner confirmation in --execute.\n'
    printf '  - The sudo password is entered in the terminal and is never captured.\n'
    printf '  - On any failed check the script stops BLOCKED with a precise reason; it\n'
    printf '    performs no automatic repair, reinstall, deletion or uninstall.\n'
  } > "$PLAN_TXT"
  printf '\n--- Planned privileged commands (exact) ---\n'
  printf '  sudo -- /usr/bin/cat -- /etc/sudoers.d/sxag-c06\n'
  printf '  sudo -- /usr/bin/cat -- /etc/sxag/c06-install.json\n'
  printf '  sudo -- python3 -m sxag.harness.c06_linux.installer --check\n'
  printf '  sudo -- /usr/local/sbin/sxag-c06-run\n'
  printf 'Plan written to: %s\n' "$PLAN_TXT"
}

confirm_execution() {
  if [[ "$ASSUME_YES" -eq 1 ]]; then
    log "Confirmation skipped by --yes."
    return 0
  fi
  printf '\n'
  printf 'The next steps reuse the conforming pre-existing Lot 4B installation.\n'
  printf 'Sudo is used for exactly four commands: two read-only root-only file reads\n'
  printf '(/etc/sudoers.d/sxag-c06 and /etc/sxag/c06-install.json), the read-only\n'
  printf 'installer --check, and the documented /usr/local/sbin/sxag-c06-run run.\n'
  printf 'Nothing is installed, reinstalled, rebuilt or uninstalled. No package\n'
  printf 'manager is invoked and no residual c06-* account or HOME is deleted.\n'
  printf 'The launcher creates and removes an ephemeral system account and systemd\n'
  printf 'scope per its fail-closed behavior. No OpenCode Desktop process is\n'
  printf 'launched as root.\n'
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
          "$EXISTING_STATUS" == "METADATA_PASS" && \
          "$PROTECTED_STATUS" == "PASS" ]]; then
      SCENARIO_STATUS="NOT_EXECUTED"
      FINAL_STATUS="NOT_EXECUTED"
      FINAL_REASON="plan mode only; no privileged command was executed and root-only file contents were not read"
    else
      SCENARIO_STATUS="BLOCKED"
      FINAL_STATUS="BLOCKED"
      if [[ "$PRECONDITIONS_STATUS" != "PASS" ]]; then
        FINAL_REASON="plan preconditions failed: $PRECONDITIONS_REASON"
      elif [[ "$EXISTING_STATUS" != "METADATA_PASS" ]]; then
        FINAL_REASON="existing installation metadata check failed: $EXISTING_REASON"
      elif [[ "$PROTECTED_STATUS" != "PASS" ]]; then
        FINAL_REASON="protected evidence: $PROTECTED_REASON"
      else
        FINAL_REASON="plan checks did not all pass: $PRECONDITIONS_REASON"
      fi
    fi
    return 0
  fi

  case "$RUN_STATUS" in
    PASS|FAIL|BLOCKED) SCENARIO_STATUS="$RUN_STATUS" ;;
    *) SCENARIO_STATUS="NOT_EXECUTED" ;;
  esac

  if [[ "$PRECONDITIONS_STATUS" != "PASS" ]]; then
    FINAL_STATUS="BLOCKED"
    FINAL_REASON="preconditions: $PRECONDITIONS_REASON"
  elif [[ "$EXISTING_STATUS" != "PASS" ]]; then
    FINAL_STATUS="BLOCKED"
    FINAL_REASON="existing installation verification: $EXISTING_REASON"
  elif [[ "$ROOT_ONLY_STATUS" != "PASS" ]]; then
    FINAL_STATUS="BLOCKED"
    FINAL_REASON="root-only verification: $ROOT_ONLY_REASON"
  elif [[ "$INSTALL_CHECK_STATUS" != "PASS" ]]; then
    FINAL_STATUS="BLOCKED"
    FINAL_REASON="installer --check did not pass (rc=${INSTALL_CHECK_RC:-unknown})"
  elif [[ "$RUN_STATUS" == "BLOCKED" ]]; then
    FINAL_STATUS="BLOCKED"
    FINAL_REASON="launcher returned BLOCKED (rc=$RUN_RC, run_id=${RUN_ID:-unknown}, errors=$RUN_ERRORS_COUNT)"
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
  export C06_EXISTING_STATUS="$EXISTING_STATUS"
  export C06_EXISTING_REASON="$EXISTING_REASON"
  export C06_EXISTING_PHASE="$EXISTING_PHASE"
  export C06_EXISTING_REPORT="$EXISTING_REPORT"
  export C06_EXISTING_REPO="$EXISTING_REPO_PATH"
  export C06_EXISTING_LAUNCHER_SHA="$EXISTING_LAUNCHER_SHA256"
  export C06_EXISTING_SUDOERS_SHA="$EXISTING_SUDOERS_SHA256"
  export C06_EXISTING_RECORD_SHA="$EXISTING_RECORD_SHA256"
  export C06_ROOT_ONLY_STATUS="$ROOT_ONLY_STATUS"
  export C06_ROOT_ONLY_REASON="$ROOT_ONLY_REASON"
  export C06_SUDOERS_READ_RC="$SUDOERS_READ_RC"
  export C06_RECORD_READ_RC="$RECORD_READ_RC"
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
  export C06_SCENARIO_STATUS="$SCENARIO_STATUS"
  export C06_FINAL_STATUS="$FINAL_STATUS"
  export C06_FINAL_REASON="$FINAL_REASON"
  export C06_FINAL_EXIT_CODE="$FINAL_EXIT_CODE"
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
    "The existing Lot 4B installation is verified and reused read-only; this script never installs, reinstalls, rebuilds the venv, uninstalls, or deletes residual c06-* accounts/HOMEs.",
    "No package manager is invoked directly and no pip/PyPI access is performed by this script.",
    "The two root-only files are read via sudo cat for verification only; their contents are captured in the 0700 evidence directory.",
    "The launcher creates and removes an ephemeral system account and systemd scope per its documented fail-closed behavior; no OpenCode Desktop process is launched as root.",
    "The launcher/verifier verdict is reported for owner review; a FAIL may be the expected case-C detection.",
]
if env("C06_SKIP_TESTS") == "1":
    limitations.append("The two targeted C06 test files were skipped by --skip-tests.")
if env("C06_GIT_DIRTY") not in ("clean", "UNKNOWN"):
    limitations.append("The repository was dirty at run time; the launcher records repo_dirty.")

next_steps = []
if final_status == "NOT_EXECUTED":
    next_steps = [
        "Review plan.txt, the static review report and existing-installation metadata.",
        "Run the same script with --execute from the normal user account when ready; root-only file contents are verified read-only at that point.",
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
        "No automatic repair, reinstall, uninstall or account deletion is attempted by this script.",
        "Fix the reported precondition or verification issue before a new explicit owner attempt.",
    ]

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
    "existing_installation": {
        "status": env("C06_EXISTING_STATUS"),
        "reason": env("C06_EXISTING_REASON"),
        "phase": env("C06_EXISTING_PHASE"),
        "report": env("C06_EXISTING_REPORT"),
        "repo_path": env("C06_EXISTING_REPO"),
        "launcher_sha256": env("C06_EXISTING_LAUNCHER_SHA"),
        "sudoers_sha256": env("C06_EXISTING_SUDOERS_SHA"),
        "install_record_sha256": env("C06_EXISTING_RECORD_SHA"),
    },
    "root_only_files": {
        "status": env("C06_ROOT_ONLY_STATUS"),
        "reason": env("C06_ROOT_ONLY_REASON"),
        "sudoers_read_exit_code": as_int(env("C06_SUDOERS_READ_RC")),
        "install_record_read_exit_code": as_int(env("C06_RECORD_READ_RC")),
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
    "action": "verify-and-reuse-existing-lot-4b-installation",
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
    "documented_installer_may_use_pip": False,
    "installer_invoked": False,
    "uninstall_invoked": False,
    "rebuild_venv_invoked": False,
    "residual_accounts_removed": False,
    "automatic_repair_attempted": False,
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
  printf '\n'
  printf 'Existing installation: %s (%s)\n' "$EXISTING_STATUS" "$EXISTING_REASON"
  printf '  install repo_path: %s\n' "${EXISTING_REPO_PATH:-unknown}"
  printf 'Root-only files: %s (%s)\n' "$ROOT_ONLY_STATUS" "$ROOT_ONLY_REASON"
  printf 'Installer check: %s\n' "$INSTALL_CHECK_STATUS"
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
  printf 'Installation action: verify and reuse only (no install/uninstall/reinstall)\n'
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
    printf 'No automatic repair, reinstall, uninstall or account deletion was attempted.\n'
  elif [[ "$FINAL_STATUS" == "NOT_EXECUTED" ]]; then
    printf 'Note: plan mode only. No privileged command was executed and root-only\n'
    printf 'file contents remain unread until the owner runs --execute.\n'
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

  if [[ "$FINALIZED" -eq 0 ]]; then
    FINAL_STATUS="BLOCKED"
    if [[ -z "$FINAL_REASON" || "$FINAL_REASON" == "not finalized" ]]; then
      FINAL_REASON="script interrupted or exited before completion; no automatic repair, reinstall, uninstall or deletion attempted"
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
    "$REPO_ROOT/sxag/evidence/lot-5/desktop-2.5.1/c06-privileged"|"$REPO_ROOT/sxag/evidence/lot-5/desktop-2.5.1/c06-privileged/"*|\
    "$REPO_ROOT/sxag/evidence"|"$REPO_ROOT/sxag/evidence/lot-5"|"$REPO_ROOT/sxag/evidence/lot-5/desktop-2.5.1"|\
    "$REPO_ROOT/sxag/evidence/lot-5/opencode-desktop"|\
    "$REPO_ROOT/sxag/evidence/lot-5/opencode-desktop/functional"|"$REPO_ROOT/sxag/evidence/lot-5/opencode-desktop/functional/"*|\
    "$REPO_ROOT/sxag/evidence/lot-5/opencode-desktop/operational-"*|\
    "$REPO_ROOT/sxag/evidence/lot-5/opencode-desktop/native-skills"|"$REPO_ROOT/sxag/evidence/lot-5/opencode-desktop/native-skills/"*|\
    "$REPO_ROOT/sxag/evidence/lot-5/opencode-desktop/task-router"|"$REPO_ROOT/sxag/evidence/lot-5/opencode-desktop/task-router/"*|\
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
  tools/verify_existing_install.py
                            read-only verifier for the pre-existing Lot 4B
                            C06 installation and its root-only file contents
  protected-hashes-*.txt    SHA-256 of the protected Lot 5 evidence
  sealed-manifest-*.json    result of the sealed manifest verification
  preflight.json            non-privileged C06 preflight output
  existing-installation-metadata.json
                            non-privileged metadata/hash check report
  existing-install-sudoers.txt
                            read-only capture of /etc/sudoers.d/sxag-c06
  existing-install-record.json
                            read-only capture of /etc/sxag/c06-install.json
  existing-installation-check.json
                            full verification report (components + root-only files)
  installer-check.json      root preflight output (--check, read-only)
  launcher-summary.json     launcher summary (run_id, verdict, evidence path)
  verify-native.json        verify-bundle on the native launcher bundle
  verify-copy.json          verify-bundle on the dedicated copy
  bundle/                   dedicated copy of the native launcher bundle
  summary.json              structured final summary
  summary.txt               human-readable final summary

The existing Lot 4B installation is verified and reused; it is never
installed, reinstalled, rebuilt, uninstalled or deleted by this script.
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

write_existing_install_helper() {
  cat > "$TOOLS_DIR/verify_existing_install.py" <<'PY'
#!/usr/bin/env python3
"""Read-only verifier for the pre-existing Lot 4B C06 installation.

This helper never modifies the system. In ``metadata`` phase it only inspects
filesystem metadata and readable hashes (launcher, trusted judge, runtime venv,
sudoers/install record metadata). In ``full`` phase it additionally validates
the content of the two root-only files already captured read-only by the owner
wrapper with sudo cat.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import stat
import sys
from pathlib import Path

LAUNCHER_PATH = "/usr/local/sbin/sxag-c06-run"
SUDOERS_PATH = "/etc/sudoers.d/sxag-c06"
INSTALL_RECORD_PATH = "/etc/sxag/c06-install.json"
TRUSTED_DIR = "/opt/sxag-c06/trusted"
RUNTIME_VENV = "/opt/sxag-c06/venv"
RUNTIME_PYTHON = "/opt/sxag-c06/venv/bin/python"
SUITE_VERSION = "4b.1"
INSTALL_RECORD_MAGIC = "sxag-c06-install-record-v1"

EXPECTED_LAUNCHER_SHA256 = "d52e4e79857bb1f7c653660ff7cef4ab812aa1f8d6d2653c58250991b866d799"
EXPECTED_TRUSTED_SHA256 = {
    "constants.py": "9e969b33603a04e5ff17a0f1ded94672a7e23aeff4eea4f08dd3ca72d3f4bd24",
    "proof.py": "f8fd688b87b8c330442ab8889ef0223c1c474c2b3cb7a3f46b5997d98fa5cf2b",
    "verify.py": "0da034c32f12242f2992a18711f7bb04c894a2abc861a15bdfd535300b8a2010",
}
EXPECTED_REPO_FILES_SHA256 = {
    "constants.py": EXPECTED_TRUSTED_SHA256["constants.py"],
    "driver.py": "928d84c3d8b0e259432379e568dee421281ddda8a34d789a9655db7da69cc9f7",
    "launcher.py": EXPECTED_LAUNCHER_SHA256,
    "proof.py": EXPECTED_TRUSTED_SHA256["proof.py"],
    "verify.py": EXPECTED_TRUSTED_SHA256["verify.py"],
}
EXPECTED_RECORD_KEYS = {
    "magic",
    "version",
    "suite_version",
    "launcher_path",
    "launcher_sha256",
    "sudoers_path",
    "sudoers_sha256",
    "trusted_dir",
    "trusted_sha256",
    "repo_path",
    "runtime_python",
    "runtime_venv",
    "sudo_rule_user",
    "installed_at",
    "installed_by_uid",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inspect_regular(path: Path, expected_mode: int, label: str, errors: list,
                    compute_hash: bool = True) -> dict:
    record = {
        "path": str(path),
        "exists": False,
        "is_symlink": False,
        "is_file": False,
        "uid": None,
        "gid": None,
        "mode": None,
        "nlink": None,
        "sha256": None,
        "ok": False,
        "reason": "",
    }
    try:
        info = os.lstat(path)
    except OSError as exc:
        record["reason"] = "absent ou illisible: %s" % exc
        errors.append("%s %s: %s" % (label, path, record["reason"]))
        return record

    mode = stat.S_IMODE(info.st_mode)
    record.update({
        "exists": True,
        "is_symlink": stat.S_ISLNK(info.st_mode),
        "is_file": stat.S_ISREG(info.st_mode),
        "uid": info.st_uid,
        "gid": info.st_gid,
        "mode": format(mode, "04o"),
        "nlink": info.st_nlink,
    })
    reasons = []
    if record["is_symlink"]:
        reasons.append("lien symbolique refusé")
    elif not record["is_file"]:
        reasons.append("n'est pas un fichier régulier")
    if info.st_uid != 0 or info.st_gid != 0:
        reasons.append("propriétaire non-root (%s:%s)" % (info.st_uid, info.st_gid))
    if mode != expected_mode:
        reasons.append("mode %04o != attendu %04o" % (mode, expected_mode))
    if info.st_nlink != 1:
        reasons.append("liens matériels multiples (nlink=%s)" % info.st_nlink)
    if reasons:
        record["reason"] = "; ".join(reasons)
        errors.append("%s %s: %s" % (label, path, record["reason"]))
        return record

    if compute_hash:
        try:
            record["sha256"] = sha256_file(path)
        except OSError as exc:
            record["reason"] = "hash illisible: %s" % exc
            errors.append("%s %s: %s" % (label, path, record["reason"]))
            return record
    record["ok"] = True
    return record


def check_dir(path: Path, expected_mode: int, label: str, errors: list) -> dict:
    record = {
        "path": str(path),
        "exists": False,
        "is_symlink": False,
        "is_dir": False,
        "uid": None,
        "gid": None,
        "mode": None,
        "ok": False,
        "reason": "",
    }
    try:
        info = os.lstat(path)
    except OSError as exc:
        record["reason"] = "absent ou illisible: %s" % exc
        errors.append("%s %s: %s" % (label, path, record["reason"]))
        return record
    mode = stat.S_IMODE(info.st_mode)
    record.update({
        "exists": True,
        "is_symlink": stat.S_ISLNK(info.st_mode),
        "is_dir": stat.S_ISDIR(info.st_mode),
        "uid": info.st_uid,
        "gid": info.st_gid,
        "mode": format(mode, "04o"),
    })
    reasons = []
    if record["is_symlink"]:
        reasons.append("lien symbolique refusé")
    elif not record["is_dir"]:
        reasons.append("n'est pas un répertoire")
    if info.st_uid != 0 or info.st_gid != 0:
        reasons.append("propriétaire non-root (%s:%s)" % (info.st_uid, info.st_gid))
    if mode != expected_mode:
        reasons.append("mode %04o != attendu %04o" % (mode, expected_mode))
    if reasons:
        record["reason"] = "; ".join(reasons)
        errors.append("%s %s: %s" % (label, path, record["reason"]))
        return record
    record["ok"] = True
    return record


def expected_sudoers_content(user: str) -> bytes:
    text = (
        "# SXAG Lot 4B — C06 : voie d'élévation étroite (lanceur uniquement).\n"
        "# Généré par sxag.harness.c06_linux.installer — ne pas modifier à la main.\n"
        "# Pas de NOPASSWD : le mot de passe sudo est saisi par l'utilisateur dans son\n"
        "# terminal et n'est jamais demandé ni consigné par l'agent.\n"
        "%s ALL=(root) %s\n" % (user, LAUNCHER_PATH)
    )
    return text.encode("utf-8")


def check_trusted(errors: list) -> dict:
    directory = check_dir(Path(TRUSTED_DIR), 0o755, "trusted", errors)
    result = {"dir": directory, "entries": [], "files": {}, "ok": False}
    if not directory["ok"]:
        return result
    try:
        entries = sorted(os.listdir(TRUSTED_DIR))
    except OSError as exc:
        errors.append("trusted %s: listage impossible: %s" % (TRUSTED_DIR, exc))
        return result
    result["entries"] = entries
    expected_names = sorted(EXPECTED_TRUSTED_SHA256)
    if entries != expected_names:
        reason = "contenu inattendu: attendu %s, observé %s" % (expected_names, entries)
        errors.append("trusted %s: %s" % (TRUSTED_DIR, reason))
    missing_or_bad = False
    for name in expected_names:
        path = Path(TRUSTED_DIR) / name
        record = inspect_regular(path, 0o444, "trusted/%s" % name, errors)
        expected = EXPECTED_TRUSTED_SHA256[name]
        if record["ok"] and record["sha256"] != expected:
            record["ok"] = False
            record["reason"] = "sha256 %s != attendu %s" % (record["sha256"], expected)
            errors.append("trusted/%s %s: %s" % (name, path, record["reason"]))
        if not record["ok"]:
            missing_or_bad = True
        result["files"][name] = record
    result["ok"] = (entries == expected_names) and not missing_or_bad
    return result


def check_venv(errors: list) -> dict:
    root = Path(RUNTIME_VENV)
    record = {
        "path": str(root),
        "exists": False,
        "is_symlink": False,
        "is_dir": False,
        "uid": None,
        "gid": None,
        "mode": None,
        "files": 0,
        "dirs": 0,
        "links": 0,
        "specials": 0,
        "bad": [],
        "python": {"path": RUNTIME_PYTHON, "ok": False, "reason": ""},
        "ok": False,
        "reason": "",
    }
    try:
        info = os.lstat(root)
    except OSError as exc:
        record["reason"] = "absent ou illisible: %s" % exc
        errors.append("runtime venv %s: %s" % (root, record["reason"]))
        return record
    mode = stat.S_IMODE(info.st_mode)
    record.update({
        "exists": True,
        "is_symlink": stat.S_ISLNK(info.st_mode),
        "is_dir": stat.S_ISDIR(info.st_mode),
        "uid": info.st_uid,
        "gid": info.st_gid,
        "mode": format(mode, "04o"),
    })
    reasons = []
    if record["is_symlink"]:
        reasons.append("lien symbolique refusé")
    elif not record["is_dir"]:
        reasons.append("n'est pas un répertoire")
    if info.st_uid != 0 or info.st_gid != 0:
        reasons.append("propriétaire non-root (%s:%s)" % (info.st_uid, info.st_gid))
    if mode & 0o022:
        reasons.append("inscriptible par groupe/autres (mode %04o)" % mode)
    if reasons:
        record["reason"] = "; ".join(reasons)
        errors.append("runtime venv %s: %s" % (root, record["reason"]))
        return record

    bad = record["bad"]

    def check_entry(path: Path) -> None:
        try:
            item = os.lstat(path)
        except OSError as exc:
            bad.append("%s: illisible: %s" % (path, exc))
            return
        item_mode = item.st_mode
        if stat.S_ISLNK(item_mode):
            record["links"] += 1
            bad.append("%s: lien symbolique refusé" % path)
            return
        if stat.S_ISDIR(item_mode):
            record["dirs"] += 1
        elif stat.S_ISREG(item_mode):
            record["files"] += 1
        else:
            record["specials"] += 1
            bad.append("%s: fichier spécial refusé" % path)
            return
        if item.st_uid != 0 or item.st_gid != 0:
            bad.append("%s: propriétaire non-root (%s:%s)"
                       % (path, item.st_uid, item.st_gid))
        if item_mode & 0o022:
            bad.append("%s: inscriptible par groupe/autres (mode %04o)"
                       % (path, stat.S_IMODE(item_mode)))

    def onerror(exc: OSError) -> None:
        bad.append("%s: parcours impossible: %s" % (exc.filename, exc.strerror))

    for dirpath, dirnames, filenames in os.walk(root, followlinks=False, onerror=onerror):
        for name in dirnames + filenames:
            check_entry(Path(dirpath) / name)

    py = Path(RUNTIME_PYTHON)
    py_record = record["python"]
    try:
        py_info = os.lstat(py)
        py_mode = stat.S_IMODE(py_info.st_mode)
        py_reasons = []
        if stat.S_ISLNK(py_info.st_mode):
            py_reasons.append("lien symbolique refusé")
        elif not stat.S_ISREG(py_info.st_mode):
            py_reasons.append("n'est pas un fichier régulier")
        if py_info.st_uid != 0 or py_info.st_gid != 0:
            py_reasons.append("propriétaire non-root (%s:%s)"
                              % (py_info.st_uid, py_info.st_gid))
        if py_mode & 0o022:
            py_reasons.append("inscriptible par groupe/autres (mode %04o)" % py_mode)
        if not (py_mode & 0o111):
            py_reasons.append("non exécutable (mode %04o)" % py_mode)
        if py_reasons:
            py_record["reason"] = "; ".join(py_reasons)
            bad.append("%s: %s" % (py, py_record["reason"]))
        else:
            py_record["ok"] = True
            py_record["reason"] = "interpréteur runtime régulier, root:root, non inscriptible"
    except OSError as exc:
        py_record["reason"] = "illisible: %s" % exc
        bad.append("%s: %s" % (py, py_record["reason"]))

    if bad:
        shown = bad[:10]
        record["reason"] = "arbre non fiable (%d anomalie(s)): %s" % (
            len(bad), "; ".join(shown))
        errors.append("runtime venv %s: %s" % (root, record["reason"]))
        return record
    record["ok"] = True
    record["reason"] = "arbre root:root sans lien/fichier spécial ni écriture groupe/autres"
    return record


def check_repo_path(repo_path: str, errors: list) -> dict:
    record = {"path": repo_path, "is_dir": False, "files": {}, "ok": False, "reason": ""}
    if not isinstance(repo_path, str) or not repo_path or not os.path.isabs(repo_path):
        record["reason"] = "repo_path non absolu ou vide"
        errors.append("install record: %s" % record["reason"])
        return record
    path = Path(repo_path)
    try:
        info = os.lstat(path)
    except OSError as exc:
        record["reason"] = "répertoire absent ou illisible: %s" % exc
        errors.append("repo_path %s: %s" % (path, record["reason"]))
        return record
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        record["reason"] = "n'est pas un répertoire régulier (lien refusé)"
        errors.append("repo_path %s: %s" % (path, record["reason"]))
        return record
    record["is_dir"] = True
    package = path / "sxag" / "harness" / "c06_linux"
    for intermediate in (path / "sxag", path / "sxag" / "harness", package):
        try:
            p_info = os.lstat(intermediate)
        except OSError as exc:
            record["reason"] = "répertoire de paquet absent ou illisible: %s (%s)" % (intermediate, exc)
            errors.append("repo_path %s: %s" % (path, record["reason"]))
            return record
        if stat.S_ISLNK(p_info.st_mode) or not stat.S_ISDIR(p_info.st_mode):
            record["reason"] = "répertoire de paquet non régulier ou lien symbolique: %s" % intermediate
            errors.append("repo_path %s: %s" % (path, record["reason"]))
            return record
    bad = []
    for name, expected in sorted(EXPECTED_REPO_FILES_SHA256.items()):
        fpath = package / name
        try:
            f_info = os.lstat(fpath)
            if stat.S_ISLNK(f_info.st_mode) or not stat.S_ISREG(f_info.st_mode):
                raise OSError("non régulier ou lien symbolique")
            actual = sha256_file(fpath)
        except OSError as exc:
            record["files"][name] = {"path": str(fpath), "ok": False, "reason": str(exc)}
            bad.append("%s: %s" % (fpath, exc))
            continue
        ok = actual == expected
        record["files"][name] = {"path": str(fpath), "ok": ok, "sha256": actual}
        if not ok:
            bad.append("%s: sha256 %s != attendu %s" % (fpath, actual, expected))
    if bad:
        record["reason"] = "code C06 du repo_path non conforme: %s" % "; ".join(bad)
        errors.append("repo_path %s: %s" % (path, record["reason"]))
        return record
    record["ok"] = True
    return record


def validate_full_content(args, checks: dict, errors: list, result: dict) -> None:
    # --- sudoers root-only file content (captured read-only by the wrapper)
    sudoers_actual = b""
    sudoers_sha = None
    try:
        with open(args.sudoers_content, "rb") as handle:
            sudoers_actual = handle.read()
        sudoers_sha = hashlib.sha256(sudoers_actual).hexdigest()
    except OSError as exc:
        errors.append("sudoers capturé illisible: %s" % exc)
    expected_sudoers = expected_sudoers_content(args.user)
    expected_sudoers_sha = hashlib.sha256(expected_sudoers).hexdigest()
    sudoers_check = checks.get("sudoers") or {}
    sudoers_check["content_verified"] = False
    sudoers_check["sha256_captured"] = sudoers_sha
    sudoers_check["sha256_expected"] = expected_sudoers_sha
    sudoers_check["bytes_captured"] = len(sudoers_actual)
    sudoers_check["bytes_expected"] = len(expected_sudoers)
    if sudoers_sha is not None:
        if sudoers_actual != expected_sudoers:
            errors.append(
                "sudoers %s: contenu non conforme au template attendu (sha256 %s, attendu %s, %d octets vs %d)"
                % (SUDOERS_PATH, sudoers_sha, expected_sudoers_sha,
                   len(sudoers_actual), len(expected_sudoers)))
        else:
            sudoers_check["content_verified"] = True
            sudoers_check["sha256"] = sudoers_sha
    checks["sudoers"] = sudoers_check
    result["sudoers_sha256"] = sudoers_sha

    # --- root-only install record content
    record_check = checks.get("install_record") or {}
    record_check["content_verified"] = False
    record_errors_before = len(errors)
    raw_record = b""
    record_sha = None
    parsed = None
    try:
        with open(args.install_record_content, "rb") as handle:
            raw_record = handle.read()
        record_sha = hashlib.sha256(raw_record).hexdigest()
        parsed = json.loads(raw_record.decode("utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        errors.append("install record capturé illisible ou JSON invalide: %s" % exc)
    record_check["sha256_captured"] = record_sha
    result["install_record_sha256"] = record_sha
    if isinstance(parsed, dict):
        keys = set(parsed)
        if keys != EXPECTED_RECORD_KEYS:
            missing = sorted(EXPECTED_RECORD_KEYS - keys)
            extra = sorted(keys - EXPECTED_RECORD_KEYS)
            errors.append("install record: clés non conformes (manquantes=%s, supplémentaires=%s)"
                          % (missing, extra))
        expected_values = {
            "magic": INSTALL_RECORD_MAGIC,
            "version": 1,
            "suite_version": SUITE_VERSION,
            "launcher_path": LAUNCHER_PATH,
            "sudoers_path": SUDOERS_PATH,
            "trusted_dir": TRUSTED_DIR,
            "runtime_python": RUNTIME_PYTHON,
            "runtime_venv": RUNTIME_VENV,
            "sudo_rule_user": args.user,
            "installed_by_uid": 0,
        }
        for key, wanted in expected_values.items():
            actual = parsed.get(key)
            if isinstance(wanted, int) and not isinstance(wanted, bool):
                ok = isinstance(actual, int) and not isinstance(actual, bool) and actual == wanted
            else:
                ok = actual == wanted
            if not ok:
                errors.append("install record: %s=%r, attendu %r" % (key, actual, wanted))

        launcher_check = checks.get("launcher") or {}
        actual_launcher_sha = launcher_check.get("sha256")
        if parsed.get("launcher_sha256") != actual_launcher_sha:
            errors.append("install record: launcher_sha256 ne correspond pas au lanceur installé")
        if parsed.get("launcher_sha256") != EXPECTED_LAUNCHER_SHA256:
            errors.append("install record: launcher_sha256 ne correspond pas à l'empreinte Lot 4B attendue")
        if parsed.get("sudoers_sha256") != sudoers_sha:
            errors.append("install record: sudoers_sha256 ne correspond pas au fragment sudoers capturé")
        if parsed.get("sudoers_sha256") != expected_sudoers_sha:
            errors.append("install record: sudoers_sha256 ne correspond pas au hash du template attendu")

        trusted_check = checks.get("trusted") or {}
        actual_trusted = {
            name: (trusted_check.get("files") or {}).get(name, {}).get("sha256")
            for name in EXPECTED_TRUSTED_SHA256
        }
        if parsed.get("trusted_sha256") != EXPECTED_TRUSTED_SHA256:
            errors.append("install record: trusted_sha256 ne correspond pas aux empreintes attendues")
        if parsed.get("trusted_sha256") != actual_trusted:
            errors.append("install record: trusted_sha256 ne correspond pas aux fichiers trusted mesurés")

        installed_at = parsed.get("installed_at")
        if not isinstance(installed_at, str):
            errors.append("install record: installed_at non textuel")
        else:
            try:
                stamp = dt.datetime.fromisoformat(installed_at)
                if stamp.tzinfo is None:
                    raise ValueError("sans fuseau")
                record_check["installed_at"] = installed_at
            except ValueError as exc:
                errors.append("install record: installed_at invalide (%s): %s" % (installed_at, exc))

        repo_result = check_repo_path(parsed.get("repo_path", ""), errors)
        record_check["repo_path_check"] = repo_result
        record_check["sudo_rule_user"] = parsed.get("sudo_rule_user")
        record_check["runtime_python"] = parsed.get("runtime_python")
        record_check["runtime_venv"] = parsed.get("runtime_venv")
        record_check["installed_at"] = parsed.get("installed_at")
        result["repo_path"] = parsed.get("repo_path", "")

        if len(errors) == record_errors_before:
            record_check["content_verified"] = True
            record_check["sha256"] = record_sha
    elif parsed is not None:
        errors.append("install record: document JSON non objet")
    checks["install_record"] = record_check


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Read-only verifier for pre-existing C06 installation")
    parser.add_argument("--phase", choices=("metadata", "full"), required=True)
    parser.add_argument("--user", required=True)
    parser.add_argument("--repo-root", required=True)
    parser.add_argument("--sudoers-content", default="")
    parser.add_argument("--install-record-content", default="")
    args = parser.parse_args(argv)

    if args.phase == "full" and (not args.sudoers_content or not args.install_record_content):
        parser.error("--phase full requires --sudoers-content and --install-record-content")

    errors = []
    checks = {}

    launcher = inspect_regular(Path(LAUNCHER_PATH), 0o755, "launcher", errors)
    if launcher["ok"] and launcher["sha256"] != EXPECTED_LAUNCHER_SHA256:
        launcher["ok"] = False
        launcher["reason"] = "sha256 %s != attendu %s" % (launcher["sha256"], EXPECTED_LAUNCHER_SHA256)
        errors.append("launcher %s: %s" % (LAUNCHER_PATH, launcher["reason"]))
    checks["launcher"] = launcher

    checks["trusted"] = check_trusted(errors)
    checks["runtime_venv"] = check_venv(errors)

    sudoers = inspect_regular(Path(SUDOERS_PATH), 0o440, "sudoers", errors,
                              compute_hash=False)
    checks["sudoers"] = sudoers

    record = inspect_regular(Path(INSTALL_RECORD_PATH), 0o600, "install_record", errors,
                             compute_hash=False)
    checks["install_record"] = record

    result = {
        "schema": "sxag-c06-existing-install-check-v1",
        "phase": args.phase,
        "status": "PASS",
        "reason": "",
        "errors": errors,
        "user": args.user,
        "repo_root_arg": args.repo_root,
        "repo_path": "",
        "launcher_sha256": launcher.get("sha256") if launcher.get("ok") else None,
        "sudoers_sha256": None,
        "install_record_sha256": None,
        "checks": checks,
    }

    if args.phase == "full":
        validate_full_content(args, checks, errors, result)
        # refresh top-level hashes from checks
        result["launcher_sha256"] = (checks.get("launcher") or {}).get("sha256")
        result["sudoers_sha256"] = (checks.get("sudoers") or {}).get("sha256_captured")
        result["install_record_sha256"] = (checks.get("install_record") or {}).get("sha256_captured")
        result["root_only_content_verified"] = bool(
            (checks.get("sudoers") or {}).get("content_verified")
            and (checks.get("install_record") or {}).get("content_verified"))
    else:
        # metadata only: keep booleans clear; root-only content is deliberately not read
        result["root_only_content_verified"] = False
        result["repo_path"] = ""

    if errors:
        result["status"] = "BLOCKED"
        result["reason"] = "; ".join(errors[:6])
        if len(errors) > 6:
            result["reason"] += "; ... (%d erreurs, voir errors)" % len(errors)
    else:
        if args.phase == "metadata":
            result["reason"] = (
                "existing Lot 4B installation metadata conforms; "
                "root-only contents intentionally not read in metadata phase")
        else:
            result["reason"] = (
                "existing Lot 4B installation conforms: launcher, trusted judge, "
                "runtime venv and both root-only files verified")

    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if not errors else 2


if __name__ == "__main__":
    raise SystemExit(main())
PY
  chmod 700 -- "$TOOLS_DIR/verify_existing_install.py"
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

check_existing_install_metadata() {
  run_cmd "existing-installation-metadata" "$REPO_ROOT" 0 \
    "$PYTHON_BIN" "$TOOLS_DIR/verify_existing_install.py" \
    --phase metadata --user "$CURRENT_USER" --repo-root "$REPO_ROOT"
  local rc=$?
  cp -- "$LAST_CMD_DIR/stdout.txt" "$EVIDENCE_DIR/existing-installation-metadata.json" 2>/dev/null || true
  EXISTING_PHASE="metadata"
  EXISTING_REPORT="$EVIDENCE_DIR/existing-installation-metadata.json"

  if [[ "$rc" -ne 0 ]]; then
    EXISTING_STATUS="BLOCKED"
    if json_valid "$LAST_CMD_DIR/stdout.txt"; then
      EXISTING_REASON="$(json_get "$LAST_CMD_DIR/stdout.txt" reason)"
    fi
    [[ -n "$EXISTING_REASON" && "$EXISTING_REASON" != "not checked" ]] || \
      EXISTING_REASON="metadata verifier failed (rc=$rc)"
    return 1
  fi
  if ! json_valid "$LAST_CMD_DIR/stdout.txt"; then
    EXISTING_STATUS="BLOCKED"
    EXISTING_REASON="metadata verifier did not return valid JSON"
    return 1
  fi

  local status reason
  status="$(json_get "$LAST_CMD_DIR/stdout.txt" status)"
  reason="$(json_get "$LAST_CMD_DIR/stdout.txt" reason)"
  if [[ "$status" != "PASS" ]]; then
    EXISTING_STATUS="BLOCKED"
    EXISTING_REASON="${reason:-metadata verifier returned status=$status}"
    return 1
  fi

  EXISTING_STATUS="METADATA_PASS"
  EXISTING_REASON="${reason:-existing Lot 4B installation metadata conforms; root-only contents not read}"
  EXISTING_REPO_PATH=""
  EXISTING_LAUNCHER_SHA256="$(json_get "$LAST_CMD_DIR/stdout.txt" launcher_sha256)"
  EXISTING_SUDOERS_SHA256=""
  EXISTING_RECORD_SHA256=""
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
run_existing_install_full() {
  EXISTING_PHASE="full"
  EXISTING_REPORT=""
  ROOT_ONLY_STATUS="IN_PROGRESS"
  ROOT_ONLY_REASON="capturing root-only files read-only"

  run_cmd "read-sudoers" "$REPO_ROOT" 1 "${SUDO_READ_SUDOERS[@]}"
  SUDOERS_READ_RC="$LAST_RC"
  cp -- "$LAST_CMD_DIR/stdout.txt" "$EVIDENCE_DIR/existing-install-sudoers.txt" 2>/dev/null || true
  chmod 600 -- "$LAST_CMD_DIR/stdout.txt" "$EVIDENCE_DIR/existing-install-sudoers.txt" 2>/dev/null || true
  if [[ "$SUDOERS_READ_RC" -ne 0 ]]; then
    ROOT_ONLY_STATUS="BLOCKED"
    ROOT_ONLY_REASON="read-only sudo cat of $SUDOERS_PATH failed (rc=$SUDOERS_READ_RC)"
    EXISTING_STATUS="BLOCKED"
    EXISTING_REASON="$ROOT_ONLY_REASON"
    return 1
  fi

  run_cmd "read-install-record" "$REPO_ROOT" 1 "${SUDO_READ_RECORD[@]}"
  RECORD_READ_RC="$LAST_RC"
  cp -- "$LAST_CMD_DIR/stdout.txt" "$EVIDENCE_DIR/existing-install-record.json" 2>/dev/null || true
  chmod 600 -- "$LAST_CMD_DIR/stdout.txt" "$EVIDENCE_DIR/existing-install-record.json" 2>/dev/null || true
  if [[ "$RECORD_READ_RC" -ne 0 ]]; then
    ROOT_ONLY_STATUS="BLOCKED"
    ROOT_ONLY_REASON="read-only sudo cat of $INSTALL_RECORD_PATH failed (rc=$RECORD_READ_RC)"
    EXISTING_STATUS="BLOCKED"
    EXISTING_REASON="$ROOT_ONLY_REASON"
    return 1
  fi

  run_cmd "existing-installation-full" "$REPO_ROOT" 0 \
    "$PYTHON_BIN" "$TOOLS_DIR/verify_existing_install.py" \
    --phase full --user "$CURRENT_USER" --repo-root "$REPO_ROOT" \
    --sudoers-content "$EVIDENCE_DIR/existing-install-sudoers.txt" \
    --install-record-content "$EVIDENCE_DIR/existing-install-record.json"
  local rc=$?
  cp -- "$LAST_CMD_DIR/stdout.txt" "$EVIDENCE_DIR/existing-installation-check.json" 2>/dev/null || true
  EXISTING_REPORT="$EVIDENCE_DIR/existing-installation-check.json"

  if [[ "$rc" -ne 0 ]]; then
    local reason=""
    if json_valid "$LAST_CMD_DIR/stdout.txt"; then
      reason="$(json_get "$LAST_CMD_DIR/stdout.txt" reason)"
    fi
    EXISTING_STATUS="BLOCKED"
    ROOT_ONLY_STATUS="BLOCKED"
    EXISTING_REASON="${reason:-full existing installation verification failed (rc=$rc)}"
    ROOT_ONLY_REASON="$EXISTING_REASON"
    return 1
  fi
  if ! json_valid "$LAST_CMD_DIR/stdout.txt"; then
    EXISTING_STATUS="BLOCKED"
    ROOT_ONLY_STATUS="BLOCKED"
    EXISTING_REASON="full verifier did not return valid JSON"
    ROOT_ONLY_REASON="$EXISTING_REASON"
    return 1
  fi

  local status reason root_verified
  status="$(json_get "$LAST_CMD_DIR/stdout.txt" status)"
  reason="$(json_get "$LAST_CMD_DIR/stdout.txt" reason)"
  root_verified="$(json_get "$LAST_CMD_DIR/stdout.txt" root_only_content_verified)"
  if [[ "$status" != "PASS" || "$root_verified" != "True" ]]; then
    EXISTING_STATUS="BLOCKED"
    ROOT_ONLY_STATUS="BLOCKED"
    EXISTING_REASON="${reason:-full verifier status=$status root_only_content_verified=$root_verified}"
    ROOT_ONLY_REASON="$EXISTING_REASON"
    return 1
  fi

  EXISTING_STATUS="PASS"
  EXISTING_REASON="${reason:-existing Lot 4B installation conforms}"
  EXISTING_REPO_PATH="$(json_get "$LAST_CMD_DIR/stdout.txt" repo_path)"
  EXISTING_LAUNCHER_SHA256="$(json_get "$LAST_CMD_DIR/stdout.txt" launcher_sha256)"
  EXISTING_SUDOERS_SHA256="$(json_get "$LAST_CMD_DIR/stdout.txt" sudoers_sha256)"
  EXISTING_RECORD_SHA256="$(json_get "$LAST_CMD_DIR/stdout.txt" install_record_sha256)"
  ROOT_ONLY_STATUS="PASS"
  ROOT_ONLY_REASON="both root-only files read with sudo cat (read-only) and verified byte-for-byte; originals untouched"
  return 0
}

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

  local evidence_path evidence_rel base expected
  evidence_path="$(json_get "$LAST_CMD_DIR/stdout.txt" evidence_path)"
  evidence_rel="$(json_get "$LAST_CMD_DIR/stdout.txt" evidence_dir)"
  if [[ -z "$evidence_path" && -n "$evidence_rel" ]]; then
    if [[ "$evidence_rel" == /* ]]; then
      evidence_path="$evidence_rel"
    else
      base="${EXISTING_REPO_PATH:-$REPO_ROOT}"
      evidence_path="$base/$evidence_rel"
    fi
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
  write_existing_install_helper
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
  if ! check_existing_install_metadata; then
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

  if ! run_existing_install_full; then
    check_protected_after || true
    finalize_status
    finalize
    exit "$FINAL_EXIT_CODE"
  fi

  if ! run_installer_check; then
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

  check_protected_after || true
  finalize_status
  finalize
  exit "$FINAL_EXIT_CODE"
}

main "$@"

