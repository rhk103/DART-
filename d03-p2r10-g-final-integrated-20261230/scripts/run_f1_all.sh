#!/usr/bin/env bash
BASE=/workspace/.tmp/d03_r10g
S=$BASE/scripts/f1
cd $BASE
run() { python3 scripts/r5g_f1_pg.py run --tag "$1" --script "$2" --timeout 250 > logs/f1-$1-run.log 2>&1; echo "$1 rc=$? :: $(grep -E '^SUMMARY' logs/f1-$1-run.log | tail -1)"; }
run f1-s1-startup-first $S/f1_s1_startup_first.py
run f1-s2-preinit $S/f1_s2_preinit.mjs
run f1-s3-idempotency $S/f1_s3_idempotency.mjs
run f1-s4-concurrency $S/f1_s4_concurrency.mjs
run f1-s5-initfail $S/f1_s5_initfail.mjs
run f1-s5b-startup-initfail $S/f1_s5b_startup_initfail.py
run f1-s6-rollback $S/f1_s6_rollback.mjs
run unit-admin-postpatch $BASE/scripts/run_tsx_test.py
