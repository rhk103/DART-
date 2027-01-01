#!/usr/bin/env bash
# DART-FV-01 — 격리 트리(R16-G / R15-G) 생성 및 shared.ts 번들 산출 재현 스크립트
# 제품 저장소 /workspace/dart 는 읽기 전용(git archive + node_modules 하드링크)으로만 사용하며 절대 수정하지 않는다.
set -euo pipefail
export PATH=/workspace/.tools/node22/bin:$PATH
LAB="${FV01_LAB:-/workspace/.tmp/dart_fv01_lab}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PKG_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
P16=/workspace/downloads/d03-p2r16-g-final-integrated-20270101/cumulative-r16-from-head.patch
P15=/workspace/downloads/d03-p2r15-g-final-integrated-20261231/cumulative-r15-from-head.patch
ESBUILD="${ESBUILD_BIN:-$LAB/fc/node_modules/.bin/esbuild}"
[ -x "$ESBUILD" ] || ESBUILD=/workspace/dart/artifacts/api-server/node_modules/.bin/esbuild

mkdir -p "$LAB/build" "$LAB/logs" "$PKG_DIR/build"

for pair in "tree_r16g:$P16" "tree_r15g:$P15"; do
  T="${pair%%:*}"; P="${pair#*:}"
  DEST="$LAB/$T"
  if [ ! -d "$DEST/.git" ]; then
    rm -rf "$DEST"; mkdir -p "$DEST"
    (cd /workspace/dart && git archive HEAD) | tar -x -C "$DEST"
    (cd "$DEST" && git init -q && git config user.email fv01@example.invalid && git config user.name "FV-01 isolated" && git add -A && git commit -qm "HEAD 2d06f523 archive")
    (cd "$DEST" && git apply "$P")
  fi
  # node_modules 하드링크(읽기 전용 사용, 제품 저장소 무변경)
  [ -e "$DEST/node_modules" ] || cp -al /workspace/dart/node_modules "$DEST/node_modules"
  [ -e "$DEST/artifacts/api-server/node_modules" ] || cp -al /workspace/dart/artifacts/api-server/node_modules "$DEST/artifacts/api-server/node_modules"
  for d in /workspace/dart/lib/*; do [ -d "$d/node_modules" ] && [ ! -e "$DEST/lib/$(basename "$d")/node_modules" ] && cp -al "$d/node_modules" "$DEST/lib/$(basename "$d")/node_modules"; done
  for d in /workspace/dart/artifacts/*; do [ -d "$d/node_modules" ] && [ ! -e "$DEST/artifacts/$(basename "$d")/node_modules" ] && cp -al "$d/node_modules" "$DEST/artifacts/$(basename "$d")/node_modules"; done
done

echo "shared.ts sha256 (R16-G, 기대 035d7bab…): $(sha256sum "$LAB/tree_r16g/artifacts/api-server/src/routes/admin/shared.ts" | cut -d' ' -f1)"
echo "shared.ts sha256 (R15-G, 기대 df9e909a…): $(sha256sum "$LAB/tree_r15g/artifacts/api-server/src/routes/admin/shared.ts" | cut -d' ' -f1)"

BANNER='import { createRequire as __cr } from "node:module"; const require = __cr(import.meta.url); const __filename = new URL(import.meta.url).pathname; const __dirname = __filename.replace(/\/[^/]+$/, "");'
for V in r16g r15g; do
  OUT="$LAB/build/shared_${V}.mjs"
  "$ESBUILD" "$LAB/tree_${V}/artifacts/api-server/src/routes/admin/shared.ts" \
    --bundle --platform=node --format=esm --target=node22 --outfile="$OUT" \
    --external:pino --external:pino-http --external:pino-pretty --external:thread-stream --external:pino-file \
    --banner:js="$BANNER" --log-level=warning
  cp "$OUT" "$LAB/tree_r16g/artifacts/api-server/test/shared_${V}.mjs"
  cp "$OUT" "$PKG_DIR/build/shared_${V}.mjs"
  sha256sum "$OUT"
done
