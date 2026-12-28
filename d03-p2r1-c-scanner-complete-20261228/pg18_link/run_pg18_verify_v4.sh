#!/usr/bin/env bash
# =====================================================================
# D-03 P2-R1-C | pg18_link/run_pg18_verify_v4.sh
# 격리 PostgreSQL 18.7 (127.0.0.1:55437) 일회성 인스턴스를 이 호출 안에서 기동→검증→정지한다.
#   - 시스템 설치 0 (PGDG .deb 를 /workspace/.tmp/d03_r1c/pg_setup/sysroot 에 전개한 것만 사용)
#   - 5432/5499 등 운영·기존 서비스 포트 접속 0
#   - 운영 DB 접속 0 — 합성 fixture(pg18_fixture_v4.sql)만 적재
#
# 사용:
#   bash pg18_link/run_pg18_verify_v4.sh [scenarios|all] [out.json]
# 예: bash pg18_link/run_pg18_verify_v4.sh S01,S02
# =====================================================================
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE="/workspace/.tmp/d03_r1c"
ENV_FILE="${BASE}/pgenv.sh"
SCENARIOS="${1:-all}"
OUT="${2:-${HERE}/pg18-verify-result.json}"
LOG_DIR="${HERE}/logs"
mkdir -p "${LOG_DIR}"

if [[ ! -f "${ENV_FILE}" ]]; then
  echo "REFUSE: isolated PG18 env not prepared (${ENV_FILE})" >&2
  exit 2
fi
# shellcheck disable=SC1090
source "${ENV_FILE}"

# 새 호출 = 새 PID 네임스페이스 → 이전 호출의 postmaster.pid 는 잔재(정지 확인됨).
if [[ -f "${PGDATA}/postmaster.pid" ]] && ! pg_ctl -D "${PGDATA}" status >/dev/null 2>&1; then
  rm -f "${PGDATA}/postmaster.pid"
fi

START_TS="$(date +%s)"
pg_ctl -D "${PGDATA}" -l "${BASE}/pg.log" -w start >/dev/null
cleanup() {
  pg_ctl -D "${PGDATA}" -m fast -w stop >/dev/null 2>&1 || true
}
trap cleanup EXIT

echo "[pg18] $(psql -X -A -t 'postgresql://postgres@127.0.0.1:55437/postgres' -c 'select version()')"
echo "[pg18] scenarios=${SCENARIOS}"
python3 "${HERE}/verify_v4_on_pg18.py" \
  --dsn "postgresql://postgres@127.0.0.1:55437/d03_p2r1c_verify" \
  --admin-dsn "postgresql://postgres@127.0.0.1:55437/postgres" \
  --fixture "${HERE}/pg18_fixture_v4.sql" \
  --sql "${HERE}/../readonly-query-plan-v4.sql" \
  --out "${OUT}" \
  --scenarios "${SCENARIOS}" 2>&1 | tee "${LOG_DIR}/pg18-verify-$(date +%Y%m%d-%H%M%S).log"
rc=${PIPESTATUS[0]}
echo "[pg18] done rc=${rc} elapsed=$(( $(date +%s) - START_TS ))s out=${OUT}"
exit "${rc}"
