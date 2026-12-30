#!/usr/bin/env python3
"""D-03 P2-R12-G — FINAL-GATE-MATRIX.json (3단위 분리 상태 + R12-C 게이트 평가기 FULL 결과).

단일 allPass 키를 두지 않는다(EXT-R10-21). 평가 성공(evaluationSucceeded·evidenceConsistent)과
업무 안전성·승인가능성은 분리한다: technicalReadiness/businessSafetyStatus = NOT_ASSESSED_BY_EVIDENCE_EVALUATOR,
approvalIssued = false, operationalCutoverReady = false.

EXT-R11-06 기준선 분리:
  - evaluatedBaseline  : 동결 R10-G 증거에 대한 평가기 회귀(39게이트) — evaluator FULL 결과
  - currentCandidateEvaluation : 기준선 평가기가 평가하지 않음(NOT_ASSESSED_BY_BASELINE_EVALUATOR)
  - currentR12CandidateVerification : R12-G 격리 통합 트리에서 별도 수행한 R12 후보 검증 실측(승인·전환준비 아님)
"""
import json, os
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = f"{OUT}/results"

def J(name):
    return json.load(open(f"{R}/{name}", encoding="utf-8"))

ev = J("r12c-full-evaluation.json")
gt1 = J("gt-01-16-selftest.json")
gt2 = J("gt-17-32-selftest.json")
gt3 = J("gt-33-46-selftest.json")
des = J("designated-regressions.json")
r12a_http = J("r12a-post/r12a-verify.json")["summary"]
r12a_fs = J("r12a-fs/r12a-verify.json")["summary"]
r11a_http = J("r11a-post/r11a-verify.json")["summary"]
r11a_fs = J("r11a-fs/r11a-verify.json")["summary"]
d10b = J("d10b-post/r10b-verify.json")["summary"]
d10b_fs = J("d10b-fs/r10b-verify.json")["summary"]
mut_a = J("mutations-r12a.json")["summary"]
mut_b = J("mutations-r12b/summary.json")
full_cmp = J("full-node-test-compare-vs-r11g.json")
golden = J("golden63-compare.json")
rb88 = J("rb-r12b-post/r12b-rb.json")["summary"]
rb88_fs = J("rb-r12b-fs/r12b-rb.json")["summary"]
rb74 = J("rb-r11b-post/r11b-rb.json")["summary"]
rb74_fs = J("rb-r11b-fs/r11b-rb.json")["summary"]
rb7c = J("r7c-rb/r7c-rb-post.json")["summary"]
rb8c = J("r8c-rb/r8c-rb.json")["summary"]
rb9c = J("r9c-rb/r9c-rb.json")["summary"]
rb10c = J("r10c-rb/r10c-rb.json")
rb7c_fs = J("r7c-fs/r7c-rb-post.json")["summary"]
rb8c_fs = J("r8c-fs/r8c-rb.json")["summary"]
rb9c_fs = J("r9c-fs/r9c-rb.json")["summary"]
rb10c_fs = J("r10c-fs/r10c-rb.json")
truth = J("ext-r7-15-check-truth.json")
sign = J("db54-failure-signatures-vs-r11g.json")
fp = J("fingerprint-separation.json")
verify_patch = J("patch-verification.json")
r6b = J("r6b-browser/r6b-admin-consistency-browser.json")
hist = J("browser-history/r5c-admin-browser.json")
ident = J("identity-browser/r5b-admin-identity-browser.json")
full_sum = J("full-node-test-summary.json")

rb01_73_total = sum(s["total"] for s in (rb7c, rb8c, rb9c, rb10c["summary"]))
rb01_73_pass = sum(s["pass"] for s in (rb7c, rb8c, rb9c, rb10c["summary"]))
rb_all_total = rb88["total"] + rb74["total"] + rb01_73_total
rb_all_pass = rb88["pass"] + rb74["pass"] + rb01_73_pass
rb_all_fs = rb88_fs["pass"] + rb74_fs["pass"] + rb7c_fs["pass"] + rb8c_fs["pass"] + rb9c_fs["pass"] + rb10c_fs["summary"]["pass"]
rb_all_fs_total = rb88_fs["total"] + rb74_fs["total"] + rb7c_fs["total"] + rb8c_fs["total"] + rb9c_fs["total"] + rb10c_fs["summary"]["total"]

