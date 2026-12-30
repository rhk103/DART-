#!/usr/bin/env python3
"""D-03 P2-R11-G — FINAL-GATE-MATRIX.json (3단위 분리 상태 + R11-C 게이트 평가기 FULL 결과).

단일 allPass 키를 두지 않는다(EXT-R10-21). 평가 성공(evaluationSucceeded·evidenceConsistent)과
업무 안전성·승인가능성은 분리한다: technicalReadiness/businessSafetyStatus = NOT_ASSESSED_BY_EVIDENCE_EVALUATOR,
approvalIssued = false.
"""
import json, os
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = f"{OUT}/results"

def J(name):
    return json.load(open(f"{R}/{name}", encoding="utf-8"))

ev = J("r11c-full-evaluation.json")
gt1 = J("gt-01-16-selftest.json")
gt2 = J("gt-17-32-selftest.json")
des = J("designated-regressions.json")
r11a_http = J("r11a-post/r11a-verify.json")["summary"]
d10b = J("d10b-post/r10b-verify.json")["summary"]
mut_a = J("mutations-r11a.json")["summary"]
mut_b = J("mutations-r11b/mutations-r11b-consolidated.json") if os.path.exists(f"{R}/mutations-r11b/mutations-r11b-consolidated.json") else json.load(open(f"{R}/mutations-r11b/mutations-r11b-consolidated.json")) if os.path.exists(f"{R}/mutations-r11b/mutations-r11b-consolidated.json") else J("mutations-r11b/summary.json")
mut_b_summary = mut_b.get("summary", mut_b)
full_cmp = J("full-node-test-compare-vs-r10g.json")
golden = J("golden63-compare.json")
rb74 = J("rb-r11b-post/r11b-rb.json")["summary"]
rb7c = J("r7c-rb/r7c-rb-post.json")["summary"]
rb8c = J("r8c-rb/r8c-rb.json")["summary"]
rb9c = J("r9c-rb/r9c-rb.json")["summary"]
rb10c = J("r10c-rb/r10c-rb.json")
truth = J("ext-r7-15-check-truth.json")
fp = J("fingerprint-separation.json")
verify_patch = J("patch-verification.json")

rb72 = next((c for c in rb10c["checks"] if c.get("id") == "RB-72"), None)
rb01_73_total = sum(s["total"] for s in (rb7c, rb8c, rb9c, rb10c["summary"]))
rb01_73_pass = sum(s["pass"] for s in (rb7c, rb8c, rb9c, rb10c["summary"]))

unit_a = {
  "unitId": "R11-A",
  "unit": "PRODUCT-FINANCIAL",
  "headline": "금융/v3 대응표 — EXT-R10-08~13",
  "targets": {
    "ZJ": {"pass": des["d03-r11a-finance-v3-zj"]["pass"], "tests": des["d03-r11a-finance-v3-zj"]["tests"]},
    "OW": {"pass": des["d03-r11a-ownership-ow"]["pass"], "tests": des["d03-r11a-ownership-ow"]["tests"]},
    "HB": {"pass": des["d03-r11a-history-binding-hb"]["pass"], "tests": des["d03-r11a-history-binding-hb"]["tests"]},
    "v2ToV3SemanticMapping": {"pass": des["d03-r11a-v3-semantic-mapping"]["pass"], "tests": des["d03-r11a-v3-semantic-mapping"]["tests"]},
    "httpR11aVerify": {"pass": r11a_http["pass"], "total": r11a_http["total"], "checksPass": r11a_http["checksPass"], "checks": r11a_http["checks"]},
    "d10bVerify": {"pass": d10b["pass"], "total": d10b["total"], "checksPass": d10b["checksPass"], "checks": d10b["checks"]},
    "mutations": {"killed": mut_a["killed"], "total": mut_a["total"], "survived": mut_a.get("survived", 0), "anchorFail": mut_a.get("anchorFail", 0), "allRestored": mut_a.get("allRestored")},
  },
  "fullNodeTest": {"tests": 1635, "pass": 1549, "fail": 75, "skipped": 11,
                   "addedTestsVsR10G": full_cmp["added"], "newFailVsR10G": full_cmp["failNewNotOld"], "missingVsR10G": full_cmp["missing"]},
  "golden63": {"changedDocs": golden["changedDocs"], "changedFields": golden["changedFields"]},
  "disclosures": ["reports.ts 훅 2곳(EDIT·RESTORE INSERT returning(id) 후 같은 트랜잭션 재씰 UPDATE 2훅) — R11-A 패키지에 포함·고지됨"],
}
unit_a["checksAllPass"] = (
  unit_a["targets"]["ZJ"]["pass"] == unit_a["targets"]["ZJ"]["tests"] == 9
  and unit_a["targets"]["OW"]["pass"] == unit_a["targets"]["OW"]["tests"] == 10
  and unit_a["targets"]["HB"]["pass"] == unit_a["targets"]["HB"]["tests"] == 7
  and unit_a["targets"]["v2ToV3SemanticMapping"]["pass"] == unit_a["targets"]["v2ToV3SemanticMapping"]["tests"] == 20
  and r11a_http["pass"] == r11a_http["total"] == 9 and r11a_http["checksPass"] == r11a_http["checks"] == 19
  and d10b["pass"] == d10b["total"] == 18
  and mut_a["killed"] == mut_a["total"] == 20 and mut_a.get("survived", 0) == 0
  and full_cmp["failNewNotOld"] == 0 and golden["changedDocs"] == 0 and golden["changedFields"] == 0
)
unit_a["state"] = "VERIFIED" if unit_a["checksAllPass"] else "EVIDENCE_INCOMPLETE"

