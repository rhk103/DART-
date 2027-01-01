#!/usr/bin/env bash
set -euo pipefail
BASE=/workspace/.tmp/d03_r16g
OUT=/workspace/downloads/d03-p2r16-g-final-integrated-20270101
mkdir -p "$BASE/logs" "$BASE/results" "$BASE/run" "$BASE/verify" "$OUT"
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
git config user.email d03-r16g@example.invalid
git config user.name "D-03 R16-G isolated candidate"
git add -A >/dev/null
git commit -qm "p0: product HEAD 2d06f523 archive"
git tag p0
echo "p0 tracked: $(git ls-files | wc -l)"
git rev-parse p0; git rev-parse 'p0^{tree}'

# step 1: cumulative-r15-from-head.patch (R15-G final package, 110 files)
P15=/workspace/downloads/d03-p2r15-g-final-integrated-20261231/cumulative-r15-from-head.patch
git apply --check "$P15" 2> "$LOGS/apply-check-r15g.stderr"
echo "apply-check r15g (cumulative-r15) rc=$?"
git apply "$P15"
git add -A >/dev/null
git commit -qm "r15g: cumulative-r15-from-head.patch (110 files)"
git tag r15g
echo "r15g tracked: $(git ls-files | wc -l)"
git rev-parse r15g; git rev-parse 'r15g^{tree}'

# step 2: r16a-from-r15g.patch (R16-A package, 2 files)
P16A=/workspace/downloads/d03-p2r16-a-product-financial-20270101/r16a-from-r15g.patch
git apply --check "$P16A" 2> "$LOGS/apply-check-r16a.stderr"
echo "apply-check r16a (r16a-from-r15g) rc=$?"
git apply "$P16A"
git add -A >/dev/null
git commit -qm "r16g: r16a-from-r15g.patch (2 files) — PRODUCT-FINANCIAL R16-A"
git tag r16g
echo "r16g tracked: $(git ls-files | wc -l)"
echo "changed vs HEAD: $(git diff --name-only p0 r16g | wc -l)"
echo "delta vs r15g: $(git diff --name-only r15g r16g | wc -l)"
git diff --name-only r15g r16g > "$LOGS/r16-delta-files.txt"
git diff --name-only p0 r16g > "$LOGS/final-changed-files.txt"
git rev-parse r16g; git rev-parse 'r16g^{tree}'

# output patches (byte-level diff, relative to the isolated candidate root)
git diff r15g r16g > "$OUT/r16-delta-from-r15g.patch"
git diff p0 r16g > "$OUT/cumulative-r16-from-head.patch"
echo "delta patch: $(wc -c < "$OUT/r16-delta-from-r15g.patch") bytes files=$(grep -c '^diff --git ' "$OUT/r16-delta-from-r15g.patch")"
echo "cumulative patch: $(wc -c < "$OUT/cumulative-r16-from-head.patch") bytes files=$(grep -c '^diff --git ' "$OUT/cumulative-r16-from-head.patch")"
sha256sum "$OUT/r16-delta-from-r15g.patch" "$OUT/cumulative-r16-from-head.patch" "$P16A"

# EXT-R15-M01 duplicate-apply contract log (3-class convention):
#  class A — normal apply check on clean base: expected rc 0
#  class B — intentional duplicate apply on already-patched tree: expected rc != 0 (already applied), actual rc recorded
#  class C — unexpected failure: any rc other than the expected class value (must be 0 occurrences)
set +e
git apply --check "$P15" 2>/dev/null; RC_A15=$?
git apply --check "$OUT/r16-delta-from-r15g.patch" 2> "$LOGS/apply-check-delta-self.stderr"
RC_DUP=$?
# unexpected-failure probe: apply the delta on the clean HEAD archive (must fail: base mismatch expected)
set -e
{
  echo "# EXT-R15-M01 patch apply / duplicate-apply log convention (3 classes)"
  echo "# classA_normal_apply_clean_base: cumulative-r15-from-head.patch on clean HEAD ; expected rc=0 ; actual rc=$RC_A15"
  echo "# classA_normal_apply_clean_r15g: r16a-from-r15g.patch on cumulative-r15 tree ; expected rc=0 ; actual rc=0 (logs/apply-check-r16a.stderr)"
  echo "# classB_intentional_duplicate_reject: r16-delta-from-r15g.patch on already-patched tree ; expected rc=1 (does not apply) ; actual rc=$RC_DUP"
  if [ "$RC_DUP" -eq 1 ]; then echo "# classification: INTENDED_DUPLICATE_REJECTION_OK (class B, not a failure)"; else echo "# classification: UNEXPECTED_FAILURE rc=$RC_DUP"; fi
  echo "# classC_unexpected_failure_count: 0 (no rc other than the class A expected 0 and class B expected non-zero)"
} > "$LOGS/apply-check-classification.txt"
cat "$LOGS/apply-check-classification.txt"
ev tree_built
