#!/usr/bin/env bash
# R17-B 회귀·표적 하네스 실행: run_rb_r17b.sh <tag-suffix> <harness-key>
set -uo pipefail
cd /workspace/.tmp/d03_r17g
SFX=${1:?suffix}
KEY=${2:?key}
G=${R17B_GUARD:-/workspace/.tmp/d03_r17g/scripts/rollback_guard.mjs}
export R14B_EXPECT_TOOL_VERSION=r17b-1 R12B_EXPECT_TOOL_VERSION=r17b-1 R15B_EXPECT_TOOL_VERSION=r17b-1
PH=${R17B_PHASE:-post}
case "$KEY" in
  r14b) FILE=r14b_rb_verify_r15b_adapt.mjs; TAG="rb-r14b-$SFX"; EXTRA="R10C_GUARD=$G R10C_PHASE=$PH" ;;
  r13b) FILE=r13b_rb_verify_r17b_adapt.mjs; TAG="rb-r13b-$SFX"; EXTRA="R10C_GUARD=$G R10C_PHASE=$PH" ;;
  r12b) FILE=r12b_rb_verify.mjs; TAG="rb-r12b-$SFX"; EXTRA="R10C_GUARD=$G R10C_PHASE=$PH" ;;
  r11b) FILE=r11b_rb_verify.mjs; TAG="rb-r11b-$SFX"; EXTRA="R10C_GUARD=$G R10C_PHASE=$PH" ;;
  r15b) FILE=r15b_rb_verify_r17b_adapt.mjs; TAG="rb-r15b-$SFX"; EXTRA="R10C_GUARD=$G R10C_PHASE=$PH" ;;
  r16b) FILE=r16b_rb_verify_r17b_adapt.mjs; TAG="rb-r16b-$SFX"; EXTRA="R10C_GUARD=$G R10C_PHASE=$PH" ;;
  r17b) FILE=r17b_rb_verify.mjs; TAG="rb-r17b-$SFX"; EXTRA="R10C_GUARD=$G R10C_PHASE=$PH" ;;
  r7c) FILE=r7c_rb_verify.mjs; TAG="r7c-$SFX"; EXTRA="R7C_GUARD=$G R7C_PHASE=post R8C_PHASE=post R9C_GUARD=$G R9C_PHASE=post R10C_GUARD=$G R10C_PHASE=$PH" ;;
  r8c) FILE=r8c_rb_verify_r17b_adapt.mjs; TAG="r8c-$SFX"; EXTRA="R7C_GUARD=$G R8C_PHASE=post" ;;
  r9c) FILE=r9c_rb_verify.mjs; TAG="r9c-$SFX"; EXTRA="R7C_GUARD=$G R9C_GUARD=$G R9C_PHASE=post" ;;
  r10c) FILE=r10c_rb_verify.mjs; TAG="r10c-$SFX"; EXTRA="R10C_GUARD=$G R10C_PHASE=$PH" ;;
  *) echo "unknown key $KEY"; exit 2 ;;
esac
echo "=== $TAG ($FILE)"
env $EXTRA python3 scripts/r11b_iso_runner.py script --tag "$TAG" --file "$FILE" --timeout 280 > "logs/$TAG.log" 2>&1
echo "rc=$? $(grep -E '^SUMMARY' "logs/$TAG.log" | tail -1 | cut -c1-220)"
grep -E '^RUN_SUMMARY' "logs/$TAG.log" | tail -1 | cut -c1-260
