#!/usr/bin/env bash
# DART-FV-02 — 격리 lab 재구축 + 실행 전 지문 결박 (EXT-FV01-07 · EXT-FV01-08 교정)
#
# 원칙:
#   · /workspace/dart(제품)는 읽기 전용(git archive)으로만 읽는다 — 수정·쓰기 없음.
#   · 새 lab(/workspace/.tmp/dart_fv02_lab)에 독립 추출본을 만든다(기존 FV-01 lab 재사용 금지).
#   · node_modules 는 하드링크(cp -al) 금지 → 독립 복사(cp -a) 후 읽기 전용(chmod -R a-w).
#   · 하드링크 0건을 dev:inode 교차 검사로 구조적으로 확인한다.
#   · HEAD·패치·tree·shared.ts·평가 번들 SHA-256 이 기대값과 다르면 즉시 중단(exit≠0).
#
# 사용: env -i PATH=/workspace/.tools/node22/bin:/usr/bin:/bin HOME=/workspace/.tmp/fv02_home \
#         FV02_PKG=<pkg> bash scripts/build_isolated_lab.sh
set -uo pipefail
export PATH="${FV02_NODE_BIN:-/workspace/.tools/node22/bin}:/usr/bin:/bin"
LAB="${FV02_LAB:-/workspace/.tmp/dart_fv02_lab}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PKG_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
PRODUCT=/workspace/dart

EXP_HEAD=2d06f5234018261301610ca72474a69fda299223
EXP_PRODUCT_TREE=95eee996c889d0c798efe51148efaf2d13bf49b8
P16=/workspace/downloads/d03-p2r16-g-final-integrated-20270101/cumulative-r16-from-head.patch
P15=/workspace/downloads/d03-p2r15-g-final-integrated-20261231/cumulative-r15-from-head.patch
EXP_P16_SHA=2bdcb5d51d49cca461617186887d6a313e94865dc468cf3e9c1c3c25dbcb6c43
EXP_P15_SHA=06d7e806f19b24255574464a77ec599444c1529539e3b54bd215cfffa250ccc4
EXP_TREE_R16=64f14524400ff3767cf0bda38ff7e7c264e79baa
EXP_TREE_R15=0000000000000000000000000000000000000000
EXP_SHARED_R16=035d7bab05e4cfcf6c898b203aca33204c22ad58cbcaf4071aa37d8d5370498f
EXP_SHARED_R15=df9e909a79fcb247652a2d4800da25c912d0989103553e5ea0d72df3e1007e1c
EXP_BUNDLE_R16=b8928ea26f30c6d3f751f9218252789efbc661d13804cff4992bd554212be0c4
EXP_BUNDLE_R15=1c8757399d57f50f2e03b7978da30f0464157dda2fd451597785db7be6a38138

fail() { echo "FINGERPRINT_BLOCK: $*" >&2; exit 3; }
sha_of() { sha256sum "$1" | cut -d' ' -f1; }

echo "== [1] 제품 불변 상태 확인 (읽기 전용) =="
HEAD="$(git -C "$PRODUCT" rev-parse HEAD)" || fail "product git HEAD 읽기 실패"
TREE="$(git -C "$PRODUCT" rev-parse HEAD^{tree})"
[ "$HEAD" = "$EXP_HEAD" ] || fail "product HEAD=$HEAD != expected $EXP_HEAD"
[ "$TREE" = "$EXP_PRODUCT_TREE" ] || fail "product HEAD tree=$TREE != expected $EXP_PRODUCT_TREE"
git -C "$PRODUCT" diff --quiet || fail "product has tracked working-tree diff"
git -C "$PRODUCT" diff --cached --quiet || fail "product has staged diff"
echo "product HEAD=$HEAD tree=$TREE trackedDiff=clean"

echo "== [2] 패치 지문 확인 =="
[ -f "$P16" ] || fail "missing $P16"
[ -f "$P15" ] || fail "missing $P15"
S16="$(sha_of "$P16")"; S15="$(sha_of "$P15")"
[ "$S16" = "$EXP_P16_SHA" ] || fail "r16 patch sha=$S16 != $EXP_P16_SHA"
[ "$S15" = "$EXP_P15_SHA" ] || fail "r15 patch sha=$S15 != $EXP_P15_SHA"
echo "patch sha256 r16=$S16 r15=$S15"

mkdir -p "$LAB" "$LAB/build" "$LAB/logs" "$PKG_DIR/build" "$PKG_DIR/results" "$PKG_DIR/logs"