unit_b = {
  "unitId": "R11-B",
  "unit": "OPERATIONAL-CUTOVER",
  "headline": "가드 public/내구성 — EXT-R10-14~18 · scripts/rollback_guard.mjs r11b-1",
  "guard": {"toolVersion": "r11b-1", "sha256": "ae1c6ffada6f7a6ad20107b581f23d8ae17f86b5e0fc245d68142e8e0199666c",
            "baseline": {"toolVersion": "r10c-1", "sha256": "5909bd0754ea697cc016ace901bda8fbc96468eb4465791430a100d82dcccfaf"}},
  "targets": {
    "RB-74~87": {"pass": rb74["pass"], "total": rb74["total"]},
    "RB-01~73": {"pass": rb01_73_pass, "total": rb01_73_total,
                 "breakdown": {"RB-01~16+09b": rb7c, "RB-17~34": rb8c, "RB-35~55": rb9c, "RB-56~73": rb10c["summary"]}},
    "isTrueCheck": {"newAllMatch": truth["newAllMatch"], "oldAllMatch": truth["oldAllMatch"], "tablesAfterReset": truth["tablesAfterReset"],
                    "leftoverScratchTables": truth["leftoverScratchTables"], "rows": len(truth["newConstraint"])},
    "RB-72rc6Contract": {"pass": bool(rb72 and rb72.get("pass")), "code": (rb72 or {}).get("detail", {}).get("code"),
                         "commitOutcome": (rb72 or {}).get("detail", {}).get("commitOutcome"),
                         "commitRecordDurable": (rb72 or {}).get("detail", {}).get("commitRecordDurable"),
                         "operationalEvidenceComplete": (rb72 or {}).get("detail", {}).get("operationalEvidenceComplete")},
    "mutations": {"killed": mut_b_summary["killed"], "total": mut_b_summary["total"], "survived": mut_b_summary.get("survived", []), "restoredIdentical": mut_b_summary.get("restoredIdentical")},
  },
  "operationalCutoverReady": False,
  "operationalCutoverNote": "가드 단독으로 운영 전환 준비를 선언하지 않는다(항상 false). RB-74 정상 경로에서도 operationalCutoverReady=false·operationalCutoverPrerequisitesMet=true.",
  "disclosures": ["운영 도구 r11b-1(r11b-1)은 저장소 밖 운영 도구 — 누적/델타 패치에 포함되지 않음", "RB 회귀 스크립트는 R11-B 라운드와 동일하게 R9-G 통합 참조 트리(dart-r9)에서 실행"],
}
unit_b["checksAllPass"] = (
  rb74["pass"] == rb74["total"] == 14
  and rb01_73_pass == rb01_73_total == 74
  and truth["newAllMatch"] is True and truth["oldAllMatch"] is False and len(truth["newConstraint"]) == 10
  and bool(rb72 and rb72.get("pass")) and (rb72 or {}).get("detail", {}).get("code") == 6
  and mut_b_summary["killed"] == mut_b_summary["total"] == 19 and mut_b_summary.get("survived") == []
  and mut_b_summary.get("restoredIdentical") is True
)
unit_b["state"] = "VERIFIED" if unit_b["checksAllPass"] else "EVIDENCE_INCOMPLETE"

