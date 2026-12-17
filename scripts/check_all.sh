#!/usr/bin/env bash
# Definition-of-done gate: lint -> style_guard -> wording_guard -> theme_contrast -> full backend suite -> e2e.
# Steps run one after another (never in parallel: the test databases already push MongoDB's open-file limit)
# and the script stops at the first failure. Usage: scripts/check_all.sh
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="${PYTHON:-python3}"
LOG_DIR="${CHECK_ALL_LOG_DIR:-/tmp/check_all}"
mkdir -p "$LOG_DIR"
RESULTS=()
START=$(date +%s)

summary() {
  echo
  echo "=============== check_all summary ==============="
  for r in "${RESULTS[@]}"; do echo "  $r"; done
  echo "  total time: $(( $(date +%s) - START ))s   logs: $LOG_DIR"
  echo "================================================="
}

step() {  # step <name> <command...>
  local name="$1"; shift
  local log="$LOG_DIR/${name// /_}.log"
  local t0; t0=$(date +%s)
  echo ">>> $name"
  if "$@" >"$log" 2>&1; then
    RESULTS+=("PASS  $name ($(( $(date +%s) - t0 ))s) — $(tail -n 3 "$log" | grep -v '^\s*$' | tail -n 1 | cut -c1-110)")
  else
    RESULTS+=("FAIL  $name ($(( $(date +%s) - t0 ))s) — see $log")
    tail -n 25 "$log"
    summary
    echo "RESULT: FAIL at '$name'"
    exit 1
  fi
}

step "lint" bash -c "cd '$ROOT/frontend' && yarn -s lint"
step "style_guard" "$PY" "$ROOT/scripts/style_guard.py"
step "wording_guard" "$PY" "$ROOT/scripts/wording_guard.py"
step "theme_contrast" "$PY" "$ROOT/scripts/theme_contrast.py"
no_skips() {  # the definition of done is 0 skipped, not just 0 failed
  if grep -Eiq '[1-9][0-9]* skipped' "$LOG_DIR/$1.log"; then
    echo "skips found in $1:"; grep -Ei '[0-9]+ skipped' "$LOG_DIR/$1.log"; return 1
  fi
  echo "no skips in $1"
}
step "backend suite" bash "$ROOT/scripts/run_backend_tests.sh"
step "backend no skips" no_skips "backend_suite"
step "e2e" bash "$ROOT/scripts/run_backend_tests.sh" __e2e
step "e2e no skips" no_skips "e2e"

summary
echo "RESULT: PASS"
