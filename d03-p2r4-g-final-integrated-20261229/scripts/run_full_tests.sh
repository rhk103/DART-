#!/usr/bin/env bash
# usage: run_full_tests.sh <group 0..3>
set -uo pipefail
BASE=/workspace/.tmp/d03_r4g
API=$BASE/dart/artifacts/api-server
G=${1:?group}
NODE=/workspace/.tools/node22/bin/node
cd $API
# sorted file list, 4 contiguous chunks
mapfile -t ALL < <(ls test/*.test.mjs | LC_ALL=C sort)
N=${#ALL[@]}
q=$((N/4)); r=$((N%4))
start=0
for i in 0 1 2 3; do
  cnt=$q; if [ $i -lt $r ]; then cnt=$((q+1)); fi
  if [ $i -eq $G ]; then FILES=("${ALL[@]:$start:$cnt}"); break; fi
  start=$((start+cnt))
done
echo "group $G: ${#FILES[@]} files (of $N)" > $BASE/logs/full-node-test-group_0$G.meta.txt
env -u DATABASE_URL -u TEST_CLIENT_DATABASE_URL \
  PATH=/workspace/.tools/node22/bin:/usr/local/bin:/usr/bin:/bin HOME=/workspace LANG=C.UTF-8 NO_COLOR=1 FORCE_COLOR=0 \
  NODE_ENV=test SESSION_SECRET=dart-test-session-secret TELEGRAM_BOT_TOKEN=123456789:dart-test-bot-token \
  GEMINI_API_KEY=dart-test-gemini-key DART_API_KEY=dart-test-dart-key TELEGRAM_CHUNK_RETRY=off \
  NODE_OPTIONS="--import $BASE/scripts/r2g_egress_guard.mjs" R2C_EGRESS_LOG="$BASE/logs/full-node-test-group_0$G.egress.jsonl" \
  $NODE --experimental-strip-types --test --test-reporter=tap --test-timeout=300000 "${FILES[@]}" \
  > $BASE/logs/full-node-test-group_0$G.log 2>&1
rc=$?
echo "group $G rc=$rc $(grep -E '^# (tests|pass|fail|skipped)' $BASE/logs/full-node-test-group_0$G.log | tr '\n' ' ')"
