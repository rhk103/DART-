#!/usr/bin/env python3
"""D-03 P2-R11-A — 신규 방어선 변이 전수 실행.

각 변이: 앵커 유일성 확인 → 교체 → (필요 시 api 재빌드) → 새 시험/HTTP 실측 실행 → FAIL(KILLED) 확인 → 원본 복원 → sha256 일치 확인.
"""
import hashlib, json, os, subprocess, sys, time

BASE = "/workspace/.tmp/d03_r11g"
TREE = f"{BASE}/dart"
API = f"{TREE}/artifacts/api-server"
NODE = "/workspace/.tools/node22/bin/node"
RES = f"{BASE}/results"
LOGS = f"{BASE}/logs"
ENV = dict(os.environ)
ENV["PATH"] = "/workspace/.tools/node22/bin:/usr/local/bin:/usr/bin:/bin"
ENV["NODE_ENV"] = "test"

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def run(cmd, timeout=240, cwd=None):
    t0 = time.time()
    p = subprocess.run(cmd, cwd=cwd, env=ENV, capture_output=True, text=True, timeout=timeout)
    return {"rc": p.returncode, "sec": round(time.time() - t0, 1), "out": (p.stdout + "\n" + p.stderr)[-1500:]}

def unit_test(test_file):
    return run([NODE, "--experimental-strip-types", "--test", "--test-reporter=tap", test_file], cwd=API)

def rebuild():
    return run([NODE, "./build.mjs"], cwd=API, timeout=180)

def http_verify(tag):
    return run(["python3", f"{BASE}/scripts/r6b_run.py", "script", "--tag", tag,
                "--file", f"{BASE}/scripts/r11a_verify.mjs", "--timeout", "240"], cwd=BASE, timeout=300)

ID = "artifacts/api-server/src/dart-bot/parse/financial-fact-identity.ts"
SH = "artifacts/api-server/src/routes/admin/shared.ts"
SN = "artifacts/api-server/src/lib/correction-history-snapshot.ts"
RP = "artifacts/api-server/src/routes/admin/reports.ts"
PM = "artifacts/api-server/src/routes/admin/power-map.ts"
TZ = "test/d03-r11a-finance-v3-zj.test.mjs"
TO = "test/d03-r11a-ownership-ow.test.mjs"
TH = "test/d03-r11a-history-binding-hb.test.mjs"
TM = "test/d03-r11a-v3-semantic-mapping.test.mjs"

