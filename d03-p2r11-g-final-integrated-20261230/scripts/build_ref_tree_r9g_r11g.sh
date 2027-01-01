#!/usr/bin/env bash
set -euo pipefail
BASE=/workspace/.tmp/d03_r11g
export PATH=/workspace/.tools/node22/bin:$PATH
NODE=/workspace/.tools/node22/bin/node
D=$BASE/dart-r9
rm -rf "$D"; mkdir -p "$D"
(cd /workspace/dart && git archive HEAD | tar -x -C "$D")
cp -a /workspace/dart/node_modules "$D/node_modules"
cp -a /workspace/dart/artifacts/api-server/node_modules "$D/artifacts/api-server/node_modules"
for x in /workspace/dart/lib/*; do [ -d "$x/node_modules" ] && cp -a "$x/node_modules" "$D/lib/$(basename $x)/node_modules"; done
for x in /workspace/dart/artifacts/*; do [ -d "$x/node_modules" ] && cp -a "$x/node_modules" "$D/artifacts/$(basename $x)/node_modules"; done
( cd "$D" && git apply /workspace/downloads/d03-p2r9-g-final-integrated-20261230/cumulative-r9-from-head.patch )
( cd "$D/artifacts/api-server" && "$NODE" ./build.mjs > "$BASE/logs/build-dart-r9.log" 2>&1 )
echo "r9 dist files: $(find "$D/artifacts/api-server/dist" -type f | wc -l)"; tail -1 "$BASE/logs/build-dart-r9.log"