gt_cases_total = gt1.get("casesTotal", 0) + gt2.get("casesTotal", 0)
gt_cases_detected = gt1.get("casesDetected", 0) + gt2.get("casesDetected", 0)
gt_subcases = sum(len(c.get("subcases", [])) for c in gt1.get("results", []) + gt2.get("results", []))
ba = gt1.get("behaviorAssurance", {})
unit_c = {
  "unitId": "R11-C",
  "unit": "EVIDENCE-ASSURANCE",
  "headline": "게이트 평가기·자체시험 교정 — EXT-R10-02~07·21 · gate_evaluator_r11.py FULL (동결 R10-G 루트 G01~G39)",
  "evaluator": {"path": "scripts/gate_evaluator_r11.py", "sha256": "1d6fec5bc6e42a277027546e9316ee35c68926a0b6c292128d7e7f847f29aff1",
                "selftestRunnerSha256": "6dc8caba93248b8c04c26e1830c5dd017c2a8b9729d4924ea0b44d6b2c1c98b6"},
  "gateEvaluation": {"evaluationMode": ev["evaluationMode"], "evaluationSucceeded": ev["evaluationSucceeded"], "evaluationComplete": ev["evaluationComplete"],
                     "coverageComplete": ev["coverageComplete"], "evidenceConsistent": ev["evidenceConsistent"],
                     "requiredGateCount": ev["requiredGateCount"], "evaluatedGateCount": ev["evaluatedGateCount"],
                     "passingGateCount": ev["passingGateCount"], "verifiedGateCount": ev["verifiedGateCount"],
                     "failedGates": ev["failedGates"], "stateCounts": ev["stateCounts"], "overallState": ev["overallState"]},
  "selftests": {"GT-01~16": {"casesTotal": gt1["casesTotal"], "casesDetected": gt1["casesDetected"], "allDetected": gt1["allDetected"]},
                "GT-17~32": {"casesTotal": gt2["casesTotal"], "casesDetected": gt2["casesDetected"], "allDetected": gt2["allDetected"]},
                "totalDetected": gt_cases_detected, "totalCases": gt_cases_total, "subcases": gt_subcases,
                "realEvidenceUnchanged": gt1.get("realEvidenceUnchanged") and gt2.get("realEvidenceUnchanged"),
                "realEvidenceDigest": gt1.get("realEvidenceDigestAfter")},
  "behaviorAssurance": ba,
  "literalPassPatternMatches": ba.get("literalPassPatternMatches", 0),
  "disclosures": ["R11-C 판정기의 39게이트 계약(G01~G39)은 R10-G 동결 증거 루트를 대상으로 한다(EXT-R10-05의 고정 입력 목록 포함).",
                  "GT-01~32 자체시험 산출물은 R11-C 패키지에서 생성된 원본을 SHA 결박으로 검증(G38)했으며, R11-G 패키지에서 FULL 평가 재실행으로 39/39·32/32 검출을 재확인했다."],
}
unit_c["checksAllPass"] = (
  ev["evaluationSucceeded"] is True and ev["evidenceConsistent"] is True and ev["evaluationComplete"] is True
  and ev["coverageComplete"] is True and ev["evaluatedGateCount"] == ev["requiredGateCount"] == 39 and ev["failedGates"] == []
  and gt_cases_detected == gt_cases_total == 32 and gt1.get("allDetected") and gt2.get("allDetected")
  and ba.get("literalPassPatternMatches", 0) == 0
)
unit_c["state"] = "EVIDENCE_CONDITIONS_MET" if unit_c["checksAllPass"] else "EVIDENCE_INCOMPLETE"