unit_a = {
  "unitId": "R12-A",
  "unit": "PRODUCT-FINANCIAL",
  "headline": "문구·비율·UPDATE 0행 — EXT-R11-01 · EXT-R11-07 · EXT-R11-02 · r12a-from-r11g.patch (4파일)",
  "targets": {
    "ZK": {"pass": des["d03-r12a-amount-binding-zk"]["pass"], "tests": des["d03-r12a-amount-binding-zk"]["tests"]},
    "ZJ": {"pass": des["d03-r11a-finance-v3-zj"]["pass"], "tests": des["d03-r11a-finance-v3-zj"]["tests"]},
    "OW": {"pass": des["d03-r11a-ownership-ow"]["pass"], "tests": des["d03-r11a-ownership-ow"]["tests"]},
    "HB": {"pass": des["d03-r11a-history-binding-hb"]["pass"], "tests": des["d03-r11a-history-binding-hb"]["tests"]},
    "v2ToV3SemanticMapping": {"pass": des["d03-r11a-v3-semantic-mapping"]["pass"], "tests": des["d03-r11a-v3-semantic-mapping"]["tests"]},
    "httpR12aVerify": {"pass": r12a_http["pass"], "total": r12a_http["total"], "checksPass": r12a_http["checksPass"], "checks": r12a_http["checks"]},
    "httpR12aVerifyFinalCleanRebuild": {"pass": r12a_fs["pass"], "total": r12a_fs["total"], "checksPass": r12a_fs["checksPass"], "checks": r12a_fs["checks"]},
    "httpR11aVerify": {"pass": r11a_http["pass"], "total": r11a_http["total"], "checksPass": r11a_http["checksPass"], "checks": r11a_http["checks"],
                        "finalCleanRebuild": {"pass": r11a_fs["pass"], "total": r11a_fs["total"]}},
    "d10bVerify": {"pass": d10b["pass"], "total": d10b["total"], "checksPass": d10b["checksPass"], "checks": d10b["checks"],
                    "finalCleanRebuild": {"pass": d10b_fs["pass"], "total": d10b_fs["total"]}},
    "mutations": {"killed": mut_a["killed"], "total": mut_a["total"], "survived": mut_a.get("survived", 0), "anchorFail": mut_a.get("anchorFail", 0),
                  "buildFail": mut_a.get("buildFail", 0), "allRestored": mut_a.get("allRestored"), "cleanRebuildRc": mut_a.get("cleanRebuildRc")},
  },
  "fullNodeTest": {"tests": full_sum["totals"]["tests"], "pass": full_sum["totals"]["pass"], "fail": full_sum["totals"]["fail"], "skipped": full_sum["totals"]["skipped"],
                   "addedTestsVsR11G": full_cmp["added"], "newFailVsR11G": full_cmp["failNewNotOld"], "missingVsR11G": full_cmp["missing"]},
  "golden63": {"changedDocs": golden["changedDocs"], "changedFields": golden["changedFields"]},
  "db54": {"files": 51, "tests": 372, "pass": 319, "fail": 52, "skipped": 1, "dartTemplate": "72/72",
           "failedNamesIdenticalToR11G": (sign["newOnlyNames"] == [] and sign["resolvedNames"] == [] and sign["newFailures"] == sign["baselineFailures"] == 52),
           "sameDateNormalizedCount": sign["sameDateNormalizedCount"], "sameStrictCount": sign["sameStrictCount"]},
  "disclosures": ["EXT-R11-01·07: 금액 서술기·비율 의미 필드(derivedRatioPercentKind·feasibleMinRatioPercent·possibleMaxRatioPercent) 추가 — 기존 공개 필드 유지, 의미 표지로 분리",
                  "EXT-R11-02: bindInsertedCorrectionHistoryRowId 공통 경계가 EDIT·RESTORE·power-map 3경로의 이력 행 id 재결박을 fail-closed 확인(실패 시 트랜잭션 원복·500)",
                  "DB54 strict 서명 51/52 — 1건(admin-events-api CSV 파일명)은 날짜(2026-12-31 vs R11-G 2026-12-30)만 다르고 날짜정규화 52/52 동일"],
}
unit_a["checksAllPass"] = (
  unit_a["targets"]["ZK"]["pass"] == unit_a["targets"]["ZK"]["tests"] == 19
  and unit_a["targets"]["ZJ"]["pass"] == unit_a["targets"]["ZJ"]["tests"] == 9
  and unit_a["targets"]["OW"]["pass"] == unit_a["targets"]["OW"]["tests"] == 10
  and unit_a["targets"]["HB"]["pass"] == unit_a["targets"]["HB"]["tests"] == 7
  and unit_a["targets"]["v2ToV3SemanticMapping"]["pass"] == unit_a["targets"]["v2ToV3SemanticMapping"]["tests"] == 20
  and r12a_http["pass"] == r12a_http["total"] == 17 and r12a_http["checksPass"] == r12a_http["checks"] == 37
  and r12a_fs["pass"] == r12a_fs["total"] == 17 and r12a_fs["checksPass"] == r12a_fs["checks"] == 37
  and r11a_http["pass"] == r11a_http["total"] == 9 and r11a_http["checksPass"] == r11a_http["checks"] == 19 and r11a_fs["pass"] == r11a_fs["total"] == 9
  and d10b["pass"] == d10b["total"] == 18 and d10b["checksPass"] == d10b["checks"] == 41 and d10b_fs["pass"] == d10b_fs["total"] == 18
  and mut_a["killed"] == mut_a["total"] == 22 and mut_a.get("survived", 0) == 0 and mut_a.get("anchorFail", 0) == 0 and mut_a.get("allRestored") is True
  and full_cmp["failNewNotOld"] == 0 and full_cmp["missing"] == 0 and full_cmp["added"] == 19
  and golden["changedDocs"] == 0 and golden["changedFields"] == 0
  and sign["newOnlyNames"] == [] and sign["resolvedNames"] == [] and sign["sameDateNormalizedCount"] == 52
)
unit_a["state"] = "VERIFIED" if unit_a["checksAllPass"] else "EVIDENCE_INCOMPLETE"

