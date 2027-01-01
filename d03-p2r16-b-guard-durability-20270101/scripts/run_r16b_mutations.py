#!/usr/bin/env python3
"""D-03 P2-R16-B 변이 시험 — r16b-1 가드 사본에 변이를 주입하고 r16b_rb_verify(RB-160~177) 로 검출 여부를 기록."""
import hashlib, json, os, subprocess, sys, time

BASE = "/workspace/.tmp/d03_r16b"
SRC = f"{BASE}/scripts/rollback_guard.mjs"
OUT = f"{BASE}/results/mutations-r16b"
MUTDIR = f"{BASE}/mut"

def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()

MUTATIONS = [
 ("MUT-R16B-01", "EXT-R15-06 손상 commitOutcome 을 NOT_STARTED 로 환원(r15b-1 회귀)", [
   ('    result.commitOutcomeInvalidKind = descriptor;\n    result.commitOutcome = "COMMIT_OUTCOME_UNKNOWN";',
    '    result.commitOutcomeInvalidKind = descriptor;\n    result.commitOutcome = "NOT_STARTED";'),
 ]),
 ("MUT-R16B-02", "EXT-R15-06 commitOutcome:invalid 위반 기록 제거", [
   ('    violations.push(`commitOutcome:invalid:${descriptor}`);\n', ''),
 ]),
 ("MUT-R16B-03", "EXT-R15-06 커밋 불명확 시 databaseChanged=null 강제 제거", [
   ('    if (result.databaseChanged !== null) { violations.push(`databaseChanged:must-be-null-when-commit-unknown:${JSON.stringify(result.databaseChanged)}`); result.databaseChanged = null; }',
    '    if (result.databaseChanged !== null) { violations.push(`databaseChanged:must-be-null-when-commit-unknown:${JSON.stringify(result.databaseChanged)}`); }'),
 ]),
 ("MUT-R16B-04", "EXT-R15-06 커밋 불명확 시 databaseOperationSucceeded=null 강제 제거", [
   ('    if (result.databaseOperationSucceeded !== null) { violations.push(`databaseOperationSucceeded:must-be-null-when-commit-unknown:${JSON.stringify(result.databaseOperationSucceeded)}`); result.databaseOperationSucceeded = null; }',
    '    if (result.databaseOperationSucceeded !== null) { violations.push(`databaseOperationSucceeded:must-be-null-when-commit-unknown:${JSON.stringify(result.databaseOperationSucceeded)}`); }'),
 ]),
 ("MUT-R16B-05", "EXT-R15-06 상태 계약 위반 시 rollbackAllowed=false 강하 제거", [
   ('    if (Object.prototype.hasOwnProperty.call(result, "rollbackAllowed")) result.rollbackAllowed = false;\n', ''),
 ]),
 ("MUT-R16B-06", "EXT-R15-06 상태 계약 위반 rc 0→1 강제 제거", [
   ('  if (contracted.stateContractValid !== true && effectiveCode === 0) {',
    '  if (false && contracted.stateContractValid !== true && effectiveCode === 0) {'),
 ]),
 ("MUT-R16B-07", "EXT-R15-07 최종화 실패 시 임시 파일 정리 생략(잔여 temp 남김)", [
   ('      try { unlinkSync(tempPath); info.tempRemoved = true; } catch { info.tempRemoved = false; }',
    '      info.tempRemoved = true;'),
 ]),
 ("MUT-R16B-08", "EXT-R15-07 최종화 실패 시 1단계 스냅샷 훼손(기존 증거 파괴)", [
   ('    if (tempCreated && !renamed) {\n      try { unlinkSync(tempPath); info.tempRemoved = true; } catch { info.tempRemoved = false; }\n    }',
    '    if (tempCreated && !renamed) {\n      try { unlinkSync(tempPath); info.tempRemoved = true; } catch { info.tempRemoved = false; }\n      try { writeFileSync(fallbackPathValue, "{\\"corrupted\\":"); } catch {}\n    }'),
 ]),
 ("MUT-R16B-09", "EXT-R15-07 임시 파일 fsync 실패 무시하고 rename 진행", [
   ('    if (tokens.includes("result-finalize-fsync-fail")) {\n      const e = new Error("fault injected: fsync failure on finalize temp file"); e.code = "EIO"; throw e;\n    }\n', ''),
 ]),
 ("MUT-R16B-10", "EXT-R15-07 임시 파일 재읽기 불일치 무시하고 rename 진행", [
   ('    if (tokens.includes("result-finalize-readback-mismatch")) {\n      const e = new Error("fault injected: finalize temp read-back mismatch"); e.code = "FALLBACK_READBACK_MISMATCH"; throw e;\n    }\n', ''),
 ]),
 ("MUT-R16B-11", "EXT-R15-07 ftruncate 실패 무시(r15b-1 try/catch 회귀)", [
   ('    if (tokens.includes("result-finalize-truncate-fail")) {\n      const e = new Error("fault injected: ftruncate failure on finalize temp file"); e.code = "EIO"; throw e;\n    }\n    ftruncateSync(fd, bytes.length);',
    '    try { ftruncateSync(fd, bytes.length); } catch {}'),
 ]),
 ("MUT-R16B-12", "EXT-R15-07 rename 실패 시에도 replaced=true 선기록", [
   ('    stage = "RENAME_ATOMIC_REPLACE";\n    info.renameAttempted = true;\n    if (tokens.includes("result-finalize-rename-fail")) {',
    '    stage = "RENAME_ATOMIC_REPLACE";\n    info.renameAttempted = true;\n    info.replaced = true;\n    if (tokens.includes("result-finalize-rename-fail")) {'),
 ]),
 ("MUT-R16B-13", "EXT-R15-07 receipt 가 교체 실패여도 FINAL 스냅샷이라고 주장", [
   ('        snapshotNowOnDisk: snapshotReplaced ? "FINAL_AFTER_DELIVERY" : "PROVISIONAL_BEFORE_VERIFICATION",',
    '        snapshotNowOnDisk: "FINAL_AFTER_DELIVERY",'),
 ]),
 ("MUT-R16B-14", "EXT-R15-06 최종 스냅샷에 fallbackFinalized:true 선기록 재도입", [
   ('      finalSnapshotText = JSON.stringify({ ...primaryPayload, resultDelivery: { ...observedDelivery } }) + "\\n";',
    '      finalSnapshotText = JSON.stringify({ ...primaryPayload, resultDelivery: { ...observedDelivery, fallbackFinalized: true } }) + "\\n";'),
 ]),
 ("MUT-R16B-15", "EXT-R15-08 마지막 완전 쓰기 직후 마감 초과 검사 제거(부분 쓰기만 검사)", [
   ('    if (writeCompletedAt >= deadline) {\n      throw timeoutError(offset >= buffer.length ? "FULL_WRITE_COMPLETED_AFTER_DEADLINE" : "PARTIAL_WRITE_COMPLETED_AFTER_DEADLINE",\n        { completedAfterDeadline: true, bytesFullyWritten: offset >= buffer.length });\n    }',
    '    if (offset < buffer.length && writeCompletedAt >= deadline) {\n      throw timeoutError("PARTIAL_WRITE_COMPLETED_AFTER_DEADLINE",\n        { completedAfterDeadline: true, bytesFullyWritten: false });\n    }'),
 ]),
 ("MUT-R16B-16", "EXT-R15-08 stdout 1차 JSON 에 deliveryElapsedMs:0/deliveryDeadlineExceeded:false 선기록 회귀", [
   ('      deliveryElapsedMs: null,\n      deliveryDeadlineExceeded: null,',
    '      deliveryElapsedMs: 0,\n      deliveryDeadlineExceeded: false,'),
 ]),
 ("MUT-R16B-17", "EXT-R15-08 최종화 temp fsync 후 마감 초과 검사 제거(rename 진입)", [
   ('    if (absoluteDeadlineAt !== null && Date.now() >= absoluteDeadlineAt) {\n      info.deadlineExceededDuring = "TEMP_FSYNC";\n      const e = new Error("finalize aborted after temp fsync: delivery deadline exceeded during sync"); e.code = "DELIVERY_TIMEOUT"; throw e;\n    }',
    '    if (absoluteDeadlineAt !== null && Date.now() >= absoluteDeadlineAt) {\n      info.deadlineExceededDuring = "TEMP_FSYNC";\n    }'),
 ]),
 ("MUT-R16B-18", "EXT-R15-08 최종화 진입 전 마감 초과 검사 제거(마감 뒤 최종화 진입)", [
   ('    if (absoluteDeadlineAt !== null && Date.now() >= absoluteDeadlineAt) {\n      info.deadlineExceededDuring = "BEFORE_ENTRY";\n      const e = new Error("result fallback finalize skipped: delivery deadline already reached"); e.code = "DELIVERY_TIMEOUT"; throw e;\n    }',
    '    if (false) {}'),
 ]),
 ("MUT-R16B-19", "EXT-R15-08 1단계 fsync 마감 초과 관찰(noteDeadline) 제거", [
   ('    try { fsyncSync(fd); info.fileSynced = true; info.fileSyncedAt = Date.now(); noteDeadline("FILE_FSYNC"); }',
    '    try { fsyncSync(fd); info.fileSynced = true; info.fileSyncedAt = Date.now(); }'),
 ]),
 ("MUT-R16B-20", "EXT-R15-07 receipt completionObservation.delivered 를 교체 성공에 종속", [
   ('          stdoutWritten: false, stderrWritten, delivered,',
    '          stdoutWritten: false, stderrWritten, delivered: delivered && snapshotReplaced,'),
 ]),
 ("MUT-R16B-21", "EXT-R15-08 전달 전면 실패 시 rc 7 강제를 비정상 rc 에도 확대(기존 실패코드 덮음)", [
   ('    if (!delivered && effectiveCode === 0) { effectiveCode = 7; exitCodeEnforcedByDelivery = true; }',
    '    if (!delivered) { effectiveCode = 7; exitCodeEnforcedByDelivery = true; }'),
 ]),
 ("MUT-R16B-22", "EXT-R15-08 receipt totalDeliveryElapsedMs 를 0 으로 선기록", [
   ('          totalDeliveryElapsedMs,\n          deliveryDeadlineExceededAtCompletion: totalDeliveryElapsedMs > RESULT_DELIVERY_TIMEOUT_MS,',
    '          totalDeliveryElapsedMs: 0,\n          deliveryDeadlineExceededAtCompletion: false,'),
 ]),
]

