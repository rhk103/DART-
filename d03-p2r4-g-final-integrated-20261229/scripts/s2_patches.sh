#!/usr/bin/env bash
set -euo pipefail
BASE=/workspace/.tmp/d03_r4g
cd $BASE/dart

git diff r3g r4b > $BASE/results/r4-delta-from-r3g.patch
git diff p0 r4b > $BASE/results/cumulative-r4-from-head.patch
echo "r4-delta files: $(grep -c '^diff --git' $BASE/results/r4-delta-from-r3g.patch)  bytes: $(stat -c %s $BASE/results/r4-delta-from-r3g.patch)"
echo "cum-r4 files: $(grep -c '^diff --git' $BASE/results/cumulative-r4-from-head.patch)  bytes: $(stat -c %s $BASE/results/cumulative-r4-from-head.patch)"
sha256sum $BASE/results/r4-delta-from-r3g.patch $BASE/results/cumulative-r4-from-head.patch | tee $BASE/logs/output-patch-sha256.txt
echo "total changed from HEAD: $(git diff --name-only p0 r4b | wc -l)"

V=$BASE/verify
rm -rf $V; mkdir -p $V/head_archive
cd /workspace/dart
git archive HEAD | tar -x -C $V/head_archive
cd $V/head_archive
git init -q; git config user.email v@local; git config user.name v; git add -A; git -c core.hooksPath=/dev/null commit -q -m head
echo "== A: cumulative-r4-from-head onto clean HEAD =="
git apply --check $BASE/results/cumulative-r4-from-head.patch; echo "apply --check rc=$?"
git apply $BASE/results/cumulative-r4-from-head.patch
diff -rq -x .git $V/head_archive $BASE/dart > $V/diff_cumulative.txt || true
echo "diff lines: $(wc -l < $V/diff_cumulative.txt)"; head -10 $V/diff_cumulative.txt || true

echo "== B: r4-delta-from-r3g onto clean R3-G =="
cd $V/head_archive && git checkout -q . && git clean -fdq
git apply /workspace/downloads/d03-p2r3-g-final-integrated-20261229/cumulative-r3-from-head.patch
mkdir -p $V/r3g_clean && cp -a $V/head_archive/. $V/r3g_clean/ && rm -rf $V/r3g_clean/.git
cd $V/r3g_clean && git init -q && git config user.email v@local && git config user.name v && git add -A && git -c core.hooksPath=/dev/null commit -q -m r3g
git apply --check $BASE/results/r4-delta-from-r3g.patch; echo "apply --check rc=$?"
git apply $BASE/results/r4-delta-from-r3g.patch
diff -rq -x .git $V/r3g_clean $BASE/dart > $V/diff_delta_on_r3g.txt || true
echo "diff lines: $(wc -l < $V/diff_delta_on_r3g.txt)"; head -10 $V/diff_delta_on_r3g.txt || true

echo "== C: sequential r3 -> r4a -> r4b onto clean HEAD =="
cd $V/head_archive && git checkout -q . && git clean -fdq
git apply /workspace/downloads/d03-p2r3-g-final-integrated-20261229/cumulative-r3-from-head.patch
git apply /workspace/downloads/d03-p2r4-a-attribution-zc-20261229/r4a-from-r3g.patch
git apply /workspace/downloads/d03-p2r4-b-admin-array-w-20261229/r4b-from-r3g.patch
diff -rq -x .git $V/head_archive $BASE/dart > $V/diff_sequential.txt || true
echo "diff lines: $(wc -l < $V/diff_sequential.txt)"; head -10 $V/diff_sequential.txt || true
ls -l $BASE/results/r4-delta-from-r3g.patch $BASE/results/cumulative-r4-from-head.patch
