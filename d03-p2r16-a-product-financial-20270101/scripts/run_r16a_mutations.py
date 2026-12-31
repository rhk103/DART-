#!/usr/bin/env python3
"""R16-A mutation testing: mutate shared.ts, run F15 unit suite, expect KILLED, restore byte-identical."""
import hashlib, json, subprocess, time
BASE = "/workspace/.tmp/d03_r16a"
TREE = f"{BASE}/dart"
TARGET = f"{TREE}/artifacts/api-server/src/routes/admin/shared.ts"
TEST = "test/d03-r16a-maximum-budget-exactness.test.mjs"
NODE = "/workspace/.tools/node22/bin/node"
orig = open(TARGET, encoding="utf-8").read()
orig_sha = hashlib.sha256(orig.encode()).hexdigest()

MUTATIONS = [
  ("MUT-R16A-01", "EXT-R15-01 회귀: 가지치기 상한에 자유 배정 금액(freeTotal) 다시 포함",
   "if (bound !== null && bound <= holder.bestConstrainedExtra) return;",
   "if (bound !== null && bound <= holder.bestConstrainedExtra + freeTotal) return;"),
  ("MUT-R16A-02", "EXT-R15-01 회귀: 최적값 비교 기준에 freeTotal 이 섞인 total 저장(과소 가지치기 유발)",
   "        holder.bestConstrainedExtra = runningExtra;",
   "        holder.bestConstrainedExtra = total;"),
  ("MUT-R16A-03", "EXT-R15-01 회귀: 완성 해석 extraTotal 에서 freeTotal 누락",
   "          extraTotal: total,\n        };\n        holder.bestConstrainedExtra = runningExtra;",
   "          extraTotal: runningExtra,\n        };\n        holder.bestConstrainedExtra = runningExtra;"),
  ("MUT-R16A-04", "EXT-R15-02 회귀: 실행 가능성 입증 없이 하한 초과로 DEFINITE_EXCESS 허용",
   "} else if (feasibilityState === \"PROVEN_FEASIBLE\" && comparedMin > limit) {",
   "} else if (comparedMin > limit) {"),
  ("MUT-R16A-05", "EXT-R15-02 회귀: 실행 가능성 입증 없이 완화 상한 이내로 WITHIN 허용",
   "} else if (feasibilityState === \"PROVEN_FEASIBLE\" && comparedMax <= limit) {",
   "} else if (comparedMax <= limit) {"),
  ("MUT-R16A-06", "EXT-R15-02 회귀: feasibilityState 를 항상 PROVEN_FEASIBLE 로 보고",
   "      const feasibilityState: FinancialFeasibleMinProof[\"feasibilityState\"] = interpretation.accepted > 0\n        ? \"PROVEN_FEASIBLE\"\n        : (interpretationCountsState === \"COMPLETE\" && interpretation.arithmetic === 0 && interpretation.infeasible > 0\n          ? \"PROVEN_INFEASIBLE\"\n          : \"NOT_ESTABLISHED\");",
   "      const feasibilityState: FinancialFeasibleMinProof[\"feasibilityState\"] = \"PROVEN_FEASIBLE\";"),
  ("MUT-R16A-07", "EXT-R15-03 회귀: RELAXED_UPPER_BOUND 비율을 '가능한 최대 비율'로 표시",
   "  } else if (input.feasibleMaximumStatus === \"RELAXED_UPPER_BOUND\") {\n    parts.push(\"실현 가능한 최대 비율 미확정\");\n    if (typeof input.relaxedUpperBoundRatioPercent === \"number\") {\n      parts.push(`행 합산 상한(완화) 비율 ${input.relaxedUpperBoundRatioPercent.toFixed(1)}%`);\n    }",
   "  } else if (input.feasibleMaximumStatus === \"RELAXED_UPPER_BOUND\") {\n    if (typeof input.possibleMaxRatioPercent === \"number\") {\n      parts.push(`가능한 최대 비율 ${input.possibleMaxRatioPercent.toFixed(1)}%`);\n    }"),
  ("MUT-R16A-08", "EXT-R15-03 회귀: RELAXED_UPPER_BOUND 에서도 실현 최대 비율을 완화 값으로 채움",
   "          const feasibleMaximumRatio = effectiveFeasibleMaximumStatus === \"EXACT\" && feasibleMaximumTotal !== null\n            ? (deriveRatio(feasibleMaximumTotal) ?? null)\n            : null;",
   "          const feasibleMaximumRatio = effectiveFeasibleMaximumStatus === \"UNCONFIRMED\"\n            ? null\n            : (deriveRatio(feasibleMaximumTotal ?? comparedMax) ?? null);"),
  ("MUT-R16A-09", "EXT-R15-03 회귀: RELAXED_UPPER_BOUND 의 의미 종류를 EXACT 로 거짓 표기",
   "? \"EXACT_FEASIBLE_MAXIMUM\"\n              : (effectiveFeasibleMaximumStatus === \"RELAXED_UPPER_BOUND\" ? \"RELAXED_UPPER_BOUND_ESTIMATE\" : null);",
   "? \"EXACT_FEASIBLE_MAXIMUM\"\n              : (effectiveFeasibleMaximumStatus === \"RELAXED_UPPER_BOUND\" ? \"EXACT_FEASIBLE_MAXIMUM\" : null);"),
  ("MUT-R16A-10", "EXT-R15-04 회귀: 안전 정수 보류 경고에서 외부 null + 상태 EXACT + 내부 숫자 proof 모순 복원",
   "          feasibleMaximum: null,\n          feasibleMaximumStatus: \"UNCONFIRMED\",\n          feasibleMaximumProof: unsafeFeasibleMaximumProof,",
   "          feasibleMaximum: null,\n          feasibleMaximumStatus: effectiveFeasibleMaximumStatus,\n          feasibleMaximumProof,"),
  ("MUT-R16A-11", "EXT-R15-04 회귀: 혼합 산술 실패 최대 증명 사유를 INCONSISTENT 로 오분류",
   "          reason: \"UNSAFE_INTEGER_SUM\",\n          maximumSearchComplete: false,",
   "          reason: \"INCONSISTENT_EVIDENCE\",\n          maximumSearchComplete: false,"),
  ("MUT-R16A-12", "EXT-R15-05 회귀: 해석 전처리의 후보 키 스캔 비용 예산 차감 제거",
   "      // EXT-R16-05: 후보 키 스캔 비용을 후보 키 수에 비례해 예산에서 차감한다.\n      chargeOwnershipCoverWork(input.budget, entry.possibleUnitKeys.length);\n      if (input.budget.exhausted || input.budget.depthExceeded) return { kind: \"EXHAUSTED\" };\n      const sameAmountHit =",
   "      const sameAmountHit ="),
  ("MUT-R16A-13", "EXT-R15-04 회귀: 최대 증명의 해석 산술 실패 수를 maxArithmetic 으로 대체",
   "        interpretationArithmeticUnrepresentable: interpretation.arithmetic,",
   "        interpretationArithmeticUnrepresentable: interpretation.maxArithmetic,"),
  ("MUT-R16A-14", "EXT-R15-03 회귀: EXACT 문구에 완화 상한 비율을 함께 섞어 표시",
   "    if (typeof feasibleMaxRatio === \"number\") parts.push(`가능한 최대 비율 ${feasibleMaxRatio.toFixed(1)}%`);\n    else parts.push(\"실현 가능한 최대 비율 미확정\");\n  } else if (input.feasibleMaximumStatus === \"RELAXED_UPPER_BOUND\") {",
   "    if (typeof feasibleMaxRatio === \"number\") parts.push(`가능한 최대 비율 ${feasibleMaxRatio.toFixed(1)}%`);\n    else parts.push(\"실현 가능한 최대 비율 미확정\");\n    if (typeof input.relaxedUpperBoundRatioPercent === \"number\") {\n      parts.push(`행 합산 상한(완화) 비율 ${input.relaxedUpperBoundRatioPercent.toFixed(1)}%`);\n    }\n  } else if (input.feasibleMaximumStatus === \"RELAXED_UPPER_BOUND\") {"),
  ("MUT-R16A-15", "EXT-R15-05 중복 이름 Map 사전계산 판정 제거(이중 방어 — 참조 횟수 검사가 동일 결과 강제)",
   "        if (entry.row.nameFallback && (jointNameFallbackCounts.get(entry.row.rowRef) ?? 0) > 1) return true;",
   "        if (entry.row.nameFallback && (jointNameFallbackCounts.get(entry.row.rowRef) ?? 0) > 1000000000) return true;"),
]

