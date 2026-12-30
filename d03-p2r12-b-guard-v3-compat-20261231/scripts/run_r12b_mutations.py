#!/usr/bin/env python3
"""D-03 P2-R12-B — 신규 변이 시험 (MUT-R12B-01~14).

각 변이는 `scripts/rollback_guard.mjs`(r12b-1) 원본에서 정확한 문자열을 바꾼다(발생 횟수 사전 확인).
변이 적용 → 표적 시험 r12b_rb_verify.mjs(RB-88~106, 실 PG18.7 55469) 실행 → KILLED 판정
→ 원본 바이트 복원 → sha256 재확인. 변이별 결과는 results/mutations-r12b/ 에 보존한다.
"""
import hashlib, json, os, subprocess, sys, time

BASE = "/workspace/.tmp/d03_r12b"
SCRIPTS = f"{BASE}/scripts"
GUARD = f"{SCRIPTS}/rollback_guard.mjs"
RES = f"{BASE}/results/mutations-r12b"
os.makedirs(RES, exist_ok=True)

MUTANTS = [
    dict(id="MUT-R12B-01", desc="EXT-R11-03: v3 신뢰 판정(rollbackTrustIssue) 전체 비활성 — classify 결과(direct)를 그대로 신뢰",
         old="  const issue = rollbackTrustIssue(record, base, rowsById);",
         new="  const issue = null;"),
    dict(id="MUT-R12B-02", desc="EXT-R11-03: originCorrectionId 행 ID 불일치 검사 제거",
         old="  if (decoded.originCorrectionId !== null && decoded.originCorrectionId !== undefined && decoded.originCorrectionId !== rowId) {\n    return \"ORIGIN_ROW_ID_MISMATCH\";\n  }",
         new="  if (false) {\n    return \"ORIGIN_ROW_ID_MISMATCH\";\n  }"),
    dict(id="MUT-R12B-03", desc="EXT-R11-03: 공시 출처(originReceiptNo/originDisclosureId) 불일치 검사 제거",
         old="  if (decoded.originReceiptNo !== receipt || decoded.originDisclosureId !== disclosureId) return \"ORIGIN_PROVENANCE_MISMATCH\";",
         new="  if (false) return \"ORIGIN_PROVENANCE_MISMATCH\";"),
    dict(id="MUT-R12B-04", desc="EXT-R11-03: v3 RESTORE 계보(대상 부재·타 공시·비신뢰·원천 불일치) 검사 제거",
         old="  if (decoded.operation === \"RESTORE\" && decoded.restoreOfCorrectionId !== null) {",
         new="  if (false && decoded.operation === \"RESTORE\" && decoded.restoreOfCorrectionId !== null) {"),
    dict(id="MUT-R12B-05", desc="EXT-R11-03: v3 봉투만 신뢰 검사하고 v2 는 기존 경로 유지 → 모든 봉투 검사 생략(v3 판정 무력화)",
         old="  if (decoded.envelopeVersion !== 3) return null;",
         new="  return null;"),
    dict(id="MUT-R12B-06", desc="EXT-R11-08: downgrade COMMITTED_CONFIRMED catch 분기 비활성 → 후속 예외가 ROLLED_BACK 으로 오분류",
         old="      if (transactionFact === \"COMMITTED_CONFIRMED\") {\n        // EXT-R11-08: COMMIT 응답 수신으로 확정된 DB 변경 사실을 후속 애플리케이션 예외가 되돌리지 않는다.",
         new="      if (false) {\n        // EXT-R11-08: COMMIT 응답 수신으로 확정된 DB 변경 사실을 후속 애플리케이션 예외가 되돌리지 않는다."),
    dict(id="MUT-R12B-07", desc="EXT-R11-08: downgrade COMMIT 확정 후 예외 보고에서 databaseChanged=false·dbChanged=0 으로 오분류",
         old="          commitOutcome: \"COMMITTED\", commitResponseReceived: true,\n          exitCodeMeaning: \"COMMITTED_POST_COMMIT_PROCESSING_FAILED\",\n          databaseChanged: true, dbChanged: changedRowsCount,",
         new="          commitOutcome: \"COMMITTED\", commitResponseReceived: true,\n          exitCodeMeaning: \"COMMITTED_POST_COMMIT_PROCESSING_FAILED\",\n          databaseChanged: false, dbChanged: 0,"),
    dict(id="MUT-R12B-08", desc="EXT-R11-08: restore-backup COMMITTED_CONFIRMED catch 분기 비활성 → 후속 예외가 ROLLED_BACK 으로 오분류",
         old="      if (transactionFact === \"COMMITTED_CONFIRMED\") {\n        // EXT-R11-08: restore-backup 의 COMMIT 확정 사실도 후속 예외가 되돌리지 않는다 — COMMITTED·rc 6.",
         new="      if (false) {\n        // EXT-R11-08: restore-backup 의 COMMIT 확정 사실도 후속 예외가 되돌리지 않는다 — COMMITTED·rc 6."),
    dict(id="MUT-R12B-09", desc="EXT-R11-08: downgrade COMMIT 확정 후 예외를 rc 6 대신 rc 5 로 종료",
         old="          backup: backupPath, backupSha256: sha256,\n          targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo(\"COMMITTED\"),\n        }, 6);",
         new="          backup: backupPath, backupSha256: sha256,\n          targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo(\"COMMITTED\"),\n        }, 5);"),
    dict(id="MUT-R12B-10", desc="EXT-R11-08: downgrade COMMIT 확정 후 예외 보고에서 legacyCodeStartAllowed=true 오보고",
         old="          operationalCutoverReady: false, operationalCutoverComplete: false, operationalCutoverPrerequisitesMet: false,\n          legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,",
         new="          operationalCutoverReady: false, operationalCutoverComplete: false, operationalCutoverPrerequisitesMet: false,\n          legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: true,"),
    dict(id="MUT-R12B-11", desc="EXT-R11-09: 상태 계약 기본값 채움 비활성(누락 키를 그대로 출력)",
         old="    if (!Object.prototype.hasOwnProperty.call(result, key)) result[key] = STATE_CONTRACT_DEFAULTS[key];",
         new="    if (false) result[key] = STATE_CONTRACT_DEFAULTS[key];"),
    dict(id="MUT-R12B-12", desc="EXT-R11-09: operationalCutoverReady 기본값 true·강제 false 제거 — 전환 준비 오보고",
         old="  result.operationalCutoverReady = false;\n  result.operationalCutoverComplete = false;",
         new="  /* mutated: forced false removed */\n  result.operationalCutoverComplete = false;",
         extra=[("  operationalCutoverReady: false,\n  operationalCutoverComplete: false,\n  operationalCutoverPrerequisitesMet: false,",
                 "  operationalCutoverReady: true,\n  operationalCutoverComplete: false,\n  operationalCutoverPrerequisitesMet: false,")]),
    dict(id="MUT-R12B-13", desc="EXT-R11-09: legacyCodeStartAllowed 기본값 true — 비변경·검증 실패 분기에서 기동 허가 오보고",
         old="  legacyCodeStartAllowed: false,\n  databaseChanged: null,\n  reconciliationRequired: false,",
         new="  legacyCodeStartAllowed: true,\n  databaseChanged: null,\n  reconciliationRequired: false,"),
    dict(id="MUT-R12B-14", desc="EXT-R11-08: restore COMMIT 확정 후 예외 보고에서 restored=0 오보고",
         old="          restored: changedRowsCount, restoredCount: changedRowsCount, backupSha256: sha256,\n          databaseChanged: true, dbChanged: changedRowsCount,",
         new="          restored: 0, restoredCount: 0, backupSha256: sha256,\n          databaseChanged: true, dbChanged: changedRowsCount,"),
]


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def apply_mutant(text, m):
    cnt = text.count(m["old"])
    if cnt != m.get("count", 1):
        raise RuntimeError(f"{m['id']}: anchor count {cnt}")
    mutated = text.replace(m["old"], m["new"])
    for extra_old, extra_new in m.get("extra", []):
        if mutated.count(extra_old) != 1:
            raise RuntimeError(f"{m['id']}: extra anchor count {mutated.count(extra_old)}")
        mutated = mutated.replace(extra_old, extra_new)
    if mutated == text:
        raise RuntimeError(f"{m['id']}: no change")
    return mutated


