#!/usr/bin/env bash
set -uo pipefail
BASE=/workspace/.tmp/d03_r11g
cd "$BASE"
r() { local tag="${1}"; shift; python3 scripts/r6b_run.py "$@" > "logs/final-${tag}.log" 2>&1; echo "${tag} rc=$? :: $(grep -E 'RUN_SUMMARY' logs/final-${tag}.log | tail -1 | cut -c1-200)"; }
R9B_PHASE=post r r9b-fs script --tag r9b-fs --file r9b_verify.mjs --timeout 200
R8B_PHASE=post r r8b-fs script --tag r8b-fs --file r8b_verify.mjs --timeout 220
R8C_PHASE=post r route-fs script --tag route-fs --file r8c_route_verify.mjs --timeout 220
R7B_FC_PHASE=post r fc-fs script --tag fc-fs --file r7b_fc_verify.mjs --timeout 220
R7B_M05_PHASE=post r m05-fs script --tag m05-fs --file r7b_m05_verify.mjs --timeout 220
r w-fs script --tag w-fs --file r7b_verify_w.mjs --timeout 220
r r6b-fs script --tag r6b-fs --file r6b_verify.mjs --timeout 220
r r3b-fs script --tag r3b-fs --file r3b_verify.mjs --timeout 220
r r2b-fs script --tag r2b-fs --file r2b_verify.mjs --timeout 220
r h-fs script --tag h-fs --file r5c_h_verify.mjs --timeout 220
r r6c-fs script --tag r6c-fs --file r6c_verify.mjs --timeout 220
R7C_GUARD=$BASE/scripts/rollback_guard.mjs R7C_PHASE=post r rblegacy-fs script --tag rblegacy-fs --file r7c_rb_verify.mjs --timeout 250
R7C_GUARD=$BASE/scripts/rollback_guard.mjs R8C_PHASE=post r rb18-fs script --tag rb18-fs --file r8c_rb_verify.mjs --timeout 260
R9C_GUARD=$BASE/scripts/rollback_guard.mjs R9C_PHASE=post r rb-r9c-fs script --tag rb-r9c-fs --file r9c_rb_verify.mjs --timeout 260
R6C_HEAD_TREE=$BASE/dart-head R6C_R4G_TREE=$BASE/dart-r4g r rollback-fs script --tag rollback-fs --file r7c_rollback_legacy_verify.mjs --timeout 250
r f6-fs f6 --tag f6-fs --timeout 220
mkdir -p results/ht-fs
PATH=/workspace/.tools/node22/bin:$PATH node scripts/r8c_ht_probe.mjs $BASE/dart/artifacts/api-server/dist/lib/correction-history-snapshot.mjs results/ht-fs/r8c-ht.json r9g-final > logs/ht-fs.log 2>&1; echo "ht-fs rc=$? :: $(tail -1 logs/ht-fs.log | cut -c1-160)"