unit_b = {
  "unitId": "R12-B",
  "unit": "OPERATIONAL-CUTOVER",
  "headline": "가드 R11-G v3 호환·COMMIT 확정 예외 분류·상태 필드 계약 — EXT-R11-03 · EXT-R11-08 · EXT-R11-09 · scripts/rollback_guard.mjs r12b-1",
  "guard": {"toolVersion": "r12b-1", "sha256": "be0c70f35abe55d985c4fc94c400b29b3a7acebae7b2fdaec4aeab34a45ced78",
            "baseline": {"toolVersion": "r11b-1", "sha256": "ae1c6ffada6f7a6ad20107b581f23d8ae17f86b5e0fc245d68142e8e0199666c"}},
  "targets": {
    "RB-88~106": {"pass": rb88["pass"], "total": rb88["total"],
                  "finalCleanRebuild": {"pass": rb88_fs["pass"], "total": rb88_fs["total"]}},
    "RB-74~87": {"pass": rb74["pass"], "total": rb74["total"],
                 "finalCleanRebuild": {"pass": rb74_fs["pass"], "total": rb74_fs["total"]}},
    "RB-01~73": {"pass": rb01_73_pass, "total": rb01_73_total,
                 "breakdown": {"RB-01~16+09b": rb7c, "RB-17~34": rb8c, "RB-35~55": rb9c, "RB-56~73": rb10c["summary"]},
                 "finalCleanRebuild": {"pass": rb7c_fs["pass"] + rb8c_fs["pass"] + rb9c_fs["pass"] + rb10c_fs["summary"]["pass"],
                                       "total": rb7c_fs["total"] + rb8c_fs["total"] + rb9c_fs["total"] + rb10c_fs["summary"]["total"]}},
    "rbTotalAll": {"pass": rb_all_pass, "total": rb_all_total, "finalCleanRebuild": {"pass": rb_all_fs, "total": rb_all_fs_total}},
    "isTrueCheck": {"newAllMatch": truth["newAllMatch"], "oldAllMatch": truth["oldAllMatch"], "tablesAfterReset": truth["tablesAfterReset"],
                    "leftoverScratchTables": truth["leftoverScratchTables"], "rows": len(truth["newConstraint"])},
    "mutations": {"killed": mut_b["killed"], "total": mut_b["total"], "survived": mut_b.get("survived", []),
                  "restoredIdentical": mut_b.get("restoredIdentical"), "originalSha256": mut_b.get("originalSha256"), "finalSha256": mut_b.get("finalSha256")},
  },
  "operationalCutoverReady": False,
  "operationalCutoverNote": "가드 단독으로 운영 전환 준비를 선언하지 않는다(항상 false). r12b-1 모든 출력에서 operationalCutoverReady=false 강제.",
  "disclosures": ["운영 도구 r12b-1(scripts/rollback_guard.mjs)은 저장소 밖 운영 도구 — 누적/델타 패치에 포함되지 않음(패키지 scripts/rollback_guard.mjs·입력 r12b-from-r11b.patch로 대표)",
                  "모든 RB 시험(RB-01~106)을 최종 R12-G v3 통합 트리(/workspace/.tmp/d03_r12g/dart)에서 실행하고 최종 클린 재빌드 뒤 107/107 재확인",
                  "rc 6 은 COMMITTED(확정)이되 운영 증거 미완성/후처리 실패 — 재실행 금지·재대조·기동 불허 계약"],
}
unit_b["checksAllPass"] = (
  rb88["pass"] == rb88["total"] == 19 and rb88_fs["pass"] == rb88_fs["total"] == 19
  and rb74["pass"] == rb74["total"] == 14 and rb74_fs["pass"] == rb74_fs["total"] == 14
  and rb01_73_pass == rb01_73_total == 74 and (rb7c_fs["pass"] + rb8c_fs["pass"] + rb9c_fs["pass"] + rb10c_fs["summary"]["pass"]) == 74
  and rb_all_pass == rb_all_total == 107 and rb_all_fs == rb_all_fs_total == 107
  and truth["newAllMatch"] is True and truth["oldAllMatch"] is False and len(truth["newConstraint"]) == 10
  and mut_b["killed"] == mut_b["total"] == 14 and mut_b.get("survived") == [] and mut_b.get("restoredIdentical") is True
)
unit_b["state"] = "VERIFIED" if unit_b["checksAllPass"] else "EVIDENCE_INCOMPLETE"

