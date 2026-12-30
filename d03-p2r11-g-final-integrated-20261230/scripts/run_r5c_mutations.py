#!/usr/bin/env python3
"""D-03 R5-C mutation run — apply each mutation to isolated tree, rebuild, run unit + H-01~14, restore."""
import hashlib, json, os, re, subprocess, sys, time

BASE = "/workspace/.tmp/d03_r11g"
TREE = f"{BASE}/dart"
API = f"{TREE}/artifacts/api-server"
SCRIPTS = f"{BASE}/scripts"
RES = f"{BASE}/results"
NODE_ENV = dict(os.environ)
NODE_ENV["PATH"] = "/workspace/.tools/node22/bin:/usr/local/bin:/usr/bin:/bin"

MUTATIONS = [
    {
        "id": "MUT-R5C-01", "target": "EXT-R4-12", "desc": "restoreCorrectionId 형상 오류(invalid)를 미제공(absent)으로 합침 → 일반 정정으로 떨어짐",
        "file": "artifacts/api-server/src/lib/correction-history-snapshot.ts",
        "anchor": '  return { kind: "invalid", rawType: jsonTypeName(raw), rawPreview: preview.slice(0, 60) };',
        "replace": '  return { kind: "absent" };',
    },
    {
        "id": "MUT-R5C-02", "target": "EXT-R4-10", "desc": "레거시 이력(봉투 없음)을 DIRECT 로 해독하고 제출 초안을 afterStored 스냅샷으로 승격",
        "file": "artifacts/api-server/src/lib/correction-history-snapshot.ts",
        "anchor": '''    kind: "legacy",
    submittedDraft: isPlainJsonObject(raw) ? raw : {},
    afterStored: null,
    source: null,
    operation: null,
    restoreOfCorrectionId: null,
    issue: null,''',
        "replace": '''    kind: "direct",
    submittedDraft: isPlainJsonObject(raw) ? raw : {},
    afterStored: isPlainJsonObject(raw) ? raw : {},
    source: "disclosure",
    operation: "EDIT",
    restoreOfCorrectionId: null,
    issue: null,''',
    },
    {
        "id": "MUT-R5C-03", "target": "EXT-R4-10", "desc": "복원 대상 원천 불일치(SOURCE_MISMATCH) 검사 비활성",
        "file": "artifacts/api-server/src/lib/correction-history-snapshot.ts",
        "anchor": "    if (decoded.source !== context.expectedSource) {",
        "replace": "    if (false && decoded.source !== context.expectedSource) {",
    },
    {
        "id": "MUT-R5C-04", "target": "EXT-R4-10", "desc": "이력 봉투 버전 검사 비활성(미지원 버전도 direct 로 해독)",
        "file": "artifacts/api-server/src/lib/correction-history-snapshot.ts",
        "anchor": "    if (marker !== CORRECTION_HISTORY_ENVELOPE_VERSION) {",
        "replace": "    if (false) {",
    },
    {
        "id": "MUT-R5C-05", "target": "EXT-R4-12", "desc": "reports 복원 대상 조회에서 disclosureId 범위 제거(다른 보고서 이력 ID 교차 조회)",
        "file": "artifacts/api-server/src/routes/admin/reports.ts",
        "anchor": '''        .where(and(
          eq(dartDisclosureExtractionCorrections.id, restoreCorrectionId),
          eq(dartDisclosureExtractionCorrections.disclosureId, row.id),
        ))''',
        "replace": '''        .where(and(
          eq(dartDisclosureExtractionCorrections.id, restoreCorrectionId),
          sql`true`,
        ))''',
    },
    {
        "id": "MUT-R5C-06", "target": "EXT-R4-10", "desc": "reports 복원의 '현재 저장본과 동일 → 변경 없음' 검사 제거",
        "file": "artifacts/api-server/src/routes/admin/reports.ts",
        "anchor": '''      if (correctionJsonMatches(row.extracted, snapshot)) {
        return { kind: "restore_no_change" as const };
      }''',
        "replace": '''      if (false && correctionJsonMatches(row.extracted, snapshot)) {
        return { kind: "restore_no_change" as const };
      }''',
    },
    {
        "id": "MUT-R5C-07", "target": "EXT-R4-10", "desc": "reports 정정 이력 봉투 afterStored 에 저장 직후 실제값 대신 제출 초안을 기록",
        "file": "artifacts/api-server/src/routes/admin/reports.ts",
        "anchor": '''      correctedExtracted: encodeCorrectionHistoryEnvelope({
        submittedDraft: body.data.extracted,
        afterStored: updatedRow.extracted as Record<string, unknown>,
        source: "disclosure",
        operation: "EDIT",
        restoreOfCorrectionId: null,
      }) as unknown as Record<string, unknown>,''',
        "replace": '''      correctedExtracted: encodeCorrectionHistoryEnvelope({
        submittedDraft: body.data.extracted,
        afterStored: body.data.extracted,
        source: "disclosure",
        operation: "EDIT",
        restoreOfCorrectionId: null,
      }) as unknown as Record<string, unknown>,''',
    },
    {
        "id": "MUT-R5C-08", "target": "EXT-R4-10", "desc": "이력 조회에서 레거시 추정 근거를 항상 CURRENT_INFERRED 로 표기(다음 행 참조 무시)",
        "file": "artifacts/api-server/src/lib/correction-history-snapshot.ts",
        "anchor": '        : hasLaterRow ? "NEXT_BEFORE_INFERRED" : "CURRENT_INFERRED";',
        "replace": '        : "CURRENT_INFERRED";',
    },
    {
        "id": "MUT-R5C-09", "target": "EXT-R4-10", "desc": "직접 스냅샷 복원이 afterStored 대신 제출 초안(submittedDraft)을 저장",
        "file": "artifacts/api-server/src/lib/correction-history-snapshot.ts",
        "anchor": '''    return {
      kind: "direct",
      snapshot: decoded.afterStored,''',
        "replace": '''    return {
      kind: "direct",
      snapshot: decoded.submittedDraft,''',
    },
    {
        "id": "MUT-R5C-10", "target": "EXT-R4-11", "desc": "레거시 추정 근거 판정의 '더 나중 이력 존재' 조건 반전",
        "file": "artifacts/api-server/src/routes/admin/reports.ts",
        "anchor": '''      const restoreDecision = resolveCorrectionRestoreTarget(restoreTargetRow, {
        expectedSource: "disclosure",
        hasLaterRow: laterRows.length > 0,
      });''',
        "replace": '''      const restoreDecision = resolveCorrectionRestoreTarget(restoreTargetRow, {
        expectedSource: "disclosure",
        hasLaterRow: laterRows.length === 0,
      });''',
    },
]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def changed_files():
    out = subprocess.run(["git", "diff", "--name-only", "r4g"], cwd=TREE, capture_output=True, text=True, check=True).stdout
    return sorted(l.strip() for l in out.splitlines() if l.strip())


