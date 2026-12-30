#!/usr/bin/env python3
"""D-03 P2-R10-C — 신규 변이 시험 (MUT-R10C-01~15).

각 변이는 `scripts/rollback_guard.mjs`(r10c-1) 원본에서 정확한 문자열을 바꾼다(발생 횟수 사전 확인).
변이 적용 → 표적 시험 r10c_rb_verify.mjs(RB-56~71, 실 PG18.7 55464) 실행 → KILLED 판정
→ 원본 바이트 복원 → sha256 재확인. 변이별 결과는 results/mutations-r10c/ 에 보존한다.
"""
import hashlib, json, os, subprocess, sys, time

BASE = "/workspace/.tmp/d03_r10g"
SCRIPTS = f"{BASE}/scripts"
GUARD = f"{SCRIPTS}/rollback_guard.mjs"
RES = f"{BASE}/results/mutations-r10c"
os.makedirs(RES, exist_ok=True)

MUTANTS = [
    dict(id="MUT-R10C-01", desc="compareRequiredIdentity: 양쪽 결측을 MATCH 로 승격(EXT-R9-11a 회귀)",
         old='''    if (isMissingIdentityValue(a) || isMissingIdentityValue(b)) {
      attributes[field] = "UNVERIFIED";
      unproven.push(field);
      continue;
    }''',
         new='''    if (isMissingIdentityValue(a) && isMissingIdentityValue(b)) { attributes[field] = "MATCH"; continue; }
    if (isMissingIdentityValue(a) || isMissingIdentityValue(b)) {
      attributes[field] = "UNVERIFIED";
      unproven.push(field);
      continue;
    }'''),
    dict(id="MUT-R10C-02", desc="compareRequiredIdentity: 결측(unproven)을 verdict 계산에서 무시",
         old='''  const verdict = mismatches.length > 0 ? "MISMATCH" : (unproven.length > 0 ? "ENV_IDENTITY_UNPROVEN" : "MATCH");''',
         new='''  const verdict = mismatches.length > 0 ? "MISMATCH" : "MATCH";'''),
    dict(id="MUT-R10C-03", desc="락 전후 ENV_IDENTITY_UNPROVEN 차단 분기 비활성(downgrade·restore)",
         old='''      if (lockIdentityComparison.verdict === "ENV_IDENTITY_UNPROVEN") {
        try { await client.query("ROLLBACK"); } catch {}''',
         new='''      if (false && lockIdentityComparison.verdict === "ENV_IDENTITY_UNPROVEN") {
        try { await client.query("ROLLBACK"); } catch {}''',
         count=2),
    dict(id="MUT-R10C-04", desc="재대조 apparentState: ENV_IDENTITY_UNPROVEN 을 COMMITTED 로 흘림(downgrade·restore)",
         old='''    else if (recon.identityStatus.verdict !== "MATCH") recon.apparentState = "ENV_IDENTITY_UNPROVEN";''',
         new='''    else if (false) recon.apparentState = "ENV_IDENTITY_UNPROVEN";''',
         count=2),
    dict(id="MUT-R10C-05", desc="단일 스냅샷 BEGIN(REPEATABLE READ READ ONLY) 제거",
         old='''  await ext.query(RECHECK_SNAPSHOT_BEGIN_SQL);
  let serverIsolation = null;''',
         new='''  /* mutated: no BEGIN */
  let serverIsolation = null;'''),
    dict(id="MUT-R10C-06", desc="외부 재확인(downgrade) ok 판정에서 신원 MATCH 요구 제거",
         old='''      ok: identityStatus.verdict === "MATCH" && c.rows[0].n === 0
        && mismatchIds.length === 0 && identityMismatchIds.length === 0,''',
         new='''      ok: c.rows[0].n === 0
        && mismatchIds.length === 0 && identityMismatchIds.length === 0,'''),
    dict(id="MUT-R10C-07", desc="serverRejectedCommit: 서버 ErrorResponse 증거(serverResponse) 요구 제거 — 클라 예외 허용목록 코드를 ROLLED_BACK 으로",
         old='''  return Boolean(evidence.serverResponse && evidence.code && COMMIT_REJECTED_SQLSTATES.has(evidence.code));''',
         new='''  return Boolean(evidence.code && COMMIT_REJECTED_SQLSTATES.has(evidence.code));'''),
    dict(id="MUT-R10C-08", desc="serverRejectedCommit: SQLSTATE 허용목록 검사 제거(모든 서버 코드를 ROLLED_BACK 으로)",
         old='''  return Boolean(evidence.serverResponse && evidence.code && COMMIT_REJECTED_SQLSTATES.has(evidence.code));''',
         new='''  return Boolean(evidence.serverResponse && evidence.code);'''),
    dict(id="MUT-R10C-09", desc="COMMIT 응답 명령 태그(COMMIT) 확인 제거(downgrade·restore)",
         old='''        if (commitResult && typeof commitResult === "object" && commitResult.command === "COMMIT") {''',
         new='''        if (true) {''',
         count=2),
    dict(id="MUT-R10C-10", desc="serverErrorEvidence: serverResponse 를 code 존재만으로 판정",
         old='''  const serverResponse = Boolean(severity && code && (routine || file || line));''',
         new='''  const serverResponse = Boolean(code);'''),
    dict(id="MUT-R10C-11", desc="isMissingIdentityValue 무력화(결측을 결측으로 보지 않음)",
         old='''const isMissingIdentityValue = (v) => v === null || v === undefined || v === "";''',
         new='''const isMissingIdentityValue = (v) => false;'''),
    dict(id="MUT-R10C-12", desc="재대조 단일 스냅샷을 가짜 증거로 대체(실제 BEGIN 없음, downgrade·restore)",
         old='''    recon.snapshot = await beginConsistentSnapshot(ext);
    snapshotOpen = true;''',
         new='''    recon.snapshot = { isolationLevel: "REPEATABLE READ", readOnly: true, singleTransaction: true, beginStatement: RECHECK_SNAPSHOT_BEGIN_SQL, serverIsolation: "repeatable read", serverReadOnly: true };
    snapshotOpen = false;''',
         count=2),
    dict(id="MUT-R10C-13", desc="외부 재확인 단일 스냅샷을 가짜 증거로 대체(실제 BEGIN 없음, downgrade·restore)",
         old='''    snapshot = await beginConsistentSnapshot(ext);
    snapshotOpen = true;''',
         new='''    snapshot = { isolationLevel: "REPEATABLE READ", readOnly: true, singleTransaction: true, beginStatement: RECHECK_SNAPSHOT_BEGIN_SQL, serverIsolation: "repeatable read", serverReadOnly: true };
    snapshotOpen = false;''',
         count=2),
    dict(id="MUT-R10C-14", desc="verifyExternalIdentity: ENV_IDENTITY_UNPROVEN 코드 필드 제거",
         old='''    code: comparison.verdict === "ENV_IDENTITY_UNPROVEN" ? "ENV_IDENTITY_UNPROVEN" : null,''',
         new='''    code: null,'''),
    dict(id="MUT-R10C-15", desc="ROLLED_BACK 결과에서 commitErrorEvidence 출력 누락(downgrade·restore)",
         old='''          commitErrorCode: commitError?.code ?? null, commitErrorEvidence,
          targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo(commitOutcome),''',
         new='''          commitErrorCode: commitError?.code ?? null,
          targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo(commitOutcome),''',
         count=2),
    dict(id="MUT-R10C-16", desc="§14.3 완료 기록 내구성 실패를 durable=true 로 오보고",
         old='''        commitRecordDurable = false;
        commitRecordWriteError = String(error?.code ?? "ERR");''',
         new='''        commitRecordDurable = true;
        commitRecordWriteError = String(error?.code ?? "ERR");'''),
    dict(id="MUT-R10C-17", desc="§14.3 operationalEvidenceComplete 를 완료 기록 내구성 없이 계산",
         old='''        operationalEvidenceComplete: recheckOk && commitRecordDurable,''',
         new='''        operationalEvidenceComplete: recheckOk,'''),
]