def main():
    original = open(GUARD, "rb").read()
    orig_sha = sha256_bytes(original)
    print("ORIGINAL_SHA", orig_sha, flush=True)
    original_text = original.decode("utf-8")
    bad = []
    for m in MUTANTS:
        try:
            apply_mutant(original_text, m)
        except Exception as e:
            bad.append(str(e))
    if bad:
        print("ANCHOR_PRECHECK_FAILED", bad, flush=True)
        sys.exit(2)
    print("ANCHOR_PRECHECK_OK", len(MUTANTS), flush=True)
    results = []
    all_killed = True
    try:
        for m in MUTANTS:
            mutated = apply_mutant(original_text, m)
            open(GUARD, "wb").write(mutated.encode("utf-8"))
            mut_sha = sha256_bytes(open(GUARD, "rb").read())
            tag = f"mut-{m['id']}"
            env = dict(os.environ)
            env["R10C_GUARD"] = GUARD
            env["R10C_PHASE"] = "post"
            t0 = time.time()
            proc = subprocess.run(
                ["python3", f"{SCRIPTS}/r11b_iso_runner.py", "script", "--tag", tag, "--file", "r12b_rb_verify.mjs", "--timeout", "150"],
                cwd=SCRIPTS, env=env, capture_output=True, text=True, timeout=240)
            open(GUARD, "wb").write(original)
            restored_sha = sha256_bytes(open(GUARD, "rb").read())
            out_json = f"{BASE}/results/{tag}/r12b-rb.json"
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
            rec = {"id": m["id"], "desc": m["desc"], "mutatedSha256": mut_sha,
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