MUTATIONS = [
    # ── EXT-R10-08·09 (financial-fact-identity.ts) — ZJ 시험 ──
    ("MUT-R11A-01", ID, "if (existing.identity !== detail.identity) return null;", "if (false) return null;", "unit", TZ,
     "종류 번호 키의 서로 다른 신원 충돌 검사 제거 → ZJ-03 덮어쓰기"),
    ("MUT-R11A-02", ID, "if (existing.value !== detail.value) return null;", "if (false) return null;", "unit", TZ,
     "같은 신원·다른 수량 충돌 검사 제거 → ZJ-02"),
    ("MUT-R11A-03", ID, "intersectionIdentities.has(node.identity) ? \"INTERSECTION_DEDUCTION\" : \"COMPONENT\"", "\"COMPONENT\"", "unit", TZ,
     "교집합 차감 근거 의미 분리 제거(COMPONENT 로 승격) → ZJ-01·R11-09A"),
    ("MUT-R11A-04", ID, "const roleReaggregationSafe = !hasComposite && !hasParentTotal;", "const roleReaggregationSafe = true;", "unit", TZ,
     "부분 범위 TOTAL 이 있는데도 역할 재합산을 안전으로 표시 → R11-09A"),
    ("MUT-R11A-05", ID, "if (confirmedCells.some((cell) => cell.aggregationContribution === \"PARTIAL_RANGE_SUBTOTAL\" || cell.aggregationContribution === \"INTERSECTION_DEDUCTION\")) {", "if (false) {", "unit", TZ,
     "역할 재합산 차단 가드 제거 → R11-09B"),
    ("MUT-R11A-06", ID, "    for (const identity of group.componentKeys) {\n      contributions.push({\n        identity, value: assignment.componentValue.get(identity) ?? 0,\n        kind: assignment.contributionKindOfIdentity.get(identity) ?? \"COMPONENT\",\n        countsTowardConfirmedTotal: false,\n      });\n    }", "    for (const identity of group.componentKeys) {\n      contributions.push({\n        identity, value: assignment.componentValue.get(identity) ?? 0,\n        kind: assignment.contributionKindOfIdentity.get(identity) ?? \"COMPONENT\",\n        countsTowardConfirmedTotal: true,\n      });\n    }", "unit", TZ,
     "부분 범위·차감 근거를 확정 총액 가산 기여로 오표시 → R11-09A"),
    # ── EXT-R10-10·11 (shared.ts) — OW 시험 ──
    ("MUT-R11A-07", SH, "      if (explicit !== null) {\n        if (!unit.explicitAmounts.includes(explicit)) unit.explicitAmounts.push(explicit);", "      if (explicit !== null && explicit > 0) {\n        if (!unit.explicitAmounts.includes(explicit)) unit.explicitAmounts.push(explicit);", "unit", TO,
     "명시적 0원을 금액 근거 집합에서 제외(교정 전 회귀) → OW-01"),
    ("MUT-R11A-08", SH, "        unresolvedAmbiguityCodes.add(\"EXPLICIT_ZERO_VS_POSITIVE_CONFLICT\");", "        // mutated: ambiguity code omitted", "unit", TO,
     "0원 양수 충돌 사유 코드 누락 → OW-01"),
    ("MUT-R11A-09", SH, "      if (row.amountHeld) unit.heldRows.push(row);", "      // mutated: held evidence dropped", "unit", TO,
     "HELD 보류 근거 보존 제거 → OW-04"),
    ("MUT-R11A-10", SH, "        const heldEvidenceExists = heldEvidenceUnits.length > 0;", "        const heldEvidenceExists = false;", "unit", TO,
     "HELD 보존 경고 트리거 제거 → OW-04"),
    ("MUT-R11A-11", SH, "          search(0, []);\n          feasibleMinJoint = best;", "          search(0, []);\n          feasibleMinJoint = jointMin;", "unit", TO,
     "실현 가능 최소 합계 대신 보수 하한 재사용 → R11-11A(90억→70억)"),
    ("MUT-R11A-12", SH, "              conservativeLowerBound: comparedMin,\n              possibleTotalMin: feasibleMin,", "              conservativeLowerBound: feasibleMin,\n              possibleTotalMin: feasibleMin,", "unit", TO,
     "보수 하한 필드에 실현 가능 최소값 기록 → R11-11A"),
    # ── EXT-R10-12 (correction-history-snapshot.ts + routes) — HB/SV3/HTTP ──
    ("MUT-R11A-13", SN, "    if (decoded.originCorrectionId !== null && decoded.originCorrectionId !== rowId) {\n      return { status: \"unverified\", issue: \"ORIGIN_ROW_ID_MISMATCH\" };\n    }", "    // mutated: row id mismatch check removed", "rebuild-unit", TH,
     "개별 이력 행 id 불일치 검사 제거 → HB-01~04"),
    ("MUT-R11A-14", SN, "      originCorrectionId = originCorrectionIdentity(input.originCorrectionId);", "      originCorrectionId = input.originCorrectionId === 0 ? 0 : null;", "rebuild-unit", TH,
     "인코딩 시 originCorrectionId 씰 결박 무력화 → HB-01·HB-05"),
    ("MUT-R11A-15", SN, "    if (isV3 && hasOwn(envelope, \"originCorrectionId\") && originCorrectionId === null) {", "    if (false) {", "rebuild-unit", TH,
     "originCorrectionId 형상 오류 수용 → HB-S1"),
    ("MUT-R11A-16", SN, "  return decoded.originCorrectionId != null ? \"EXACT_ROW_ID_BOUND\" : \"DISCLOSURE_SCOPE_ONLY\";", "  return \"DISCLOSURE_SCOPE_ONLY\";", "rebuild-unit", TH,
     "행 결박과 공시 스코프 분리 표시 무력화 → HB-01·HB-S1"),
    ("MUT-R11A-17", SN, "    if (isV3 && (originReceiptNo === null || originDisclosureId === null)) {\n      return malformed(\"INVALID_ENVELOPE_SHAPE\");\n    }\n    // EXT-R10-12", "    // mutated: origin required check removed\n    // EXT-R10-12", "rebuild-unit", TM,
     "v3 공시 출처 필수 검사 제거 → SV3-06"),
    ("MUT-R11A-18", RP, "originCorrectionId: insertedEdit.id", "originCorrectionId: undefined", "rebuild-http", "mut-r11a-18",
     "reports EDIT 라우트 행 id 결박 제거 → HB-R1"),
    ("MUT-R11A-19", RP, "originCorrectionId: insertedRestore.id", "originCorrectionId: undefined", "rebuild-http", "mut-r11a-19",
     "reports RESTORE 라우트 행 id 결박 제거 → HB-R2"),
    ("MUT-R11A-20", PM, "originCorrectionId: insertedCorrection.id", "originCorrectionId: undefined", "rebuild-http", "mut-r11a-20",
     "power-map backfill 라우트 행 id 결박 제거 → HB-R3"),
]