def run(ids_filter):
    os.makedirs(OUT, exist_ok=True); os.makedirs(MUTDIR, exist_ok=True)
    orig_sha = sha(SRC)
    out_summary_path = f"{OUT}/summary.json"
    summary = json.load(open(out_summary_path)) if os.path.exists(out_summary_path) else {"mutations": {}}
    env_base = dict(os.environ)
    env_base.update({"R14B_EXPECT_TOOL_VERSION": "r16b-1", "R12B_EXPECT_TOOL_VERSION": "r16b-1", "R15B_EXPECT_TOOL_VERSION": "r16b-1"})
    for mid, desc, edits in MUTATIONS:
        if ids_filter and mid not in ids_filter: continue
        text = open(SRC, encoding="utf-8").read()
        for old, new in edits:
            assert text.count(old) == 1, f"{mid}: replacement count {text.count(old)} for {old[:60]!r}"
            text = text.replace(old, new)
        mpath = f"{MUTDIR}/{mid}.mjs"
        open(mpath, "w", encoding="utf-8").write(text)
        tag = f"mut-{mid}"
        env = dict(env_base)
        env.update({"R10C_GUARD": mpath, "R10C_PHASE": "post"})
        t0 = time.time()
        r = subprocess.run([sys.executable, f"{BASE}/scripts/r11b_iso_runner.py", "script", "--tag", tag,
                            "--file", "r16b_rb_verify.mjs", "--timeout", "200"], cwd=BASE, env=env,
                           capture_output=True, text=True, timeout=260)
        open(f"{BASE}/logs/{tag}.log", "w").write(r.stdout + r.stderr)
        res = {}
        try:
            j = json.load(open(f"{BASE}/results/{tag}/r16b-rb.json"))
            res = {"summary": j.get("summary"), "failedChecks": [c["id"] for c in j.get("checks", []) if not c.get("pass")],
                   "guardSha256": j.get("guardSha256")}
        except Exception as e:
            res = {"summary": {"error": str(e)}, "failedChecks": []}
        killed = res.get("summary", {}).get("fail", 0) > 0
        rec = {"id": mid, "name": desc, "mutantSha256": sha(mpath), "runnerRc": r.returncode,
               "durationSec": round(time.time() - t0, 1), "killed": killed, "result": res}
        json.dump(rec, open(f"{OUT}/{mid}.json", "w"), ensure_ascii=False, indent=1)
        summary["mutations"][mid] = {"name": desc, "killed": killed, "failedChecks": res.get("failedChecks", []),
                                     "mutantSha256": rec["mutantSha256"], "runnerRc": r.returncode}
        print(mid, "KILLED" if killed else "SURVIVED", res.get("failedChecks"), res.get("summary"), flush=True)
    muts = summary["mutations"]
    summary.update({"total": len(muts), "killed": sum(1 for v in muts.values() if v["killed"]),
                    "survived": [k for k, v in muts.items() if not v["killed"]],
                    "originalGuardSha256Before": orig_sha, "originalGuardSha256After": sha(SRC),
                    "restoredIdentical": orig_sha == sha(SRC)})
    json.dump(summary, open(out_summary_path, "w"), ensure_ascii=False, indent=1)
    print("SUMMARY", json.dumps({k: summary[k] for k in ("total", "killed", "survived", "restoredIdentical")}, ensure_ascii=False))

if __name__ == "__main__":
    filt = set(sys.argv[1:]) if len(sys.argv) > 1 else None
    run(filt)
