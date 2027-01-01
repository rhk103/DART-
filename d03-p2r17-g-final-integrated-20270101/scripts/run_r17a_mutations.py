#!/usr/bin/env python3
"""R17-A mutation testing: re-verify surviving MUT-R16A-15 with F16-12 counterexample + new EXT-R16-01/02 mutants.
Mutates shared.ts, runs F16 unit suite (and F15 for MUT-R16A-15), expects KILLED, restores byte-identical."""
import hashlib, json, subprocess, time
BASE = "/workspace/.tmp/d03_r17g"
TREE = f"{BASE}/dart"
TARGET = f"{TREE}/artifacts/api-server/src/routes/admin/shared.ts"
NODE = "/workspace/.tools/node22/bin/node"
F16 = "test/d03-r17a-financial-arithmetic-cost-identity.test.mjs"
F15 = "test/d03-r16a-maximum-budget-exactness.test.mjs"
orig = open(TARGET, encoding="utf-8").read()
orig_sha = hashlib.sha256(orig.encode()).hexdigest()

MUTATIONS = [
  ("MUT-R16A-15", "EXT-R15-05 중복 이름 Map 사전계산 임계값 방어 무력화(두 Map 모집단 차이 반례 — F16-12)",
   "        if (entry.row.nameFallback && (jointNameFallbackCounts.get(entry.row.rowRef) ?? 0) > 1) return true;",
   "        if (entry.row.nameFallback && (jointNameFallbackCounts.get(entry.row.rowRef) ?? 0) > 1000000000) return true;",
   [F16, F15]),
  ("MUT-R17A-01", "EXT-R16-01 회귀: 제외 정당성 미입증에도 최소 EXACT 강행(입증 조건 무력화)",
   "          if (unprovenArithmeticExclusions === 0) {",
   "          if (true) {",
   [F16]),
  ("MUT-R17A-02", "EXT-R16-01 회귀: 산술 제외 사유를 항상 PROVEN_ABOVE_SAFE_MINIMUM 으로 오분류",
   "function classifyFailedSafeSum(terms: readonly number[]): FinancialArithmeticExclusionDisposition {\n  for (const term of terms) {\n    if (!Number.isSafeInteger(term) || term < 0) return \"INPUT_PRECISION_UNVERIFIED\";\n  }\n  return \"PROVEN_ABOVE_SAFE_MINIMUM\";\n}",
   "function classifyFailedSafeSum(terms: readonly number[]): FinancialArithmeticExclusionDisposition {\n  return \"PROVEN_ABOVE_SAFE_MINIMUM\";\n}",
   [F16]),
  ("MUT-R17A-03", "EXT-R16-02 회귀: 최대 최선값 갱신 복사 비용 예산 차감 제거",
   "        chargeOwnershipCoverWork(input.budget, copiedEntries);\n        if (input.budget.exhausted || input.budget.depthExceeded) return;",
   "        if (input.budget.exhausted || input.budget.depthExceeded) return;",
   [F16]),
  ("MUT-R17A-04", "EXT-R16-02 회귀: 동일 금액 선택 단위 Set 조회 무력화(같은 금액 흡수 판정 실패)",
   "          if (sameAmountSelectedSet.has(key)) { sameAmountHit = key; break; }",
   "          if (sameAmountSelectedSet.has(key) && false) { sameAmountHit = key; break; }",
   [F16]),
  ("MUT-R17A-05", "EXT-R17-01 회귀: 산술 제외 집계 증가 누락(수 제외 수 보존 위반)",
   "      const noteMinimumArithmeticExclusion = (disposition: FinancialArithmeticExclusionDisposition): void => {\n        interpretation.arithmetic += 1;",
   "      const noteMinimumArithmeticExclusion = (disposition: FinancialArithmeticExclusionDisposition): void => {\n        interpretation.arithmetic += 0;",
   [F16]),
  ("MUT-R17A-06", "EXT-R15-04 회귀: 최대 배정 행 복사 누락(빈 배정 증거)",
   "          assignmentKeys: [...assignmentKeys],\n          extraTotal: total,",
   "          assignmentKeys: [],\n          extraTotal: total,",
   [F16]),
]

def run_test(testfile):
    r = subprocess.run([NODE, "--experimental-strip-types", "--test", testfile], cwd=f"{TREE}/artifacts/api-server",
                       capture_output=True, text=True, timeout=180)
    out = r.stdout + r.stderr
    failed = [line for line in out.splitlines() if line.startswith("not ok ")]
    return r.returncode, failed

results = []
for mid, desc, old, new, suites in MUTATIONS:
    rec = {"id": mid, "description": desc, "applied": False}
    if old not in orig:
        rec["error"] = "pattern not found"; results.append(rec); print("MISSING", mid); continue
    mutated = orig.replace(old, new, 1)
    if mutated == orig:
        rec["error"] = "no change"; results.append(rec); print("MISSING", mid); continue
    rec["applied"] = True
    try:
        open(TARGET, "w", encoding="utf-8").write(mutated)
        rec["suites"] = {}
        t0 = time.time()
        for testfile in suites:
            rc, failed = run_test(testfile)
            rec["suites"][testfile.split("/")[-1]] = {"rc": rc, "killed": rc != 0 and len(failed) > 0, "failedTests": [x[:180] for x in failed[:4]]}
        rec["durationSec"] = round(time.time() - t0, 2)
        rec["killed"] = any(s["killed"] for s in rec["suites"].values())
        rec["killedBy"] = [k for k, s in rec["suites"].items() if s["killed"]]
    finally:
        open(TARGET, "w", encoding="utf-8").write(orig)
    rec["restoredSha256"] = hashlib.sha256(open(TARGET, "rb").read()).hexdigest()
    rec["restoredIdentical"] = rec["restoredSha256"] == orig_sha
    results.append(rec)
    print(("KILLED  " if rec.get("killed") else "SURVIVED"), mid, rec.get("killedBy"), desc)

summary = {
  "schema": "d03-r17a-mutations-v1",
  "target": "artifacts/api-server/src/routes/admin/shared.ts",
  "originalSha256": orig_sha,
  "total": len(results),
  "killed": sum(1 for x in results if x.get("killed")),
  "survived": [x["id"] for x in results if not x.get("killed")],
  "notApplied": [x["id"] for x in results if not x.get("applied")],
  "allRestoredIdentical": all(x.get("restoredIdentical") for x in results if x.get("applied")),
  "mutations": results,
}
json.dump(summary, open(f"{BASE}/results/mutations-r17a.json", "w"), ensure_ascii=False, indent=1)
print("SUMMARY", json.dumps({k: summary[k] for k in ("total","killed","survived","notApplied","allRestoredIdentical")}, ensure_ascii=False))
