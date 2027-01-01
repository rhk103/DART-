#!/usr/bin/env bash
set -euo pipefail
BASE=/workspace/.tmp/d03_r10g
export PATH=/workspace/.tools/node22/bin:$PATH
NODE=/workspace/.tools/node22/bin/node

mk() {
  local D=$1
  rm -rf "$D"; mkdir -p "$D"
  (cd /workspace/dart && git archive HEAD | tar -x -C "$D")
  cp -a /workspace/dart/node_modules "$D/node_modules"
  cp -a /workspace/dart/artifacts/api-server/node_modules "$D/artifacts/api-server/node_modules"
  for d in /workspace/dart/lib/*; do [ -d "$d/node_modules" ] && cp -a "$d/node_modules" "$D/lib/$(basename $d)/node_modules"; done
  for d in /workspace/dart/artifacts/*; do [ -d "$d/node_modules" ] && cp -a "$d/node_modules" "$D/artifacts/$(basename $d)/node_modules"; done
}
mk "$BASE/dart-head"
( cd "$BASE/dart-head/artifacts/api-server" && "$NODE" ./build.mjs > "$BASE/logs/build-dart-head.log" 2>&1 )
echo "head dist files: $(find "$BASE/dart-head/artifacts/api-server/dist" -type f | wc -l)"
mk "$BASE/dart-r4g"
( cd "$BASE/dart-r4g" && git apply /workspace/downloads/d03-p2r4-g-final-integrated-20261229/cumulative-r4-from-head.patch 2>/dev/null )
( cd "$BASE/dart-r4g/artifacts/api-server" && "$NODE" ./build.mjs > "$BASE/logs/build-dart-r4g.log" 2>&1 )
echo "r4g dist files: $(find "$BASE/dart-r4g/artifacts/api-server/dist" -type f | wc -l)"
tail -1 "$BASE/logs/build-dart-head.log"; tail -1 "$BASE/logs/build-dart-r4g.log"
