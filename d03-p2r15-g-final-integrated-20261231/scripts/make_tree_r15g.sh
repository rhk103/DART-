#!/usr/bin/env bash
set -euo pipefail
BASE=/workspace/.tmp/d03_r15g
OUT=/workspace/downloads/d03-p2r15-g-final-integrated-20261231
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
git config user.email d03-r15g@example.invalid
git config user.name "D-03 R15-G isolated candidate"
git add -A >/dev/null
git commit -qm "p0: product HEAD 2d06f523 archive"
git tag p0
echo "p0 tracked: $(git ls-files | wc -l)"
git rev-parse p0; git rev-parse 'p0^{tree}'

# step 1: cumulative-r14-from-head.patch (R14-G final package, 109 files)
P14=/workspace/downloads/d03-p2r14-g-final-integrated-20261231/cumulative-r14-from-head.patch
git apply --check "$P14" 2> "$LOGS/apply-check-r14g.stderr"
echo "apply-check r14g (cumulative-r14) rc=$?"
git apply "$P14"
git add -A >/dev/null
git commit -qm "r14g: cumulative-r14-from-head.patch (109 files)"
git tag r14g
echo "r14g tracked: $(git ls-files | wc -l)"
git rev-parse r14g; git rev-parse 'r14g^{tree}'

# step 2: r15a-from-r14g.patch (R15-A package, 2 files)
P15A=/workspace/downloads/d03-p2r15-a-product-financial-20261231/r15a-from-r14g.patch
git apply --check "$P15A" 2> "$LOGS/apply-check-r15a.stderr"
echo "apply-check r15a (r15a-from-r14g) rc=$?"
git apply "$P15A"
git add -A >/dev/null
git commit -qm "r15g: r15a-from-r14g.patch (2 files) — PRODUCT-FINANCIAL R15-A"
git tag r15g
echo "r15g tracked: $(git ls-files | wc -l)"
echo "changed vs HEAD: $(git diff --name-only p0 r15g | wc -l)"
echo "delta vs r14g: $(git diff --name-only r14g r15g | wc -l)"
git diff --name-only r14g r15g > "$LOGS/r15-delta-files.txt"
git diff --name-only p0 r15g > "$LOGS/final-changed-files.txt"
git rev-parse r15g; git rev-parse 'r15g^{tree}'

# output patches (byte-level diff, relative to the isolated candidate root)
git diff r14g r15g > "$OUT/r15-delta-from-r14g.patch"
git diff p0 r15g > "$OUT/cumulative-r15-from-head.patch"
echo "delta patch: $(wc -c < "$OUT/r15-delta-from-r14g.patch") bytes files=$(grep -c '^diff --git ' "$OUT/r15-delta-from-r14g.patch")"
echo "cumulative patch: $(wc -c < "$OUT/cumulative-r15-from-head.patch") bytes files=$(grep -c '^diff --git ' "$OUT/cumulative-r15-from-head.patch")"
sha256sum "$OUT/r15-delta-from-r14g.patch" "$OUT/cumulative-r15-from-head.patch" "$P15A"
git apply --check "$OUT/r15-delta-from-r14g.patch" 2> "$LOGS/apply-check-delta-self.stderr" && echo "self apply-check delta rc=0"