echo "== [3] 독립 트리 추출 + 패치 + tree 지문 =="
for pair in "tree_r16g:$P16:$EXP_TREE_R16:r16g" "tree_r15g:$P15:$EXP_TREE_R15:r15g"; do
  T="${pair%%:*}"; rest="${pair#*:}"; P="${rest%%:*}"; rest="${rest#*:}"; EXP_TREE="${rest%%:*}"; V="${rest#*:}"
  DEST="$LAB/$T"
  if [ -d "$DEST" ]; then chmod -R u+w "$DEST" 2>/dev/null || true; rm -rf "$DEST"; fi; mkdir -p "$DEST"
  (cd "$PRODUCT" && git archive HEAD) | tar -x -C "$DEST" || fail "git archive 실패 ($T)"
  (cd "$DEST" && git init -q && git config user.email fv02@example.invalid && git config user.name "FV-02 isolated" && git add -A && git commit -qm "product HEAD $EXP_HEAD archive") || fail "init commit 실패 ($T)"
  BASE_TREE="$(cd "$DEST" && git rev-parse HEAD^{tree})"
  [ "$BASE_TREE" = "$EXP_PRODUCT_TREE" ] || fail "archive tree=$BASE_TREE != $EXP_PRODUCT_TREE ($T)"
  (cd "$DEST" && git apply "$P") || fail "git apply 실패 ($T)"
  (cd "$DEST" && git add -A) || fail "git add 실패 ($T)"
  APPLIED_TREE="$(cd "$DEST" && git write-tree)"
  if [ "$EXP_TREE" != "0000000000000000000000000000000000000000" ] && [ "$APPLIED_TREE" != "$EXP_TREE" ]; then
    fail "patched tree=$APPLIED_TREE != expected $EXP_TREE ($T)"
  fi
  echo "$T: baseTree=$BASE_TREE patchedTree=$APPLIED_TREE"
done

echo "== [4] node_modules 독립 복사(하드링크 금지) + 읽기 전용 =="
copy_deps() {
  SRC="$1"; DST="$2"
  if [ -d "$SRC" ] && [ ! -e "$DST" ]; then
    mkdir -p "$(dirname "$DST")"
    cp -a "$SRC" "$DST" || fail "cp -a 실패 $SRC"
  fi
}
for T in tree_r16g tree_r15g; do
  DEST="$LAB/$T"
  copy_deps "$PRODUCT/node_modules" "$DEST/node_modules"
  for d in "$PRODUCT"/artifacts/*/node_modules; do [ -d "$d" ] || continue; rel="${d#$PRODUCT/}"; copy_deps "$d" "$DEST/$rel"; done
  for d in "$PRODUCT"/lib/*/node_modules; do [ -d "$d" ] || continue; rel="${d#$PRODUCT/}"; copy_deps "$d" "$DEST/$rel"; done
  # 구조적 쓰기 방지: 복사본 의존성 디렉터리를 읽기 전용으로
  find "$DEST" -name node_modules -type d -prune -exec chmod -R a-w {} + 2>/dev/null || true
done
echo "node_modules copied independently"

echo "== [5] 하드링크 0건 구조 검증 (dev:inode 교차) =="
/workspace/.tools/node22/bin/node "$SCRIPT_DIR/verify_no_hardlinks.mjs" --lab "$LAB" --product "$PRODUCT" --out "$PKG_DIR/results/isolation_inode_check.json" || fail "hardlink/inode 교차 검출"
cat "$PKG_DIR/results/isolation_inode_check.json" | head -40

echo "== [6] shared.ts 지문 =="
S_R16="$(sha_of "$LAB/tree_r16g/artifacts/api-server/src/routes/admin/shared.ts")"
S_R15="$(sha_of "$LAB/tree_r15g/artifacts/api-server/src/routes/admin/shared.ts")"
[ "$S_R16" = "$EXP_SHARED_R16" ] || fail "R16-G shared.ts sha=$S_R16 != $EXP_SHARED_R16"
[ "$S_R15" = "$EXP_SHARED_R15" ] || fail "R15-G shared.ts sha=$S_R15 != $EXP_SHARED_R15"
echo "shared.ts r16g=$S_R16 r15g=$S_R15"

echo "== [7] 평가 번들 재빌드 + 지문 =="
# FV-01 기준 번들(b8928ea2…)은 esbuild 0.25.12 로 빌드됐다. 제품 동봉 esbuild 는 0.28.2 이므로
# 같은 도구 버전(0.25.12)을 lab 도구 디렉터리에 독립 복사해 지문을 재현한다(복사본 inode 는 제품과 무관).
TOOLS="$LAB/tools"
if [ ! -x "$TOOLS/node_modules/.bin/esbuild" ]; then
  mkdir -p "$TOOLS"
  cp -a /workspace/.tmp/dart_fv01_lab/fc/node_modules "$TOOLS/node_modules" || fail "esbuild 도구 복사 실패"
