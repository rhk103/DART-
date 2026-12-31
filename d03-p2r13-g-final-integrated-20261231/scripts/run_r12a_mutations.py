#!/usr/bin/env python3
"""D-03 P2-R12-A — 신규 방어선 변이 전수 실행.

각 변이: 앵커 유일성 확인 → 교체 → (HTTP 변이는 api 재빌드) → 새 단위/HTTP 시험 실행 → FAIL(KILLED) 확인 → 원본 복원 → sha256 일치 확인.
"""
import hashlib, json, os, subprocess, sys, time

BASE = "/workspace/.tmp/d03_r13g"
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
    return {"rc": p.returncode, "sec": round(time.time() - t0, 1), "out": (p.stdout + "\n" + p.stderr)[-1800:]}

def unit_test():
    return run([NODE, "--experimental-strip-types", "--test", "--test-reporter=tap",
                "test/d03-r12a-amount-binding-zk.test.mjs"], cwd=API, timeout=180)

def rebuild():
    return run([NODE, "./build.mjs"], cwd=API, timeout=180)

def http_verify(tag):
    return run(["python3", f"{BASE}/scripts/r12g_run.py", "script", "--tag", tag,
                "--file", f"{BASE}/scripts/r12a_verify.mjs", "--timeout", "240"], cwd=BASE, timeout=300)

SH = "artifacts/api-server/src/routes/admin/shared.ts"
RP = "artifacts/api-server/src/routes/admin/reports.ts"
PM = "artifacts/api-server/src/routes/admin/power-map.ts"
TU = "test/d03-r12a-amount-binding-zk.test.mjs"

