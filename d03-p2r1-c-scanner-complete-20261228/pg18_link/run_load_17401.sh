#!/usr/bin/env bash
# =====================================================================
# D-03 P2-R1-C | pg18_link/run_load_17401.sh
# 격리 PostgreSQL 18.7 (127.0.0.1:55437) 일회성 인스턴스를 기동→17,401행 부하 측정→정지한다.
#   - 시스템 설치 0 (PGDG .deb sysroot 만 사용) · 운영 DB 접속 0
#   - 합성 fixture(pg18_fixture_load_17401.sql)만 적재한 일회성 DB d03_p2r1c_load 사용
#
# 사용: bash pg18_link/run_load_17401.sh [out.json]
# =====================================================================
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE="/workspace/.tmp/d03_r1c"
ENV_FILE="${BASE}/pgenv.sh"
OUT="${1:-${HERE}/load-measure-result.json}"
LOG_DIR="${HERE}/logs"
mkdir -p "${LOG_DIR}"

if [[ ! -f "${ENV_FILE}" ]]; then
  echo "REFUSE: isolated PG18 env not prepared (${ENV_FILE})" >&2
  exit 2
fi
# shellcheck disable=SC1090
source "${ENV_FILE}"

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
python3 "${HERE}/load_measure_17401.py" \
  --dsn "postgresql://postgres@127.0.0.1:55437/d03_p2r1c_load" \
  --admin-dsn "postgresql://postgres@127.0.0.1:55437/postgres" \
  --dbname "d03_p2r1c_load" \
  --out "${OUT}" 2>&1 | tee "${LOG_DIR}/load-measure-$(date +%Y%m%d-%H%M%S).log"
rc=${PIPESTATUS[0]}
echo "[pg18] load done rc=${rc} elapsed=$(( $(date +%s) - START_TS ))s out=${OUT}"
exit "${rc}"
