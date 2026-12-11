#!/usr/bin/env bash
# sx-facts.sh — SentinelX factual collector (SX-FACTS, Phase 1A)
# Deterministic, editor-agnostic, read-only on the repository.
# Requires: bash 4+, git, grep, sha256sum, python3 (stdlib only), flock (util-linux).
# Linux only (flock, O_NOFOLLOW via python). Windows/macOS: adaptation required.
#
# Exit codes:
#   0  collection OK, changes observed (report produced)
#  10  collection OK, no relevant change (no-op, no report)
#   5  collection OK, but an abandoned 'pending' from a previous interrupted run was detected
#   2  workspace incompatible (rebase/merge in progress, detached HEAD, unexpected branch)
#   3  another execution holds the lock
#   4  state.json invalid (archived, state reinitialized)
#   6  environment unauthorized (paths, symlinks, not a git worktree)
#   1  collection error (incomplete controls are never reported as success)
#
# Environment overrides (for isolated testing ONLY):
#   SX_REPO_ROOT  repository to observe (default /home/anonymous/sentinelX)
#   SX_STATE_DIR  runtime state dir  (default $HOME/.sx-automation)
set -u

SX_REPO_ROOT="${SX_REPO_ROOT:-/home/anonymous/sentinelX}"
SX_STATE_DIR="${SX_STATE_DIR:-$HOME/.sx-automation}"
EXPECTED_BRANCHES="a4-arena|main|master"
STATE_FILE="$SX_STATE_DIR/state.json"
PENDING_FILE="$SX_STATE_DIR/pending.json"
REPORTS_DIR="$SX_STATE_DIR/reports"
LOCK_FILE="$SX_STATE_DIR/locks/sx-facts.lock"
RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)-$(head -c8 /dev/urandom | od -An -tx1 | tr -d ' \n')"
STARTED_AT="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
EXIT_CODE=1

log() { printf '%s %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*" >> "$SX_STATE_DIR/logs/sx-facts.log" 2>/dev/null || true; }

die() { EXIT_CODE="$1"; log "exit=$EXIT_CODE reason=$2"; rm -f "$PENDING_FILE" 2>/dev/null; printf 'SX-FACTS: %s (exit %s)\n' "$2" "$1" >&2; exit "$EXIT_CODE"; }

# --- Environment checks (exit 6) -------------------------------------------
[ -L "$SX_STATE_DIR" ] && die 6 "state dir is a symlink"
[ -d "$SX_STATE_DIR" ] || die 6 "state dir missing"
mkdir -p "$SX_STATE_DIR/locks" "$SX_STATE_DIR/logs" "$REPORTS_DIR" 2>/dev/null || die 6 "cannot create state subdirs"
REAL_STATE="$(realpath "$SX_STATE_DIR")"
[ "$REAL_STATE" = "$SX_STATE_DIR" ] || die 6 "state dir realpath mismatch"
[ -L "$SX_REPO_ROOT" ] && die 6 "repo root is a symlink"
[ -d "$SX_REPO_ROOT" ] || die 6 "repo root missing"

# --- Concurrency: single effective collection -------------------------------
exec 9>"$LOCK_FILE" || die 6 "cannot open lock"
flock -n 9 || die 3 "another sx-facts execution is running"

# --- Repository checks -------------------------------------------------------
GIT="git -C $SX_REPO_ROOT"
TOPLEVEL="$($GIT rev-parse --show-toplevel 2>/dev/null)" || die 6 "not a git worktree"
[ "$TOPLEVEL" = "$(realpath "$SX_REPO_ROOT")" ] || die 6 "git toplevel mismatch"
[ -d "$SX_REPO_ROOT/.git/rebase-merge" ] || [ -d "$SX_REPO_ROOT/.git/rebase-apply" ] || [ -f "$SX_REPO_ROOT/.git/MERGE_HEAD" ] && die 2 "rebase/merge in progress"
BRANCH="$($GIT rev-parse --abbrev-ref HEAD)" || die 1 "cannot read branch"
[ "$BRANCH" = "HEAD" ] && die 2 "detached HEAD"
printf '%s' "$BRANCH" | grep -qE "^($EXPECTED_BRANCHES)\$" || die 2 "unexpected branch: $BRANCH"

# --- Previous interrupted run detection --------------------------------------
PREV_INTERRUPTED=0
if [ -f "$PENDING_FILE" ]; then
  PREV_PENDING_RUN="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("run_id",""))' "$PENDING_FILE" 2>/dev/null || echo unreadable)"
  PREV_INTERRUPTED=1
  PREV_INTERRUPTED_ID="$PREV_PENDING_RUN"
  log "abandoned pending detected (previous run_id=$PREV_PENDING_RUN) — will be recorded, never counted as success"
fi

# --- Write pending marker (transition 1) ------------------------------------
printf '{"run_id":"%s","started_at":"%s"}\n' "$RUN_ID" "$STARTED_AT" > "$PENDING_FILE.tmp" && mv "$PENDING_FILE.tmp" "$PENDING_FILE" || die 1 "cannot write pending marker"

# --- Load previous state ------------------------------------------------------
STATE_ARCHIVED=""
if [ -f "$STATE_FILE" ]; then
  if ! python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d.get("version") in (1,2)' "$STATE_FILE" 2>/dev/null; then
    STATE_ARCHIVED="state.json-$(date -u +%Y%m%dT%H%M%SZ)"
    mv "$STATE_FILE" "$SX_STATE_DIR/$STATE_ARCHIVED" || die 1 "cannot archive corrupt state"
    log "state.json invalid — archived as $STATE_ARCHIVED, state reinitialized"
  fi
fi

# --- Collect raw facts (whitelisted commands only) ---------------------------
TMP="$(mktemp -d "$SX_STATE_DIR/facts-XXXXXX")" || die 1 "cannot create tmp dir"
trap 'rm -rf "$TMP"' EXIT

collect() {  # every collector failure is recorded, never silent
  local name="$1"; shift
  "$@" > "$TMP/$name" 2>"$TMP/$name.err" || echo "FAILED" > "$TMP/$name.err"
}
collect branch      $GIT rev-parse --abbrev-ref HEAD
collect head        $GIT rev-parse HEAD
collect porcelain   $GIT status --porcelain
collect commits_all $GIT log --format='%H %s' -n 200
collect_nocheck() { local name="$1"; shift; "$@" > "$TMP/$name" 2>"$TMP/$name.err"; true; }
collect_nocheck diffcheck $GIT diff --check
collect porcelain_after $GIT status --porcelain

# per-path content fingerprints (tracked diff / untracked file or collapsed dir)
: > "$TMP/dirhashes"
while IFS= read -r line; do
  [ -z "$line" ] && continue
  path="${line:3}"
  code="${line:0:2}"
  case "$code" in
    M*|A*|D*) h="$($GIT diff -- "$path" 2>/dev/null | sha256sum | cut -c1-16)" ;;
    '??')
      if [ -f "$SX_REPO_ROOT/$path" ]; then h="$(sha256sum "$SX_REPO_ROOT/$path" 2>/dev/null | cut -c1-16)"
      else h="$($GIT ls-files -o --directory -- "$path" 2>/dev/null | sha256sum | cut -c1-16)"; fi ;;
    *) h="raw" ;;
  esac
  printf '%s|%s|%s\n' "$code" "$h" "$path" >> "$TMP/dirhashes"
