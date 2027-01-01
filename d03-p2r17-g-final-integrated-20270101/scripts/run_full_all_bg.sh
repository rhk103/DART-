#!/usr/bin/env bash
BASE=/workspace/.tmp/d03_r17g
cd $BASE
echo "START $(date -Iseconds)" > logs/full-node-test-run-all.out
( bash scripts/run_full_tests.sh 0 >> logs/full-node-test-run-all.out 2>&1 ) &
P0=$!
( bash scripts/run_full_tests.sh 1 >> logs/full-node-test-run-all.out 2>&1 ) &
P1=$!
wait $P0 $P1
bash scripts/run_full_tests.sh 2 >> logs/full-node-test-run-all.out 2>&1
bash scripts/run_full_tests.sh 3 >> logs/full-node-test-run-all.out 2>&1
echo "DONE $(date -Iseconds)" >> logs/full-node-test-run-all.out
