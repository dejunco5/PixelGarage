#!/usr/bin/env bash
# Full backend suite (backend/tests + backend/e1_tests) on a throwaway DB, local backend,
# local S3 stand-in (moto), fake Resend key and FAKE_AI. Never touches preview email/storage.
# Usage: scripts/run_backend_tests.sh            (full suite)
#        scripts/run_backend_tests.sh tests/test_x.py -k name   (ad-hoc subset)
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="${PYTHON:-$(command -v python3)}"
[ -x /root/.venv/bin/python ] && PY="${PYTHON:-/root/.venv/bin/python}"
export TEST_BACKEND_PORT="${TEST_BACKEND_PORT:-8021}"
APP_URL="http://localhost:${TEST_BACKEND_PORT}"
PID_FILE="/tmp/artgarage_test_backend_${TEST_BACKEND_PORT}.pid"
LOG="/tmp/artgarage_test_backend_${TEST_BACKEND_PORT}.log"

start_backend() {
  "$PY" "$ROOT/scripts/backend_test_server.py" >>"$LOG" 2>&1 &
  echo $! >"$PID_FILE"
  for _ in $(seq 1 60); do
    curl -sf "$APP_URL/api/openapi.json" -o /dev/null && return 0
    sleep 1
  done
  echo "test backend did not start; see $LOG" >&2
  return 1
}
stop_backend() {  # wait until the old process is really gone (port free) so the new one can bind
  local pid; pid="$(cat "$PID_FILE" 2>/dev/null)"
  [ -n "$pid" ] || return 0
  kill "$pid" 2>/dev/null
  for _ in $(seq 1 60); do kill -0 "$pid" 2>/dev/null || return 0; sleep 0.5; done
  kill -9 "$pid" 2>/dev/null; sleep 0.5
}

if [ "${1:-}" = "__restart" ]; then  # called by restart tests; env is inherited from the run
  stop_backend; start_backend; exit $?
fi

