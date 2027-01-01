#!/usr/bin/env python3
"""R15-A mutation testing: mutate shared.ts, run F14 unit suite, expect KILLED, restore byte-identical."""
import hashlib, json, os, subprocess, time
BASE = "/workspace/.tmp/d03_r15a"
TREE = f"{BASE}/dart"
TARGET = f"{TREE}/artifacts/api-server/src/routes/admin/shared.ts"
TEST = "test/d03-r15a-financial-range-exactness.test.mjs"
NODE = "/workspace/.tools/node22/bin/node"
orig = open(TARGET, encoding="utf-8").read()
orig_sha = hashlib.sha256(orig.encode()).hexdigest()

MUTATIONS = [
  ("MUT-R15A-01", "원문 주장 금액(rawRowAmount)을 선택 해석 금액으로 덮어쓰기",
   "rawRowAmount: input.rawRowAmount,", "rawRowAmount: input.selectedAmount,"),
  ("MUT-R15A-02", "금액 상충 상태를 항상 OBSERVED_AND_SELECTED 로 보고",
   'evidenceState: rawAmount === null\n                ? "UNIT_ASSIGNED_AMOUNT_UNOBSERVED"\n                : (rawAmount === chosenAmount ? "OBSERVED_AND_SELECTED" : "CONFLICTING_ALTERNATIVE"),',
   'evidenceState: "OBSERVED_AND_SELECTED",'),
  ("MUT-R15A-03", "실현 가능한 최대를 단순 행 합산 상한(jointMax)으로 대체",
   'feasibleMaximumStatus = "EXACT";\n        feasibleMaxJoint = bestMaxInterpretation.total;',
   'feasibleMaximumStatus = "EXACT";\n        feasibleMaxJoint = jointMax;'),
  ("MUT-R15A-04", "초과 가능성 판정을 완화 행 합산 상한(comparedMax) 기준으로 되돌림",
   'if (feasibleMaximumTotal > limit) {',
   'if (comparedMax > limit) {'),
  ("MUT-R15A-05", "실행 가능 배정 0건에서도 DEFINITE_EXCESS 유지",
   '} else if (feasibleMinProof.reason === "INCONSISTENT_EVIDENCE") {\n            fundingComparison = "UNKNOWN";\n            fundingComparisonBasis = "INCONSISTENT_OWNERSHIP_EVIDENCE";',
   '} else if (feasibleMinProof.reason === "INCONSISTENT_EVIDENCE") {\n            fundingComparison = "DEFINITE_EXCESS";\n            fundingComparisonBasis = "INCONSISTENT_OWNERSHIP_EVIDENCE";'),
  ("MUT-R15A-06", "최대 미확정 상태에서도 가능한 최대 합계 숫자 문구 노출",
   '  } else {\n    parts.push("실현 가능한 최대 합계 미확정");\n  }\n  return parts.join(" · ");',
   '  } else {\n    parts.push(`가능한 최대 합계 ${format(input.possibleTotalMax)}`);\n  }\n  return parts.join(" · ");'),
  ("MUT-R15A-07", "기본 예산 상한(400,000) 절감 제거",
   'if (requested > OWNERSHIP_COVER_SEARCH_BUDGET_CAP) {\n    return { budget: OWNERSHIP_COVER_SEARCH_BUDGET_CAP, requested, capped: true };\n  }',
   'if (requested > OWNERSHIP_COVER_SEARCH_BUDGET_CAP) {\n    return { budget: requested, requested, capped: false };\n  }'),
  ("MUT-R15A-08", "전처리·분기 비용 예산 차감 무력화",
   'function chargeOwnershipCoverWork(budget: OwnershipCoverSearchBudget, units: number): void {\n  for (let i = 0; i < units; i += 1) {\n    if (!consumeOwnershipCoverStep(budget)) return;\n  }\n}',
   'function chargeOwnershipCoverWork(budget: OwnershipCoverSearchBudget, units: number): void {\n  void budget; void units;\n}'),
  ("MUT-R15A-09", "재귀 깊이 상한 무력화(128 → 1e9)",
   'if (depth > budget.depthLimit) { budget.depthExceeded = true; return; }',
   'if (depth > 1000000000) { budget.depthExceeded = true; return; }'),
  ("MUT-R15A-10", "정수 합계 불가를 소유권 불가능(infeasible)으로 혼동",
   'if (total === null) {\n            interpretation.arithmetic += 1;\n            interpretation.reason = interpretation.reason ?? "UNSAFE_INTEGER_SUM";\n            return;\n          }\n          interpretation.accepted += 1;',
   'if (total === null) {\n            interpretation.infeasible += 1;\n            return;\n          }\n          interpretation.accepted += 1;'),
  ("MUT-R15A-11", "불명확한 행 신원(중복 이름·키 누락)에서도 확정 배정 허용",
   'const ambiguousRowIdentity = unresolvedBuckets.some((bucket) => bucket.entries.some((entry) => {',
   'const ambiguousRowIdentity = false && unresolvedBuckets.some((bucket) => bucket.entries.some((entry) => {'),
  ("MUT-R15A-12", "예산 중단 시 부분 집계 상태를 COMPLETE 로 거짓 보고",
   'interpretationCountsState = coverBudget.exhausted ? "PARTIAL_BUDGET_ABORTED" : "PARTIAL_RECURSION_DEPTH_ABORTED";\n        } else if (interpretation.best !== null) {',
   'interpretationCountsState = "COMPLETE";\n        } else if (interpretation.best !== null) {'),
  ("MUT-R15A-13", "최대 해석 배정 증거를 비움",
   'selectedUnitAmounts: maxProofSelectedUnitAmounts,\n        assignmentByRow: maxProofAssignmentByRow,',
   'selectedUnitAmounts: [],\n        assignmentByRow: [],'),
  ("MUT-R15A-15", "재귀 깊이 상한 무력화(최소·최대·해석 열거 3층 모두, 128 → 1e9)", "__MULTI__:" + json.dumps([
    ["if (depth > budget.depthLimit) { budget.depthExceeded = true; return; }", "if (depth > 1000000000) { budget.depthExceeded = true; return; }"],
    ["if (depth > input.budget.depthLimit) { input.budget.depthExceeded = true; return; }", "if (depth > 1000000000) { input.budget.depthExceeded = true; return; }"],
    ["if (depth > coverBudget.depthLimit) { coverBudget.depthExceeded = true; return; }", "if (depth > 1000000000) { coverBudget.depthExceeded = true; return; }"],
  ]), ""),
  ("MUT-R15A-14", "후보 배정·근거 없음 배정의 원문 금액을 null 로 소실",
   'rowRef: entry.rowRef, rawRowAmount: bucket.amount, selectedAmount: bucket.amount,\n            unitKey: sameAmountSelected[0]!, basis: "UNCONSTRAINED", evidenceState: "UNCONSTRAINED_ASSIGNMENT",',
   'rowRef: entry.rowRef, rawRowAmount: null, selectedAmount: bucket.amount,\n            unitKey: sameAmountSelected[0]!, basis: "UNCONSTRAINED", evidenceState: "UNCONSTRAINED_ASSIGNMENT",'),
]