def source_manifest_hash():
    rows = []
    for rel in changed_files():
        p = os.path.join(TREE, rel)
        if os.path.isfile(p):
            rows.append((rel, sha256_file(p)))
    text = "".join(f"{h}  {r}\n" for r, h in rows)
    return hashlib.sha256(text.encode()).hexdigest(), rows


def dist_manifest(normalize=True):
    dist = f"{API}/dist"
    rows = []
    for root, _dirs, fs in os.walk(dist):
        for f in fs:
            p = os.path.join(root, f)
            rel = os.path.relpath(p, dist).replace(os.sep, "/")
            data = open(p, "rb").read()
            if normalize and rel in ("app.mjs", "index.mjs", "routes/health.mjs"):
                text = data.decode("utf-8", "replace")
                text = re.sub(r"version=\d{8}-\d{4}", "version=<STAMP>", text)
                text = re.sub(r"buildTime=\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+09:00", "buildTime=<STAMP>", text)
                # 빌드 스탬프 3토큰(injected = { version, commit, buildTime })만 정규화한다(그 외 코드·데이터 불변).
                text = re.sub(r'version: true \? "\d{8}-\d{4}" : ""', 'version: true ? "<STAMP>" : ""', text)
                text = re.sub(r'commit: true \? "[0-9a-f]+" : ""', 'commit: true ? "<STAMP>" : ""', text)
                text = re.sub(r'buildTime: true \? "[0-9T:+\-]+" : ""', 'buildTime: true ? "<STAMP>" : ""', text)
                data = text.encode("utf-8")
            rows.append((rel, hashlib.sha256(data).hexdigest()))
    rows.sort()
    text = "".join(f"{h}  {r}\n" for r, h in rows)
    return hashlib.sha256(text.encode()).hexdigest(), len(rows)


def build_api(log_name):
    r = subprocess.run(["/workspace/.tools/node22/bin/node", "./build.mjs"], cwd=API, env=NODE_ENV, capture_output=True, text=True, timeout=240)
    open(f"{BASE}/logs/{log_name}", "w").write(r.stdout + "\n" + r.stderr)
    return r.returncode


def run_unit():
    r = subprocess.run(["/workspace/.tools/node22/bin/node", "--test", "test/d03-r5c-history-restore.test.mjs"], cwd=API, env=NODE_ENV, capture_output=True, text=True, timeout=120)
    return r.returncode, (r.stdout + "\n" + r.stderr)[-2000:]