done < "$TMP/porcelain"

# P5 static checks
: > "$TMP/p5_print";  grep -rnE '^[[:space:]]*print\(' --include='*.py' "$SX_REPO_ROOT/core" "$SX_REPO_ROOT/recon" "$SX_REPO_ROOT/detect" "$SX_REPO_ROOT/sentinel" "$SX_REPO_ROOT/cleanup" "$SX_REPO_ROOT/reports" 2>/dev/null | grep -v '/venv/' > "$TMP/p5_print" || true
: > "$TMP/p5_sqlite"; grep -rnE '^[[:space:]]*(import sqlite3|from sqlite3)' --include='*.py' "$SX_REPO_ROOT/core" "$SX_REPO_ROOT/recon" "$SX_REPO_ROOT/detect" "$SX_REPO_ROOT/sentinel" "$SX_REPO_ROOT/cleanup" "$SX_REPO_ROOT/reports" 2>/dev/null | grep -v 'core/database.py' | grep -v '/venv/' > "$TMP/p5_sqlite" || true
: > "$TMP/p5_risk"; grep -rnE '^[[:space:]]*risk_score[[:space:]]*=[^=]' --include='*.py' "$SX_REPO_ROOT/core" "$SX_REPO_ROOT/recon" "$SX_REPO_ROOT/detect" "$SX_REPO_ROOT/sentinel" 2>/dev/null | grep -v 'core/risk_scorer.py' | grep -v '/venv/' > "$TMP/p5_risk" || true
: > "$TMP/p5_trackingsha"; grep -oE '\b[0-9a-f]{40}\b' "$SX_REPO_ROOT/docs/IMPLEMENTATION-TRACKING.md" 2>/dev/null | sort -u > "$TMP/p5_trackingsha" || echo "ABSENT" > "$TMP/p5_trackingsha"
: > "$TMP/p5_deadrefs"
for doc in "$SX_REPO_ROOT"/docs/*.md; do
  [ -f "$doc" ] || continue
  grep -ohE '\b[A-Za-z0-9_-]+/[A-Za-z0-9_./-]+\.(py|md|json)\b' "$doc" 2>/dev/null | while IFS= read -r ref; do
    [ -e "$SX_REPO_ROOT/$ref" ] || printf '%s -> %s\n' "$(basename "$doc")" "$ref" >> "$TMP/p5_deadrefs"
  done
done

# --- Invoke state/decision/report engine --------------------------------------
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ENGINE="$SCRIPT_DIR/sx-facts-engine.py"
[ -f "$ENGINE" ] || { rm -f "$PENDING_FILE"; die 1 "engine missing: $ENGINE"; }

export SXF_RUN_ID="$RUN_ID" SXF_STARTED_AT="$STARTED_AT" SXF_TMP="$TMP" \
       SXF_STATE_FILE="$STATE_FILE" SXF_REPORTS_DIR="$REPORTS_DIR" \
       SXF_PREV_INTERRUPTED="$PREV_INTERRUPTED" SXF_PREV_INTERRUPTED_ID="${PREV_INTERRUPTED_ID:-}" SXF_STATE_ARCHIVED="$STATE_ARCHIVED" \
       SXF_BRANCH="$BRANCH" SXF_REPO_ROOT="$SX_REPO_ROOT" SXF_PENDING="$PENDING_FILE"

python3 "$ENGINE"
RC=$?
log "run=$RUN_ID exit=$RC changed_report_or_noop"
printf 'SX-FACTS run %s: exit %s\n' "$RUN_ID" "$RC"
exit $RC