# (id, file, old, new, kind, desc) — kind: unit | rebuild-http
MUTATIONS = [
    # ── EXT-R11-01 (shared.ts) — ZK 단위 ──
    ("MUT-R12A-01", SH,
     "parts.push(`실현 가능한 최소 합계 ${format(input.possibleTotalMin)}`);",
     "parts.push(`실현 가능한 최소 합계 ${format(input.conservativeLowerBound)}`);", "unit",
     "금액 범위 서술기가 실현 가능한 최소 대신 보수 하한을 최소로 표기 → ZK-01"),
    ("MUT-R12A-02", SH,
     'parts.push("실현 가능한 최소 합계 미확정(보수적 하한값만 제공)");',
     "parts.push(`실현 가능한 최소 합계 ${format(input.possibleTotalMin)}`);", "unit",
     "CONSERVATIVE_ONLY 에서 미확정 대신 하한 숫자를 실현 최소로 표기 → ZK-04"),
    ("MUT-R12A-03", SH,
     "const parts = [`보수적 하한 ${format(input.conservativeLowerBound)}`];",
     "const parts = [`합산 투자금액 ${format(input.conservativeLowerBound)}`];", "unit",
     "보수 하한 라벨을 '합산 투자금액'으로 되돌림 → ZK-01"),
    ("MUT-R12A-04", SH,
     'const effectiveMinimum = feasibleMinStatus === "EXACT" ? feasibleMin : comparedMin;',
     "const effectiveMinimum = comparedMin;", "unit",
     "확정 초과 판정을 실현 가능한 최소가 아닌 보수 하한 기준으로 되돌림 → ZK-03(조달 80억)"),
    ("MUT-R12A-11", SH,
     'detail: limit > 0\n                ? `recipientDetails 합산 투자금액: ${amountRangeText} — 비율: ${ratioSemanticsText}; 조달금액 ${limit.toLocaleString("en-US")}원 대비 ${fundingComparison} 상태입니다`',
     'detail: limit > 0\n                ? `recipientDetails 합산 투자금액 ${comparedMin.toLocaleString("en-US")}원이 조달금액 ${limit.toLocaleString("en-US")}원을 초과합니다(합산 비율 ${derived!.toFixed(1)}%)`', "unit",
     "TOTAL_INVESTMENT_EXCEEDS_FUNDING 문구를 실현 최소 서술기 이전으로 되돌림 → ZK-05"),
    # ── EXT-R11-07 (shared.ts) — ZK 단위 ──
    ("MUT-R12A-05", SH,
     'derivedRatioPercentKind: "CONSERVATIVE_LOWER_BOUND_ESTIMATE" as const,',
     'derivedRatioPercentKind: "EXACT_FEASIBLE_MIN" as const,', "unit",
     "하한 추정치 비율 의미 표지를 확정 실현 최소 표지로 바꿈 → ZK-02"),
    ("MUT-R12A-06", SH,
     'const feasibleMinRatio = feasibleMinStatus === "EXACT" ? (deriveRatio(feasibleMin) ?? null) : null;',
     "const feasibleMinRatio = deriveRatio(comparedMin) ?? null;", "unit",
     "실현 가능한 최소 비율을 보수 하한 기준 비율(35%)로 되돌림 → ZK-02"),
    ("MUT-R12A-07", SH,
     "const possibleMaxRatio = deriveRatio(comparedMax) ?? null;",
     "const possibleMaxRatio = deriveRatio(comparedMin) ?? null;", "unit",
     "가능한 최대 비율을 보수 하한 기준으로 계산 → ZK-02"),
    ("MUT-R12A-08", SH,
     '? (feasibleMinStatus === "EXACT" ? "EXACT_FEASIBLE_MIN" : "UNCONFIRMED_CONSERVATIVE_ONLY")',
     '? "EXACT_FEASIBLE_MIN"', "unit",
     "CONSERVATIVE_ONLY 미확정 비율 상태를 EXACT 로 오표시 → ZK-04"),
    ("MUT-R12A-09", SH,
     'else {\n    parts.push("실현 가능한 최소 비율 미확정");\n  }',
     'else {\n    parts.push(`실현 가능한 최소 비율 ${(input.derivedRatioPercent ?? 0).toFixed(1)}%`);\n  }', "unit",
     "미확정 상태에서 하한 비율을 실현 가능한 최소 비율로 표기 → ZK-04·ZK-08"),
    ("MUT-R12A-10", SH,
     'if (input.derivedRatioPercent !== undefined) parts.push(`보수적 하한 비율 ${input.derivedRatioPercent.toFixed(1)}%(하한 추정치)`);',
     'if (input.derivedRatioPercent !== undefined) parts.push(`확정 투자 비율 ${input.derivedRatioPercent.toFixed(1)}%`);', "unit",
     "하한 추정치 비율을 확정 투자비율로 표기 → ZK-01"),
    # ── EXT-R11-02 (shared.ts helper) — HB-U 단위 ──
    ("MUT-R12A-12", SH,
     'if (rows.length !== 1 || typeof id !== "number" || !Number.isSafeInteger(id) || id <= 0) {',
     "if (rows.length !== 1) {", "unit",
     "INSERT id 의 양의 안전 정수 검사 제거 → HB-U02"),
    ("MUT-R12A-13", SH,
     "if (!Array.isArray(updated) || updated.length !== 1 || updated[0]?.id !== id) {\n    throw new Error(CORRECTION_HISTORY_BINDING_ERRORS.bindingFailed);\n  }",
     "if (!Array.isArray(updated) || updated.length !== 1 || updated[0]?.id !== id) {\n    if (Array.isArray(updated) && updated.length === 0) return { id, correctedExtracted: sealed };\n    throw new Error(CORRECTION_HISTORY_BINDING_ERRORS.bindingFailed);\n  }", "unit",
     "UPDATE 0행을 성공으로 넘김(교정 전 구조) → HB-U03"),
    ("MUT-R12A-14", SH,
     "if (!Array.isArray(reread) || reread.length !== 1 || reread[0]?.id !== id) {\n    throw new Error(CORRECTION_HISTORY_BINDING_ERRORS.rereadFailed);\n  }",
     "if (!Array.isArray(reread) || reread.length !== 1 || reread[0]?.id !== id) {\n    if (Array.isArray(reread) && reread.length === 0) return { id, correctedExtracted: sealed };\n    throw new Error(CORRECTION_HISTORY_BINDING_ERRORS.rereadFailed);\n  }", "unit",
     "재읽기 0행을 성공으로 넘김 → HB-U08"),
    ("MUT-R12A-15", SH,
     "decoded.originCorrectionId !== id || decoded.originReceiptNo !== expectedReceiptNo || decoded.originDisclosureId !== expectedDisclosureId",
     "decoded.originReceiptNo !== expectedReceiptNo || decoded.originDisclosureId !== expectedDisclosureId", "unit",
     "저장 봉투의 행 id 결박 검증 제거 → HB-U06"),
    ("MUT-R12A-16", SH,
     "if (!correctionJsonMatches(decoded.submittedDraft, envelopeInput.submittedDraft)\n    || !correctionJsonMatches(decoded.afterStored, envelopeInput.afterStored)) {",
     "if (false) {", "unit",
     "저장 봉투의 초안·저장 스냅샷 일치 검증 제거 → HB-U07"),
    ("MUT-R12A-17", SH,
     "|| decoded.source !== envelopeInput.source || decoded.operation !== envelopeInput.operation",
     "|| false", "unit",
     "저장 봉투의 원천·처리 유형 일치 검증 제거 → HB-U07"),
    # ── HTTP 경로 변이 (재빌드) — r12a_verify ──
    ("MUT-R12A-18", RP,
     "    await bindInsertedCorrectionHistoryRowId(tx, { insertedRows: insertedEdit, envelopeInput: editEnvelopeInput });",
     "    if (Array.isArray(insertedEdit) && insertedEdit[0]?.id) {\n      await tx.update(dartDisclosureExtractionCorrections)\n        .set({ correctedExtracted: encodeCorrectionHistoryEnvelope({ ...editEnvelopeInput, originCorrectionId: insertedEdit[0].id }) as unknown as Record<string, unknown> })\n        .where(eq(dartDisclosureExtractionCorrections.id, insertedEdit[0].id));\n    }", "rebuild-http",
     "reports EDIT 의 fail-closed 행 id 재결박을 교정 전 무검사 구조로 되돌림 → HB-X01·X02·X04·X05·X05B"),
    ("MUT-R12A-19", RP,
     "      await bindInsertedCorrectionHistoryRowId(tx, { insertedRows: insertedRestore, envelopeInput: restoreEnvelopeInput });",
     "      if (Array.isArray(insertedRestore) && insertedRestore[0]?.id) {\n        await tx.update(dartDisclosureExtractionCorrections)\n          .set({ correctedExtracted: encodeCorrectionHistoryEnvelope({ ...restoreEnvelopeInput, originCorrectionId: insertedRestore[0].id }) as unknown as Record<string, unknown> })\n          .where(eq(dartDisclosureExtractionCorrections.id, insertedRestore[0].id));\n      }", "rebuild-http",
     "reports RESTORE 의 fail-closed 행 id 재결박을 교정 전 무검사 구조로 되돌림 → HB-X09·X10"),
    ("MUT-R12A-20", PM,
     "    await bindInsertedCorrectionHistoryRowId(tx, { insertedRows: insertedCorrection, envelopeInput: pmEnvelopeInput });",
     "    if (Array.isArray(insertedCorrection) && insertedCorrection[0]?.id) {\n      await tx.update(dartDisclosureExtractionCorrections)\n        .set({ correctedExtracted: encodeCorrectionHistoryEnvelope({ ...pmEnvelopeInput, originCorrectionId: insertedCorrection[0].id }) as unknown as Record<string, unknown> })\n        .where(eq(dartDisclosureExtractionCorrections.id, insertedCorrection[0].id));\n    }", "rebuild-http",
     "power-map 의 fail-closed 행 id 재결박을 교정 전 무검사 구조로 되돌림 → HB-X11·X12"),
    ("MUT-R12A-21", SH,
     "parts.push(`실현 가능한 최소 합계 ${format(input.possibleTotalMin)}`);",
     "parts.push(`실현 가능한 최소 합계 ${format(input.conservativeLowerBound)}`);", "rebuild-http",
     "HTTP 경로에서 금액 범위 서술기가 보수 하한을 실현 최소로 표기 → ZK-H01·H02·H03"),
    ("MUT-R12A-22", SH,
     'const effectiveMinimum = feasibleMinStatus === "EXACT" ? feasibleMin : comparedMin;',
     "const effectiveMinimum = comparedMin;", "rebuild-http",
     "HTTP 경로에서 조달 80억 반례 DEFINITE_EXCESS 판정을 보수 하한 기준으로 되돌림 → ZK-H02·H03"),
]

