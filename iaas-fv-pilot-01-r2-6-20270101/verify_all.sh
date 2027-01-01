#!/usr/bin/env bash
# IAAS-FV-PILOT-01 — 전 시험군(A~E) 재현 실행 + 무결성 게이트
#   1) SHA256SUMS.txt 초기 검증(배포 패키지 무수정)
#   2) 전 시험군 재실행 (결과는 임시 디렉터리로 -> 배포 results/ 무수정)
#   3) 재계산 metrics.json 의 결정적 지표를 배포 metrics.json 과 대조
#   4) 민감정보 스캔(PASS_0_HITS) + SHA256SUMS 재검증
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PY="${FV_PYTHON:-/workspace/.tmp/iaas_fv_pilot_01_lab/venv/bin/python}"
TMP_ROOT="${FV_TMP_DIR:-/workspace/.tmp/iaas_fv_pilot_01_lab/run}"
VERIFY_OUT="${FV_VERIFY_OUT:-$TMP_ROOT/verify_all_results}"
export PYTHONDONTWRITEBYTECODE=1
mkdir -p "$TMP_ROOT"
rm -rf "$VERIFY_OUT"
mkdir -p "$VERIFY_OUT"
cd "$HERE"

echo "[1/4] SHA256SUMS 초기 검증"
sha256sum -c SHA256SUMS.txt --quiet && echo "  SHA256SUMS OK ($(wc -l < SHA256SUMS.txt) files)"

echo "[2/4] 전 시험군 재현 실행 (A~E + 동결 스냅샷)"
FV_RESULTS_DIR="$VERIFY_OUT" FV_TMP_DIR="$TMP_ROOT" "$PY" run_measure.py

echo "[3/4] 재계산 지표 vs 배포 metrics.json 대조"
"$PY" tools/compare_metrics.py "$HERE/metrics.json" "$VERIFY_OUT/metrics.json"

echo "[4/4] 민감정보 스캔 + SHA256SUMS 재검증"
"$PY" tools/check_sensitive.py "$HERE" "$VERIFY_OUT/sensitive_scan.json"
sha256sum -c SHA256SUMS.txt --quiet && echo "  SHA256SUMS OK"

echo "VERIFY_ALL: PASS"
