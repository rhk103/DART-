#!/usr/bin/env python3
"""D-03 P2-R14-B — 신규 변이 시험 (MUT-R14B-01~18).

각 변이는 `scripts/rollback_guard.mjs`(r14b-1) 원본에서 정확한 문자열을 바꾼다(발생 횟수 사전 확인).
변이 적용 → 표적 시험 r14b_rb_verify.mjs(RB-120~145, 실 PG18.7 55479) 실행 → KILLED 판정
→ 원본 바이트 복원 → sha256 재확인. 변이별 결과는 results/mutations-r14b/ 에 보존한다.
사용: run_r14b_mutations.py [MUT-R14B-01,MUT-R14B-05,...]  (생략 시 전건)
"""
import hashlib, json, os, subprocess, sys, time

BASE = "/workspace/.tmp/d03_r15g"
SCRIPTS = f"{BASE}/scripts"
GUARD = f"{SCRIPTS}/rollback_guard.mjs"
RES = f"{BASE}/results/mutations-r14b"
os.makedirs(RES, exist_ok=True)

MUTANTS = [
    dict(id="MUT-R14B-01", desc="EXT-R13-05: 형상 손상 행의 독립 출처 재판정을 건너뛰고 전부 shape(--allow-untrusted 가능)로 분류(r13b-1 동작 복원)",
         old='    const provenance = independentShapeProvenance(record, rowsById);\n    if (provenance.status === "proven") {',
         new='    const provenance = { status: "proven", issue: null };\n    if (provenance.status === "proven") {'),
    dict(id="MUT-R14B-02", desc="EXT-R13-05: 손상 행 독립 재판정에서 originCorrectionId 행 id 대조 제거 → 동일 행 형상+행 id 충돌을 입증으로 통과",
         old='    if (oc !== rowId) return { status: "conflict", issue: "ORIGIN_ROW_ID_MISMATCH", envelopeVersion: 3 };',
         new='    if (false) return { status: "conflict", issue: "ORIGIN_ROW_ID_MISMATCH", envelopeVersion: 3 };'),
    dict(id="MUT-R14B-03", desc="EXT-R13-05: 손상+출처 충돌 행에 대체 초안 보존 + --allow-untrusted 허용(강제 격리 해제)",
         old='      issueClass: "provenance", provenanceStatus: provenance.status, provenanceIssue,',
         new='      issueClass: "shape", provenanceStatus: provenance.status, provenanceIssue,'),
    dict(id="MUT-R14B-04", desc="EXT-R13-05: v2 손상 봉투(출처 미결박)를 입증으로 승격 → 출처 미입증인데 기존 호환 예외 허용",
         old='    if (version === 2) return { status: "unproven", issue: "V2_ORIGIN_UNBOUND", envelopeVersion };',
         new='    if (version === 2) return { status: "proven", issue: null, envelopeVersion };'),
    dict(id="MUT-R14B-05", desc="EXT-R13-05: 미지원 봉투 버전을 출처 미입증이 아니라 입증으로 취급",
         old='    return { status: "unproven", issue: "UNSUPPORTED_ENVELOPE_VERSION", envelopeVersion };',
         new='    return { status: "proven", issue: null, envelopeVersion };'),
    dict(id="MUT-R14B-06", desc="EXT-R13-06: downgrade 트랜잭션 내부 물리 행 신원 재대조 전체 제거(행별 신원 + 신원 집합 지문 + 처리 행 수)",
         old='      const identityBefore = identitySetFingerprint(dbNow);\n      const identityAfter = identitySetFingerprint(rowsAfter);\n      const identityMismatchRows = [];\n      const valueMismatchRows = [];\n      for (const row of onDisk.rows) {\n        const dbRow = afterById.get(row.id);\n        if (!dbRow) { identityMismatchRows.push(row.id); valueMismatchRows.push(row.id); continue; }\n        if (!rowIdentityMatches(row, dbRow)) { identityMismatchRows.push(row.id); continue; }\n        if (!jsonEqual(dbRow.correctedExtracted, row.downgradedDraft)) valueMismatchRows.push(row.id);\n      }\n      if (identityMismatchRows.length > 0 || identityBefore !== identityAfter) {',
         new='      const identityBefore = identitySetFingerprint(dbNow);\n      const identityAfter = identitySetFingerprint(rowsAfter);\n      const identityMismatchRows = [];\n      const valueMismatchRows = [];\n      for (const row of onDisk.rows) {\n        const dbRow = afterById.get(row.id);\n        if (!dbRow) { valueMismatchRows.push(row.id); continue; }\n        if (!jsonEqual(dbRow.correctedExtracted, row.downgradedDraft)) valueMismatchRows.push(row.id);\n      }\n      if (false) {'),
    dict(id="MUT-R14B-07", desc="EXT-R13-06: restore-backup 트랜잭션 내부 물리 행 신원 재대조 전체 제거",
         old='      const identityBefore = identitySetFingerprint(dbNow);\n      const identityAfter = identitySetFingerprint(rowsAfter);\n      const identityFailures = [];\n      const verifyFailures = [];\n      for (const row of backup.rows) {\n        const dbRow = afterById.get(row.id);\n        if (!dbRow) { verifyFailures.push(row.id); continue; }\n        if (!rowIdentityMatches(row, dbRow)) { identityFailures.push(row.id); continue; }\n        if (!jsonEqual(dbRow.correctedExtracted, row.originalCorrectedExtracted)) verifyFailures.push(row.id);\n      }\n      if (identityFailures.length > 0 || identityBefore !== identityAfter) {',
         new='      const identityBefore = identitySetFingerprint(dbNow);\n      const identityAfter = identitySetFingerprint(rowsAfter);\n      const identityFailures = [];\n      const verifyFailures = [];\n      for (const row of backup.rows) {\n        const dbRow = afterById.get(row.id);\n        if (!dbRow) { verifyFailures.push(row.id); continue; }\n        if (!jsonEqual(dbRow.correctedExtracted, row.originalCorrectedExtracted)) verifyFailures.push(row.id);\n      }\n      if (false) {'),
    dict(id="MUT-R14B-09", desc="EXT-R13-07: COMMIT 상태와 모순되는 databaseReconciliationRequired 기존 값을 덮어쓰지 않고 통과",
         old='  } else if (result.databaseReconciliationRequired !== expectedDatabaseReconciliation) {\n    violations.push(`databaseReconciliationRequired:contradicts-commitOutcome:${result.databaseReconciliationRequired}:expected:${expectedDatabaseReconciliation}`);\n    result.databaseReconciliationRequired = expectedDatabaseReconciliation;\n  }',
         new='  }'),
    dict(id="MUT-R14B-10", desc="EXT-R13-07: rc 0 + 미해결 재대조 상태 검사 제거(정상 종료가 모순 상태를 통과)",
         old='  if (exitCode === 0 && (result.reconciliationRequired === true || result.operatorInterventionRequired === true',
         new='  if (false && (result.reconciliationRequired === true || result.operatorInterventionRequired === true'),
    dict(id="MUT-R14B-11", desc="EXT-R13-07: reconciliationRequired 와 operatorInterventionRequired 동치 강제 제거",
         old='  result.reconciliationRequired = expectedOperatorIntervention;',
         new='  /* mutated: reconciliationRequired unify removed */'),
    dict(id="MUT-R14B-12", desc="EXT-R13-07: 상태 계약 위반 시에도 rc 0 유지(종료코드 강제 제거)",
         old='  if (contracted.stateContractValid !== true && effectiveCode === 0) {',
         new='  if (false) {'),
    dict(id="MUT-R14B-13", desc="EXT-R13-08: commitConfirmed 를 COMMIT 확정에서 null 로(DB 성공 의미 혼재 재도입)",
         old='  const expectedCommitConfirmed = commitConfirmedOutcome ? true : (commitRejectedOutcome ? false : null);',
         new='  const expectedCommitConfirmed = null;'),
    dict(id="MUT-R14B-14", desc="EXT-R13-09: fallback 결과 파일을 O_EXCL 이 아닌 일반 쓰기로(기존 파일 덮어쓰기)",
         old='      fd = openSync(fallbackPathValue, fsConstants.O_WRONLY | fsConstants.O_CREAT | fsConstants.O_EXCL, 0o600);',
         new='      fd = openSync(fallbackPathValue, fsConstants.O_WRONLY | fsConstants.O_CREAT | fsConstants.O_TRUNC, 0o600);'),
    dict(id="MUT-R14B-15", desc="EXT-R13-09: fallback 경로와 백업·완료 기록 충돌 검사 제거(기존 증거 덮어쓰기 허용)",
         old='  if (forbidden.has(resolved)) {\n    info.error = `FALLBACK_PATH_CONFLICTS_${forbidden.get(resolved)}`;\n    return info;\n  }',
         new='  if (false) {\n    info.error = `FALLBACK_PATH_CONFLICTS_${forbidden.get(resolved)}`;\n    return info;\n  }'),
    dict(id="MUT-R14B-16", desc="EXT-R13-09: 전달 수단 전면 실패 시 rc 0 유지(rc 7 강제 제거)",
         old='    if (!delivered && effectiveCode === 0) { effectiveCode = 7; exitCodeEnforcedByDelivery = true; }',
         new='    if (false) { effectiveCode = 7; exitCodeEnforcedByDelivery = true; }'),
    dict(id="MUT-R14B-17", desc="EXT-R13-09: 출력 재시도에서 벽시계 마감시간 무시(무한 스핀 복원)",
         old='        const remaining = deadline - Date.now();\n        if (remaining <= 0) {',
         new='        const remaining = deadline - Date.now();\n        if (false) {'),
    dict(id="MUT-R14B-18", desc="EXT-R13-09: stdout/stderr 비차단 전환 제거 → 커널 블로킹 쓰기로 마감시간 무력화(읽지 않는 소비자에서 무한 대기)",
         old='    if (fd === 1 && process.stdout?._handle && typeof process.stdout._handle.setBlocking === "function") process.stdout._handle.setBlocking(false);',
         new='    if (false) process.stdout?._handle.setBlocking(false);'),
]

