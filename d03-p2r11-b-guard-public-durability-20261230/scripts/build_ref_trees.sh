#!/usr/bin/env bash
set -euo pipefail
BASE=/workspace/.tmp/d03_r11b
export PATH=/workspace/.tools/node22/bin:$PATH
NODE=/workspace/.tools/node22/bin/node

mk() {
  local D=$1
  rm -rf "$D"; mkdir -p "$D"
  (cd /workspace/dart && git archive HEAD | tar -x -C "$D")
  cp -a /workspace/dart/node_modules "$D/node_modules"
  cp -a /workspace/dart/artifacts/api-server/node_modules "$D/artifacts/api-server/node_modules"
  for d in /workspace/dart/lib/*; do [ -d "$d/node_modules" ] && cp -a "$d/node_modules" "$D/lib/$(basename $d)/node_modules"; done
  for d in /workspace/dart/artifacts/*; do [ -d "$d/node_modules" ] && cp -a "$d/node_modules" "$D/artifacts/$(basename $d)/node_modules"; done
}

# 롤백 호환 시험(r7c_rollback_legacy_verify.mjs)용 HEAD·R4-G 트리
mk "$BASE/dart-head"
( cd "$BASE/dart-head/artifacts/api-server" && "$NODE" ./build.mjs > "$BASE/logs/build-dart-head.log" 2>&1 )
echo "head dist files: $(find "$BASE/dart-head/artifacts/api-server/dist" -type f | wc -l)"
mk "$BASE/dart-r4g"
( cd "$BASE/dart-r4g" && git apply /workspace/downloads/d03-p2r4-g-final-integrated-20261229/cumulative-r4-from-head.patch )
( cd "$BASE/dart-r4g/artifacts/api-server" && "$NODE" ./build.mjs > "$BASE/logs/build-dart-r4g.log" 2>&1 )
echo "r4g dist files: $(find "$BASE/dart-r4g/artifacts/api-server/dist" -type f | wc -l)"

# 가드 회귀 기준 제품 트리 = R10-C 라운드와 같은 R9-G 통합 트리(cumulative-r9-from-head.patch).
# R10-G 통합 트리(cumulative-r10-from-head.patch)는 R10-B v3 전환으로 H-13·R6C 등 v2 시험이 새로 실패하므로
# 가드 단독 회귀의 기준 트리로 쓰지 않는다(제품 변경은 이 라운드 범위 밖).
mk "$BASE/dart-r9"
( cd "$BASE/dart-r9" && git apply /workspace/downloads/d03-p2r9-g-final-integrated-20261230/cumulative-r9-from-head.patch )
( cd "$BASE/dart-r9/artifacts/api-server" && "$NODE" ./build.mjs > "$BASE/logs/build-dart-r9.log" 2>&1 )
echo "r9 dist files: $(find "$BASE/dart-r9/artifacts/api-server/dist" -type f | wc -l)"
ln -sfn dart-r9 "$BASE/dart"
tail -1 "$BASE/logs/build-dart-head.log"; tail -1 "$BASE/logs/build-dart-r4g.log"; tail -1 "$BASE/logs/build-dart-r9.log"