gt_cases_total = gt1.get("casesTotal", 0) + gt2.get("casesTotal", 0) + gt3.get("casesTotal", 0)
gt_cases_detected = gt1.get("casesDetected", 0) + gt2.get("casesDetected", 0) + gt3.get("casesDetected", 0)
gt_subcases = sum(len(c.get("subcases", [])) for c in gt1.get("results", []) + gt2.get("results", []) + gt3.get("results", []))
ba = gt1.get("behaviorAssurance", {})
unit_c = {
  "unitId": "R12-C",
  "unit": "EVIDENCE-ASSURANCE",
  "headline": "게이트 평가기·자체시험 기준선 분리·불변식 교정 — EXT-R11-04/05/06/M01 · gate_evaluator_r12.py FULL (동결 R10-G 루트 G01~G39)",
  "evaluator": {"path": "scripts/gate_evaluator_r12.py", "sha256": "fce30c6a50c5df962da352ff04245fd9767d07cc19d8104abefea083689f843b",
                "selftestRunnerSha256": "a9556f8137c916385b39e5f0f638945f9ed9c6550ac93f3eea108be4e78c433e"},
  "gateEvaluation": {"schema": ev.get("schema"), "evaluationMode": ev["evaluationMode"], "evaluationSubject": ev.get("evaluationSubject"),
                     "evaluationSucceeded": ev["evaluationSucceeded"], "evaluationComplete": ev["evaluationComplete"],
                     "coverageComplete": ev["coverageComplete"], "evidenceConsistent": ev["evidenceConsistent"],
                     "requiredGateCount": ev["requiredGateCount"], "evaluatedGateCount": ev["evaluatedGateCount"],
                     "passingGateCount": ev["passingGateCount"], "verifiedGateCount": ev["verifiedGateCount"],
                     "failedGates": ev["failedGates"], "stateCounts": ev["stateCounts"], "overallState": ev["overallState"]},
  "evaluatedBaseline": ev.get("evaluatedBaseline"),
  "currentCandidateEvaluation": ev.get("currentCandidateEvaluation"),
  "selftests": {"GT-01~16": {"casesTotal": gt1["casesTotal"], "casesDetected": gt1["casesDetected"], "allDetected": gt1["allDetected"]},
                "GT-17~32": {"casesTotal": gt2["casesTotal"], "casesDetected": gt2["casesDetected"], "allDetected": gt2["allDetected"]},
                "GT-33~46": {"casesTotal": gt3["casesTotal"], "casesDetected": gt3["casesDetected"], "allDetected": gt3["allDetected"]},
                "totalDetected": gt_cases_detected, "totalCases": gt_cases_total, "subcases": gt_subcases,
                "realEvidenceUnchanged": bool(gt1.get("realEvidenceUnchanged") and gt2.get("realEvidenceUnchanged") and gt3.get("realEvidenceUnchanged")),
                "realEvidenceDigest": gt1.get("realEvidenceDigestAfter"),
                "rerunInPackage": True},
  "behaviorAssurance": ba,
  "literalPassPatternMatches": ba.get("literalPassPatternMatches", 0),
  "disclosures": ["R12-C 판정기의 39게이트 계약(G01~G39)은 동결 R10-G 증거 루트를 대상으로 한다(evaluatedBaseline = R10-G-FROZEN-EVIDENCE-20261230).",
                  "currentCandidateEvaluation.status = NOT_ASSESSED_BY_BASELINE_EVALUATOR — 이 39/39 를 현재 R12 후보 안전성·승인으로 읽으면 안 된다(EXT-R11-06). 현재 R12 후보 검증은 currentR12CandidateVerification 에 별도 기록.",
                  "GT-01~46 자체시험을 R12-G 패키지 scripts/gt_self_test_r12.py 로 동결 R10-G 루트에 재실행(46/46 DETECTED, 62 subcase)하고, 그 산출물을 G38 이 SHA 결박으로 검증하도록 FULL 평가를 재실행했다.",
                  "G38 은 자체시험 산출물을 패키지 results/ 에서 읽는다(<package>/results/gt-*-selftest.json)."],
}
unit_c["checksAllPass"] = (
  ev["evaluationSucceeded"] is True and ev["evidenceConsistent"] is True and ev["evaluationComplete"] is True
  and ev["coverageComplete"] is True and ev["evaluatedGateCount"] == ev["requiredGateCount"] == 39 and ev["failedGates"] == []
  and gt_cases_detected == gt_cases_total == 46 and gt1.get("allDetected") and gt2.get("allDetected") and gt3.get("allDetected")
  and gt_subcases == 62 and ba.get("literalPassPatternMatches", 0) == 0
  and ("allPass" not in ev)
  and ev.get("evaluatedBaseline", {}).get("baselineId") == "R10-G-FROZEN-EVIDENCE-20261230"
  and ev.get("currentCandidateEvaluation", {}).get("status") == "NOT_ASSESSED_BY_BASELINE_EVALUATOR"
  and ev["approvalIssued"] is False
)
unit_c["state"] = "EVIDENCE_CONDITIONS_MET" if unit_c["checksAllPass"] else "EVIDENCE_INCOMPLETE"

