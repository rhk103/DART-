#!/usr/bin/env bash
# usage: run_rb_all_r16g.sh <post|fs>
set -uo pipefail
cd /workspace/.tmp/d03_r17g
PHASE=${1:?post or fs}
G=/workspace/.tmp/d03_r17g/scripts/rollback_guard.mjs
export R15B_EXPECT_TOOL_VERSION=r16b-1 R14B_EXPECT_TOOL_VERSION=r16b-1 R12B_EXPECT_TOOL_VERSION=r16b-1
if [ "$PHASE" = "post" ]; then
  T_r16b=rb-r16b-post; T_r15b=rb-r15b-post; T_r14b=rb-r14b-post; T_r13b=rb-r13b-post; T_r12b=rb-r12b-post; T_r11b=rb-r11b-post
  T_r7c=r7c-rb; T_r8c=r8c-rb; T_r9c=r9c-rb; T_r10c=r10c-rb
else
  T_r16b=rb-r16b-fs; T_r15b=rb-r15b-fs; T_r14b=rb-r14b-fs; T_r13b=rb-r13b-fs; T_r12b=rb-r12b-fs; T_r11b=rb-r11b-fs
  T_r7c=r7c-fs; T_r8c=r8c-fs; T_r9c=r9c-fs; T_r10c=r10c-fs
fi
run() {
  local tag="$1"; shift
  echo "=== $tag"
  env "$@" python3 scripts/r11b_iso_runner.py script --tag "$tag" --file "$FILE" --timeout 280 > "logs/$tag.log" 2>&1
  echo "rc=$? $(grep -E '^SUMMARY' "logs/$tag.log" | tail -1 | cut -c1-200)"
  grep -E '^RUN_SUMMARY' "logs/$tag.log" | tail -1 | cut -c1-200
}
FILE=r16b_rb_verify.mjs;        run "$T_r16b" R10C_GUARD=$G R10C_PHASE=post
FILE=r15b_rb_verify_r16b_adapt.mjs; run "$T_r15b" R10C_GUARD=$G R10C_PHASE=post
FILE=r14b_rb_verify_r15b_adapt.mjs; run "$T_r14b" R10C_GUARD=$G R10C_PHASE=post
FILE=r13b_rb_verify_r16b_adapt.mjs; run "$T_r13b" R10C_GUARD=$G R10C_PHASE=post
FILE=r12b_rb_verify.mjs;        run "$T_r12b" R10C_GUARD=$G R10C_PHASE=post
FILE=r11b_rb_verify.mjs;        run "$T_r11b" R10C_GUARD=$G R10C_PHASE=post
FILE=r7c_rb_verify.mjs;  run "$T_r7c"  R7C_GUARD=$G R7C_PHASE=post R8C_PHASE=post R9C_GUARD=$G R9C_PHASE=post R10C_GUARD=$G R10C_PHASE=post
FILE=r8c_rb_verify.mjs;  run "$T_r8c"  R7C_GUARD=$G R8C_PHASE=post
FILE=r9c_rb_verify.mjs;  run "$T_r9c"  R7C_GUARD=$G R9C_GUARD=$G R9C_PHASE=post
FILE=r10c_rb_verify.mjs; run "$T_r10c" R10C_GUARD=$G R10C_PHASE=post
echo "=== truth"
python3 scripts/r10c_check_truth.py > logs/check-truth.log 2>&1
echo "rc=$? $(tail -1 logs/check-truth.log | cut -c1-240)"
