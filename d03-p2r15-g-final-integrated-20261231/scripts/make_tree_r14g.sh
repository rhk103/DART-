#!/usr/bin/env bash
set -euo pipefail
BASE=/workspace/.tmp/d03_r15g
OUT=/workspace/downloads/d03-p2r14-g-final-integrated-20261231
mkdir -p "$BASE/logs" "$BASE/results" "$BASE/run" "$BASE/verify"
TREE=$BASE/dart
LOGS=$BASE/logs
export PATH=/workspace/.tools/node22/bin:$PATH
ev() { echo "{\"at\":\"$(date -Iseconds)\",\"event\":\"$1\"}" >> "$BASE/results/execution-timeline.jsonl"; }

ev start
rm -rf "$TREE"
mkdir -p "$TREE"
(cd /workspace/dart && git archive HEAD | tar -x -C "$TREE")
cp -a /workspace/dart/node_modules "$TREE/node_modules"
cp -a /workspace/dart/artifacts/api-server/node_modules "$TREE/artifacts/api-server/node_modules"
for d in /workspace/dart/lib/*; do [ -d "$d/node_modules" ] && cp -a "$d/node_modules" "$TREE/lib/$(basename $d)/node_modules"; done
for d in /workspace/dart/artifacts/*; do [ -d "$d/node_modules" ] && cp -a "$d/node_modules" "$TREE/artifacts/$(basename $d)/node_modules"; done
cd "$TREE"
git init -q
git config user.email d03-r14g@example.invalid
git config user.name "D-03 R14-G isolated candidate"
git add -A >/dev/null
git commit -qm "p0: product HEAD 2d06f523 archive"
git tag p0
echo "p0 tracked: $(git ls-files | wc -l)"
git rev-parse p0; git rev-parse 'p0^{tree}'

# step 1: cumulative-r13-from-head.patch (R13-G final package, 108 files)
P13=/workspace/downloads/d03-p2r13-g-final-integrated-20261231/cumulative-r13-from-head.patch
git apply --check "$P13" 2> "$LOGS/apply-check-r13g.stderr"
echo "apply-check r13g (cumulative-r13) rc=$?"
git apply "$P13"
git add -A >/dev/null
git commit -qm "r13g: cumulative-r13-from-head.patch (108 files)"
git tag r13g
echo "r13g tracked: $(git ls-files | wc -l)"
git rev-parse r13g; git rev-parse 'r13g^{tree}'

# step 2: r14a-from-r13g.patch (R14-A package, 2 files)
P14A=/workspace/downloads/d03-p2r14-a-product-financial-20261231/r14a-from-r13g.patch
git apply --check "$P14A" 2> "$LOGS/apply-check-r14a.stderr"
echo "apply-check r14a (r14a-from-r13g) rc=$?"
git apply "$P14A"
git add -A >/dev/null
git commit -qm "r14g: r14a-from-r13g.patch (2 files) — PRODUCT-FINANCIAL R14-A"
git tag r14g
echo "r14g tracked: $(git ls-files | wc -l)"
echo "changed vs HEAD: $(git diff --name-only p0 r14g | wc -l)"
echo "delta vs r13g: $(git diff --name-only r13g r14g | wc -l)"
git diff --name-only r13g r14g > "$LOGS/r14-delta-files.txt"
git diff --name-only p0 r14g > "$LOGS/final-changed-files.txt"
git rev-parse r14g; git rev-parse 'r14g^{tree}'

# output patches (byte-level diff, relative to the isolated candidate root)
git diff r13g r14g > "$OUT/r14-delta-from-r13g.patch"
git diff p0 r14g > "$OUT/cumulative-r14-from-head.patch"
echo "delta patch: $(wc -c < "$OUT/r14-delta-from-r13g.patch") bytes files=$(grep -c '^diff --git ' "$OUT/r14-delta-from-r13g.patch")"
echo "cumulative patch: $(wc -c < "$OUT/cumulative-r14-from-head.patch") bytes files=$(grep -c '^diff --git ' "$OUT/cumulative-r14-from-head.patch")"
sha256sum "$OUT/r14-delta-from-r13g.patch" "$OUT/cumulative-r14-from-head.patch" "$P14A"
git apply --check "$OUT/r14-delta-from-r13g.patch" 2> "$LOGS/apply-check-delta-self.stderr" && echo "self apply-check delta rc=0"
