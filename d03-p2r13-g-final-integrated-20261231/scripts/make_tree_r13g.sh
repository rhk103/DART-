#!/usr/bin/env bash
set -euo pipefail
BASE=/workspace/.tmp/d03_r13g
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
git config user.email d03-r13g@example.invalid
git config user.name "D-03 R13-G isolated candidate"
git add -A >/dev/null
git commit -qm "p0: product HEAD 2d06f523 archive"
git tag p0
echo "p0 tracked: $(git ls-files | wc -l)"
git rev-parse p0; git rev-parse 'p0^{tree}'

# step 1: cumulative-r12-from-head.patch (R12-G final package, 107 files)
P12=/workspace/downloads/d03-p2r12-g-final-integrated-20261231/cumulative-r12-from-head.patch
git apply --check "$P12" 2> "$LOGS/apply-check-r12g.stderr"
echo "apply-check r12g (cumulative-r12) rc=$?"
git apply "$P12"
git add -A >/dev/null
git commit -qm "r12g: cumulative-r12-from-head.patch (107 files)"
git tag r12g
echo "r12g tracked: $(git ls-files | wc -l)"
git rev-parse r12g; git rev-parse 'r12g^{tree}'

# step 2: r13a-from-r12g.patch (R13-A package, 3 files)
P13A=/workspace/downloads/d03-p2r13-a-product-financial-20261231/r13a-from-r12g.patch
git apply --check "$P13A" 2> "$LOGS/apply-check-r13a.stderr"
echo "apply-check r13a (r13a-from-r12g) rc=$?"
git apply "$P13A"
git add -A >/dev/null
git commit -qm "r13a: r13a-from-r12g.patch (3 files) — PRODUCT-FINANCIAL"
git tag r13a
echo "r13a tracked: $(git ls-files | wc -l)"
echo "changed vs HEAD: $(git diff --name-only p0 r13a | wc -l)"
echo "delta vs r12g: $(git diff --name-only r12g r13a | wc -l)"
git diff --name-only r12g r13a > "$LOGS/r13-delta-files.txt"
git diff --name-only p0 r13a > "$LOGS/final-changed-files.txt"
git rev-parse r13a; git rev-parse 'r13a^{tree}'