current_r12 = {
  "note": "R12-G 격리 통합 후보 트리(/workspace/.tmp/d03_r12g/dart, p0→r11g→r12a)에서 R12-G 작업이 별도 수행한 후보 검증 실측 요약. 동결 R10-G 증거에 대한 gateEvaluator(39/39) 결과와는 다른 축이며, 승인·기술 준비도·업무 안전성·운영 전환 준비를 뜻하지 않는다.",
  "approvalIssued": False,
  "operationalCutoverReady": False,
  "candidate": {
    "candidateCommit": verify_patch["isolatedCandidate"]["commit"],
    "candidateTree": verify_patch["isolatedCandidate"]["tree"],
    "trackedFiles": verify_patch["summary"]["trackedFiles"],
    "changedVsHead": verify_patch["summary"]["changedVsHead"],
    "changedVsR11G": verify_patch["summary"]["changedVsR11G"],
    "deltaFiles": verify_patch["summary"]["deltaFiles"],
    "cumulativeFiles": verify_patch["summary"]["cumulativeFiles"],
    "overlapTotal": verify_patch["summary"]["overlapTotal"],
    "ddlChanges": verify_patch["summary"]["ddlChanges"],
    "patchVerificationAllPass": verify_patch["summary"]["allPass"],
    "unitOverlapChromium": {
      "r6bAdminConsistency": {"pass": r6b.get("checksPass"), "total": r6b.get("checksTotal"), "consoleErrors": len(r6b.get("consoleErrors", []))},
      "historyBrowser": {"pass": hist.get("checksPass"), "total": hist.get("checksTotal"), "consoleErrors": len(hist.get("consoleErrors", []))},
      "identityBrowser": {"pass": ident.get("checksPass"), "total": ident.get("checksTotal"), "consoleErrors": len(ident.get("consoleErrors", []))},
    },
    "mutations": {"r12a": {"killed": mut_a["killed"], "total": mut_a["total"]},
                  "r12b": {"killed": mut_b["killed"], "total": mut_b["total"]},
                  "totalKilled": mut_a["killed"] + mut_b["killed"], "total": mut_a["total"] + mut_b["total"]},
    "fullNodeTest": {"tests": full_sum["totals"]["tests"], "pass": full_sum["totals"]["pass"], "fail": full_sum["totals"]["fail"], "skipped": full_sum["totals"]["skipped"],
                     "addedTestsVsR11G": full_cmp["added"], "newFailVsR11G": full_cmp["failNewNotOld"], "missingVsR11G": full_cmp["missing"]},
    "golden63": {"changedDocs": golden["changedDocs"], "changedFields": golden["changedFields"]},
    "db54": {"files": 51, "tests": 372, "pass": 319, "fail": 52, "skipped": 1, "dartTemplate": "72/72",
             "failedNamesIdenticalToR11G": True, "sameDateNormalizedCount": sign["sameDateNormalizedCount"], "sameStrictCount": sign["sameStrictCount"]},
    "fingerprints": {
      "firstRaw": fp["combinedSingleFingerprint"]["firstBuildRaw"],
      "finalRaw": fp["combinedSingleFingerprint"]["finalCleanRebuildRaw"],
      "stampNormalized": fp["combinedSingleFingerprint"]["stampNormalized"],
      "stampNormalizedEqualsFirstRaw": fp["combinedSingleFingerprint"]["stampNormalizedEqualsFirstRaw"],
      "pathAndStampNormalized": fp["combinedSingleFingerprint"]["pathAndStampNormalized"],
    },
  },
  "unitStates": {"R12-A": unit_a["state"], "R12-B": unit_b["state"], "R12-C": unit_c["state"]},
}

