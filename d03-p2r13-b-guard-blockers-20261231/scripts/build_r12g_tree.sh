#!/usr/bin/env bash
set -euo pipefail
BASE=/workspace/.tmp/d03_r13b
export PATH=/workspace/.tools/node22/bin:$PATH
NODE=/workspace/.tools/node22/bin/node
D=$BASE/dart-r12g
rm -rf "$D"; mkdir -p "$D"
( cd /workspace/dart && git archive HEAD | tar -x -C "$D" )
cp -a /workspace/dart/node_modules "$D/node_modules"
cp -a /workspace/dart/artifacts/api-server/node_modules "$D/artifacts/api-server/node_modules"
for d in /workspace/dart/lib/*; do [ -d "$d/node_modules" ] && cp -a "$d/node_modules" "$D/lib/$(basename "$d")/node_modules"; done
for d in /workspace/dart/artifacts/*; do [ -d "$d/node_modules" ] && cp -a "$d/node_modules" "$D/artifacts/$(basename "$d")/node_modules"; done
( cd "$D" && git apply /workspace/downloads/d03-p2r12-g-final-integrated-20261231/cumulative-r12-from-head.patch )
( cd "$D/artifacts/api-server" && "$NODE" ./build.mjs > "$BASE/logs/build-dart-r12g.log" 2>&1 )
echo "r12g dist files: $(find "$D/artifacts/api-server/dist" -type f | wc -l)"
ln -sfn dart-r12g "$BASE/dart"
tail -2 "$BASE/logs/build-dart-r12g.log"