fi
ESBUILD_VERSION="$("$TOOLS/node_modules/.bin/esbuild" --version)"
[ "$ESBUILD_VERSION" = "0.25.12" ] || fail "esbuild 버전=$ESBUILD_VERSION != 0.25.12"
echo "esbuild(격리 도구 복사본)=$ESBUILD_VERSION / product-bundled=$(/workspace/.tmp/dart_fv02_lab/tree_r16g/artifacts/api-server/node_modules/.bin/esbuild --version)"
BANNER='import { createRequire as __cr } from "node:module"; const require = __cr(import.meta.url); const __filename = new URL(import.meta.url).pathname; const __dirname = __filename.replace(/\/[^/]+$/, "");'
for V in r16g r15g; do
  ESBUILD="$TOOLS/node_modules/.bin/esbuild"
  [ -x "$ESBUILD" ] || fail "esbuild 없음: $ESBUILD"
  OUT="$LAB/build/shared_${V}.mjs"
  (cd /workspace && "$ESBUILD" "$LAB/tree_${V}/artifacts/api-server/src/routes/admin/shared.ts" \
    --bundle --platform=node --format=esm --target=node22 --outfile="$OUT" \
    --external:pino --external:pino-http --external:pino-pretty --external:thread-stream --external:pino-file \
    --banner:js="$BANNER" --log-level=warning) || fail "esbuild 실패 ($V)"
  cp "$OUT" "$LAB/tree_${V}/artifacts/api-server/test/shared_${V}.mjs"
  cp "$OUT" "$PKG_DIR/build/shared_${V}.mjs"
done
B_R16="$(sha_of "$PKG_DIR/build/shared_r16g.mjs")"
B_R15="$(sha_of "$PKG_DIR/build/shared_r15g.mjs")"
echo "bundle sha256 r16g=$B_R16 r15g=$B_R15"
# esbuild 는 번들 주석에 cwd 기준 상대 경로(랩 디렉터리명 포함)를 적는다. 소스·도구가 같으면
# 경로 문자열만 정규화한 번들이 FV-01 기준 번들과 바이트 동일해야 한다. 다르면 중단.
NORM_R16="$(/workspace/.tools/node22/bin/node -e '
const fs=require("fs"),c=require("crypto");let s=fs.readFileSync(process.argv[1],"utf8");s=s.split(".tmp/dart_fv02_lab").join(".tmp/dart_fv01_lab");process.stdout.write(c.createHash("sha256").update(s).digest("hex"));' "$PKG_DIR/build/shared_r16g.mjs")"
NORM_R15="$(/workspace/.tools/node22/bin/node -e '
const fs=require("fs"),c=require("crypto");let s=fs.readFileSync(process.argv[1],"utf8");s=s.split(".tmp/dart_fv02_lab").join(".tmp/dart_fv01_lab");process.stdout.write(c.createHash("sha256").update(s).digest("hex"));' "$PKG_DIR/build/shared_r15g.mjs")"
[ "$NORM_R16" = "$EXP_BUNDLE_R16" ] || fail "R16-G 정규화 번들 sha=$NORM_R16 != baseline $EXP_BUNDLE_R16"
[ "$NORM_R15" = "$EXP_BUNDLE_R15" ] || fail "R15-G 정규화 번들 sha=$NORM_R15 != baseline $EXP_BUNDLE_R15"
echo "bundle normalized-path sha256 equals FV-01 baseline: r16g=$NORM_R16 r15g=$NORM_R15 (byte-identical modulo embedded lab path)"
BUNDLE_R16_MATCH=true; BUNDLE_R15_MATCH=true

echo "== [8] 지문 기록 =="
cat > "$LAB/fingerprints.json" <<JSON
{
  "generatedAt": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "lab": "$LAB",
  "productHead": "$HEAD",
  "productHeadTree": "$TREE",
  "productTrackedDiff": "clean",
  "r16g": {
    "patch": "$P16", "patchSha256": "$S16",
    "archiveTree": "$EXP_PRODUCT_TREE", "patchedTree": "$EXP_TREE_R16",
    "sharedTsSha256": "$S_R16", "bundle": "build/shared_r16g.mjs", "bundleSha256": "$B_R16",
    "bundleSha256NormalizedLabPath": "$NORM_R16",
    "expectedBaselineBundleSha256Normalized": "$EXP_BUNDLE_R16", "bundleMatchesFv01BaselineNormalized": $BUNDLE_R16_MATCH
  },
  "r15g": {
    "patch": "$P15", "patchSha256": "$S15",
    "patchedTree": "$(cd "$LAB/tree_r15g" && git write-tree)",
    "sharedTsSha256": "$S_R15", "bundle": "build/shared_r15g.mjs", "bundleSha256": "$B_R15",
    "bundleSha256NormalizedLabPath": "$NORM_R15",
    "expectedBaselineBundleSha256Normalized": "$EXP_BUNDLE_R15", "bundleMatchesFv01BaselineNormalized": $BUNDLE_R15_MATCH
  },
  "esbuildToolVersion": "$ESBUILD_VERSION",
  "esbuildToolPath": "$TOOLS/node_modules/.bin/esbuild",
  "hardlinkIsolation": "results/isolation_inode_check.json"
}
JSON
echo "OK build_isolated_lab complete"
