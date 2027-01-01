#!/bin/sh
# R2-C 일괄 검증(읽기 전용) — 패키지 파일을 바꾸지 않도록 결과는 /tmp 에만 쓴다.
set -e
cd "$(dirname "$0")/.."
TMP="$(mktemp -d)"
echo "[1/5] manifest 445 경로 계약 검증"
python3 -B scripts/validate_manifest_r2c.py --out "$TMP/manifest-validation.json"
echo "[2/5] 승인 결과 슬롯 직접 legacy 호출 0건 검사"
python3 -B scripts/check_no_direct_legacy_precheck_call.py --out "$TMP/legacy-call-check.json"
echo "[3/5] 체크리스트 28개 의미상 정합성 검사"
python3 -B scripts/check_checklist_semantic_integrity.py --out "$TMP/semantic.json"
echo "[4/5] 민감정보 스캔"
python3 -B scripts/sensitive_scan_r2c.py --out "$TMP/sensitive.json"
echo "[5/5] SHA256SUMS.txt 검증"
if [ -f SHA256SUMS.txt ]; then sha256sum -c SHA256SUMS.txt > "$TMP/sha-check.txt" && tail -1 "$TMP/sha-check.txt"; fi
rm -rf "$TMP"
echo "ALL_CHECKS_OK"