results = []
for mid, desc, old, new in MUTATIONS:
    rec = {"id": mid, "description": desc, "applied": False}
    if old not in orig:
        rec["error"] = "pattern not found"
        results.append(rec); print("MISSING", mid); continue
    mutated = orig.replace(old, new, 1)
    if mutated == orig:
        rec["error"] = "no change"; results.append(rec); print("MISSING", mid); continue
    rec["applied"] = True
    try:
        open(TARGET, "w", encoding="utf-8").write(mutated)
        t0 = time.time()
        r = subprocess.run([NODE, "--experimental-strip-types", "--test", TEST], cwd=f"{TREE}/artifacts/api-server",
                           capture_output=True, text=True, timeout=180)
        rec["durationSec"] = round(time.time() - t0, 2)
        rec["rc"] = r.returncode
        out = r.stdout + r.stderr
        rec["failedTests"] = [line for line in out.splitlines() if line.startswith("not ok ")]
        rec["killed"] = r.returncode != 0 and len(rec["failedTests"]) > 0
        rec["firstFailure"] = rec["failedTests"][:3]
    finally:
        open(TARGET, "w", encoding="utf-8").write(orig)
    rec["restoredSha256"] = hashlib.sha256(open(TARGET, "rb").read()).hexdigest()
    rec["restoredIdentical"] = rec["restoredSha256"] == orig_sha
    results.append(rec)
    print(("KILLED  " if rec.get("killed") else "SURVIVED"), mid, desc, rec.get("failedTests", [])[:2])

summary = {
  "schema": "d03-r16a-mutations-v1",
  "target": "artifacts/api-server/src/routes/admin/shared.ts",
  "originalSha256": orig_sha,
  "total": len(results),
  "killed": sum(1 for x in results if x.get("killed")),
  "survived": [x["id"] for x in results if not x.get("killed")],
  "notApplied": [x["id"] for x in results if not x.get("applied")],
  "allRestoredIdentical": all(x.get("restoredIdentical") for x in results if x.get("applied")),
  "mutations": results,
}
json.dump(summary, open(f"{BASE}/results/mutations-r16a.json", "w"), ensure_ascii=False, indent=1)
print("SUMMARY", json.dumps({k: summary[k] for k in ("total","killed","survived","notApplied","allRestoredIdentical")}, ensure_ascii=False))
