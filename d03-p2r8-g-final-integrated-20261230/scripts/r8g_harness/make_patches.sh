#!/usr/bin/env bash
set -euo pipefail
BASE=/workspace/.tmp/d03_r8g
OUT=/workspace/downloads/d03-p2r8-g-final-integrated-20261230
mkdir -p "$OUT"/{results,logs,scripts}
cd "$BASE/dart"
P0=$(git rev-parse p0)
R7G=$(git rev-parse r7g)
R8C=$(git rev-parse HEAD)
git diff --binary "$R7G" "$R8C" > "$OUT/r8-delta-from-r7g.patch"
git diff --binary "$P0" "$R8C" > "$OUT/cumulative-r8-from-head.patch"
echo "delta files: $(grep -c '^diff --git' "$OUT/r8-delta-from-r7g.patch") bytes: $(wc -c < "$OUT/r8-delta-from-r7g.patch")"
echo "cumulative files: $(grep -c '^diff --git' "$OUT/cumulative-r8-from-head.patch") bytes: $(wc -c < "$OUT/cumulative-r8-from-head.patch")"
sha256sum "$OUT/r8-delta-from-r7g.patch" "$OUT/cumulative-r8-from-head.patch"
grep '^diff --git' "$OUT/r8-delta-from-r7g.patch" | sed 's#^diff --git a/##; s# b/.*$##' | sort > "$BASE/logs/r8-delta-files.txt"
cat "$BASE/logs/r8-delta-files.txt"
for x in a b c; do
  case $x in
    a) P=/workspace/downloads/d03-p2r8-a-overlap-auth-20261230/r8a-from-r7g.patch;;
    b) P=/workspace/downloads/d03-p2r8-b-admin-warnings-20261230/r8b-from-r7g.patch;;
    c) P=/workspace/downloads/d03-p2r8-c-restore-guard-20261230/r8c-from-r7g.patch;;
  esac
  grep '^diff --git' "$P" | sed 's#^diff --git a/##; s# b/.*$##' | sort > "$BASE/logs/r8$x-files.txt"
done
echo "overlap ab: $(comm -12 "$BASE/logs/r8a-files.txt" "$BASE/logs/r8b-files.txt" | wc -l)"
echo "overlap ac: $(comm -12 "$BASE/logs/r8a-files.txt" "$BASE/logs/r8c-files.txt" | wc -l)"
echo "overlap bc: $(comm -12 "$BASE/logs/r8b-files.txt" "$BASE/logs/r8c-files.txt" | wc -l)"
echo "union: $(cat "$BASE/logs/r8a-files.txt" "$BASE/logs/r8b-files.txt" "$BASE/logs/r8c-files.txt" | sort -u | wc -l)"
# clean apply checks: delta on clean R7-G (HEAD + cumulative-r7)
rm -rf "$BASE/applycheck-delta" "$BASE/applycheck-cum"
mkdir -p "$BASE/applycheck-delta/pending" "$BASE/applycheck-cum"
(cd /workspace/dart && git archive HEAD | tar -x -C "$BASE/applycheck-delta/pending")
(cd "$BASE/applycheck-delta/pending" && git apply /workspace/downloads/d03-p2r7-g-final-integrated-20261230/cumulative-r7-from-head.patch 2>/dev/null)
(cd "$BASE/applycheck-delta/pending" && git apply --check "$OUT/r8-delta-from-r7g.patch" && git apply "$OUT/r8-delta-from-r7g.patch")
diff -rq -x .git -x node_modules "$BASE/dart" "$BASE/applycheck-delta/pending" > "$BASE/logs/delta-diff.txt" || true
echo "delta diff lines: $(wc -l < "$BASE/logs/delta-diff.txt")"
(cd /workspace/dart && git archive HEAD | tar -x -C "$BASE/applycheck-cum")
(cd "$BASE/applycheck-cum" && git apply --check "$OUT/cumulative-r8-from-head.patch" && git apply "$OUT/cumulative-r8-from-head.patch")
diff -rq -x .git -x node_modules "$BASE/dart" "$BASE/applycheck-cum" > "$BASE/logs/cum-diff.txt" || true
echo "cum diff lines: $(wc -l < "$BASE/logs/cum-diff.txt")"
head -5 "$BASE/logs/delta-diff.txt" "$BASE/logs/cum-diff.txt"
rm -rf "$BASE/applycheck-delta" "$BASE/applycheck-cum"
