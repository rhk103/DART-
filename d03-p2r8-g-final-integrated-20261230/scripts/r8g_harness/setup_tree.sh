#!/usr/bin/env bash
# D-03 P2-R8-G — 격리 통합 트리 구성 (재현용 기록). 주의: BASE를 지우고 다시 만든다.
set -euo pipefail
BASE=/workspace/.tmp/d03_r8g
rm -rf "$BASE"; mkdir -p "$BASE"/{logs,results,scripts,run,dart}
export PATH=/workspace/.tools/node22/bin:$PATH
cd /workspace/dart && git archive HEAD | tar -x -C "$BASE/dart"
cd "$BASE/dart"
git init -q
git config user.email "r8g@local"; git config user.name "r8g"
git add -A && git commit -qm "p0: product HEAD 2d06f523 archive"
git tag p0
echo "p0 files: $(git ls-files | wc -l)"
git apply --check /workspace/downloads/d03-p2r7-g-final-integrated-20261230/cumulative-r7-from-head.patch && echo R7G_CK_OK | tee "$BASE/logs/apply-check-r7g.log"
git apply /workspace/downloads/d03-p2r7-g-final-integrated-20261230/cumulative-r7-from-head.patch
git add -A && git commit -qm "r7g: cumulative-r7-from-head"
git tag r7g
echo "r7g files: $(git ls-files | wc -l)"
for x in a b c; do
  case $x in
    a) P=/workspace/downloads/d03-p2r8-a-overlap-auth-20261230/r8a-from-r7g.patch;;
    b) P=/workspace/downloads/d03-p2r8-b-admin-warnings-20261230/r8b-from-r7g.patch;;
    c) P=/workspace/downloads/d03-p2r8-c-restore-guard-20261230/r8c-from-r7g.patch;;
  esac
  git apply --check "$P" && echo "R8${x^^}_CK_OK" | tee "$BASE/logs/apply-check-r8$x.log"
  git apply "$P"
  git add -A && git commit -qm "r8$x"
  git tag "r8$x"
  echo "r8$x files: $(git ls-files | wc -l) changed_vs_r7g: $(git diff --name-only r7g HEAD | wc -l) changed_vs_p0: $(git diff --name-only p0 HEAD | wc -l)"
done
# node_modules 주입 (제품 저장소에서 복사)
cp -a /workspace/dart/node_modules "$BASE/dart/node_modules"
cp -a /workspace/dart/scripts/node_modules "$BASE/dart/scripts/node_modules" 2>/dev/null || true
for d in /workspace/dart/lib/*; do [ -d "$d/node_modules" ] && cp -a "$d/node_modules" "$BASE/dart/lib/$(basename $d)/node_modules"; done
for d in /workspace/dart/artifacts/*; do [ -d "$d/node_modules" ] && cp -a "$d/node_modules" "$BASE/dart/artifacts/$(basename $d)/node_modules"; done
