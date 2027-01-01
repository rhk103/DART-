#!/usr/bin/env python3
"""D-03 P2-R13-B — 신규 변이 시험 (MUT-R13B-01~16).

각 변이는 `scripts/rollback_guard.mjs`(r13b-1) 원본에서 정확한 문자열을 바꾼다(발생 횟수 사전 확인).
변이 적용 → 표적 시험 r13b_rb_verify.mjs(RB-107~119, 실 PG18.7 55472) 실행 → KILLED 판정
→ 원본 바이트 복원 → sha256 재확인. 변이별 결과는 results/mutations-r13b/ 에 보존한다.
사용: run_r13b_mutations.py [MUT-R13B-01,MUT-R13B-05,...]  (생략 시 전건)
"""
import hashlib, json, os, subprocess, sys, time

BASE = "/workspace/.tmp/d03_r13b"
SCRIPTS = f"{BASE}/scripts"
GUARD = f"{SCRIPTS}/rollback_guard.mjs"
RES = f"{BASE}/results/mutations-r13b"
os.makedirs(RES, exist_ok=True)

MUTANTS = [
    dict(id="MUT-R13B-01", desc="EXT-R12-01: 시작 모듈 계약 검사(validateRollbackModule) 비활성 → 해독 함수 부재 시에도 실행",
         old='  if (contract.missingExports.length > 0 || contract.nonFunctionExports.length > 0) {\n    return { ok: false, code: "ENV_CONTRACT_MISSING", ...contract };\n  }',
         new='  if (false) {\n    return { ok: false, code: "ENV_CONTRACT_MISSING", ...contract };\n  }'),
    dict(id="MUT-R13B-02", desc="EXT-R12-01: 필수 인터페이스 목록에서 decodeCorrectionHistoryRecord 누락 → 해독 함수 부재를 계약 위반으로 보지 않음",
         old='  "decodeCorrectionHistoryRecord",\n]);',
         new=']);'),
    dict(id="MUT-R13B-03", desc="EXT-R12-01: 비함수 export 검사 제거 → decodeCorrectionHistoryRecord=문자열 모듈을 통과",
         old='  contract.nonFunctionExports = REQUIRED_MODULE_CONTRACT.filter((k) => (k in mod) && typeof mod[k] !== "function");',
         new='  contract.nonFunctionExports = [];'),
    dict(id="MUT-R13B-04", desc="EXT-R12-01: 해독 중 예외를 신뢰 판정 오류 없음(null)으로 반환 → 신뢰 불가 통과",
         old='  } catch (error) {\n    return "ENVELOPE_DECODE_FAILED";\n  }',
         new='  } catch (error) {\n    return null;\n  }'),
    dict(id="MUT-R13B-05", desc="EXT-R12-02: provenance 차단 행에 대체 초안 보존 + --allow-untrusted 예외 허용(자동 초안 승격 재개)",
         old='    fallbackDraft: null,\n    fallbackDraftWithheld: rawFallback !== null,\n    exemptibleWithAllowUntrusted: false,',
         new='    fallbackDraft: rawFallback,\n    fallbackDraftWithheld: rawFallback !== null,\n    exemptibleWithAllowUntrusted: rawFallback !== null,'),
    dict(id="MUT-R13B-06", desc="EXT-R12-02: --allow-untrusted 가 있으면 provenance 강제 격리를 건너뜀",
         old='      if (blocking.length > 0 && (forcedQuarantine.length > 0 || !allowUntrusted)) {',
         new='      if (blocking.length > 0 && !allowUntrusted) {'),
    dict(id="MUT-R13B-07", desc="EXT-R12-04: restore databaseOperationSucceeded 를 recheckOk 로 계산(외부 재확인 실패 시 false — downgrade 와 불일치)",
         old='        databaseOperationSucceeded: true, dataCompatibleWithLegacyCode: recheckOk ? legacyCompatible : null,',
         new='        databaseOperationSucceeded: recheckOk, dataCompatibleWithLegacyCode: recheckOk ? legacyCompatible : null,'),
    dict(id="MUT-R13B-08", desc="EXT-R12-04: downgrade operationSucceeded 를 recheckOk 로 계산(운영 증거 미완성 rc 6 을 전체 성공으로 보고)",
         old='        operationSucceeded: operationalEvidenceComplete,',
         new='        operationSucceeded: recheckOk,'),
    dict(id="MUT-R13B-09", desc="EXT-R12-05: 상태 계약 경계에서 operatorInterventionRequired → reconciliationRequired 통일 제거",
         old='  if (result.operatorInterventionRequired) result.reconciliationRequired = true;',
         new='  /* mutated: reconciliationRequired unify removed */'),
    dict(id="MUT-R13B-10", desc="EXT-R12-05: downgrade 완료 기록 실패(rc 6) 분기 evidenceRepairRequired=false 오보고",
         old='        evidenceRepairRequired: !operationalEvidenceComplete,',
         new='        evidenceRepairRequired: false,'),
    dict(id="MUT-R13B-11", desc="EXT-R12-05: 파생 evidenceRepairRequired 항상 false",
         old='    result.evidenceRepairRequired = (commitConfirmed || commitUnknown) ? result.operationalEvidenceComplete !== true : false;',
         new='    result.evidenceRepairRequired = false;'),
    dict(id="MUT-R13B-12", desc="EXT-R12-06: 비동기 process.stdout.write 직후 process.exit(절단 결함 재도입)",
         old='    writeAllSyncFd(1, bytes);',
         new='    process.stdout.write(text);'),
    dict(id="MUT-R13B-13", desc="EXT-R12-06: stdout 쓰기 실패 시 fallback 파일 보존 비활성",
         old='    if (fallbackPath) { try { writeFileSync(fallbackPath, text); } catch {} }',
         new='    if (false) { try { writeFileSync(fallbackPath, text); } catch {} }'),
    dict(id="MUT-R13B-14", desc="EXT-R12-06: 초기 예외 상태 계약 JSON 보고 제거(예외 재던짐)",
         old='  out(initializationFailurePayload(code, initStage, error), 1);\n}',
         new='  throw error;\n}'),
    dict(id="MUT-R13B-15", desc="EXT-R12-M04: rc 6 사용 설명을 과거 문구(외부 재확인 성공 전제)로 되돌림",
         old=' *             rc 6 은 "외부 재확인까지 성공했다"는 뜻이 아니다(외부 재확인 실패는 rc 5).',
         new=' *           6 COMMITTED(외부 재확인 성공) 이되 운영 증거(완료 기록) 미완성 — DB 변경은 존재, 구버전 기동·전환 보류'),
    dict(id="MUT-R13B-16", desc="EXT-R12-M04/버전: TOOL_VERSION r13b-1 → r12b-1",
         old='const TOOL_VERSION = "r13b-1";',
         new='const TOOL_VERSION = "r12b-1";'),
]


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def apply_mutant(text, m):
    cnt = text.count(m["old"])
    if cnt != 1:
        raise RuntimeError(f"{m['id']}: anchor count {cnt}")
    mutated = text.replace(m["old"], m["new"])
    if mutated == text:
        raise RuntimeError(f"{m['id']}: no change")
    return mutated


