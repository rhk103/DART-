#!/bin/sh
# D-03 v2.2.8-RC2 — 재빌드(tsc → build.mjs → dist-v228-rc2.mjs → 격리 번들 5종)
set -e
export PATH=/workspace/.tools/node22/bin:$PATH
ROOT=/workspace/.tmp/d03_v228_rc2_impl
TREE=$ROOT/dart
API=$TREE/artifacts/api-server
cd "$API"
npx tsc -p tsconfig.json --noEmit > "$ROOT/tsc-rc2.log" 2>&1 || { echo TSC_FAIL; head -40 "$ROOT/tsc-rc2.log"; exit 1; }
node ./build.mjs > "$ROOT/build-rc2.log" 2>&1 || { echo BUILD_FAIL; tail -40 "$ROOT/build-rc2.log"; exit 1; }
cp dist/dart-bot/dart-client.mjs "$ROOT/dist-v228-rc2.mjs"
cp dist/dart-bot/service.mjs "$ROOT/dist-v228-rc2-service.mjs"
cd "$ROOT"
node "$ROOT/scripts/build-rc2-bundles.mjs" "$TREE" "$ROOT" > "$ROOT/build-bundles-rc2.log" 2>&1 || { echo BUNDLE_FAIL; tail -40 "$ROOT/build-bundles-rc2.log"; exit 1; }
node "$ROOT/scripts/build-public-projection-bundle.mjs" "$API/src/routes/public.ts" "$ROOT/bundles/public-projection-v228rc2.mjs" > "$ROOT/build-public-rc2.log" 2>&1 || { echo PUBLIC_FAIL; tail -40 "$ROOT/build-public-rc2.log"; exit 1; }
sha256sum "$ROOT/dist-v228-rc2.mjs" "$ROOT/dist-v228-rc2-service.mjs" "$ROOT/dist-v228-rc2-internal.mjs" "$ROOT/bundles/"*-v228rc2.mjs
