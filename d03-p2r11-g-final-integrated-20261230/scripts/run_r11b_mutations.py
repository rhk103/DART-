#!/usr/bin/env python3
"""D-03 P2-R11-B — 신규 변이 시험 (MUT-R11B-01~19).

각 변이는 `scripts/rollback_guard.mjs`(r11b-1) 원본에서 정확한 문자열을 바꾼다(발생 횟수 사전 확인).
변이 적용 → 표적 시험 r11b_rb_verify.mjs(RB-74~87, 실 PG18.7 55467) 실행 → KILLED 판정
→ 원본 바이트 복원 → sha256 재확인. 변이별 결과는 results/mutations-r11b/ 에 보존한다.
"""
import hashlib, json, os, subprocess, sys, time

BASE = "/workspace/.tmp/d03_r11g"
SCRIPTS = f"{BASE}/scripts"
GUARD = f"{SCRIPTS}/rollback_guard.mjs"
RES = f"{BASE}/results/mutations-r11b"
os.makedirs(RES, exist_ok=True)

MUTANTS = [
    dict(id="MUT-R11B-01", desc="EXT-R10-14: 테이블 OID 조회를 current_schema() 로 되돌림",
         old='''      `SELECT c.oid::text AS oid FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = $1 AND c.relname = $2`, [TARGET.schema, TARGET.table]);''',
         new='''      `SELECT c.oid::text AS oid FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = current_schema() AND c.relname = $1`, [TARGET.table]);'''),
    dict(id="MUT-R11B-02", desc="EXT-R10-14: 열 정보 조회를 current_schema() 로 되돌림",
         old='''      `SELECT column_name, data_type, is_nullable FROM information_schema.columns
        WHERE table_schema = $1 AND table_name = $2
        ORDER BY ordinal_position`, [TARGET.schema, TARGET.table]);''',
         new='''      `SELECT column_name, data_type, is_nullable FROM information_schema.columns
        WHERE table_schema = current_schema() AND table_name = $1
        ORDER BY ordinal_position`, [TARGET.table]);'''),
    dict(id="MUT-R11B-03", desc="EXT-R10-14: 신원 schema 필드를 관측 current_schema() 로 채움",
         old='''    schema: TARGET.schema,
    currentSchemaObserved: server.current_schema_observed ?? null,''',
         new='''    schema: server.current_schema_observed ?? null,
    currentSchemaObserved: server.current_schema_observed ?? null,'''),
    dict(id="MUT-R11B-04", desc="EXT-R10-14: advisory lock 키를 current_schema() 로 되돌림",
         old='''  await client.query(`SELECT pg_advisory_xact_lock(hashtext('d03_rollback_guard'), hashtext(current_database() || ':' || $1::text))`, [TARGET.schema]);''',
         new='''  await client.query(`SELECT pg_advisory_xact_lock(hashtext('d03_rollback_guard'), hashtext(current_database() || ':' || current_schema()))`);'''),
    dict(id="MUT-R11B-05", desc="EXT-R10-15: check 의 legacyCodeStartAllowed 를 데이터 호환만으로 결정",
         old='''      legacyCompatibilityVerified: false,
      legacyCodeStartAllowed: false,
      operationalEvidenceComplete: false,''',
         new='''      legacyCompatibilityVerified: false,
      legacyCodeStartAllowed: dataCompatibleWithLegacyCode,
      operationalEvidenceComplete: false,'''),
    dict(id="MUT-R11B-06", desc="EXT-R10-15: check identityStatus.verdict 를 NOT_APPLICABLE 로 되돌림",
         old='''        verdict: "UNVERIFIED", code: "CHECK_MODE_NO_APPROVED_REFERENCE_IDENTITY",''',
         new='''        verdict: "NOT_APPLICABLE", code: "CHECK_MODE_NO_APPROVED_REFERENCE_IDENTITY",'''),
    dict(id="MUT-R11B-07", desc="EXT-R10-15: check legacyCompatibilityVerified=true 오보고",
         old='''      legacyCompatibilityVerified: false,
      legacyCodeStartAllowed: false,
      operationalEvidenceComplete: false,
      operationalCutoverReady: false,
      operationalCutoverComplete: false,
      rollbackAllowed: summary.rollbackSafeWithoutDowngrade,''',
         new='''      legacyCompatibilityVerified: true,
      legacyCodeStartAllowed: false,
      operationalEvidenceComplete: false,
      operationalCutoverReady: false,
      operationalCutoverComplete: false,
      rollbackAllowed: summary.rollbackSafeWithoutDowngrade,'''),
    dict(id="MUT-R11B-08", desc="EXT-R10-16: 서버 관측 스냅샷 설정 검증을 null 여부만으로 완화",
         old='''  const snapshotServerSettingsVerified = serverIsolation === "repeatable read" && serverReadOnly === true;''',
         new='''  const snapshotServerSettingsVerified = serverIsolation !== null || serverReadOnly !== null;'''),
    dict(id="MUT-R11B-09", desc="EXT-R10-16: 외부 재확인(downgrade) ok 판정에서 snapshotConsistencyConfirmed 요구 제거",
         old='''      ok: identityStatus.verdict === "MATCH" && c.rows[0].n === 0
        && mismatchIds.length === 0 && identityMismatchIds.length === 0
        && snapshot?.snapshotConsistencyConfirmed === true,''',
         new='''      ok: identityStatus.verdict === "MATCH" && c.rows[0].n === 0
        && mismatchIds.length === 0 && identityMismatchIds.length === 0,'''),
    dict(id="MUT-R11B-10", desc="EXT-R10-16: 재대조 apparentState 의 SNAPSHOT_NOT_CONFIRMED 게이트 제거(downgrade·restore)",
         old='''    else if (!recon.snapshotConsistencyConfirmed) recon.apparentState = "SNAPSHOT_NOT_CONFIRMED";''',
         new='''    else if (false) recon.apparentState = "SNAPSHOT_NOT_CONFIRMED";''',
         count=2),
    dict(id="MUT-R11B-11", desc="EXT-R10-16: beginConsistentSnapshot 이 관측 불일치/조회 실패도 confirmed=true 로 승격",
         old='''    snapshotServerSettingsVerified, snapshotConsistencyConfirmed: snapshotServerSettingsVerified,
    snapshotSettingsError,''',
         new='''    snapshotServerSettingsVerified: true, snapshotConsistencyConfirmed: true,
    snapshotSettingsError,'''),
    dict(id="MUT-R11B-12", desc="EXT-R10-17: 완료 기록 부모 디렉터리 fsync 생략",
         old='''      dirFsyncResult = fsyncDirectory(dirname(path), "commit-record");
      stages.dirFsync = true;''',
         new='''      dirFsyncResult = { status: "ok", code: null };
      stages.dirFsync = true;'''),
    dict(id="MUT-R11B-13", desc="EXT-R10-17: 완료 기록 재읽기·sha256·필드 대조 생략",
         old='''    // 재읽기 검증 — 바이트 동일성 · sha256 · 필수 필드
    if (tokens.includes("commit-record-readback-corrupt")) {''',
         new='''    return { durable: true, sha256: expectedSha, bytes: bytes.length, fileFsync: true, dirFsync: dirFsyncResult.status, dirFsyncDetail: dirFsyncResult, readBackVerified: true, fieldsVerified: true, stages };
    // 재읽기 검증 — 바이트 동일성 · sha256 · 필수 필드
    if (tokens.includes("commit-record-readback-corrupt")) {'''),
    dict(id="MUT-R11B-14", desc="EXT-R10-17: 완료 기록을 배타 생성(O_EXCL) 대신 덮어쓰기(O_TRUNC)로",
         old='''      fd = openSync(path, fsConstants.O_WRONLY | fsConstants.O_CREAT | fsConstants.O_EXCL, 0o600);
      created = true;
      stages.created = true;''',
         new='''      fd = openSync(path, fsConstants.O_WRONLY | fsConstants.O_CREAT | fsConstants.O_TRUNC, 0o600);
      created = true;
      stages.created = true;'''),
    dict(id="MUT-R11B-15", desc="EXT-R10-17: 완료 기록 실패를 commitRecordDurable=true 로 오보고",
         old='''        commitRecordDurable = false;
        commitRecordWriteError = String(error?.code ?? "ERR");''',
         new='''        commitRecordDurable = true;
        commitRecordWriteError = String(error?.code ?? "ERR");'''),
    dict(id="MUT-R11B-16", desc="EXT-R10-18: 운영 증거 미완료 COMMITTED 의 rc 6 제거(rc 0)",
         old='''      const downgradeExitCode = recheckOk ? (operationalEvidenceComplete ? 0 : 6) : 5;''',
         new='''      const downgradeExitCode = recheckOk ? 0 : 5;'''),
    dict(id="MUT-R11B-17", desc="EXT-R10-18: downgrade legacyCodeStartAllowed 에서 운영 증거 완성 요구 제거",
         old='''      const legacyCodeStartAllowed = recheckOk && legacyCompatible && commitRecordDurable;''',
         new='''      const legacyCodeStartAllowed = recheckOk && legacyCompatible;'''),
    dict(id="MUT-R11B-18", desc="EXT-R10-14: downgrade 의 TARGET_TABLE_ABSENT 차단 비활성",
         old='''    if (targetIdentity.tableOid === null) {
      out({ mode, toolVersion: TOOL_VERSION,
        error: "target table not found in target schema (explicit schema lookup; search_path independent)",
        code: "TARGET_TABLE_ABSENT", targetIdentity,
        commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
        rollbackAllowed: false, operationSucceeded: false, remainingV2Count: null, remainingEnvelopeRows: null,''',
         new='''    if (false && targetIdentity.tableOid === null) {
      out({ mode, toolVersion: TOOL_VERSION,
        error: "target table not found in target schema (explicit schema lookup; search_path independent)",
        code: "TARGET_TABLE_ABSENT", targetIdentity,
        commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
        rollbackAllowed: false, operationSucceeded: false, remainingV2Count: null, remainingEnvelopeRows: null,'''),
    dict(id="MUT-R11B-19", desc="EXT-R10-18: 준비 조건 충족 시 operationalCutoverReady=true 로 오보고",
         old='''        operationalCutoverReady: false,
        operationalCutoverPrerequisitesMet,''',
         new='''        operationalCutoverReady: operationalCutoverPrerequisitesMet,
        operationalCutoverPrerequisitesMet,'''),
]


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def main():
    original = open(GUARD, "rb").read()
    orig_sha = sha256_bytes(original)
    print("ORIGINAL_SHA", orig_sha, flush=True)
    original_text = original.decode("utf-8")
    # 사전 검증: 모든 변이의 앵커가 기대 횟수만큼 정확히 존재하는지 먼저 확인한다.
    bad = []
    for m in MUTANTS:
        cnt = original_text.count(m["old"])
        expect = m.get("count", 1)
        if cnt != expect:
            bad.append((m["id"], cnt, expect))
    if bad:
        print("ANCHOR_PRECHECK_FAILED", bad, flush=True)
        sys.exit(2)
    print("ANCHOR_PRECHECK_OK", len(MUTANTS), flush=True)
    results = []
    all_killed = True
    try:
        for m in MUTANTS:
            text = original_text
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
                ["python3", f"{SCRIPTS}/r11b_iso_runner.py", "script", "--tag", tag, "--file", "r11b_rb_verify.mjs", "--timeout", "120"],
                cwd=SCRIPTS, env=env, capture_output=True, text=True, timeout=200)
            # restore original immediately after the run
            open(GUARD, "wb").write(original)
            restored_sha = sha256_bytes(open(GUARD, "rb").read())
            out_json = f"{BASE}/results/{tag}/r11b-rb.json"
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
