#!/usr/bin/env bash
set -euo pipefail
BASE=/workspace/.tmp/d03_r4g
cd $BASE/dart
P3=/workspace/downloads/d03-p2r3-g-final-integrated-20261229/cumulative-r3-from-head.patch
PA=/workspace/downloads/d03-p2r4-a-attribution-zc-20261229/r4a-from-r3g.patch
PB=/workspace/downloads/d03-p2r4-b-admin-array-w-20261229/r4b-from-r3g.patch

git apply --check $P3 > $BASE/logs/apply-check-r3.log 2>&1; echo "check r3 rc=$?" | tee -a $BASE/logs/apply-check-r3.log
git apply $P3 2>> $BASE/logs/apply-check-r3.log
git add -A && git commit -q -m "r3g: cumulative-r3-from-head" && git tag r3g
git rev-parse HEAD > $BASE/logs/r3g-commit.txt
echo "r3g files changed: $(git diff --name-only p0 r3g | wc -l)  tracked: $(git ls-files | wc -l)"

git apply --check $PA > $BASE/logs/apply-check-r4a.log 2>&1; echo "check r4a rc=$?" | tee -a $BASE/logs/apply-check-r4a.log
git apply $PA 2>> $BASE/logs/apply-check-r4a.log
git add -A && git commit -q -m "r4a: r4a-from-r3g" && git tag r4a
git rev-parse HEAD > $BASE/logs/r4a-commit.txt
echo "r4a files changed: $(git diff --name-only r3g r4a | wc -l)  tracked: $(git ls-files | wc -l)"

git apply --check $PB > $BASE/logs/apply-check-r4b.log 2>&1; echo "check r4b rc=$?" | tee -a $BASE/logs/apply-check-r4b.log
git apply $PB 2>> $BASE/logs/apply-check-r4b.log
git add -A && git commit -q -m "r4b: r4b-from-r3g" && git tag r4b
git rev-parse HEAD > $BASE/logs/r4b-commit.txt
echo "r4b files changed: $(git diff --name-only r3g r4b | wc -l)  tracked: $(git ls-files | wc -l)"
git diff --name-only r3g r4b
