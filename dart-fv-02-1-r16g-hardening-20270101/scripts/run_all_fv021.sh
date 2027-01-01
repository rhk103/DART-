#!/usr/bin/env bash
# DART-FV-02.1 — 전체 재실행 스크립트 (격리 env 전용; DB/시크릿 env 미상속)
# 사용: env -i PATH=/workspace/.node/bin:/usr/bin:/bin HOME=/workspace/.tmp/fv02_home \
#         FV021_LAB=/workspace/.tmp/dart_fv02_lab bash scripts/run_all_fv021.sh [RUNS]
set -uo pipefail
export PATH="${FV021_PATH:-/workspace/.node/bin}:/usr/bin:/bin"
LAB="${FV021_LAB:-/workspace/.tmp/dart_fv02_lab}"
export FV021_LAB="$LAB"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PKG_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
PY="${FV021_Z3_PYTHON:-/workspace/.tmp/dart_fv01_lab/venv/bin/python}"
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
# 1) 사전 지문 차단(실행 전 빠른 차단; 신원 없는 1차 검사)
run_step "1_fingerprints_precheck" node "$SCRIPT_DIR/verify_fingerprints_fv021.mjs" --lab "$LAB" > "$PKG_DIR/logs/fingerprint_precheck.log" 2>&1
# 2) Z3 대조 케이스(결정적 생성) — 입력 코퍼스 지문의 입력
run_step "2_z3_cases" node "$SCRIPT_DIR/make_z3_cases_fv021.mjs" --out "$PKG_DIR/results/z3_cases_fv021.json" > "$PKG_DIR/logs/z3_cases_fv021.log" 2>&1
# 3) 단일 실행 신원(runRecord) 발급
run_step "3_init_run" node "$SCRIPT_DIR/init_run_fv021.mjs" --out "$PKG_DIR/results/run_identity.json" > "$PKG_DIR/logs/init_run_fv021.log" 2>&1
# 4) 실행 전 지문 검증 결과(신원 결박본)
run_step "4_fingerprints" node "$SCRIPT_DIR/verify_fingerprints_fv021.mjs" --lab "$LAB" --run-record "$PKG_DIR/results/run_identity.json" --out "$PKG_DIR/results/fingerprint_verification.json" > "$PKG_DIR/logs/fingerprint_verification.log" 2>&1
# 5) Z3 3자 대조(Python 재도출 모델)
run_step "5_z3_verify" "$PY" "$SCRIPT_DIR/z3_verify_fv021.py" --cases "$PKG_DIR/results/z3_cases_fv021.json" --out "$PKG_DIR/results/z3_results_fv021.json" --identity "$PKG_DIR/results/run_identity.json" > "$PKG_DIR/logs/z3_verify_fv021.log" 2>&1
# 6) 속성 P01~P24
run_step "6_properties" node "$SCRIPT_DIR/run_properties_fv021.mjs" --runs "$RUNS" --seed 20270101 --out "$PKG_DIR/results/properties_fv021.json" > "$PKG_DIR/logs/properties_fv021.log" 2>&1
# 7) 완전열거 ENUM-A·B
run_step "7_exhaustive" node "$SCRIPT_DIR/run_exhaustive_fv021.mjs" --out "$PKG_DIR/results/exhaustive_fv021.json" > "$PKG_DIR/logs/exhaustive_fv021.log" 2>&1
# 8) 명시 회귀·R15-G 대조군
run_step "8_regressions" node "$SCRIPT_DIR/run_regressions_fv021.mjs" --out "$PKG_DIR/results/regressions_fv021.json" > "$PKG_DIR/logs/regressions_fv021.log" 2>&1
# 9) 변이 M01~M28(분류 계약 강화판)
run_step "9_mutations" node "$SCRIPT_DIR/run_mutations_fv021.mjs" --out "$PKG_DIR/results/mutations_fv021.json" > "$PKG_DIR/logs/mutations_fv021.log" 2>&1
# 10) FV01-NEW-01 조사(보존 관찰)
run_step "10_new01" node "$SCRIPT_DIR/investigate_new01_fv021.mjs" --out "$PKG_DIR/findings/FV01-NEW-01-investigation.json" > "$PKG_DIR/logs/investigate_new01.log" 2>&1
# 11) 게시 전 안전 스캔(중간 스캔; 최종 스캔은 문서·매니페스트 생성 후 재실행)
run_step "11_safety_scan" node "$SCRIPT_DIR/scan_safety_fv021.mjs" --out "$PKG_DIR/results/safety_scan_fv021.json" > "$PKG_DIR/logs/safety_scan_fv021.log" 2>&1
# 12) 추가 음성 대조 M29~M56 (실제 최종 집계기 경로)
run_step "12_negative_controls" node "$SCRIPT_DIR/run_negative_controls_fv021.mjs" --out "$PKG_DIR/results/negative_controls_fv021.json" > "$PKG_DIR/logs/negative_controls_fv021.log" 2>&1
# 13) 최종 게이트 집계(독립 재판정)
run_step "13_gate_summary" node "$SCRIPT_DIR/make_gate_summary_fv021.mjs" --out "$PKG_DIR/results/gate_summary_fv021.json" > "$PKG_DIR/logs/gate_summary_fv021.log" 2>&1
echo "RUN_ALL_OVERALL_RC=$rc_all"
exit "$rc_all"
