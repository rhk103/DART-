#!/usr/bin/env bash
set -uo pipefail
cd /workspace/.tmp/d03_r17a
run() {
  local tag="$1" file="$2" mode="${3:-default}"
  case "$mode" in
    budget3) export R14A_MODE=budget3 DART_OWNERSHIP_COVER_SEARCH_BUDGET=3 ;;
    budget4) export R14A_MODE=default DART_OWNERSHIP_COVER_SEARCH_BUDGET=4 ;;
    *) export R14A_MODE=default; unset DART_OWNERSHIP_COVER_SEARCH_BUDGET ;;
  esac
  python3 scripts/r17a_run.py script --tag "$tag" --file "$file" --timeout 280 > "logs/$tag.log" 2>&1
  echo "== $tag rc=$? $(grep -E '^SUMMARY' "logs/$tag.log" | tail -1 | cut -c1-230)"
}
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
