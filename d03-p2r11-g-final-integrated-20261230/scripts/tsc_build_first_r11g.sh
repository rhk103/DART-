#!/usr/bin/env bash
set -uo pipefail
BASE=/workspace/.tmp/d03_r11g
TREE=$BASE/dart
LOGS=$BASE/logs
RES=$BASE/results
NODE=/workspace/.tools/node22/bin/node
export PATH=/workspace/.tools/node22/bin:/usr/local/bin:/usr/bin:/bin
export NO_COLOR=1 FORCE_COLOR=0
now() { date -Iseconds; }
logtimeline() { echo "{\"at\":\"$(date -Iseconds)\",\"event\":\"$1\"}" >> "$RES/execution-timeline.jsonl"; }

cd "$TREE"
$NODE node_modules/typescript/bin/tsc --build > "$LOGS/tsc-root-build.log" 2>&1; RC1=$?
$NODE node_modules/typescript/bin/tsc -p tsconfig.json --noEmit > "$LOGS/tsc-root.log" 2>&1; RC2=$?
( cd "$TREE/artifacts/api-server" && "$NODE" "$TREE/node_modules/typescript/bin/tsc" -p tsconfig.json --noEmit > "$LOGS/tsc-api.log" 2>&1 ); RC3=$?
( cd "$TREE/artifacts/dart-admin" && "$NODE" "$TREE/node_modules/typescript/bin/tsc" -p tsconfig.json --noEmit > "$LOGS/tsc-admin.log" 2>&1 ); RC4=$?
echo "TSC root-build=$RC1 root=$RC2 api=$RC3 admin=$RC4"
python3 - "$RC1" "$RC2" "$RC3" "$RC4" <<'PY'
import json,os,sys
rcs=[int(x) for x in sys.argv[1:5]]
base="/workspace/.tmp/d03_r11g"
out={"schema":"d03-r11g-tsc-summary-v1","commands":[
 {"name":"root-build","cmd":"node node_modules/typescript/bin/tsc --build","rc":rcs[0],"log":"logs/tsc-root-build.log","bytes":os.path.getsize(f"{base}/logs/tsc-root-build.log")},
 {"name":"root-noemit","cmd":"node node_modules/typescript/bin/tsc -p tsconfig.json --noEmit","rc":rcs[1],"log":"logs/tsc-root.log","bytes":os.path.getsize(f"{base}/logs/tsc-root.log")},
 {"name":"api-noemit","cmd":"node node_modules/typescript/bin/tsc -p tsconfig.json --noEmit","rc":rcs[2],"log":"logs/tsc-api.log","bytes":os.path.getsize(f"{base}/logs/tsc-api.log")},
 {"name":"admin-noemit","cmd":"node node_modules/typescript/bin/tsc -p tsconfig.json --noEmit","rc":rcs[3],"log":"logs/tsc-admin.log","bytes":os.path.getsize(f"{base}/logs/tsc-admin.log")},
],"allRcZero": all(r==0 for r in rcs)}
json.dump(out,open(f"{base}/results/tsc-summary.json","w"),ensure_ascii=False,indent=1)
PY
if [ $RC1 -ne 0 ] || [ $RC2 -ne 0 ] || [ $RC3 -ne 0 ] || [ $RC4 -ne 0 ]; then echo TSC_FAIL; exit 1; fi
logtimeline "tsc_done"
# api build (first)
( cd "$TREE/artifacts/api-server" && "$NODE" ./build.mjs > "$LOGS/build-api.log" 2>&1 ); RCB=$?
echo "api build rc=$RCB files=$(find "$TREE/artifacts/api-server/dist" -type f | wc -l)"; tail -1 "$LOGS/build-api.log"
logtimeline "api_build_first"
# admin build (first)
( cd "$TREE/artifacts/dart-admin" && "$NODE" node_modules/vite/bin/vite.js build --config vite.config.ts > "$LOGS/build-admin.log" 2>&1 ); RCA=$?
echo "admin build rc=$RCA files=$(find "$TREE/artifacts/dart-admin/dist/public" -type f | wc -l)"; tail -3 "$LOGS/build-admin.log"
logtimeline "admin_build_first"
if [ $RCB -ne 0 ] || [ $RCA -ne 0 ]; then echo BUILD_FAIL; exit 1; fi
# capture FIRST fingerprint immediately after first build (EXT-R8-15 pre-freeze)
python3 "$BASE/scripts/capture_fp.py" first
logtimeline "first_fingerprint_captured"
# freeze first dist copies (read-only)
rm -rf "$BASE/dist-first-frozen"
mkdir -p "$BASE/dist-first-frozen"
cp -a "$TREE/artifacts/api-server/dist" "$BASE/dist-first-frozen/api-dist"
cp -a "$TREE/artifacts/dart-admin/dist/public" "$BASE/dist-first-frozen/admin-dist"
chmod -R a-w "$BASE/dist-first-frozen"
find "$BASE/dist-first-frozen" -type f | wc -l
logtimeline "first_dist_frozen"
