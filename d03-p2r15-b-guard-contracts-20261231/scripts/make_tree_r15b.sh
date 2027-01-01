#!/usr/bin/env bash
set -euo pipefail
BASE=/workspace/.tmp/d03_r15b
TREE=$BASE/dart
LOGS=$BASE/logs
export PATH=/workspace/.tools/node22/bin:$PATH
NODE=/workspace/.tools/node22/bin/node
ev() { echo "{\"at\":\"$(date -Iseconds)\",\"event\":\"$1\"}" >> "$BASE/results/execution-timeline.jsonl"; }
ev start
rm -rf "$TREE"; mkdir -p "$TREE"
(cd /workspace/dart && git archive HEAD | tar -x -C "$TREE")
cp -a /workspace/dart/node_modules "$TREE/node_modules"
cp -a /workspace/dart/artifacts/api-server/node_modules "$TREE/artifacts/api-server/node_modules"
for d in /workspace/dart/lib/*; do [ -d "$d/node_modules" ] && cp -a "$d/node_modules" "$TREE/lib/$(basename $d)/node_modules"; done
for d in /workspace/dart/artifacts/*; do [ -d "$d/node_modules" ] && cp -a "$d/node_modules" "$TREE/artifacts/$(basename $d)/node_modules"; done
cd "$TREE"
git init -q
git config user.email d03-r15b@example.invalid
git config user.name "D-03 R15-B isolated candidate"
git add -A >/dev/null; git commit -qm "p0: product HEAD 2d06f523 archive"; git tag p0
echo "p0 tracked: $(git ls-files | wc -l)"; git rev-parse 'p0^{tree}'
P13=/workspace/downloads/d03-p2r13-g-final-integrated-20261231/cumulative-r13-from-head.patch
git apply --check "$P13"
git apply "$P13"
git add -A >/dev/null; git commit -qm "r13g: cumulative-r13-from-head.patch (108 files)"; git tag r13g
echo "r13g tracked: $(git ls-files | wc -l)"; git rev-parse 'r13g^{tree}'
P14A=/workspace/downloads/d03-p2r14-a-product-financial-20261231/r14a-from-r13g.patch
git apply --check "$P14A"
git apply "$P14A"
git add -A >/dev/null; git commit -qm "r14g: r14a-from-r13g.patch (2 files) — PRODUCT-FINANCIAL R14-A"; git tag r14g
echo "r14g tracked: $(git ls-files | wc -l)"; git rev-parse r14g; git rev-parse 'r14g^{tree}'
ev tree_built
( cd "$TREE/artifacts/api-server" && "$NODE" ./build.mjs > "$LOGS/build-api.log" 2>&1 )
echo "api dist files: $(find "$TREE/artifacts/api-server/dist" -type f | wc -l)"
tail -2 "$LOGS/build-api.log"
ev api_built