def main():
    os.makedirs(RES, exist_ok=True)
    results = []
    for mid, rel, old, new, kind, desc in MUTATIONS:
        path = f"{TREE}/{rel}"
        orig = open(path, encoding="utf-8").read()
        orig_sha = sha(path)
        count = orig.count(old)
        rec = {"id": mid, "file": rel, "kind": kind, "desc": desc, "anchorCount": count, "origSha256": orig_sha}
        if count != 1:
            rec.update({"status": "ANCHOR_FAIL", "killed": False})
            results.append(rec); print(mid, "ANCHOR_FAIL", count, flush=True); continue
        mutated = orig.replace(old, new)
        try:
            open(path, "w", encoding="utf-8").write(mutated)
            if kind == "rebuild-http":
                rb = rebuild()
                rec["rebuildRc"] = rb["rc"]
                if rb["rc"] != 0:
                    rec.update({"status": "BUILD_FAIL", "killed": False, "buildOut": rb["out"][-400:]})
                    results.append(rec); print(mid, "BUILD_FAIL", flush=True); continue
                r = http_verify(f"mut-{mid}")
            else:
                r = unit_test()
            rec["testRc"] = r["rc"]
            rec["testSec"] = r["sec"]
            rec["testTail"] = r["out"][-700:]
            rec["killed"] = r["rc"] != 0
            rec["status"] = "KILLED" if rec["killed"] else "SURVIVED"
        finally:
            open(path, "w", encoding="utf-8").write(orig)
            rec["restoredSha256"] = sha(path)
            rec["restoredMatches"] = rec["restoredSha256"] == orig_sha
        results.append(rec)
        print(mid, rec["status"], f"rc={rec.get('testRc')} {rec.get('testSec')}s restored={rec['restoredMatches']}", flush=True)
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
    with open(f"{RES}/mutations-r12a.json", "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "results": results}, f, ensure_ascii=False, indent=1)
    print("SUMMARY", json.dumps(summary, ensure_ascii=False))
    sys.exit(0 if summary["killed"] == summary["total"] and summary["allRestored"] and rb["rc"] == 0 else 1)

if __name__ == "__main__":
    main()
