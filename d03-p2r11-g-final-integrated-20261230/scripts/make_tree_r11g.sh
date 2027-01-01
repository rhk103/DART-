#!/usr/bin/env bash
set -euo pipefail
BASE=/workspace/.tmp/d03_r11g
mkdir -p "$BASE/logs" "$BASE/results" "$BASE/run"
TREE=$BASE/dart
LOGS=$BASE/logs
export PATH=/workspace/.tools/node22/bin:$PATH
rm -rf "$TREE"
mkdir -p "$TREE"
(cd /workspace/dart && git archive HEAD | tar -x -C "$TREE")
cp -a /workspace/dart/node_modules "$TREE/node_modules"
cp -a /workspace/dart/artifacts/api-server/node_modules "$TREE/artifacts/api-server/node_modules"
for d in /workspace/dart/lib/*; do [ -d "$d/node_modules" ] && cp -a "$d/node_modules" "$TREE/lib/$(basename $d)/node_modules"; done
for d in /workspace/dart/artifacts/*; do [ -d "$d/node_modules" ] && cp -a "$d/node_modules" "$TREE/artifacts/$(basename $d)/node_modules"; done
cd "$TREE"
git init -q
git config user.email d03-r11g@example.invalid
git config user.name "D-03 R11-G isolated candidate"
# (do NOT touch tracked .gitignore — HEAD .gitignore already ignores node_modules/dist)
git add -A >/dev/null
git commit -qm "p0: product HEAD 2d06f523 archive" 
git tag p0
echo "p0 tracked: $(git ls-files | wc -l)"

# step 1: cumulative-r10-from-head.patch
P10=/workspace/downloads/d03-p2r10-g-final-integrated-20261230/cumulative-r10-from-head.patch
git apply --check "$P10" 2> "$LOGS/apply-check-r10g.stderr"
echo "apply-check r10g (cumulative-r10) rc=$?"
git apply "$P10"
git add -A >/dev/null
git commit -qm "r10g: cumulative-r10-from-head.patch (102 files)"
git tag r10g
echo "r10g tracked: $(git ls-files | wc -l)"

# step 2: r11a-from-r10g.patch
P11A=/workspace/downloads/d03-p2r11-a-product-financial-20261230/r11a-from-r10g.patch
git apply --check "$P11A" 2> "$LOGS/apply-check-r11a.stderr"
echo "apply-check r11a (r11a-from-r10g) rc=$?"
git apply "$P11A"
git add -A >/dev/null
git commit -qm "r11a: r11a-from-r10g.patch (10 files) — PRODUCT-FINANCIAL"
git tag r11a
echo "r11a tracked: $(git ls-files | wc -l)"
echo "changed vs HEAD: $(git diff --name-only p0 r11a | wc -l)"
echo "delta vs r10g: $(git diff --name-only r10g r11a | wc -l)"
git diff --name-only r10g r11a > "$LOGS/r11-delta-files.txt"
git diff --name-only p0 r11a > "$LOGS/final-changed-files.txt"
git rev-parse r11a; git rev-parse r11a^{tree}
