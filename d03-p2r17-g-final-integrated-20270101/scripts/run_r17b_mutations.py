#!/usr/bin/env python3
"""D-03 P2-R17-B 변이 시험 — r17b-1 가드·소비자 사본에 변이를 주입하고 r17b_rb_verify(RB-178~192) 로 검출 여부를 기록.

- 가드 변이(MUT-R17B-xx): /workspace/.tmp/d03_r17g/scripts/rollback_guard.mjs 사본에 주입, 원본 무수정(전후 sha 동일).
- 소비자 변이(MUT-R17B-Cxx): scripts/r17b_receipt_consumer.mjs 를 임시 변이본으로 바꿔 실행 후 원본 복원(전후 sha 동일).
"""
import hashlib, json, os, shutil, subprocess, sys, time

BASE = "/workspace/.tmp/d03_r17g"
SRC = f"{BASE}/scripts/rollback_guard.mjs"
CONSUMER = f"{BASE}/scripts/r17b_receipt_consumer.mjs"
OUT = f"{BASE}/results/mutations-r17b"
MUTDIR = f"{BASE}/mut"

def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()

GUARD_MUTATIONS = [
 ("MUT-R17B-01", "EXT-R16-04 재읽기 실패(UNAVAILABLE)에도 observedSha256 을 예상값으로 채움", [
   ('    } else {\n      disk.observedSha256 = null; disk.observedBytes = null;\n    }\n  }\n  const provisional = {',
    '    } else {\n      disk.observedSha256 = intendedSha256; disk.observedBytes = intendedBytes;\n    }\n  }\n  const provisional = {'),
 ]),
 ("MUT-R17B-02", "EXT-R16-04 교체 후 재읽기 불일치를 MATCH 로 기록", [
   ('      info.postReplaceReadbackStatus = "MISMATCH";\n      info.postReplaceReadbackError = "FALLBACK_POST_REPLACE_READBACK_MISMATCH";\n      info.error = "FALLBACK_POST_REPLACE_READBACK_MISMATCH"; info.errorStage = stage;\n    } else if (tokens.includes("result-finalize-postreadback-eio")) {',
    '      info.postReplaceReadbackStatus = "MATCH";\n      info.postReplaceReadbackError = "FALLBACK_POST_REPLACE_READBACK_MISMATCH";\n      info.error = "FALLBACK_POST_REPLACE_READBACK_MISMATCH"; info.errorStage = stage;\n    } else if (tokens.includes("result-finalize-postreadback-eio")) {'),
 ]),
 ("MUT-R17B-03", "EXT-R16-05 교체 직전 신원 불일치를 관측했는데도 MATCHED 로 기록하고 교체 진행", [
   ('    if (preObserved.dev !== expectedInode.dev || preObserved.ino !== expectedInode.ino) {\n      setIdentity("preReplace", "MISMATCHED", preObserved, null);\n      const e = new Error("finalize target inode changed before rename"); e.code = "FINALIZE_TARGET_CHANGED"; throw e;\n    }',
    '    if (preObserved.dev !== expectedInode.dev || preObserved.ino !== expectedInode.ino) {\n      setIdentity("preReplace", "MATCHED", preObserved, null);\n    }'),
 ]),
 ("MUT-R17B-04", "EXT-R16-04 신원 불확실(UNKNOWN) 시 기존 스냅샷 보존을 MATCH 로 확정", [
   ('    if (identityNegative) {\n      provisional.readbackStatus = "UNKNOWN";\n      provisional.identityVerified = false;\n      provisional.observationMethod = "SKIPPED_TARGET_IDENTITY_NOT_CONFIRMED";\n    } else {',
    '    if (identityNegative) {\n      provisional.readbackStatus = "MATCH";\n      provisional.observedSha256 = provisionalExpectedSha256;\n      provisional.observedBytes = intendedBytes;\n      provisional.identityVerified = true;\n      provisional.observationMethod = "DIRECT_REREAD_AFTER_FINALIZE_DID_NOT_REPLACE";\n    } else {'),
 ]),
 ("MUT-R17B-05", "EXT-R16-05 최종 신원 재검사 실패(EIO)를 MATCHED 로 기록", [
   ('      setIdentity("preReplace", "UNAVAILABLE", null, recheckErr?.code ?? "ERR");',
    '      setIdentity("preReplace", "MATCHED", null, recheckErr?.code ?? "ERR");'),
 ]),
 ("MUT-R17B-06", "EXT-R16-05 최초·최종 신원 검사 단일화(교체 직전 상태가 최초 상태를 덮음)", [
   ('    else info.identityChecks.preReplaceTargetIdentity = state;',
    '    else { info.identityChecks.preReplaceTargetIdentity = state; info.identityChecks.initialTargetIdentity = state; }'),
 ]),
 ("MUT-R17B-07", "EXT-R16-05 교체 직전 신원 검사 미시행을 MATCHED 기본값으로 선기록", [
   ('      preReplaceTargetIdentity: "NOT_ATTEMPTED",\n      initial: { state: "NOT_ATTEMPTED", checkedAt: null, expected: expectedInode, observed: null, error: null },',
    '      preReplaceTargetIdentity: "MATCHED",\n      initial: { state: "NOT_ATTEMPTED", checkedAt: null, expected: expectedInode, observed: null, error: null },'),
 ]),
 ("MUT-R17B-08", "EXT-R16-05 디렉터리 fsync 실패를 내구성 확인됨(true)으로 기록", [
   ('      } catch (error) { info.directorySyncError = error?.code ?? "ERR"; info.directorySyncedAfterReplace = false; }',
    '      } catch (error) { info.directorySyncError = error?.code ?? "ERR"; info.directorySyncedAfterReplace = true; }'),
 ]),
 ("MUT-R17B-09", "EXT-R16-05 마감 경계 비교를 > 로(동일 시각 미도달 처리)", [
   ('function deadlineReachedAt(instantMs, deadlineAt) { return instantMs >= deadlineAt; }',
    'function deadlineReachedAt(instantMs, deadlineAt) { return instantMs > deadlineAt; }'),
 ]),
 ("MUT-R17B-10", "EXT-R16-05 완료 상태만 > 비교로(단계 검사 >= 와 경계 불일치 재도입)", [
   ('function deadlineStatusFor(instantMs, deadlineAt) { return deadlineReachedAt(instantMs, deadlineAt) ? "EXCEEDED" : "WITHIN_BUDGET"; }',
    'function deadlineStatusFor(instantMs, deadlineAt) { return instantMs > deadlineAt ? "EXCEEDED" : "WITHIN_BUDGET"; }'),
 ]),
 ("MUT-R17B-11", "EXT-R16-M04 최종화 소요시간을 99ms 로 축소 보고(성능 임계값 세탁)", [
   ('            finalizationElapsedMs: typeof observedDelivery.deliveryElapsedMs === "number" ? totalDeliveryElapsedMs - observedDelivery.deliveryElapsedMs : null,',
    '            finalizationElapsedMs: typeof observedDelivery.deliveryElapsedMs === "number" ? Math.min(99, totalDeliveryElapsedMs - observedDelivery.deliveryElapsedMs) : null,'),
 ]),
 ("MUT-R17B-12", "EXT-R16-05 완료 마감 상태를 WITHIN_BUDGET 고정(초과 관측과 상태 불일치)", [
   ('    const deadlineStatusAtCompletion = deadlineStatusFor(deliveryCompletedAt, deliveryDeadlineAt);',
    '    const deadlineStatusAtCompletion = "WITHIN_BUDGET";'),
 ]),
 ("MUT-R17B-13", "EXT-R16-04 최종 스냅샷에 자기 인증(finalizationSelfCertified:true) 선기록", [
   ('      completedAt: null, totalDeliveryElapsedMs: null,\n      finalizationSelfCertified: false,\n      finalizationPendingExternalConfirmation: true,\n      finalizationReceiptPath: receiptPathForRun,',
    '      completedAt: null, totalDeliveryElapsedMs: null,\n      finalizationSelfCertified: true,\n      finalizationPendingExternalConfirmation: true,\n      finalizationReceiptPath: receiptPathForRun,'),
 ]),
 ("MUT-R17B-14", "EXT-R16-05 마감 도달(동일 시각)에서도 stdout 쓰기 진입 허용", [
   ('    if (deadlineReachedAt(nowMs(), deadline)) throw timeoutError("PRE_WRITE_ENTRY_BEFORE_DEADLINE_CHECK");',
    '    if (false) throw timeoutError("PRE_WRITE_ENTRY_BEFORE_DEADLINE_CHECK");'),
 ]),
 ("MUT-R17B-15", "EXT-R16-04 receipt 쓰기 실패 시 부분 파일 제거 생략", [
   ('    if (created) { try { unlinkSync(receiptPathValue); info.removed = true; } catch { info.removed = false; } }',
    '    if (created) { info.removed = false; }'),
 ]),
 ("MUT-R17B-16", "EXT-R16-05 receipt runId 를 실행 ID 와 무관한 새 UUID 로 기록(스냅샷·delivery 결박 깨짐)", [
   ('        runId: EXECUTION_ID, exitCode: effectiveCode,\n        fallbackPath: fbPath, snapshotPath: fbPath,',
    '        runId: randomUUID(), exitCode: effectiveCode,\n        fallbackPath: fbPath, snapshotPath: fbPath,'),
 ]),
 ("MUT-R17B-17", "EXT-R16-04 교체 실패에도 replacementObserved=true 선기록", [
   ('  const disk = {\n    replacementObserved: replaced,\n    observedSha256: null, observedBytes: null,',
    '  const disk = {\n    replacementObserved: true,\n    observedSha256: null, observedBytes: null,'),
 ]),
]

