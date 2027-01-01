#!/usr/bin/env bash
set -uo pipefail
BASE=/workspace/.tmp/d03_r8g
T=$BASE/dart
L=$BASE/logs
export PATH=/workspace/.tools/node22/bin:$PATH
NODE=/workspace/.tools/node22/bin/node
cd "$T"
./node_modules/.bin/tsc --build > "$L/tsc-root-build.log" 2>&1; echo "root build rc=$? bytes=$(wc -c < "$L/tsc-root-build.log")"
./node_modules/.bin/tsc -p tsconfig.json --noEmit > "$L/tsc-root.log" 2>&1; echo "root noEmit rc=$? bytes=$(wc -c < "$L/tsc-root.log")"
( cd "$T/artifacts/api-server" && ../../node_modules/.bin/tsc -p tsconfig.json --noEmit > "$L/tsc-api.log" 2>&1; echo "api noEmit rc=$? bytes=$(wc -c < "$L/tsc-api.log")" )
( cd "$T/artifacts/dart-admin" && ../../node_modules/.bin/tsc -p tsconfig.json --noEmit > "$L/tsc-admin.log" 2>&1; echo "admin noEmit rc=$? bytes=$(wc -c < "$L/tsc-admin.log")" )
( cd "$T/artifacts/api-server" && "$NODE" ./build.mjs > "$L/build-api.log" 2>&1; echo "api build rc=$? files=$(find dist -type f | wc -l)" )
tail -2 "$L/build-api.log"
( cd "$T/artifacts/dart-admin" && PATH=/workspace/.tools/node22/bin:$PATH ./node_modules/.bin/vite build --config vite.config.ts > "$L/build-admin.log" 2>&1; echo "admin build rc=$? files=$(find dist/public -type f | wc -l)" )
tail -3 "$L/build-admin.log"
