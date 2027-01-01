#!/usr/bin/env python3
"""D-03 P2-R8-C — 신규 변이 시험 (MUT-R8C-01~14).

각 변이는 원본 파일에서 정확한 문자열 1곳을 바꾼다. 변이 적용 → 검출기 실행 → KILLED 판정 → 원본 바이트 복원 → sha 검증.
검출기:
  ht     = scripts/r8c_ht_probe.mjs (순수 모듈, 재빌드 dist 대상)
  unit   = artifacts/api-server/test/d03-r8c-restore-attribution.test.mjs
  route  = scripts/r8c_route_verify.mjs (실 PG18.7 55467 + 실 HTTP)
  rb     = scripts/r8c_rb_verify.mjs (실 PG18.7 55467 + 가드)
"""
import hashlib, json, os, re, subprocess, sys, time

BASE = "/workspace/.tmp/d03_r11g"
TREE = f"{BASE}/dart"
API = f"{TREE}/artifacts/api-server"
LIB = f"{API}/src/lib/correction-history-snapshot.ts"
REPORTS = f"{API}/src/routes/admin/reports.ts"
GUARD = f"{BASE}/scripts/rollback_guard.mjs"
NODE = "/workspace/.tools/node22/bin/node"
RES = f"{BASE}/results/mutations"
os.makedirs(RES, exist_ok=True)

MUTANTS = [
    # ── lib: 이력 귀속 fail-closed ────────────────────────────────────────────
    dict(id="MUT-R8C-01", target=LIB, detector="ht", desc="기대 공시 ID 있는데 행 disclosureId 누락 → 통과(비교 생략)",
         old='''    if (disclosureId === null) return { status: "unverified", issue: "DISCLOSURE_IDENTITY_ABSENT" };
    if (disclosureId !== context.expectedDisclosureId) {''',
         new='''    if (disclosureId !== null && disclosureId !== context.expectedDisclosureId) {'''),
    dict(id="MUT-R8C-02", target=LIB, detector="ht", desc="접수번호 최빈값 동률 → 정상 확정 허용",
         old='''  if (context.scopeReceiptAmbiguous === true) return { status: "unverified", issue: "RECEIPT_SCOPE_AMBIGUOUS" };''',
         new='''  if (context.scopeReceiptAmbiguous === true && false) return { status: "unverified", issue: "RECEIPT_SCOPE_AMBIGUOUS" };'''),
    dict(id="MUT-R8C-03", target=LIB, detector="ht", desc="scopeRows 중복 ID → 마지막 행 자동 선택 허용",
         old='''  if (context.scopeRowsDuplicate === true) return { status: "unverified", issue: "SCOPE_ROWS_DUPLICATE" };''',
         new='''  if (context.scopeRowsDuplicate === true && false) return { status: "unverified", issue: "SCOPE_ROWS_DUPLICATE" };'''),
    dict(id="MUT-R8C-04", target=LIB, detector="ht", desc="partial(대상 범위 밖)을 직접 복원 결정으로 허용",
         old='''    if (attribution.status === "partial") {
      // partial(대상이 공급 범위 밖)도 미검증으로 거부한다 — 직접 복원 결정을 내리지 않는다(EXT-R7-09/10).''',
         new='''    if (attribution.status === "partial" && false) {
      // partial(대상이 공급 범위 밖)도 미검증으로 거부한다 — 직접 복원 결정을 내리지 않는다(EXT-R7-09/10).'''),
    dict(id="MUT-R8C-05", target=LIB, detector="ht", desc="엄격 조회에서 partial 스냅샷 은닉 제거(검증 완료로 오인)",
         old='''  const strictScope = context.expectedReceiptNo != null || context.expectedDisclosureId != null || scopeComplete;''',
         new='''  const strictScope = false;'''),
    # ── routes/reports.ts ─────────────────────────────────────────────────────
    dict(id="MUT-R8C-06", target=REPORTS, detector="route", desc="이력 조회에서 범위 사실 미전달(partial 스냅샷 노출)",
         old='''  res.json(describeExtractionCorrectionHistory(rows, {
    expectedSource: "disclosure",
    expectedReceiptNo: report[0].receiptNo,
    expectedDisclosureId: report[0].id,
    scopeComplete: rows.length < 50,
  }));''',
         new='''  res.json(describeExtractionCorrectionHistory(rows, { expectedSource: "disclosure" }));'''),
    dict(id="MUT-R8C-07", target=REPORTS, detector="route", desc="참조 대상 조회에 공시 범위 필터를 다시 넣음(타 공시 대상이 404로 숨음)",
         old='''          .where(eq(dartDisclosureExtractionCorrections.id, restoreDecoded.restoreOfCorrectionId))''',
         new='''          .where(and(eq(dartDisclosureExtractionCorrections.id, restoreDecoded.restoreOfCorrectionId),
            eq(dartDisclosureExtractionCorrections.disclosureId, row.id)))'''),
    # ── rollback_guard.mjs ────────────────────────────────────────────────────
    dict(id="MUT-R8C-08", target=GUARD, detector="rb", desc="백업 디렉터리 내구성 실패를 무시하고 진행(EXT-R7-11)",
         old='''    const dirFsyncResult = fsyncDirectory(dirname(path));''',
         new='''    let dirFsyncResult = { status: "ok", code: null };
    try { dirFsyncResult = fsyncDirectory(dirname(path)); } catch { dirFsyncResult = { status: "ignored", code: "IGNORED" }; }'''),
    dict(id="MUT-R8C-09", target=GUARD, detector="rb", desc="COMMIT 예외를 전부 ROLLED_BACK 으로 단정(EXT-R7-12)",
         old='''        commitOutcome = serverRejectedCommit(error) ? "ROLLED_BACK" : "COMMIT_OUTCOME_UNKNOWN";
      }
      const committedAt = new Date().toISOString();''',
         new='''        commitOutcome = "ROLLED_BACK";
      }
      const committedAt = new Date().toISOString();'''),
    dict(id="MUT-R8C-10", target=GUARD, detector="rb", desc="신원 UNVERIFIED 를 MATCH 로 승격(EXT-R7-13)",
         old='''  const verdict = mismatches.length > 0 ? "MISMATCH" : (blockingUnverified.length > 0 ? "UNVERIFIED" : "MATCH");''',
         new='''  const verdict = mismatches.length > 0 ? "MISMATCH" : "MATCH";'''),
    dict(id="MUT-R8C-11", target=GUARD, detector="rb", desc="락 획득 후 신원 재확인 제거(EXT-R7-13 후반)",
         old='''      const drift = identityChanged(targetIdentity, lockedIdentity);
      if (drift.length > 0) {
        try { await client.query("ROLLBACK"); } catch {}
        txOpen = false;
        out({
          mode, toolVersion: TOOL_VERSION, error: "target identity changed while acquiring write lock",
          code: "TARGET_IDENTITY_CHANGED", identityDrift: drift, databaseChanged: false, dbChanged: 0,''',
         new='''      const drift = [];
      if (drift.length > 0) {
        try { await client.query("ROLLBACK"); } catch {}
        txOpen = false;
        out({
          mode, toolVersion: TOOL_VERSION, error: "target identity changed while acquiring write lock",
          code: "TARGET_IDENTITY_CHANGED", identityDrift: drift, databaseChanged: false, dbChanged: 0,'''),
    dict(id="MUT-R8C-12", target=GUARD, detector="rb", desc="운영 전환 원자성을 보장으로 표기(EXT-R7-14)",
         old='''    operationalCutover: {
      atomic: false,
      guaranteed: false,''',
         new='''    operationalCutover: {
      atomic: true,
      guaranteed: true,'''),
    dict(id="MUT-R8C-13", target=GUARD, detector="rb", desc="커밋 후 재확인 실패를 COMMITTED 로 보고",
         old='''      const finalOutcome = recheckOk ? "COMMITTED" : "COMMITTED_RECHECK_FAILED";
      let commitRecordPath = null;''',
         new='''      const finalOutcome = "COMMITTED";
      let commitRecordPath = null;'''),
    dict(id="MUT-R8C-14", target=GUARD, detector="rb", desc="COMMIT 불명확 시 별도 연결 재대조 제거",
         old='''        const reconciliation = await reconcileDowngradeOutcome(onDisk.rows);''',
         new='''        const reconciliation = { performed: false, apparentState: "ROLLED_BACK" };'''),
]


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run(cmd, timeout=300, cwd=None, env=None):
    t0 = time.time()
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
    return {"cmd": cmd, "rc": r.returncode, "out": (r.stdout or "")[-6000:], "err": (r.stderr or "")[-3000:],
            "sec": round(time.time() - t0, 1)}