# 동등 변이(equivalent) — 같은 사실을 두 겹(행별 신원 + 신원 집합 지문)으로 검사해 한 겹만 제거하면
# 결함이 재현되지 않는다. KILLED 요구 대상이 아니며 생존 사실을 그대로 보고한다.
EQUIVALENT = [
    dict(id="MUT-R14B-EQ-01", desc="EXT-R13-06(동등): downgrade 행별 신원 대조만 제거 — 신원 집합 지문이 같은 변조를 계속 검출",
         old='        if (!rowIdentityMatches(row, dbRow)) { identityMismatchRows.push(row.id); continue; }',
         new='        if (false) { identityMismatchRows.push(row.id); continue; }'),
    dict(id="MUT-R14B-EQ-03", desc="EXT-R13-06(동등·도달 불가): downgrade 처리 행 수 검사 제거 — UPDATE 루프가 rowCount!==1 이면 즉시 예외로 원복하므로 updated≠대상 수 상태에 도달할 수 없는 방어 불변식",
         old='      if (changedRowsCount !== onDisk.rows.length) {',
         new='      if (false) {'),
    dict(id="MUT-R14B-EQ-02", desc="EXT-R13-06(동등): downgrade 신원 집합 지문 비교만 제거 — 행별 신원 대조가 같은 변조를 계속 검출",
         old='      if (identityMismatchRows.length > 0 || identityBefore !== identityAfter) {',
         new='      if (identityMismatchRows.length > 0) {'),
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
    equiv = [m for m in EQUIVALENT if only is None or m["id"] in only]
    run_set = mutants + equiv
    original = open(GUARD, "rb").read()
    orig_sha = sha256_bytes(original)
    print("ORIGINAL_SHA", orig_sha, flush=True)
    original_text = original.decode("utf-8")
    bad = []
    for m in run_set:
        try:
            apply_mutant(original_text, m)
        except Exception as e:
            bad.append(str(e))
    if bad:
        print("ANCHOR_PRECHECK_FAILED", bad, flush=True)
        sys.exit(2)
    print("ANCHOR_PRECHECK_OK", len(run_set), flush=True)
    results = []
    all_killed = True
    try:
        for m in run_set:
            mutated = apply_mutant(original_text, m)
            open(GUARD, "wb").write(mutated.encode("utf-8"))
            mut_sha = sha256_bytes(open(GUARD, "rb").read())
            tag = f"mut-{m['id']}"
            env = dict(os.environ)
            env["R10C_GUARD"] = GUARD
            env["R10C_PHASE"] = "post"
            t0 = time.time()
            proc = subprocess.run(
                ["python3", f"{SCRIPTS}/r11b_iso_runner.py", "script", "--tag", tag, "--file", "r14b_rb_verify.mjs", "--timeout", "240"],
                cwd=SCRIPTS, env=env, capture_output=True, text=True, timeout=290)
            open(GUARD, "wb").write(original)
            restored_sha = sha256_bytes(open(GUARD, "rb").read())
            out_json = f"{BASE}/results/{tag}/r14b-rb.json"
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
            if not killed and m["id"] in {x["id"] for x in mutants}:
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
    killed_mutants = [r["id"] for r in results if r.get("killed") and r["id"] in {m["id"] for m in mutants}]
    survived_mutants = [r["id"] for r in results if not r.get("killed") and r["id"] in {m["id"] for m in mutants}]
    equiv_survived = [r["id"] for r in results if not r.get("killed") and r["id"] in {m["id"] for m in equiv}]
    out = {"guard": GUARD, "originalSha256": orig_sha, "finalSha256": final_sha,
           "restoredIdentical": final_sha == orig_sha,
           "total": len(results), "killed": len(killed_mutants),
           "survived": survived_mutants, "equivalentSurvived": equiv_survived, "results": results}
    suffix = "" if only is None else "-" + "-".join(sorted(x.replace("MUT-R14B-", "") for x in only))
    json.dump(out, open(f"{RES}/summary{suffix}.json", "w"), ensure_ascii=False, indent=1)
    print("SUMMARY", json.dumps({k: out[k] for k in ("originalSha256", "finalSha256", "restoredIdentical", "total", "killed", "survived", "equivalentSurvived")}, ensure_ascii=False))
    sys.exit(0 if (all_killed and out["restoredIdentical"]) else 1)


if __name__ == "__main__":
    main()