def run_h(tag):
    env = dict(NODE_ENV)
    env["R5C_PHASE"] = "post"
    r = subprocess.run([sys.executable, f"{SCRIPTS}/r5g_run.py", "script", "--tag", tag, "--file", f"{SCRIPTS}/r5g_h_verify.mjs", "--timeout", "200"],
                       cwd=BASE, env=env, capture_output=True, text=True, timeout=260)
    out = f"{RES}/{tag}/r5c-h.json"
    failed = []
    checks = None
    if os.path.exists(out):
        try:
            d = json.load(open(out))
            s = d.get("summary", {})
            failed = s.get("failedCases", [])
            checks = f"{s.get('checksPass')}/{s.get('checks')}"
        except Exception:
            pass
    return r.returncode, failed, checks


def main():
    os.makedirs(RES, exist_ok=True)
    src_base, rows_base = source_manifest_hash()
    dist_base_norm, dist_n = dist_manifest(True)
    print("baseline source manifest", src_base, "files", len(rows_base), "dist(norm)", dist_base_norm, dist_n, flush=True)
    results = {"startedAt": time.time(), "baselineSourceManifest": src_base, "baselineDistNormalized": dist_base_norm, "distFiles": dist_n, "mutations": []}
    for m in MUTATIONS:
        p = os.path.join(TREE, m["file"])
        original = open(p, "r", encoding="utf-8").read()
        before_sha = hashlib.sha256(original.encode()).hexdigest()
        cnt = original.count(m["anchor"])
        rec = {"id": m["id"], "target": m["target"], "desc": m["desc"], "file": m["file"], "anchorCount": cnt}
        if cnt != 1:
            rec["error"] = f"anchor count {cnt}"
            results["mutations"].append(rec)
            print(rec, flush=True)
            continue
        t0 = time.time()
        try:
            open(p, "w", encoding="utf-8").write(original.replace(m["anchor"], m["replace"]))
            brc = build_api(f"mut-{m['id']}-build.log")
            urc, utail = run_unit()
            hrc, failed, checks = run_h(f"mut-{m['id']}")
            killed = (urc != 0) or (hrc != 0)
            rec.update({
                "buildRc": brc, "unitRc": urc, "hRc": hrc, "killed": killed,
                "hFailedCases": failed, "hChecks": checks,
                "unitTail": utail[-400:] if urc != 0 else "",
                "durationSec": round(time.time() - t0, 1),
            })
        finally:
            open(p, "w", encoding="utf-8").write(original)
        after_sha = hashlib.sha256(open(p, "r", encoding="utf-8").read().encode()).hexdigest()
        rec["restoredShaMatches"] = (before_sha == after_sha)
        rec["fileSha256"] = before_sha
        results["mutations"].append(rec)
        print(f"{rec['id']} killed={rec.get('killed')} unitRc={rec.get('unitRc')} hRc={rec.get('hRc')} failed={failed} restore={rec['restoredShaMatches']} {rec.get('durationSec')}s", flush=True)

    # restored baseline: rebuild + unit + H
    brc = build_api("build-api-final.log")
    urc, _ = run_unit()
    hrc, failed, checks = run_h("mut-final-restored")
    src_final, rows_final = source_manifest_hash()
    dist_final_norm, dist_n2 = dist_manifest(True)
    results.update({
        "finishedAt": time.time(),
        "restored": {
            "sourceManifest": src_final, "sourceMatchesBaseline": src_final == src_base,
            "distNormalized": dist_final_norm, "distMatchesBaseline": dist_final_norm == dist_base_norm, "distFiles": dist_n2,
            "buildRc": brc, "unitRc": urc, "hRc": hrc, "hFailedCases": failed, "hChecks": checks,
        },
        "allRestored": all(x.get("restoredShaMatches") for x in results["mutations"]) and src_final == src_base and dist_final_norm == dist_base_norm,
    })
    killed_n = sum(1 for x in results["mutations"] if x.get("killed"))
    results["summary"] = {"total": len(MUTATIONS), "killed": killed_n, "survived": len(MUTATIONS) - killed_n, "allRestored": results["allRestored"]}
    open(f"{RES}/mutations-r5c.json", "w").write(json.dumps(results, ensure_ascii=False, indent=1) + "\n")
    print("SUMMARY", json.dumps(results["summary"], ensure_ascii=False), "restored:", json.dumps(results["restored"], ensure_ascii=False), flush=True)
    return 0 if results["summary"]["killed"] == len(MUTATIONS) and results["allRestored"] else 1


if __name__ == "__main__":
    sys.exit(main())
