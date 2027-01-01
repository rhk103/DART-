#!/usr/bin/env bash
# usage: run_http_all_r17g.sh <post|fs> [tag-filter]
set -uo pipefail
cd /workspace/.tmp/d03_r17g
PHASE=${1:?post or fs}
FILTER=${2:-}
run() {
  local tag="$1" file="$2" mode="$3"
  case "$mode" in
    budget3) export R14A_MODE=budget3 DART_OWNERSHIP_COVER_SEARCH_BUDGET=3 ;;
    budget4) export R14A_MODE=default DART_OWNERSHIP_COVER_SEARCH_BUDGET=4 ;;
    *) export R14A_MODE=default; unset DART_OWNERSHIP_COVER_SEARCH_BUDGET ;;
  esac
  if [ -n "$FILTER" ] && [ "$tag" != "$FILTER" ]; then return 0; fi
  echo "=== $tag ($file, $mode)"
  python3 scripts/r13a_run.py script --tag "$tag" --file "$file" --timeout 250 > "logs/$tag.log" 2>&1
  echo "rc=$? $(tail -1 "logs/$tag.log" | cut -c1-260)"
}
if [ "$PHASE" = "post" ]; then S=-post; else S=-fs; fi
run "r17a$S" r17a_verify.mjs default
run "r16a$S" r16a_verify.mjs default
run "r16a-budget3$S" r16a_budget_verify.mjs budget3
run "r16a-budget4$S" r16a_budget_verify.mjs budget4
run "r15a$S" r15a_verify.mjs default
run "r14a$S" r14a_verify.mjs default
run "r14a-budget3$S" r14a_verify.mjs budget3
run "r13a$S" r13a_verify.mjs default
run "r12a$S" r12a_verify.mjs default
run "r11a$S" r11a_verify.mjs default
run "d10b$S" d10b_verify.mjs default
unset R14A_MODE DART_OWNERSHIP_COVER_SEARCH_BUDGET