results = []
for mid, desc, old, new in MUTATIONS:
    rec = {"id": mid, "description": desc, "applied": False}
    if old.startswith("__MULTI__:"):
        pairs = json.loads(old[len("__MULTI__:"):])
        mutated = orig
        for o, n in pairs:
            if o not in mutated:
                rec["error"] = f"pattern not found: {o}"
                break
            mutated = mutated.replace(o, n)
        if rec.get("error"):
            results.append(rec); print("MISSING", mid); continue
        if mutated == orig:
            rec["error"] = "no change"; results.append(rec); print("MISSING", mid); continue
        rec["applied"] = True
        old = None
    replace_all = old is not None and old.startswith("__ALL__:")
    if old is None:
        pass
    elif replace_all:
        old = old[len("__ALL__:"):]; new = new[len("__ALL__:"):]
        if old not in orig:
            rec["error"] = "pattern not found"
            results.append(rec); print("MISSING", mid); continue
        mutated = orig.replace(old, new)
    else:
        if old not in orig:
            rec["error"] = "pattern not found"
            results.append(rec); print("MISSING", mid); continue
        mutated = orig.replace(old, new, 1)
    assert mutated != orig
    rec["applied"] = True
    try:
        open(TARGET, "w", encoding="utf-8").write(mutated)
        t0 = time.time()
        r = subprocess.run([NODE, "--experimental-strip-types", "--test", TEST], cwd=f"{TREE}/artifacts/api-server",
                           capture_output=True, text=True, timeout=120)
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
  "schema": "d03-r15a-mutations-v1",
  "target": "artifacts/api-server/src/routes/admin/shared.ts",
  "originalSha256": orig_sha,
  "total": len(results),
  "killed": sum(1 for x in results if x.get("killed")),
  "survived": [x["id"] for x in results if not x.get("killed")],
  "notApplied": [x["id"] for x in results if not x.get("applied")],
  "allRestoredIdentical": all(x.get("restoredIdentical") for x in results if x.get("applied")),
  "mutations": results,
}
json.dump(summary, open(f"{BASE}/results/mutations-r15a.json", "w"), ensure_ascii=False, indent=1)
print("SUMMARY", json.dumps({k: summary[k] for k in ("total","killed","survived","notApplied","allRestoredIdentical")}, ensure_ascii=False))
