#!/usr/bin/env bash
# DART-FV-02 — 전체 재실행 스크립트 (격리 env 전용; DB/시크릿 env 미상속)
# 사용: env -i PATH=/workspace/.tools/node22/bin:/usr/bin:/bin HOME=/workspace/.tmp/fv02_home \
#         FV02_LAB=/workspace/.tmp/dart_fv02_lab bash scripts/run_all_fv02.sh [RUNS]
set -uo pipefail
export PATH="${FV02_PATH:-/workspace/.tools/node22/bin}:/usr/bin:/bin"
LAB="${FV02_LAB:-/workspace/.tmp/dart_fv02_lab}"
export FV02_LAB="$LAB"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PKG_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
PY="${FV02_Z3_PYTHON:-/workspace/.tmp/dart_fv01_lab/venv/bin/python}"
RUNS="${1:-1200}"
export DATABASE_URL="postgres://fv02:fv02@127.0.0.1:5499/fv02"
export NODE_ENV=test
mkdir -p "$PKG_DIR/results" "$PKG_DIR/logs" "$PKG_DIR/findings"
cd "$PKG_DIR" || exit 2
rc_all=0
run_step() {
  name="$1"; shift
  echo "== $name =="
  "$@"
  rc=$?
  echo "$name rc=$rc"
  [ "$rc" -eq 0 ] || rc_all=1
  return 0
}
run_step "1_fingerprints" node "$SCRIPT_DIR/verify_fingerprints_fv02.mjs" --lab "$LAB" --out "$PKG_DIR/results/fingerprint_verification.json" > "$PKG_DIR/logs/fingerprint_verification.log" 2>&1
run_step "2_z3_cases" node "$SCRIPT_DIR/make_z3_cases_fv02.mjs" --out "$PKG_DIR/results/z3_cases_fv02.json" > "$PKG_DIR/logs/z3_cases_fv02.log" 2>&1
run_step "3_z3_verify" "$PY" "$SCRIPT_DIR/z3_verify_fv02.py" --cases "$PKG_DIR/results/z3_cases_fv02.json" --out "$PKG_DIR/results/z3_results_fv02.json" > "$PKG_DIR/logs/z3_verify_fv02.log" 2>&1
run_step "4_properties" node "$SCRIPT_DIR/run_properties_fv02.mjs" --runs "$RUNS" --seed 20270101 --out "$PKG_DIR/results/properties_fv02.json" > "$PKG_DIR/logs/properties_fv02.log" 2>&1
run_step "5_exhaustive" node "$SCRIPT_DIR/run_exhaustive_fv02.mjs" --out "$PKG_DIR/results/exhaustive_fv02.json" > "$PKG_DIR/logs/exhaustive_fv02.log" 2>&1
run_step "6_regressions" node "$SCRIPT_DIR/run_regressions_fv02.mjs" --out "$PKG_DIR/results/regressions_fv02.json" > "$PKG_DIR/logs/regressions_fv02.log" 2>&1
run_step "7_mutations" node "$SCRIPT_DIR/run_mutations_fv02.mjs" --out "$PKG_DIR/results/mutations_fv02.json" > "$PKG_DIR/logs/mutations_fv02.log" 2>&1
run_step "8_new01" node "$SCRIPT_DIR/investigate_new01_fv02.mjs" --out "$PKG_DIR/findings/FV01-NEW-01-investigation.json" > "$PKG_DIR/logs/investigate_new01.log" 2>&1
run_step "9_safety_scan" node "$SCRIPT_DIR/scan_safety_fv02.mjs" --out "$PKG_DIR/results/safety_scan_fv02.json" > "$PKG_DIR/logs/safety_scan_fv02.log" 2>&1
run_step "10_gate_summary" node "$SCRIPT_DIR/make_gate_summary_fv02.mjs" --out "$PKG_DIR/results/gate_summary_fv02.json" > "$PKG_DIR/logs/gate_summary_fv02.log" 2>&1
echo "RUN_ALL_OVERALL_RC=$rc_all"
exit "$rc_all"