matrix = {
  "schema": "d03-r12g-final-gate-matrix-v1",
  "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
  "task": "D-03 P2-R12-G — 최종 통합·3단위 (R12-A PRODUCT-FINANCIAL · R12-B OPERATIONAL-CUTOVER · R12-C EVIDENCE-ASSURANCE)",
  "note": "단일 allPass 키 없음(EXT-R10-21). 평가 조건 충족(evaluationSucceeded·evidenceConsistent)과 업무 안전성·기술 준비도·승인·운영 전환 준비는 분리한다. 3단위 상태를 각각 분리 기록한다. EXT-R11-06: evaluatedBaseline(동결 R10-G 평가기 회귀)과 currentCandidateEvaluation(기준선 평가기 미평가) 및 currentR12CandidateVerification(R12-G 별도 통합 검증)을 명확히 분리한다.",
  "approvalIssued": False,
  "operationalCutoverReady": False,
  "technicalReadiness": "NOT_ASSESSED_BY_EVIDENCE_EVALUATOR",
  "businessSafetyStatus": "NOT_ASSESSED_BY_EVIDENCE_EVALUATOR",
  "evaluationMode": ev["evaluationMode"],
  "evaluationSubject": ev.get("evaluationSubject"),
  "evaluatedBaseline": ev.get("evaluatedBaseline"),
  "currentCandidateEvaluation": ev.get("currentCandidateEvaluation"),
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
  "unitStates": {"R12-A": unit_a, "R12-B": unit_b, "R12-C": unit_c},
  "currentR12CandidateVerification": current_r12,
  "integration": {
    "candidateCommit": verify_patch["isolatedCandidate"]["commit"],
    "candidateTree": verify_patch["isolatedCandidate"]["tree"],
    "trackedFiles": verify_patch["summary"]["trackedFiles"],
    "changedVsHead": verify_patch["summary"]["changedVsHead"],
    "changedVsR11G": verify_patch["summary"]["changedVsR11G"],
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
assert matrix["approvalIssued"] is False and matrix["operationalCutoverReady"] is False
json.dump(matrix, open(f"{OUT}/FINAL-GATE-MATRIX.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({"units": {k: {"state": v["state"], "checksAllPass": v["checksAllPass"]} for k, v in matrix["unitStates"].items()},
                  "evaluationSucceeded": matrix["evaluationSucceeded"], "evidenceConsistent": matrix["evidenceConsistent"],
                  "approvalIssued": matrix["approvalIssued"], "evaluatedBaselineId": matrix["evaluatedBaseline"]["baselineId"],
                  "currentCandidateEvaluationStatus": matrix["currentCandidateEvaluation"]["status"]}, ensure_ascii=False, indent=1))