def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()

def main():
    original = open(GUARD, "rb").read()
    orig_sha = sha256_bytes(original)
    print("ORIGINAL_SHA", orig_sha, flush=True)
    original_text = original.decode("utf-8")
    results = []
    all_killed = True
    try:
        for m in MUTANTS:
            text = original_text
            cnt = text.count(m["old"])
            expect = m.get("count", 1)
            if cnt != expect:
                rec = {"id": m["id"], "desc": m["desc"], "error": f"old occurrence count {cnt} != {expect}", "killed": False}
                results.append(rec); all_killed = False
                print(json.dumps(rec, ensure_ascii=False), flush=True); continue
            mutated = text.replace(m["old"], m["new"])
            assert mutated != text
            open(GUARD, "wb").write(mutated.encode("utf-8"))
            mut_sha = sha256_bytes(open(GUARD, "rb").read())
            tag = f"mut-{m['id']}"
            env = dict(os.environ)
            env["R10C_GUARD"] = GUARD
            env["R10C_PHASE"] = "post"
            t0 = time.time()
            proc = subprocess.run(
                ["python3", f"{SCRIPTS}/r10c_iso_runner.py", "script", "--tag", tag, "--file", "r10c_rb_verify.mjs", "--timeout", "120"],
                cwd=SCRIPTS, env=env, capture_output=True, text=True, timeout=200)
            # restore original immediately after the run
            open(GUARD, "wb").write(original)
            restored_sha = sha256_bytes(open(GUARD, "rb").read())
            out_json = f"{BASE}/results/{tag}/r10c-rb.json"
            summary = None; failed = []; total = None
            if os.path.exists(out_json):
                try:
                    d = json.load(open(out_json))
                    summary = d.get("summary")
                    failed = summary.get("failed", []) if summary else []
                    total = summary.get("total") if summary else None
                except Exception as e:
                    summary = {"parseError": str(e)}
            killed = bool(failed) and restored_sha == orig_sha
            if not killed: all_killed = False
            rec = {"id": m["id"], "desc": m["desc"], "mutatedSha256": mut_sha, "oldCount": cnt,
                   "runnerExit": proc.returncode, "durationSec": round(time.time() - t0, 1),
                   "total": total, "failed": failed, "killed": killed,
                   "restoredSha256": restored_sha, "restoredIdentical": restored_sha == orig_sha,
                   "summary": summary}
            results.append(rec)
            json.dump(rec, open(f"{RES}/{m['id']}.json", "w"), ensure_ascii=False, indent=1)
            print(json.dumps({"id": rec["id"], "killed": killed, "failed": failed, "total": total,
                              "mutSha": mut_sha[:12], "restored": rec["restoredIdentical"]}, ensure_ascii=False), flush=True)
    finally:
        open(GUARD, "wb").write(original)
    final_sha = sha256_bytes(open(GUARD, "rb").read())
    out = {"guard": GUARD, "originalSha256": orig_sha, "finalSha256": final_sha,
           "restoredIdentical": final_sha == orig_sha,
           "total": len(results), "killed": sum(1 for r in results if r.get("killed")),
           "survived": [r["id"] for r in results if not r.get("killed")], "results": results}
    json.dump(out, open(f"{RES}/summary.json", "w"), ensure_ascii=False, indent=1)
    print("SUMMARY", json.dumps({k: out[k] for k in ("originalSha256", "finalSha256", "restoredIdentical", "total", "killed", "survived")}, ensure_ascii=False))
    sys.exit(0 if (all_killed and out["restoredIdentical"]) else 1)

if __name__ == "__main__":
    main()
