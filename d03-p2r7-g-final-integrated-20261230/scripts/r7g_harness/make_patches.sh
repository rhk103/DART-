#!/usr/bin/env bash
set -euo pipefail
BASE=/workspace/.tmp/d03_r7g
OUT=/workspace/downloads/d03-p2r7-g-final-integrated-20261230
mkdir -p "$OUT"/{results,logs,scripts}
cd "$BASE/dart"
P0=$(git rev-list --max-parents=0 HEAD)
R6G=$(git rev-parse r6g 2>/dev/null || git log --format=%H --grep='^r6g:' -1)
R6G=$(git log --format=%H --grep='r6g:' -1)
R7C=$(git rev-parse HEAD)
git diff --binary "$R6G" "$R7C" > "$OUT/r7-delta-from-r6g.patch"
git diff --binary "$P0" "$R7C" > "$OUT/cumulative-r7-from-head.patch"
echo "delta files: $(grep -c '^diff --git' "$OUT/r7-delta-from-r6g.patch") bytes: $(wc -c < "$OUT/r7-delta-from-r6g.patch")"
echo "cumulative files: $(grep -c '^diff --git' "$OUT/cumulative-r7-from-head.patch") bytes: $(wc -c < "$OUT/cumulative-r7-from-head.patch")"
sha256sum "$OUT/r7-delta-from-r6g.patch" "$OUT/cumulative-r7-from-head.patch"
# overlap check
grep '^diff --git' "$OUT/r7-delta-from-r6g.patch" | sed 's#^diff --git a/##; s# b/.*$##' | sort > "$BASE/logs/r7-delta-files.txt"
cat "$BASE/logs/r7-delta-files.txt"
# cross-check against track patches
for x in a b c; do
  case $x in a) P=/workspace/downloads/d03-p2r7-a-finance-identity-20261230/r7a-from-r6g.patch;; b) P=/workspace/downloads/d03-p2r7-b-admin-consistency-20261230/r7b-from-r6g.patch;; c) P=/workspace/downloads/d03-p2r7-c-rollback-history-20261230/r7c-from-r6g.patch;; esac
  grep '^diff --git' "$P" | sed 's#^diff --git a/##; s# b/.*$##' | sort > "$BASE/logs/r7$x-files.txt"
done
echo "overlap ab: $(comm -12 "$BASE/logs/r7a-files.txt" "$BASE/logs/r7b-files.txt" | wc -l)"
echo "overlap ac: $(comm -12 "$BASE/logs/r7a-files.txt" "$BASE/logs/r7c-files.txt" | wc -l)"
echo "overlap bc: $(comm -12 "$BASE/logs/r7b-files.txt" "$BASE/logs/r7c-files.txt" | wc -l)"
echo "union: $(cat "$BASE/logs/r7a-files.txt" "$BASE/logs/r7b-files.txt" "$BASE/logs/r7c-files.txt" | sort -u | wc -l)"
# clean apply checks
rm -rf "$BASE/applycheck-delta" "$BASE/applycheck-cum"
mkdir -p "$BASE/applycheck-delta" "$BASE/applycheck-cum"
# clean R6-G tree = p0 + cumulative-r6
(cd /workspace/dart && git archive HEAD | tar -x -C "$BASE/applycheck-delta")
(cd "$BASE/applycheck-delta" && git apply /workspace/downloads/d03-p2r6-g-final-integrated-20261229/cumulative-r6-from-head.patch 2>/dev/null)
(cd "$BASE/applycheck-delta" && git apply --check "$OUT/r7-delta-from-r6g.patch" && git apply "$OUT/r7-delta-from-r6g.patch")
diff -rq -x .git "$BASE/dart" "$BASE/applycheck-delta" > "$BASE/logs/delta-diff.txt" || true
echo "delta diff lines: $(wc -l < "$BASE/logs/delta-diff.txt")"
# clean HEAD tree + cumulative
(cd /workspace/dart && git archive HEAD | tar -x -C "$BASE/applycheck-cum")
(cd "$BASE/applycheck-cum" && git apply --check "$OUT/cumulative-r7-from-head.patch" && git apply "$OUT/cumulative-r7-from-head.patch")
diff -rq -x .git "$BASE/dart" "$BASE/applycheck-cum" > "$BASE/logs/cum-diff.txt" || true
echo "cum diff lines: $(wc -l < "$BASE/logs/cum-diff.txt")"
head -5 "$BASE/logs/delta-diff.txt" "$BASE/logs/cum-diff.txt"
rm -rf "$BASE/applycheck-delta" "$BASE/applycheck-cum"
