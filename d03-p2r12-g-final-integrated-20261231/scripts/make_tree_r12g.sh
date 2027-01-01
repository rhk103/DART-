#!/usr/bin/env bash
set -euo pipefail
BASE=/workspace/.tmp/d03_r12g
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
git config user.email d03-r12g@example.invalid
git config user.name "D-03 R12-G isolated candidate"
git add -A >/dev/null
git commit -qm "p0: product HEAD 2d06f523 archive"
git tag p0
echo "p0 tracked: $(git ls-files | wc -l)"
git rev-parse p0; git rev-parse 'p0^{tree}'

# step 1: cumulative-r11-from-head.patch (R11-G final package, 106 files)
P11=/workspace/downloads/d03-p2r11-g-final-integrated-20261230/cumulative-r11-from-head.patch
git apply --check "$P11" 2> "$LOGS/apply-check-r11g.stderr"
echo "apply-check r11g (cumulative-r11) rc=$?"
git apply "$P11"
git add -A >/dev/null
git commit -qm "r11g: cumulative-r11-from-head.patch (106 files)"
git tag r11g
echo "r11g tracked: $(git ls-files | wc -l)"
git rev-parse r11g; git rev-parse 'r11g^{tree}'

# step 2: r12a-from-r11g.patch (R12-A package, 4 files)
P12A=/workspace/downloads/d03-p2r12-a-product-financial-20261231/r12a-from-r11g.patch
git apply --check "$P12A" 2> "$LOGS/apply-check-r12a.stderr"
echo "apply-check r12a (r12a-from-r11g) rc=$?"
git apply "$P12A"
git add -A >/dev/null
git commit -qm "r12a: r12a-from-r11g.patch (4 files) — PRODUCT-FINANCIAL"
git tag r12a
echo "r12a tracked: $(git ls-files | wc -l)"
echo "changed vs HEAD: $(git diff --name-only p0 r12a | wc -l)"
echo "delta vs r11g: $(git diff --name-only r11g r12a | wc -l)"
git diff --name-only r11g r12a > "$LOGS/r12-delta-files.txt"
git diff --name-only p0 r12a > "$LOGS/final-changed-files.txt"
git rev-parse r12a; git rev-parse 'r12a^{tree}'