matrix = {
  "schema": "d03-r11g-final-gate-matrix-v1",
  "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
  "task": "D-03 P2-R11-G — 최종 통합·3단위 (R11-A PRODUCT-FINANCIAL · R11-B OPERATIONAL-CUTOVER · R11-C EVIDENCE-ASSURANCE)",
  "note": "단일 allPass 키 없음(EXT-R10-21). 평가 조건 충족(evaluationSucceeded·evidenceConsistent)과 업무 안전성·기술 준비도·승인은 분리한다. 3단위 상태를 각각 분리 기록한다.",
  "approvalIssued": False,
  "technicalReadiness": "NOT_ASSESSED_BY_EVIDENCE_EVALUATOR",
  "businessSafetyStatus": "NOT_ASSESSED_BY_EVIDENCE_EVALUATOR",
  "evaluationMode": ev["evaluationMode"],
  "evaluationSucceeded": ev["evaluationSucceeded"],
  "evaluationComplete": ev["evaluationComplete"],
  "coverageComplete": ev["coverageComplete"],
  "evidenceConsistent": ev["evidenceConsistent"],
  "requiredGateCount": ev["requiredGateCount"],
  "evaluatedGateCount": ev["evaluatedGateCount"],
  "verifiedGateCount": ev["verifiedGateCount"],
  "passingGateCount": ev["passingGateCount"],
  "failedGates": ev["failedGates"],
  "stateCounts": ev["stateCounts"],
  "overallState": ev["overallState"],
  "baselineExceptions": ev["baselineExceptions"],
  "contractTransitions": ev["contractTransitions"],
  "knownLimitations": ev["knownLimitations"],
  "disclosures": ev["disclosures"],
  "disclosedLimitations": ev["disclosedLimitations"],
  "unresolvedRisks": ev["unresolvedRisks"],
  "unitStates": {"R11-A": unit_a, "R11-B": unit_b, "R11-C": unit_c},
  "integration": {
    "candidateCommit": verify_patch["isolatedCandidate"]["commit"],
    "candidateTree": verify_patch["isolatedCandidate"]["tree"],
    "trackedFiles": verify_patch["summary"]["trackedFiles"],
    "changedVsHead": verify_patch["summary"]["changedVsHead"],
    "changedVsR10G": verify_patch["summary"]["changedVsR10G"],
    "overlapTotal": verify_patch["summary"]["overlapTotal"],
    "ddlChanges": verify_patch["summary"]["ddlChanges"],
    "patchVerificationAllPass": verify_patch["summary"]["allPass"],
    "fingerprints": {
      "firstRaw": fp["combinedSingleFingerprint"]["firstBuildRaw"],
      "finalRaw": fp["combinedSingleFingerprint"]["finalCleanRebuildRaw"],
      "stampNormalized": fp["combinedSingleFingerprint"]["stampNormalized"],
      "stampNormalizedEqualsFirstRaw": fp["combinedSingleFingerprint"]["stampNormalizedEqualsFirstRaw"],
      "pathAndStampNormalized": fp["combinedSingleFingerprint"]["pathAndStampNormalized"],
    },
  },
  "gateEvaluation": ev,
}
# 안전장치: allPass 키 부재 확인
def has_allpass(o):
    if isinstance(o, dict):
        return ("allPass" in o) or any(has_allpass(v) for v in o.values())
    if isinstance(o, list):
        return any(has_allpass(v) for v in o)
    return False
assert not has_allpass(matrix), "allPass key must not exist anywhere"
json.dump(matrix, open(f"{OUT}/FINAL-GATE-MATRIX.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({"units": {k: {"state": v["state"], "checksAllPass": v["checksAllPass"]} for k, v in matrix["unitStates"].items()},
                  "evaluationSucceeded": matrix["evaluationSucceeded"], "evidenceConsistent": matrix["evidenceConsistent"],
                  "approvalIssued": matrix["approvalIssued"]}, ensure_ascii=False, indent=1))
