#!/usr/bin/env bash
# =====================================================================
# D-03 P1-B | pg18_link/run_pg18_verify.sh
# P1-C 격리 PostgreSQL 18 연계 검증 러너 (운영 DB 접속 금지·로컬 sandbox 전용).
#
# 전제:
#   · P1-C 가 샌드박스에 일회성 PostgreSQL 18 을 127.0.0.1:55432 로 띄워 둔 상태
#     (이 스크립트는 PostgreSQL 설치·기동을 하지 않는다).
#   · 이 스크립트는 일회성 로컬 DB `d03_p1b_verify` 만 DROP/CREATE 하고 fixture 를 적재한 뒤
#     read-only 세션(PGOPTIONS)으로 verify_v2_on_pg18.py 를 실행한다.
#   · 5432/5499 등 운영·기존 서비스로의 fallback 금지. 호스트는 127.0.0.1/localhost 만 허용.
#
# 사용:
#   PG18_ADMIN_DSN='postgresql://postgres@127.0.0.1:55432/postgres' \
#   PG18_TEST_DB=d03_p1b_verify \
#   bash pg18_link/run_pg18_verify.sh
# =====================================================================
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ADMIN_DSN="${PG18_ADMIN_DSN:-postgresql://postgres@127.0.0.1:55432/postgres}"
TEST_DB="${PG18_TEST_DB:-d03_p1b_verify}"

case "$ADMIN_DSN" in
  *@127.0.0.1:*|*@localhost:*|*@\[::1\]:*) ;;
  *) echo "REFUSE: non-local DSN host (isolated sandbox PG18 only): $ADMIN_DSN" >&2; exit 2 ;;
esac
if [[ ! "$TEST_DB" =~ ^d03_p1b_[a-z0-9_]+$ ]]; then
  echo "REFUSE: test db name must match ^d03_p1b_[a-z0-9_]+$ (got: $TEST_DB)" >&2; exit 2
fi
command -v psql >/dev/null || { echo "psql not found" >&2; exit 2; }

TEST_DSN="${PG18_DSN:-postgresql://postgres@127.0.0.1:55432/${TEST_DB}}"

echo "[1/3] recreate disposable local DB: ${TEST_DB}"
psql "$ADMIN_DSN" -X -q -v ON_ERROR_STOP=1 \
  -c "DROP DATABASE IF EXISTS ${TEST_DB};" \
  -c "CREATE DATABASE ${TEST_DB};"

echo "[2/3] load fixture: pg18_fixture_v2.sql"
psql "$TEST_DSN" -X -q -v ON_ERROR_STOP=1 -f "${HERE}/pg18_fixture_v2.sql"

echo "[3/3] verify v2 SQL (all blocks) + PopulationScanner full scan (read-only session)"
PGOPTIONS='-c default_transaction_read_only=on -c statement_timeout=30s -c lock_timeout=2s' \
  python3 "${HERE}/verify_v2_on_pg18.py" --dsn "$TEST_DSN" \
    --sql "${HERE}/../readonly-query-plan-v2.sql" \
    --out "${HERE}/pg18-verify-result.json"

echo "DONE. result: ${HERE}/pg18-verify-result.json"
