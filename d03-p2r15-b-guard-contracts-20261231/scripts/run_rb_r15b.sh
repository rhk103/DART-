#!/usr/bin/env bash
# usage: run_rb_r15b.sh <tag-suffix>
set -uo pipefail
cd /workspace/.tmp/d03_r15b
SFX=${1:?post or fs}
G=/workspace/.tmp/d03_r15b/scripts/rollback_guard.mjs
export R15B_EXPECT_TOOL_VERSION=r15b-1 R14B_EXPECT_TOOL_VERSION=r15b-1 R12B_EXPECT_TOOL_VERSION=r15b-1
run() {
  local tag="$1"; shift
  echo "=== $tag"
  env "$@" python3 scripts/r11b_iso_runner.py script --tag "$tag" --file "$FILE" --timeout 280 > "logs/$tag.log" 2>&1
  echo "rc=$? $(grep -E '^(SUMMARY)' "logs/$tag.log" | tail -1 | cut -c1-220)"
}
case "$SFX" in
  r14b) FILE=r14b_rb_verify.mjs; run "rb-r14b-$SFX" R10C_GUARD=$G R10C_PHASE=post ;;
  r13b) FILE=r13b_rb_verify.mjs; run "rb-r13b-$SFX" R10C_GUARD=$G R10C_PHASE=post ;;
  r12b) FILE=r12b_rb_verify.mjs; run "rb-r12b-$SFX" R10C_GUARD=$G R10C_PHASE=post ;;
  r11b) FILE=r11b_rb_verify.mjs; run "rb-r11b-$SFX" R10C_GUARD=$G R10C_PHASE=post ;;
  r7c)  FILE=r7c_rb_verify.mjs;  run "r7c-$SFX"  R7C_GUARD=$G R7C_PHASE=post R8C_PHASE=post R9C_GUARD=$G R9C_PHASE=post R10C_GUARD=$G R10C_PHASE=post ;;
  r8c)  FILE=r8c_rb_verify.mjs;  run "r8c-$SFX"  R7C_GUARD=$G R8C_PHASE=post ;;
  r9c)  FILE=r9c_rb_verify.mjs;  run "r9c-$SFX"  R7C_GUARD=$G R9C_GUARD=$G R9C_PHASE=post ;;
  r10c) FILE=r10c_rb_verify.mjs; run "r10c-$SFX" R10C_GUARD=$G R10C_PHASE=post ;;
  r15b) FILE=r15b_rb_verify.mjs; run "rb-r15b-$SFX" R10C_GUARD=$G R10C_PHASE=post ;;
esac
