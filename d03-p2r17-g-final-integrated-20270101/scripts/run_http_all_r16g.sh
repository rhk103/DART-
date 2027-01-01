#!/usr/bin/env bash
# usage: run_http_all_r16g.sh <post|fs>
set -uo pipefail
cd /workspace/.tmp/d03_r17g
PHASE=${1:?post or fs}
run() {
  local tag="$1" file="$2" mode="$3"
  case "$mode" in
    budget3) export R14A_MODE=budget3 DART_OWNERSHIP_COVER_SEARCH_BUDGET=3 ;;
    budget4) export R14A_MODE=default DART_OWNERSHIP_COVER_SEARCH_BUDGET=4 ;;
    *) export R14A_MODE=default; unset DART_OWNERSHIP_COVER_SEARCH_BUDGET ;;
  esac
  echo "=== $tag ($file, $mode)"
  python3 scripts/r13a_run.py script --tag "$tag" --file "$file" --timeout 220 > "logs/$tag.log" 2>&1
  echo "rc=$? $(tail -1 "logs/$tag.log" | cut -c1-260)"
}
if [ "$PHASE" = "post" ]; then
  run r16a-post r16a_verify.mjs default
  run r16a-budget3-post r16a_budget_verify.mjs budget3
  run r16a-budget4-post r16a_budget_verify.mjs budget4
  run r15a-post r15a_verify.mjs default
  run r14a-post r14a_verify.mjs default
  run r14a-budget3-post r14a_verify.mjs budget3
  run r13a-post r13a_verify.mjs default
  run r12a-post r12a_verify.mjs default
  run r11a-post r11a_verify.mjs default
  run d10b-post d10b_verify.mjs default
else
  run r16a-fs r16a_verify.mjs default
  run r16a-budget3-fs r16a_budget_verify.mjs budget3
  run r16a-budget4-fs r16a_budget_verify.mjs budget4
  run r15a-fs r15a_verify.mjs default
  run r14a-fs r14a_verify.mjs default
  run r14a-budget3-fs r14a_verify.mjs budget3
  run r13a-fs r13a_verify.mjs default
  run r12a-fs r12a_verify.mjs default
  run r11a-fs r11a_verify.mjs default
  run d10b-fs d10b_verify.mjs default
fi
unset R14A_MODE DART_OWNERSHIP_COVER_SEARCH_BUDGET
