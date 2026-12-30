#!/usr/bin/env python3
"""D-03 P2-R9-C — 신규 변이 시험 (MUT-R9C-01~15).

각 변이는 `scripts/rollback_guard.mjs` 원본에서 정확한 문자열 1곳을 바꾼다.
변이 적용 → RB-35~54 검출기(r9c_rb_verify.mjs, 실 PG18.7 55460) 실행 → KILLED 판정 → 원본 바이트 복원 → sha 검증.
"""
import hashlib, json, os, subprocess, sys, time

BASE = "/workspace/.tmp/d03_r9c"
GUARD = f"{BASE}/dart/scripts/rollback_guard.mjs"
HARNESS_GUARD = f"{BASE}/scripts/rollback_guard.mjs"
RES = f"{BASE}/results/mutations-r9c"
os.makedirs(RES, exist_ok=True)

MUTANTS = [
    dict(id="MUT-R9C-01", desc="serverRejectedCommit 를 5자리 형태검사(/^[0-9A-Z]{5}$/)로 회귀(EXT-R8-09)",
         old='''function serverRejectedCommit(error) {
  const code = error && typeof error.code === "string" ? error.code : null;
  return Boolean(code && COMMIT_REJECTED_SQLSTATES.has(code));
}''',
         new='''function serverRejectedCommit(error) {
  const code = error && typeof error.code === "string" ? error.code : null;
  return Boolean(code && /^[0-9A-Z]{5}$/.test(code));
}'''),
    dict(id="MUT-R9C-02", desc="화이트리스트에 Node 오류코드 EPIPE 를 허용 추가",
         old='''  return Boolean(code && COMMIT_REJECTED_SQLSTATES.has(code));
}''',
         new='''  return Boolean(code && (COMMIT_REJECTED_SQLSTATES.has(code) || code === "EPIPE"));
}'''),
    dict(id="MUT-R9C-03", desc="지연 제약 위반 23514 를 화이트리스트에서 제외(실서버 거부를 UNKNOWN 으로)",
         old='''  "23000", "23001", "23502", "23503", "23505", "23514", "23P01",''',
         new='''  "23000", "23001", "23502", "23503", "23505", "23P01",'''),
    dict(id="MUT-R9C-04", desc="restore-backup 성공 시 rollbackAllowed=recheckOk 로 회귀(EXT-R8-10)",
         old='''        operationSucceeded: recheckOk, restoreSucceeded: recheckOk, restorationVerified: recheckOk,
        remainingV2Count, remainingEnvelopeRows: remainingV2Count,
        legacyCompatible, legacyCompatibilityVerified: recheckOk, legacyCodeStartAllowed: legacyCompatible,
        rollbackAllowed: legacyCompatible, rollbackAllowedScope: ROLLBACK_ALLOWED_SCOPE, rollbackAllowedSemantics: ROLLBACK_ALLOWED_SEMANTICS,''',
         new='''        operationSucceeded: recheckOk, restoreSucceeded: recheckOk, restorationVerified: recheckOk,
        remainingV2Count, remainingEnvelopeRows: remainingV2Count,
        legacyCompatible, legacyCompatibilityVerified: recheckOk, legacyCodeStartAllowed: legacyCompatible,
        rollbackAllowed: recheckOk, rollbackAllowedScope: ROLLBACK_ALLOWED_SCOPE, rollbackAllowedSemantics: ROLLBACK_ALLOWED_SEMANTICS,'''),
    dict(id="MUT-R9C-05", desc="restore-backup 성공 시 remainingV2Count 를 0 으로 단정",
         old='''      // EXT-R8-10: 복원 작업 성공과 구버전 호환을 분리한다. v2 봉투를 되살린 restore-backup 은
      // 성공했더라도 remainingV2Count > 0 이므로 legacyCompatible·rollbackAllowed 는 false 다.
      const remainingV2Count = recheckOk ? (externalRecheck?.envelopesAfter ?? null) : null;
      const legacyCompatible = recheckOk && remainingV2Count === 0;''',
         new='''      // EXT-R8-10: 복원 작업 성공과 구버전 호환을 분리한다. v2 봉투를 되살린 restore-backup 은
      // 성공했더라도 remainingV2Count > 0 이므로 legacyCompatible·rollbackAllowed 는 false 다.
      const remainingV2Count = recheckOk ? 0 : null;
      const legacyCompatible = recheckOk && remainingV2Count === 0;'''),
    dict(id="MUT-R9C-06", desc="restore-backup 멱등 재실행에서 rollbackAllowed=true 회귀",
         old='''          legacyCompatible, legacyCompatibilityVerified: true, legacyCodeStartAllowed: legacyCompatible,
          rollbackAllowed: legacyCompatible, rollbackAllowedScope: ROLLBACK_ALLOWED_SCOPE, rollbackAllowedSemantics: ROLLBACK_ALLOWED_SEMANTICS,
          operationalCutoverGuaranteed: false, reconciliationRequired: false,''',
         new='''          legacyCompatible, legacyCompatibilityVerified: true, legacyCodeStartAllowed: legacyCompatible,
          rollbackAllowed: true, rollbackAllowedScope: ROLLBACK_ALLOWED_SCOPE, rollbackAllowedSemantics: ROLLBACK_ALLOWED_SEMANTICS,
          operationalCutoverGuaranteed: false, reconciliationRequired: false,'''),
    dict(id="MUT-R9C-07", desc="restore-backup 성공 시 restoreSucceeded=false 로 회귀",
         old='''        operationSucceeded: recheckOk, restoreSucceeded: recheckOk, restorationVerified: recheckOk,
        remainingV2Count, remainingEnvelopeRows: remainingV2Count,
        legacyCompatible, legacyCompatibilityVerified: recheckOk, legacyCodeStartAllowed: legacyCompatible,
        rollbackAllowed: legacyCompatible, rollbackAllowedScope: ROLLBACK_ALLOWED_SCOPE, rollbackAllowedSemantics: ROLLBACK_ALLOWED_SEMANTICS,''',
         new='''        operationSucceeded: recheckOk, restoreSucceeded: false, restorationVerified: recheckOk,
        remainingV2Count, remainingEnvelopeRows: remainingV2Count,
        legacyCompatible, legacyCompatibilityVerified: recheckOk, legacyCodeStartAllowed: legacyCompatible,
        rollbackAllowed: legacyCompatible, rollbackAllowedScope: ROLLBACK_ALLOWED_SCOPE, rollbackAllowedSemantics: ROLLBACK_ALLOWED_SEMANTICS,'''),
    dict(id="MUT-R9C-08", desc="외부 재확인(downgrade) 행 신원 비교 제거(EXT-R8-11)",
         old='''      if (!rowIdentityMatches(row, dbRow)) { identityMismatchIds.push(row.id); continue; }
      if (!jsonEqual(dbRow.corrected_extracted, row.downgradedDraft)) mismatchIds.push(row.id);''',
         new='''      if (!jsonEqual(dbRow.corrected_extracted, row.downgradedDraft)) mismatchIds.push(row.id);'''),
    dict(id="MUT-R9C-09", desc="재대조(downgrade) 행 신원 불일치 검사 무력화",
         old='''      else if (!rowIdentityMatches(bRow, dbRow)) {
        state = "identity_mismatch"; identityMismatch += 1; recon.rowIdentityMismatchIds.push(bRow.id);
      } else if (jsonEqual(dbRow.correctedExtracted, bRow.downgradedDraft)) { state = "downgraded"; downgraded += 1; }''',
         new='''      else if (false) {
        state = "identity_mismatch"; identityMismatch += 1; recon.rowIdentityMismatchIds.push(bRow.id);
      } else if (jsonEqual(dbRow.correctedExtracted, bRow.downgradedDraft)) { state = "downgraded"; downgraded += 1; }'''),
    dict(id="MUT-R9C-10", desc="재대조(restore) 행 신원 불일치 검사 무력화",
         old='''      else if (!rowIdentityMatches(bRow, dbRow)) {
        state = "identity_mismatch"; identityMismatch += 1; recon.rowIdentityMismatchIds.push(bRow.id);
      } else if (jsonEqual(dbRow.correctedExtracted, bRow.originalCorrectedExtracted)) { state = "restored"; restored += 1; }''',
         new='''      else if (false) {
        state = "identity_mismatch"; identityMismatch += 1; recon.rowIdentityMismatchIds.push(bRow.id);
      } else if (jsonEqual(dbRow.correctedExtracted, bRow.originalCorrectedExtracted)) { state = "restored"; restored += 1; }'''),
    dict(id="MUT-R9C-11", desc="재대조(downgrade) 대상 환경 신원 불일치 거부 무력화",
         old='''    if (recon.identityStatus.verdict !== "MATCH") recon.apparentState = "TARGET_IDENTITY_MISMATCH";
    else if (identityMismatch > 0) recon.apparentState = "ROW_IDENTITY_MISMATCH";
    else if (downgraded === backupRows.length && recon.envelopesAfter === 0) recon.apparentState = "COMMITTED";''',
         new='''    if (false) recon.apparentState = "TARGET_IDENTITY_MISMATCH";
    else if (identityMismatch > 0) recon.apparentState = "ROW_IDENTITY_MISMATCH";
    else if (downgraded === backupRows.length && recon.envelopesAfter === 0) recon.apparentState = "COMMITTED";'''),
    dict(id="MUT-R9C-12", desc="재대조(restore) 대상 환경 신원 불일치 거부 무력화",
         old='''    if (recon.identityStatus.verdict !== "MATCH") recon.apparentState = "TARGET_IDENTITY_MISMATCH";
    else if (identityMismatch > 0) recon.apparentState = "ROW_IDENTITY_MISMATCH";
    else if (restored === backupRows.length) recon.apparentState = "COMMITTED";''',
         new='''    if (false) recon.apparentState = "TARGET_IDENTITY_MISMATCH";
    else if (identityMismatch > 0) recon.apparentState = "ROW_IDENTITY_MISMATCH";
    else if (restored === backupRows.length) recon.apparentState = "COMMITTED";'''),
    dict(id="MUT-R9C-13", desc="외부 재확인(restore) 행 신원 비교 제거",
         old='''      if (!rowIdentityMatches(row, dbRow)) { identityMismatchIds.push(row.id); continue; }
      if (!jsonEqual(dbRow.corrected_extracted, row.originalCorrectedExtracted)) mismatchIds.push(row.id);''',
         new='''      if (!jsonEqual(dbRow.corrected_extracted, row.originalCorrectedExtracted)) mismatchIds.push(row.id);'''),
    dict(id="MUT-R9C-14", desc="restore-backup COMMIT 불명확 시 restored=0 단정 회귀",
         old='''          code: "COMMIT_OUTCOME_UNKNOWN", commitOutcome: "COMMIT_OUTCOME_UNKNOWN", commitResponseReceived: false,
          restored: null, restoredCount: null, backupSha256: sha256,''',
         new='''          code: "COMMIT_OUTCOME_UNKNOWN", commitOutcome: "COMMIT_OUTCOME_UNKNOWN", commitResponseReceived: false,
          restored: 0, restoredCount: 0, backupSha256: sha256,'''),
    dict(id="MUT-R9C-15", desc="downgrade 성공 시 legacyCompatible·rollbackAllowed 를 true 로 고정",
         old='''      const recheckOk = Boolean(externalRecheck?.ok);
      const finalOutcome = recheckOk ? "COMMITTED" : "COMMITTED_RECHECK_FAILED";
      const remainingV2Count = recheckOk ? (externalRecheck?.envelopesAfter ?? null) : null;
      const legacyCompatible = recheckOk && remainingV2Count === 0;
      let commitRecordPath = null;''',
         new='''      const recheckOk = Boolean(externalRecheck?.ok);
      const finalOutcome = recheckOk ? "COMMITTED" : "COMMITTED_RECHECK_FAILED";
      const remainingV2Count = recheckOk ? (externalRecheck?.envelopesAfter ?? null) : null;
      const legacyCompatible = true;
      let commitRecordPath = null;'''),
]


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    if not os.path.exists(GUARD):
        raise SystemExit(f"missing guard {GUARD}")
    orig = open(GUARD, "rb").read()
    orig_sha = sha(GUARD)
    results = {"originalSha256": orig_sha, "mutants": []}
    all_killed = True
    try:
        for m in MUTANTS:
            text = orig.decode("utf-8")
            count = text.count(m["old"])
            if count != 1:
                rec = {"id": m["id"], "desc": m["desc"], "error": f"anchor count {count}", "killed": False}
                results["mutants"].append(rec); all_killed = False
                print(json.dumps(rec, ensure_ascii=False)); continue
            mutated = text.replace(m["old"], m["new"], 1)
            open(GUARD, "w", encoding="utf-8").write(mutated)
            open(HARNESS_GUARD, "w", encoding="utf-8").write(mutated)
            tag = f"mut-{m['id']}"
            env = dict(os.environ)
            env["R9C_GUARD"] = GUARD
            env["R9C_PHASE"] = "post"
            t0 = time.time()
            r = subprocess.run([sys.executable, f"{BASE}/scripts/r8c_iso_runner.py", "script",
                                "--tag", tag, "--file", "r9c_rb_verify.mjs", "--timeout", "240"],
                               cwd=BASE, env=env, capture_output=True, text=True, timeout=280)
            json_path = f"{BASE}/results/{tag}/r9c-rb.json"
            failed = []
            summary = None
            if os.path.exists(json_path):
                try:
                    d = json.load(open(json_path))
                    summary = d.get("summary")
                    failed = [c["id"] for c in d.get("checks", []) if not c.get("pass")]
                except Exception as e:
                    summary = {"parseError": str(e)}
            killed = bool(failed) or (r.returncode not in (0,) and summary is not None and summary.get("fail", 0) > 0)
            # restore original bytes immediately
            open(GUARD, "wb").write(orig)
            open(HARNESS_GUARD, "wb").write(orig)
            restored_sha = sha(GUARD)
            rec = {"id": m["id"], "desc": m["desc"], "killed": killed, "failedChecks": failed,
                   "summary": summary, "runnerExit": r.returncode, "sec": round(time.time() - t0, 1),
                   "restoredSha256": restored_sha, "restoredOk": restored_sha == orig_sha}
            results["mutants"].append(rec)
            if not killed or restored_sha != orig_sha:
                all_killed = False
            print(json.dumps({k: rec[k] for k in ("id", "killed", "failedChecks", "sec", "restoredOk")}, ensure_ascii=False), flush=True)
    finally:
        open(GUARD, "wb").write(orig)
        open(HARNESS_GUARD, "wb").write(orig)
    results["allKilled"] = all_killed
    results["finalSha256"] = sha(GUARD)
    results["finalMatchesOriginal"] = results["finalSha256"] == orig_sha
    results["killedCount"] = sum(1 for x in results["mutants"] if x.get("killed"))
    results["total"] = len(results["mutants"])
    with open(f"{RES}/mutations-r9c.json", "w") as fh:
        json.dump(results, fh, ensure_ascii=False, indent=1)
    print("TOTAL", json.dumps({k: results[k] for k in ("total", "killedCount", "allKilled", "finalMatchesOriginal", "finalSha256")}))
    sys.exit(0 if all_killed else 1)


if __name__ == "__main__":
    main()