CONSUMER_MUTATIONS = [
 ("MUT-R17B-C01", "소비자: readbackStatus != MATCH 거부 사유 제거", [
   ('  if (disk.readbackStatus !== "MATCH") reasons.push(`READBACK_STATUS_${String(disk.readbackStatus ?? "ABSENT")}`);',
    '  if (false) reasons.push(`READBACK_STATUS_${String(disk.readbackStatus ?? "ABSENT")}`);'),
 ]),
 ("MUT-R17B-C02", "소비자: 스냅샷 runId 결박 대조 제거", [
   ('  if (snapshotRunId !== receiptRunId) reasons.push("RUN_ID_SNAPSHOT_MISMATCH");',
    '  if (false && snapshotRunId !== receiptRunId) reasons.push("RUN_ID_SNAPSHOT_MISMATCH");'),
 ]),
 ("MUT-R17B-C03", "소비자: 디렉터리 fsync 미확인(내구성) 거부 제거", [
   ('  if (!durabilityConfirmed) reasons.push("DURABILITY_DIRECTORY_FSYNC_NOT_CONFIRMED");',
    '  if (false) reasons.push("DURABILITY_DIRECTORY_FSYNC_NOT_CONFIRMED");'),
 ]),
]

def run_one(mid, desc, edits, target):
    backup = None
    orig_sha = None
    if target == "consumer":
        orig_sha = sha(CONSUMER)
        backup = f"{MUTDIR}/{mid}.orig-backup.mjs"
        shutil.copyfile(CONSUMER, backup)
        src = f"{MUTDIR}/{mid}.mjs"
        text = open(backup, encoding="utf-8").read()
    else:
        src = SRC
        text = open(src, encoding="utf-8").read()
    for old, new in edits:
        assert text.count(old) == 1, f"{mid}: replacement count {text.count(old)} for {old[:70]!r}"
        text = text.replace(old, new)
    mpath_for_env = f"{MUTDIR}/{mid}.mjs"
    open(mpath_for_env, "w", encoding="utf-8").write(text)
    if target == "consumer":
        mpath = CONSUMER
        open(CONSUMER, "w", encoding="utf-8").write(text)
    else:
        mpath = mpath_for_env
    tag = f"mut-{mid}"
    env = dict(os.environ)
    env.update({"R14B_EXPECT_TOOL_VERSION": "r17b-1", "R12B_EXPECT_TOOL_VERSION": "r17b-1", "R15B_EXPECT_TOOL_VERSION": "r17b-1"})
    env.update({"R10C_GUARD": (f"{BASE}/scripts/rollback_guard.mjs" if target == "consumer" else mpath_for_env), "R10C_PHASE": "post"})
    t0 = time.time()
    try:
        r = subprocess.run([sys.executable, f"{BASE}/scripts/r11b_iso_runner.py", "script", "--tag", tag,
                            "--file", "r17b_rb_verify.mjs", "--timeout", "200"], cwd=BASE, env=env,
                           capture_output=True, text=True, timeout=260)
        open(f"{BASE}/logs/{tag}.log", "w").write(r.stdout + r.stderr)
        res = {}
        try:
            j = json.load(open(f"{BASE}/results/{tag}/r17b-rb.json"))
            res = {"summary": j.get("summary"), "failedChecks": [c["id"] for c in j.get("checks", []) if not c.get("pass")],
                   "guardSha256Recorded": j.get("guardSha256")}
        except Exception as e:
            res = {"summary": {"error": str(e)}, "failedChecks": []}
        runner_rc = r.returncode
    finally:
        if target == "consumer":
            shutil.copyfile(backup, CONSUMER)
            os.unlink(backup)
    killed = res.get("summary", {}).get("fail", 0) > 0
    rec = {"id": mid, "target": target, "name": desc, "mutantSha256": sha(f"{MUTDIR}/{mid}.mjs"),
           "runnerRc": runner_rc, "durationSec": round(time.time() - t0, 1), "killed": killed, "result": res,
           "originalSha256": orig_sha, "originalRestoredIdentical": (sha(CONSUMER) == orig_sha) if target == "consumer" else None}
    json.dump(rec, open(f"{OUT}/{mid}.json", "w"), ensure_ascii=False, indent=1)
    return rec