def node_env():
    env = dict(os.environ)
    env["PATH"] = "/workspace/.tools/node22/bin:/usr/local/bin:/usr/bin:/bin"
    return env


def rebuild():
    r1 = run([NODE, f"{TREE}/node_modules/typescript/bin/tsc", "--build"], cwd=TREE, env=node_env(), timeout=300)
    if r1["rc"] != 0:
        return {"stage": "tsc", **r1}
    r2 = run([NODE, "./build.mjs"], cwd=API, env=node_env(), timeout=300)
    return {"stage": "build", "tsc": r1["rc"], **r2}


def detector_run(kind):
    env = dict(os.environ)
    env["PATH"] = "/workspace/.tools/node22/bin:/usr/local/bin:/usr/bin:/bin"
    if kind == "ht":
        out = f"{RES}/ht-mutant.json"
        r = run([NODE, f"{BASE}/scripts/r8c_ht_probe.mjs",
                 f"file://{API}/dist/lib/correction-history-snapshot.mjs", out, "mutant"], env=env, timeout=120)
        return {"detector": "ht-probe", "killed": r["rc"] != 0, **r}
    if kind == "unit":
        r = run([NODE, "--test", "--test-reporter=tap", "test/d03-r8c-restore-attribution.test.mjs"], cwd=API, env=env, timeout=180)
        return {"detector": "r8c-unit", "killed": r["rc"] != 0, **r}
    tag = "mut-" + str(int(time.time() * 1000) % 1000000)
    if kind == "route":
        script = f"{BASE}/scripts/r8c_route_verify.mjs"
        cmd = [sys.executable, f"{BASE}/scripts/r8c_iso_runner.py", "script", "--tag", tag, "--file", script, "--timeout", "240"]
        env["R7C_PHASE"] = "post"
        env["R7C_GUARD"] = GUARD
        r = run(cmd, cwd=f"{BASE}/scripts", env=env, timeout=290)
        killed = r["rc"] != 0
        # 결과 JSON 의 failedCases 로 어떤 검사가 잡았는지 남긴다.
        detail = None
        path = f"{BASE}/results/{tag}/r8c-route.json"
        if os.path.exists(path):
            detail = json.load(open(path)).get("summary")
        return {"detector": "route-verify", "killed": killed, "summary": detail, "rc": r["rc"], "out": r["out"][-2000:], "sec": r["sec"]}
    if kind == "rb":
        script = f"{BASE}/scripts/r8c_rb_verify.mjs"
        cmd = [sys.executable, f"{BASE}/scripts/r8c_iso_runner.py", "script", "--tag", tag, "--file", script, "--timeout", "260"]
        env["R7C_PHASE"] = "post"
        env["R7C_GUARD"] = GUARD
        env.pop("R8C_PHASE", None)
        r = run(cmd, cwd=f"{BASE}/scripts", env=env, timeout=300)
        killed = r["rc"] != 0
        detail = None
        path = f"{BASE}/results/{tag}/r8c-rb.json"
        if os.path.exists(path):
            detail = json.load(open(path)).get("summary")
        return {"detector": "rb-verify", "killed": killed, "summary": detail, "rc": r["rc"], "out": r["out"][-2000:], "sec": r["sec"]}
    raise SystemExit(f"unknown detector {kind}")


