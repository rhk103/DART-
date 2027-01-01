#!/usr/bin/env bash
set -uo pipefail
BASE=/workspace/.tmp/d03_r17g
TREE=$BASE/dart
LOGS=$BASE/logs
NODE=/workspace/.tools/node22/bin/node
export PATH=/workspace/.tools/node22/bin:/usr/local/bin:/usr/bin:/bin
export NO_COLOR=1 FORCE_COLOR=0
cd "$TREE"
$NODE node_modules/typescript/bin/tsc --build > "$LOGS/tsc-root-build.log" 2>&1; RC1=$?
$NODE node_modules/typescript/bin/tsc -p tsconfig.json --noEmit > "$LOGS/tsc-root.log" 2>&1; RC2=$?
( cd "$TREE/artifacts/api-server" && "$NODE" "$TREE/node_modules/typescript/bin/tsc" -p tsconfig.json --noEmit > "$LOGS/tsc-api.log" 2>&1 ); RC3=$?
( cd "$TREE/artifacts/dart-admin" && "$NODE" "$TREE/node_modules/typescript/bin/tsc" -p tsconfig.json --noEmit > "$LOGS/tsc-admin.log" 2>&1 ); RC4=$?
echo "TSC root-build=$RC1 root=$RC2 api=$RC3 admin=$RC4"
python3 - "$RC1" "$RC2" "$RC3" "$RC4" <<'PY'
import json,os,sys
rcs=[int(x) for x in sys.argv[1:5]]
base="/workspace/.tmp/d03_r17g"
out={"schema":"d03-r17a-tsc-summary-v1","commands":[
 {"name":"root-build","cmd":"node node_modules/typescript/bin/tsc --build","rc":rcs[0],"log":"logs/tsc-root-build.log","bytes":os.path.getsize(f"{base}/logs/tsc-root-build.log")},
 {"name":"root-noemit","cmd":"node node_modules/typescript/bin/tsc -p tsconfig.json --noEmit","rc":rcs[1],"log":"logs/tsc-root.log","bytes":os.path.getsize(f"{base}/logs/tsc-root.log")},
 {"name":"api-noemit","cmd":"tsc -p tsconfig.json --noEmit (artifacts/api-server)","rc":rcs[2],"log":"logs/tsc-api.log","bytes":os.path.getsize(f"{base}/logs/tsc-api.log")},
 {"name":"admin-noemit","cmd":"tsc -p tsconfig.json --noEmit (artifacts/dart-admin)","rc":rcs[3],"log":"logs/tsc-admin.log","bytes":os.path.getsize(f"{base}/logs/tsc-admin.log")},
],"allRcZero": all(r==0 for r in rcs)}
json.dump(out,open(f"{base}/results/tsc-summary.json","w"),ensure_ascii=False,indent=1)
print(json.dumps(out,ensure_ascii=False))
PY
