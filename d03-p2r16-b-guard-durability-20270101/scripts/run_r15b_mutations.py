#!/usr/bin/env python3
"""D-03 P2-R15-B 변이 시험 — r15b-1 가드 사본에 변이를 주입하고 r15b_rb_verify(RB-146~159) 로 검출 여부를 기록."""
import hashlib, json, os, shutil, subprocess, sys, time

BASE = "/workspace/.tmp/d03_r15b"
SRC = f"{BASE}/scripts/rollback_guard.mjs"
OUT = f"{BASE}/results/mutations-r15b"
MUTDIR = f"{BASE}/mut"
NODE = "/workspace/.tools/node22/bin/node"

def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()

MUTATIONS = [
 ("MUT-R15B-01", "EXT-R14-06 대상 접수번호 부재 시 불일치 검사 생략(구 r14b-1 동작 재도입)", [
   ('  if (targetReceipt === null) return { status: "unproven", issue: "RESTORE_TARGET_RECEIPT_IDENTITY_ABSENT" };\n', ''),
   ('  if (targetReceipt !== receipt || targetDisclosure !== disclosureId) {\n    return { status: "conflict", issue: "RESTORE_TARGET_FOREIGN_SCOPE" };\n  }',
    '  if (targetReceipt !== null && targetReceipt !== receipt) return { status: "conflict", issue: "RESTORE_TARGET_FOREIGN_SCOPE" };\n  if (targetDisclosure !== null && targetDisclosure !== disclosureId) {\n    return { status: "conflict", issue: "RESTORE_TARGET_FOREIGN_SCOPE" };\n  }'),
 ]),
 ("MUT-R15B-02", "EXT-R14-06 대상 공시 ID 형상 오류 시 불일치 검사 생략(구 r14b-1 동작 재도입)", [
   ('  if (targetDisclosure === null) return { status: "unproven", issue: "RESTORE_TARGET_DISCLOSURE_IDENTITY_INVALID" };\n', ''),
   ('  if (targetReceipt !== receipt || targetDisclosure !== disclosureId) {\n    return { status: "conflict", issue: "RESTORE_TARGET_FOREIGN_SCOPE" };\n  }',
    '  if (targetReceipt !== receipt || (targetDisclosure !== null && targetDisclosure !== disclosureId)) {\n    return { status: "conflict", issue: "RESTORE_TARGET_FOREIGN_SCOPE" };\n  }'),
 ]),
 ("MUT-R15B-03", "EXT-R14-06 대상 원천 귀속 행 id(originCorrectionId) 대조 제거", [
   ('    if (targetDecoded.originCorrectionId !== null && targetDecoded.originCorrectionId !== targetId) {\n      return { status: "conflict", issue: "RESTORE_TARGET_ATTRIBUTION_ROW_MISMATCH" };\n    }\n', ''),
 ]),
 ("MUT-R15B-04", "EXT-R14-06 restoreTargetAttributionIssue 전체 무력화(항상 null)", [
   ('function restoreTargetAttributionIssue(targetDecoded, targetId, receipt, disclosureId) {\n  if (!targetDecoded || targetDecoded.kind !== "direct") return { status: "unproven", issue: "RESTORE_TARGET_UNVERIFIED" };',
    'function restoreTargetAttributionIssue(targetDecoded, targetId, receipt, disclosureId) {\n  return null;\n  if (!targetDecoded || targetDecoded.kind !== "direct") return { status: "unproven", issue: "RESTORE_TARGET_UNVERIFIED" };'),
 ]),
 ("MUT-R15B-05", "EXT-R14-07 commitOutcome 닫힌 허용목록 검사 제거", [
   ('  } else if (!COMMIT_OUTCOME_ALLOWED_VALUES.includes(result.commitOutcome)) {\n    // EXT-R14-07: 미등록 commitOutcome 은 계약 위반이다 — NOT_STARTED 로 강등하지 않고 보존하며 사실 파생은 보수적(불명확)으로 한다.\n    commitOutcomeRegistered = false;\n    violations.push(`commitOutcome:unregistered:${result.commitOutcome}`);\n  }', '  }'),
 ]),
 ("MUT-R15B-06", "EXT-R14-07 최종 legacyCodeStartAllowed vs 재대조 필요 동시 성립 차단 제거", [
   ('  if (result.legacyCodeStartAllowed === true && actionPermissionBlocked) {\n    violations.push("legacyCodeStartAllowed:with-reconciliation-or-intervention-required");\n    result.legacyCodeStartAllowed = false;\n  }\n', ''),
 ]),
 ("MUT-R15B-07", "EXT-R14-07 상태 계약 위반 시 rollbackAllowed=false 강하 제거", [
   ('    if (Object.prototype.hasOwnProperty.call(result, "rollbackAllowed")) result.rollbackAllowed = false;\n', ''),
 ]),
 ("MUT-R15B-08", "EXT-R14-08 fallback 1단계 선기록 회귀(stderrWritten=true·delivered=true·durable=true) + 2단계 갱신 생략", [
   ('          stderrAttempted: false, stderrWritten: null, stderrError: null, stderrDelivery: "PENDING",\n          fallbackAttempted: true, fallbackWritten: null, fallbackError: null,',
    '          stderrAttempted: true, stderrWritten: true, stderrError: null, stderrDelivery: "DELIVERED",\n          fallbackAttempted: true, fallbackWritten: true, fallbackError: null,'),
   ('          delivered: null, durable: null, exitCode: effectiveCode,', '          delivered: true, durable: true, exitCode: effectiveCode,'),
   ('    if (fbPath && fallback.created === true && fallback.written === true) {', '    if (false && fbPath && fallback.created === true && fallback.written === true) {'),
 ]),
 ("MUT-R15B-09", "EXT-R14-08 durable = written (부모 디렉터리 fsync 결과 무시)", [
   ('    info.durable = info.written && info.directorySynced;', '    info.durable = info.written;'),
 ]),
 ("MUT-R15B-10", "EXT-R14-09 stdout 이 전체 예산을 혼자 사용(하위 마감 분배 제거)", [
   ('const DELIVERY_STDOUT_BUDGET_SHARE = 0.5;', 'const DELIVERY_STDOUT_BUDGET_SHARE = 1.0;'),
 ]),
 ("MUT-R15B-11", "EXT-R14-09 stderr 가 전체 예산과 무관한 새 예산을 사용", [
   ('    const stderrDeadlineAt = deliveryStageDeadline(deliveryDeadlineAt, DELIVERY_STDERR_BUDGET_SHARE);',
    '    const stderrDeadlineAt = Date.now() + RESULT_DELIVERY_TIMEOUT_MS;'),
 ]),
 ("MUT-R15B-12", "EXT-R14-09 부분 쓰기 성공 직후 경과시간 검사 제거(EAGAIN 경로만 남김)", [
   ('    // EXT-R14-09: 부분 쓰기가 성공해 계속 진행 중이어도 전체 마감을 넘기지 않는다.\n    if (offset < buffer.length && Date.now() >= deadline) throw timeoutError();\n', ''),
 ]),
 ("MUT-R15B-13", "EXT-R14-09 완료 기록(commit record)에서 runId 제거 — rc7 DB 재대조 연결 소실", [
   ('          toolVersion: TOOL_VERSION, runId: EXECUTION_ID, workId: workId ?? null, environment: environment ?? null,',
    '          toolVersion: TOOL_VERSION, workId: workId ?? null, environment: environment ?? null,'),
   ('          commitOutcome: finalOutcome, backupSha256: sha256, backupPath, toolVersion: TOOL_VERSION, runId: EXECUTION_ID,',
    '          commitOutcome: finalOutcome, backupSha256: sha256, backupPath, toolVersion: TOOL_VERSION,'),
 ]),
 ("MUT-R15B-14", "EXT-R14-09 전달 전면 실패 시 rc 7 강제를 rc 0 이 아닌 경우까지 확대(rc 6 사실 덮음)", [
   ('    if (!delivered && effectiveCode === 0) { effectiveCode = 7; exitCodeEnforcedByDelivery = true; }',
    '    if (!delivered) { effectiveCode = 7; exitCodeEnforcedByDelivery = true; }'),
 ]),
 ("MUT-R15B-15", "EXT-R13-06 downgrade 전체 행 신원 집합 지문 비교 제거(대상 행만 비교)", [
   ('      if (identityMismatchRows.length > 0 || identityBefore !== identityAfter) {',
    '      if (identityMismatchRows.length > 0) {'),
 ]),
 ("MUT-R15B-16", "EXT-R13-06 restore 트랜잭션 내부 신원 불일치 차단 제거", [
   ('      if (identityFailures.length > 0 || identityBefore !== identityAfter) {',
    '      if (false) {'),
   ('        e.code = "POST_RESTORE_IDENTITY_MISMATCH";', '        e.code = "POST_RESTORE_IDENTITY_MISMATCH"; // mutated'),
 ]),
 ("MUT-R15B-17", "EXT-R14-06 대상 신원 부재를 conflict(unproven 아님)로 오분류", [
   ('  if (targetReceipt === null) return { status: "unproven", issue: "RESTORE_TARGET_RECEIPT_IDENTITY_ABSENT" };',
    '  if (targetReceipt === null) return { status: "conflict", issue: "RESTORE_TARGET_RECEIPT_IDENTITY_ABSENT" };'),
 ]),
]