RUN_ID="$(date +%s)$$"
S3_PORT="${TEST_S3_PORT:-9021}"
export MONGO_URL="${TEST_MONGO_URL:-mongodb://localhost:27017}"
export DB_NAME="artgarage_test_${RUN_ID}"
export APP_URL="http://localhost:${TEST_BACKEND_PORT}"
export REACT_APP_BACKEND_URL="$APP_URL"
export CORS_ORIGINS="http://localhost:3000"
export SECRET_KEY="test-only-not-a-real-secret"
export FAKE_AI=1 GEMINI_API_KEY="fake-test-key-not-real"
# Dummy key: moderation is stubbed in backend_test_server.py; the real key is shared with production.
export OPENAI_API_KEY="sk-test-dummy-never-valid"
export OPENAI_ADMIN_KEY="" OPENAI_MODERATION_MONTHLY_BUDGET="" RESEND_MONTHLY_LIMIT="" RESEND_DAILY_LIMIT=""  # usage reads are mocked in tests
export RESEND_API_KEY="re_test_dummy_never_sends" PREVIEW_EMAIL_ALLOWLIST="nobody@example.com"
export ADMIN_INBOX="admin-inbox@example.com" BOOTSTRAP_ADMIN_EMAIL="bootstrap.admin@example.com"
export REDIS_URL="" REGISTER_MAX_PER_IP=1000 FORGOT_PW_MAX_PER_IP=1000
export TEST_STORAGE_ENDPOINT="${TEST_STORAGE_ENDPOINT:-http://127.0.0.1:${S3_PORT}}"
export STORAGE_ENDPOINT_URL="https://00000000000000000000000000000000.r2.cloudflarestorage.com"
export STORAGE_BUCKET="artgarage-test" STORAGE_ACCESS_KEY_ID="test" STORAGE_SECRET_ACCESS_KEY="test" STORAGE_REGION="us-east-1"
export AWS_ACCESS_KEY_ID="test" AWS_SECRET_ACCESS_KEY="test"
# Throwaway Fernet keys for this run only (BYOK keys of fake users, MFA secrets, backups).
_fk() { "$PY" -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"; }
export BYOK_FERNET_KEY="$(_fk)" MFA_FERNET_KEY="$(_fk)" BACKUP_ENCRYPTION_KEY="$(_fk)"
export BACKEND_RESTART_CMD="$ROOT/scripts/run_backend_tests.sh __restart"
S3_PID=""
if [ -z "${TEST_S3_EXTERNAL:-}" ]; then
  "$PY" -m moto.server -H 127.0.0.1 -p "$S3_PORT" >/tmp/artgarage_test_s3.log 2>&1 &
  S3_PID=$!
  for _ in $(seq 1 30); do curl -s "$TEST_STORAGE_ENDPOINT" -o /dev/null && break; sleep 0.5; done
fi
"$PY" - <<'EOF'
import os, boto3
s3 = boto3.client("s3", endpoint_url=os.environ["TEST_STORAGE_ENDPOINT"], region_name="us-east-1",
                  aws_access_key_id="test", aws_secret_access_key="test")
try:
    s3.create_bucket(Bucket=os.environ["STORAGE_BUCKET"])
except s3.exceptions.BucketAlreadyOwnedByYou:
    pass
EOF

cleanup() {
  stop_backend
  [ -n "$S3_PID" ] && kill "$S3_PID" 2>/dev/null
  "$PY" -c "import os; from pymongo import MongoClient; MongoClient(os.environ['MONGO_URL']).drop_database(os.environ['DB_NAME'])"
}
trap cleanup EXIT

: >"$LOG"
start_backend || exit 1
START=$(date +%s)
if [ "${1:-}" = "__e2e" ]; then  # frontend e2e against this isolated backend (never preview)
  FE_PORT="${TEST_FRONTEND_PORT:-3100}"
  export CORS_ORIGINS="http://localhost:${FE_PORT}"
  stop_backend; start_backend || exit 1
  cd "$ROOT/frontend"
  # Browser binaries can vanish on environment restarts; reinstall the build this @playwright/test needs (no-op when present).
  yarn -s playwright install chromium --only-shell >/tmp/artgarage_pw_install.log 2>&1 || { echo "playwright browser install failed (see /tmp/artgarage_pw_install.log)"; exit 1; }
  PORT="$FE_PORT" BROWSER=none REACT_APP_BACKEND_URL="$APP_URL" WDS_SOCKET_PORT=0 yarn start >/tmp/artgarage_test_frontend.log 2>&1 &
  FE_PID=$!
  trap 'kill $FE_PID 2>/dev/null; for p in $(ss -ltnp 2>/dev/null | grep ":${FE_PORT} " | grep -o "pid=[0-9]*" | cut -d= -f2); do kill "$p"; done; cleanup' EXIT
  for _ in $(seq 1 180); do curl -sf "http://localhost:${FE_PORT}" -o /dev/null && break; sleep 1; done
  shift
  E2E_BASE_URL="http://localhost:${FE_PORT}" CI=1 yarn -s playwright test --retries=0 --reporter=line "$@"; exit $?
fi
cd "$ROOT/backend"
if [ $# -gt 0 ]; then  # ad-hoc: run only the given pytest targets/args
  "$PY" -m pytest -n 0 -p no:cacheprovider -q --timeout=120 "$@"; exit $?
fi
# Two invocations: both folders have their own conftest.py (imported as `conftest`).
"$PY" -m pytest tests/ -n 0 -p no:cacheprovider -q --timeout=120 \
  --ignore=tests/test_iter111_google_gemini_scan.py
RC1=$?
"$PY" -m pytest e1_tests/ -n 0 -p no:cacheprovider -q --timeout=120
RC2=$?
echo "backend suite finished in $(( $(date +%s) - START ))s (tests rc=$RC1, e1_tests rc=$RC2)"
[ $RC1 -eq 0 ] && [ $RC2 -eq 0 ]