def main():
    only = sys.argv[1:] or None
    originals = {}
    for path in (LIB, REPORTS, GUARD):
        originals[path] = {"bytes": open(path, "rb").read(), "sha": sha(path)}
    before = {p: originals[p]["sha"] for p in originals}
    results = []
    for mut in MUTANTS:
        if only and mut["id"] not in only:
            continue
        path = mut["target"]
        src = originals[path]["bytes"].decode("utf-8")
        assert mut["old"] in src, f"{mut['id']}: anchor not found in {path}"
        assert src.count(mut["old"]) == 1, f"{mut['id']}: anchor not unique in {path}"
        mutated = src.replace(mut["old"], mut["new"])
        open(path, "w").write(mutated)
        rec = {"id": mut["id"], "desc": mut["desc"], "target": os.path.relpath(path, TREE) if path.startswith(TREE) else path}
        try:
            if path != GUARD:
                build = rebuild()
                rec["build"] = {"tsc": build.get("tsc"), "rc": build.get("rc")}
                if build.get("rc") != 0:
                    rec.update({"killed": True, "note": "mutant failed to build (compile-time detection)", "buildTail": build.get("out", "")[-800:]})
                    results.append(rec)
                    continue
            det = detector_run(mut["detector"])
            rec.update({"killed": det["killed"], "detector": det["detector"], "summary": det.get("summary"), "sec": det.get("sec")})
            if not det["killed"]:
                rec["survivorDetail"] = det.get("out", "")[-1200:]
        finally:
            open(path, "wb").write(originals[path]["bytes"])
        results.append(rec)
        print(json.dumps({k: rec[k] for k in ("id", "killed", "detector") if k in rec} | {"summary": rec.get("summary")}, ensure_ascii=False), flush=True)
    # 원복 확인: 원본 바이트·sha 복원 + 재빌드
    restored = {}
    for path in (LIB, REPORTS, GUARD):
        restored[os.path.basename(path)] = {"shaBefore": before[path], "shaAfter": sha(path),
                                            "bytesEqual": open(path, "rb").read() == originals[path]["bytes"]}
    rebuild_info = rebuild()
    path_out = f"{BASE}/results/mutations-r8c.json"
    merged = {}
    if os.path.exists(path_out):
        try:
            prev = json.load(open(path_out))
            for item in prev.get("mutants", []):
                merged[item["id"]] = item
        except Exception:
            merged = {}
    for item in results:
        merged[item["id"]] = item
    all_items = [merged[k] for k in sorted(merged)]
    out = {
        "schema": "d03-r8c-mutations-v1", "at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "summary": {"total": len(all_items), "killed": sum(1 for r in all_items if r.get("killed")),
                    "survived": [r["id"] for r in all_items if not r.get("killed")]},
        "mutants": all_items, "restoration": restored, "rebuildAfterRestore": {"rc": rebuild_info.get("rc")},
    }
    with open(path_out, "w") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print("SUMMARY", json.dumps(out["summary"], ensure_ascii=False))
    print("RESTORATION", json.dumps(restored, ensure_ascii=False))
    print("REBUILD", rebuild_info.get("rc"))


if __name__ == "__main__":
    main()
