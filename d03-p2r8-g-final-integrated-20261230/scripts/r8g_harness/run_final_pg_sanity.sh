#!/usr/bin/env bash
set -uo pipefail
BASE=/workspace/.tmp/d03_r8g
cd "$BASE"
r() { local tag=$1; shift; python3 scripts/r6b_run.py "$@" > "logs/final-$tag.log" 2>&1; echo "$tag rc=$? :: $(grep -E 'RUN_SUMMARY' logs/final-$tag.log | tail -1 | cut -c1-200)"; }
R8B_PHASE=post r r8b-final script --tag r8b-final --file r8b_verify.mjs --timeout 220
R8C_PHASE=post r route-final script --tag route-final --file r8c_route_verify.mjs --timeout 220
R7B_FC_PHASE=post r fc-final script --tag fc-final --file r7b_fc_verify.mjs --timeout 220
R7B_M05_PHASE=post r m05-final script --tag m05-final --file r7b_m05_verify.mjs --timeout 220
r w-final script --tag w-final --file r7b_verify_w.mjs --timeout 220
r r6b-final script --tag r6b-final --file r6b_verify.mjs --timeout 220
r r3b-final script --tag r3b-final --file r3b_verify.mjs --timeout 220
r r2b-final script --tag r2b-final --file r2b_verify.mjs --timeout 220
r h-final script --tag h-final --file r5c_h_verify.mjs --timeout 220
r r6c-final script --tag r6c-final --file r6c_verify.mjs --timeout 220
R7C_GUARD=$BASE/scripts/rollback_guard.mjs R7C_PHASE=post r rblegacy-final script --tag rblegacy-final --file r7c_rb_verify.mjs --timeout 250
R7C_GUARD=$BASE/scripts/rollback_guard.mjs R8C_PHASE=post r rb18-final script --tag rb18-final --file r8c_rb_verify.mjs --timeout 260
R6C_HEAD_TREE=$BASE/dart-head R6C_R4G_TREE=$BASE/dart-r4g r rollback-final script --tag rollback-final --file r7c_rollback_legacy_verify.mjs --timeout 250
r f6-final f6 --tag f6-final --timeout 220
mkdir -p results/ht-final
PATH=/workspace/.tools/node22/bin:$PATH node scripts/r8c_ht_probe.mjs $BASE/dart/artifacts/api-server/dist/lib/correction-history-snapshot.mjs results/ht-final/r8c-ht.json r8g-final > logs/ht-final.log 2>&1; echo "ht-final rc=$? :: $(tail -1 logs/ht-final.log | cut -c1-160)"