def main():
    filt = set(sys.argv[1:]) if len(sys.argv) > 1 else None
    os.makedirs(OUT, exist_ok=True); os.makedirs(MUTDIR, exist_ok=True)
    orig_guard_sha = sha(SRC); orig_consumer_sha = sha(CONSUMER)
    out_summary_path = f"{OUT}/summary.json"
    summary = json.load(open(out_summary_path)) if os.path.exists(out_summary_path) else {"mutations": {}}
    for mid, desc, edits in GUARD_MUTATIONS:
        if filt and mid not in filt: continue
        rec = run_one(mid, desc, edits, "guard")
        summary["mutations"][mid] = {"target": "guard", "name": desc, "killed": rec["killed"],
                                     "failedChecks": rec["result"].get("failedChecks", []),
                                     "mutantSha256": rec["mutantSha256"], "runnerRc": rec["runnerRc"]}
        print(mid, "KILLED" if rec["killed"] else "SURVIVED", rec["result"].get("failedChecks"), rec["result"].get("summary"), flush=True)
    for mid, desc, edits in CONSUMER_MUTATIONS:
        if filt and mid not in filt: continue
        rec = run_one(mid, desc, edits, "consumer")
        summary["mutations"][mid] = {"target": "consumer", "name": desc, "killed": rec["killed"],
                                     "failedChecks": rec["result"].get("failedChecks", []),
                                     "mutantSha256": rec["mutantSha256"], "runnerRc": rec["runnerRc"],
                                     "originalRestoredIdentical": rec["originalRestoredIdentical"]}
        print(mid, "KILLED" if rec["killed"] else "SURVIVED", rec["result"].get("failedChecks"), rec["result"].get("summary"), flush=True)
    muts = summary["mutations"]
    summary.update({"total": len(muts), "killed": sum(1 for v in muts.values() if v["killed"]),
                    "survived": [k for k, v in muts.items() if not v["killed"]],
                    "originalGuardSha256Before": orig_guard_sha, "originalGuardSha256After": sha(SRC),
                    "restoredIdentical": orig_guard_sha == sha(SRC),
                    "originalConsumerSha256Before": orig_consumer_sha, "originalConsumerSha256After": sha(CONSUMER),
                    "consumerRestoredIdentical": orig_consumer_sha == sha(CONSUMER)})
    json.dump(summary, open(out_summary_path, "w"), ensure_ascii=False, indent=1)
    print("SUMMARY", json.dumps({k: summary[k] for k in ("total", "killed", "survived", "restoredIdentical", "consumerRestoredIdentical")}, ensure_ascii=False))

if __name__ == "__main__":
    main()