def run(ids_filter):
    os.makedirs(OUT, exist_ok=True); os.makedirs(MUTDIR, exist_ok=True)
    orig_sha = sha(SRC)
    out_summary_path = f"{OUT}/summary.json"
    summary = json.load(open(out_summary_path)) if os.path.exists(out_summary_path) else {"mutations": {}}
    for mid, desc, edits in MUTATIONS:
        if ids_filter and mid not in ids_filter: continue
        text = open(SRC, encoding="utf-8").read()
        for old, new in edits:
            assert text.count(old) == 1, f"{mid}: replacement count {text.count(old)} for {old[:60]!r}"
            text = text.replace(old, new)
        mpath = f"{MUTDIR}/{mid}.mjs"
        open(mpath, "w", encoding="utf-8").write(text)
        tag = f"mut-{mid}"
        env = dict(os.environ)
        env.update({"R10C_GUARD": mpath, "R10C_PHASE": "post", "R10C_TAG": tag})
        t0 = time.time()
        r = subprocess.run([sys.executable, f"{BASE}/scripts/r11b_iso_runner.py", "script", "--tag", tag,
                            "--file", "r15b_rb_verify.mjs", "--timeout", "200"], cwd=BASE, env=env,
                           capture_output=True, text=True, timeout=260)
        open(f"{BASE}/logs/{tag}.log", "w").write(r.stdout + r.stderr)
        res = {}
        try:
            j = json.load(open(f"{BASE}/results/{tag}/r15b-rb.json"))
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
    # summary totals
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