def main():
    only = None
    if len(sys.argv) > 1 and sys.argv[1].strip():
        only = {x.strip() for x in sys.argv[1].split(",") if x.strip()}
    mutants = [m for m in MUTANTS if only is None or m["id"] in only]
    original = open(GUARD, "rb").read()
    orig_sha = sha256_bytes(original)
    print("ORIGINAL_SHA", orig_sha, flush=True)
    original_text = original.decode("utf-8")
    bad = []
    for m in mutants:
        try:
            apply_mutant(original_text, m)
        except Exception as e:
            bad.append(str(e))
    if bad:
        print("ANCHOR_PRECHECK_FAILED", bad, flush=True)
        sys.exit(2)
    print("ANCHOR_PRECHECK_OK", len(mutants), flush=True)
    results = []
    all_killed = True
    try:
        for m in mutants:
            mutated = apply_mutant(original_text, m)
            open(GUARD, "wb").write(mutated.encode("utf-8"))
            mut_sha = sha256_bytes(open(GUARD, "rb").read())
            tag = f"mut-{m['id']}"
            env = dict(os.environ)
            env["R10C_GUARD"] = GUARD
            env["R10C_PHASE"] = "post"
            t0 = time.time()
            proc = subprocess.run(
                ["python3", f"{SCRIPTS}/r11b_iso_runner.py", "script", "--tag", tag, "--file", "r13b_rb_verify.mjs", "--timeout", "200"],
                cwd=SCRIPTS, env=env, capture_output=True, text=True, timeout=290)
            open(GUARD, "wb").write(original)
            restored_sha = sha256_bytes(open(GUARD, "rb").read())
            out_json = f"{BASE}/results/{tag}/r13b-rb.json"
            summary = None
            failed = []
            total = None
            if os.path.exists(out_json):
                try:
                    d = json.load(open(out_json))
                    summary = d.get("summary")
                    failed = summary.get("failed", []) if summary else []
                    total = summary.get("total") if summary else None
                except Exception as e:
                    summary = {"parseError": str(e)}
            killed = bool(failed) and restored_sha == orig_sha
            if not killed:
                all_killed = False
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
    suffix = "" if only is None else "-" + "-".join(sorted(x.replace("MUT-R13B-", "") for x in only))
    json.dump(out, open(f"{RES}/summary{suffix}.json", "w"), ensure_ascii=False, indent=1)
    print("SUMMARY", json.dumps({k: out[k] for k in ("originalSha256", "finalSha256", "restoredIdentical", "total", "killed", "survived")}, ensure_ascii=False))
    sys.exit(0 if (all_killed and out["restoredIdentical"]) else 1)


if __name__ == "__main__":
    main()
