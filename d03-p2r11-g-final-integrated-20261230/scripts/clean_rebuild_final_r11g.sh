#!/usr/bin/env bash
set -uo pipefail
BASE=/workspace/.tmp/d03_r11g
TREE=$BASE/dart
LOGS=$BASE/logs
RES=$BASE/results
NODE=/workspace/.tools/node22/bin/node
export PATH=/workspace/.tools/node22/bin:/usr/local/bin:/usr/bin:/bin
ev() { echo "{\"at\":\"$(date -Iseconds)\",\"event\":\"$1\"}" >> "$RES/execution-timeline.jsonl"; }
# clean rebuild 1
rm -rf "$TREE/artifacts/api-server/dist"
( cd "$TREE/artifacts/api-server" && "$NODE" ./build.mjs > "$LOGS/build-api-clean1.log" 2>&1 ); RC1=$?
echo "clean1 rc=$RC1 files=$(find "$TREE/artifacts/api-server/dist" -type f | wc -l) $(tail -1 "$LOGS/build-api-clean1.log")"
ev clean_rebuild1_done
# clean rebuild 2 (final)
rm -rf "$TREE/artifacts/api-server/dist"
( cd "$TREE/artifacts/api-server" && "$NODE" ./build.mjs > "$LOGS/build-api-final.log" 2>&1 ); RC2=$?
echo "final rc=$RC2 files=$(find "$TREE/artifacts/api-server/dist" -type f | wc -l) $(tail -1 "$LOGS/build-api-final.log")"
ev clean_rebuild_final_done
if [ $RC1 -ne 0 ] || [ $RC2 -ne 0 ]; then exit 1; fi
python3 "$BASE/scripts/capture_fp.py" final > "$LOGS/capture-fp-final.log" 2>&1; echo "capture final rc=$?"
ev final_fingerprint_captured
