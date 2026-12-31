#!/usr/bin/env bash
# DART-FV-01 — 전체 실증 재실행 스크립트 (R16-G fast-check · 역방향 R15-G · 완전열거 · 안전정수 · Z3 · 회귀)
# 사용: bash scripts/run_all.sh [RUNS]   (기본 RUNS=30000)
set -uo pipefail
export PATH=/workspace/.tools/node22/bin:$PATH
export DATABASE_URL="${DATABASE_URL:-postgres://fv01:fv01@127.0.0.1:5499/fv01}"
export NODE_ENV=test
LAB="${FV01_LAB:-/workspace/.tmp/dart_fv01_lab}"
export FV01_LAB="$LAB"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PKG_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
RUNS="${1:-30000}"
BUNDLE_DIR="$LAB/tree_r16g/artifacts/api-server/test"
export FV01_BUNDLE_DIR="$BUNDLE_DIR"
cd "$BUNDLE_DIR"
mkdir -p "$PKG_DIR/results" "$PKG_DIR/logs"

echo "== 1) R16-G fast-check (P1~P8, runs=$RUNS) =="
node "$SCRIPT_DIR/run_fastcheck.mjs" --target r16g --runs "$RUNS" --seed 20270101 \
  --out "$PKG_DIR/results/fastcheck_r16g.json" > "$PKG_DIR/logs/fastcheck_r16g.log" 2>&1
echo "rc=$?"

echo "== 2) R15-G 역방향 교정 fast-check (runs=2000) =="
node "$SCRIPT_DIR/run_fastcheck.mjs" --target r15g --runs 2000 --seed 20270101 \
  --out "$PKG_DIR/results/reverse_r15g_fastcheck.json" > "$PKG_DIR/logs/reverse_r15g_fastcheck.log" 2>&1
echo "rc=$?"

echo "== 3) 완전열거 R16-G (n=2,3,4) =="
node "$SCRIPT_DIR/run_exhaustive.mjs" --target r16g --n 2,3,4 \
  --out "$PKG_DIR/results/exhaustive_r16g.json" > "$PKG_DIR/logs/exhaustive_r16g.log" 2>&1
echo "rc=$?"

echo "== 4) 완전열거 R15-G 비교 (n=2,3) =="
node "$SCRIPT_DIR/run_exhaustive.mjs" --target r15g --n 2,3 \
  --out "$PKG_DIR/results/exhaustive_r15g.json" > "$PKG_DIR/logs/exhaustive_r15g.log" 2>&1
echo "rc=$?"

echo "== 5) 안전 정수 경계 R16-G (runs=10000) =="
node "$SCRIPT_DIR/run_safe_integer.mjs" --runs 10000 --seed 20270102 \
  --out "$PKG_DIR/results/safe_integer_r16g.json" > "$PKG_DIR/logs/safe_integer_r16g.log" 2>&1
echo "rc=$?"

echo "== 6) Z3 3자 대조 =="
node "$SCRIPT_DIR/make_z3_cases.mjs" --out "$PKG_DIR/results/z3_cases.json" > "$PKG_DIR/logs/z3_cases.log" 2>&1
"$LAB/venv/bin/python" "$SCRIPT_DIR/z3_verify.py" --cases "$PKG_DIR/results/z3_cases.json" --out "$PKG_DIR/results/z3_results.json" > "$PKG_DIR/logs/z3_verify.log" 2>&1
echo "rc=$?"

echo "== 7) 명시 회귀·신규 관찰 FV01-NEW-01 =="
node "$SCRIPT_DIR/run_regressions.mjs" --out "$PKG_DIR/results/regressions.json" > "$PKG_DIR/logs/regressions.log" 2>&1
echo "rc=$?"

echo "== 8) 축소 반례·신규 관찰 개별 JSON 추출 =="
node "$SCRIPT_DIR/make_counterexamples.mjs" > "$PKG_DIR/logs/make_counterexamples.log" 2>&1
echo "rc=$?"