def main():
    os.makedirs(RES, exist_ok=True)
    results = []
    for mid, rel, old, new, kind, target, desc in MUTATIONS:
        path = f"{TREE}/{rel}"
        orig = open(path, encoding="utf-8").read()
        orig_sha = sha(path)
        count = orig.count(old)
        replace_all = mid == "MUT-R11A-12"
        rec = {"id": mid, "file": rel, "kind": kind, "target": target, "desc": desc, "anchorCount": count,
               "replaceAll": replace_all, "origSha256": orig_sha}
        if (replace_all and count < 1) or ((not replace_all) and count != 1):
            rec.update({"status": "ANCHOR_FAIL", "killed": False})
            results.append(rec); print(mid, "ANCHOR_FAIL", count); continue
        mutated = orig.replace(old, new) if not replace_all else orig.replace(old, new)
        try:
            open(path, "w", encoding="utf-8").write(mutated)
            if kind in ("rebuild-unit", "rebuild-http"):
                rb = rebuild()
                rec["rebuildRc"] = rb["rc"]
                if rb["rc"] != 0:
                    rec.update({"status": "BUILD_FAIL", "killed": False, "buildOut": rb["out"][-400:]}); results.append(rec); print(mid, "BUILD_FAIL"); continue
            if kind == "unit" or kind == "rebuild-unit":
                r = unit_test(target)
            else:
                r = http_verify(target)
            rec["testRc"] = r["rc"]
            rec["testSec"] = r["sec"]
            rec["testTail"] = r["out"][-600:]
            rec["killed"] = r["rc"] != 0
            rec["status"] = "KILLED" if rec["killed"] else "SURVIVED"
        finally:
            open(path, "w", encoding="utf-8").write(orig)
            rec["restoredSha256"] = sha(path)
            rec["restoredMatches"] = rec["restoredSha256"] == orig_sha
        results.append(rec)
        print(mid, rec["status"], f"rc={rec.get('testRc')} {rec.get('testSec')}s restored={rec['restoredMatches']}")
    # 원복 뒤 최종 빌드(클린 dist 복구)
    rb = rebuild()
    summary = {
        "total": len(results),
        "killed": sum(1 for r in results if r.get("killed")),
        "survived": sum(1 for r in results if r.get("status") == "SURVIVED"),
        "anchorFail": sum(1 for r in results if r.get("status") == "ANCHOR_FAIL"),
        "buildFail": sum(1 for r in results if r.get("status") == "BUILD_FAIL"),
        "allRestored": all(r.get("restoredMatches") for r in results if r.get("anchorCount", 0) >= 1),
        "cleanRebuildRc": rb["rc"],
    }
    with open(f"{RES}/mutations-r11a.json", "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "results": results}, f, ensure_ascii=False, indent=1)
    print("SUMMARY", json.dumps(summary, ensure_ascii=False))
    sys.exit(0 if summary["killed"] == summary["total"] and summary["allRestored"] and rb["rc"] == 0 else 1)

if __name__ == "__main__":
    main()
