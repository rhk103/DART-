#!/usr/bin/env bash
set -euo pipefail
BASE=/workspace/.tmp/d03_r17b
TREE=$BASE/dart
LOGS=$BASE/logs
export PATH=/workspace/.tools/node22/bin:$PATH
NODE=/workspace/.tools/node22/bin/node
rm -rf "$TREE"; mkdir -p "$TREE"
(cd /workspace/dart && git archive HEAD | tar -x -C "$TREE")
cp -a /workspace/dart/node_modules "$TREE/node_modules"
cp -a /workspace/dart/artifacts/api-server/node_modules "$TREE/artifacts/api-server/node_modules"
for d in /workspace/dart/lib/*; do [ -d "$d/node_modules" ] && cp -a "$d/node_modules" "$TREE/lib/$(basename $d)/node_modules"; done
for d in /workspace/dart/artifacts/*; do [ -d "$d/node_modules" ] && cp -a "$d/node_modules" "$TREE/artifacts/$(basename $d)/node_modules"; done
cd "$TREE"
git init -q
git config user.email d03-r17b@example.invalid
git config user.name "D-03 R17-B isolated candidate"
git add -A >/dev/null; git commit -qm "p0: product HEAD 2d06f523 archive"; git tag p0
echo "p0 tracked: $(git ls-files | wc -l) tree: $(git rev-parse 'p0^{tree}')"
P15=/workspace/downloads/d03-p2r15-g-final-integrated-20261231/cumulative-r15-from-head.patch
sha256sum "$P15"
git apply --check "$P15"
git apply "$P15"
git add -A >/dev/null; git commit -qm "r15g: cumulative-r15-from-head.patch (110 files) = R14-G + R15-A"; git tag r15g
echo "r15g tracked: $(git ls-files | wc -l) commit: $(git rev-parse r15g) tree: $(git rev-parse 'r15g^{tree}')"
( cd "$TREE/artifacts/api-server" && "$NODE" ./build.mjs > "$LOGS/build-api.log" 2>&1 )
echo "api dist files: $(find "$TREE/artifacts/api-server/dist" -type f | wc -l)"
tail -2 "$LOGS/build-api.log"
ls "$TREE/artifacts/api-server/dist/lib/correction-history-snapshot.mjs"
