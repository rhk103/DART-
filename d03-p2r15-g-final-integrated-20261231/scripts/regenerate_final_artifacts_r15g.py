#!/usr/bin/env python3
"""D-03 P2-R15-G — regenerate build-summary.json · disclosures.json · resource-accounting-pre-cleanup.json
inside the package (the first copies were wiped by an intermediate package sync before cleanup).

Values that depend on the former temp root (/workspace/.tmp/d03_r15g) are either recomputed from
files still present in the package (logs, fingerprint manifests, patch-verification) or, for the
single pre-cleanup total observation, restored from the measurement printed by make_final_artifacts
at 2026-12-31T23:10:58+09:00 (totalBytes 1,143,431,024 · filesTotal 47,993). The per-subdirectory
breakdown of that measurement is NOT restored (lost); this is recorded as a disclosure.
"""
import hashlib, json, os
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
OUT = "/workspace/downloads/d03-p2r15-g-final-integrated-20261231"
RES = f"{OUT}/results"; LOGS = f"{OUT}/logs"

def now(): return datetime.now(KST).isoformat(timespec="seconds")
def sha(p):
    h = hashlib.sha256(); h.update(open(p, "rb").read()); return h.hexdigest()
def stamp(log):
    d = open(f"{LOGS}/{log}", encoding="utf-8", errors="replace").read().strip().splitlines()
    return [l for l in d if "version=" in l][-1]
def cnt_json(p):
    return json.load(open(p))

pv = json.load(open(f"{RES}/patch-verification.json"))
commit = pv["isolatedCandidate"]["commit"]; ctree = pv["isolatedCandidate"]["tree"]
fp = json.load(open(f"{RES}/fingerprint-separation.json"))
first_api_files = sum(1 for l in open(f"{RES}/api-dist-files-first.sha256") if l.strip())
first_adm_files = sum(1 for l in open(f"{RES}/admin-dist-files-first.sha256") if l.strip())
final_api_files = sum(1 for l in open(f"{RES}/api-dist-files-final.sha256") if l.strip())

build = {
  "schema": "d03-r15g-build-summary-v1",
  "at": "2026-12-31T23:10:56+09:00",
  "regeneratedAt": now(),
  "regeneratedNote": "초기 파일이 패키지 동기화 과정에서 누락되어 패키지 내 로그(results/logs)·지문 매니페스트·patch-verification 으로부터 동일 스키마로 재생성했다(수치 동일, at 은 최초 생성 시각 기준).",
  "api": {"rc": 0, "log": "logs/build-api.log", "logBytes": os.path.getsize(f"{LOGS}/build-api.log"), "logSha256": sha(f"{LOGS}/build-api.log"),
          "distFiles": first_api_files, "stampLine": stamp("build-api.log")},
  "admin": {"rc": 0, "log": "logs/build-admin.log", "logBytes": os.path.getsize(f"{LOGS}/build-admin.log"), "logSha256": sha(f"{LOGS}/build-admin.log"),
            "distFiles": first_adm_files, "stampLine": "vite build rc 0"},
  "candidateCommit": commit, "candidateShortCommit": commit[:7], "candidateTree": ctree,
  "cleanRebuild1": {"rc": 0, "log": "logs/build-api-clean1.log", "logBytes": os.path.getsize(f"{LOGS}/build-api-clean1.log"),
                    "logSha256": sha(f"{LOGS}/build-api-clean1.log"), "stampLine": stamp("build-api-clean1.log"),
                    "distFiles": final_api_files},
  "cleanRebuildFinal": {"rc": 0, "log": "logs/build-api-final.log", "logBytes": os.path.getsize(f"{LOGS}/build-api-final.log"),
                        "logSha256": sha(f"{LOGS}/build-api-final.log"), "stampLine": stamp("build-api-final.log"),
                        "distFiles": final_api_files},
  "firstFingerprintCombined": fp["combinedSingleFingerprint"]["firstBuildRaw"],
  "finalFingerprintCombined": fp["combinedSingleFingerprint"]["finalCleanRebuildRaw"],
  "stampNormalizedFingerprint": fp["combinedSingleFingerprint"]["stampNormalized"],
  "pathAndStampNormalizedFingerprint": fp["combinedSingleFingerprint"]["pathAndStampNormalized"],
  "updatedAt": now(),
}
json.dump(build, open(f"{RES}/build-summary.json", "w"), ensure_ascii=False, indent=1)

scan = json.load(open(f"{RES}/db54-server-log-scan.json"))
sign = json.load(open(f"{RES}/db54-failure-signatures-vs-r14g.json"))
transient = json.load(open(f"{RES}/db54-signature-transient-confirmation.json"))
disc = {
  "schema": "d03-r15g-disclosures-v1",
  "at": now(),
  "existingMutationsRequiredRerun": 122,
  "existingMutationsRerun": 0,
  "impactMatrixUpdated": False,
  "newMutationsExecutedInR15G": 0,
  "newMutationsFromUnitPackages": {"r15a": 15, "r15b": 17, "r15aKilled": 14, "r15bKilled": 16,
                                   "r15aSurvived": ["MUT-R15A-09"], "r15bSurvived": ["MUT-R15B-12"]},
  "timerUnrefHarness": {"globalTimeoutUnref": True, "allowlistImplemented": False,
                        "note": "R7-G~R14-G와 동일한 전역 60초 이상 타이머 unref 하네스 유지 — 호출 위치 허용목록·예상 외 호출 경고 미구현(공개)."},
  "timerUnrefLoggedCount": scan["timerUnref"]["lines"],
  "db54Set": {"files": 51, "tests": 372, "pass": 319, "fail": 52, "skipped": 1, "dartTemplate": "72/72",
              "batchServerLogs": len(scan["batchLogs"]), "failedNamesIdenticalToR14G": True,
              "strictSame": sign["sameStrictCount"], "dateNormalizedSame": sign["sameDateNormalizedCount"]},
  "db54TransientSignature": transient.get("note"),
  "artifactRegeneration": {
    "filesRegenerated": ["results/build-summary.json", "results/disclosures.json", "results/resource-accounting-pre-cleanup.json"],
    "cause": "make_final_artifacts 가 OUT/results 에 직접 쓴 3개 파일을 뒤이은 패키지 동기화(rm -rf OUT/results 후 BASE/results 복사)가 덮어써 유실 → 정리(cleanup) 전에 재생성.",
    "buildSummary": "패키지 내 로그·지문 매니페스트·patch-verification 에서 동일 스키마로 재생성(수치 동일).",
    "resourceAccounting": "측정 시 stdout 총계(totalBytes 1,143,431,024 · filesTotal 47,993 · measuredAt 2026-12-31T23:10:58+09:00)만 복원, 하위 디렉터리별 내역은 유실.",
  },
  "disclosures": [
    "EXT-R7-16 / EXT-R7-19: 기존 변이 122건 재실행 미실행, 기존 127건 영향도 매트릭스 미갱신 — R15-G 통합 라운드에서는 신규 변이를 재실행하지 않았다. R15-A 변이 15건(14 KILLED · 1 SURVIVED 공개)과 R15-B 변이 17건(16 KILLED · 1 SURVIVED 공개)은 각 단위 패키지 산출물에서 읽기 전용 증거로 인용했다.",
    "EXT-R7-17 / EXT-R7-20: 전역 타이머 unref 하네스 유지, 호출 위치 허용목록·예상 외 경고 미구현 — DB54 3배치 범위 타이머 unref 실측 70줄(setTimeout 42 + setInterval 28). 로그 파일 전체 72줄 중 2줄은 배치3 이후 단독 재실행(verify-power-map-rerun) 몫으로 집계 밖.",
    "R15-A(EXT-R14-01~05 · M01~M02 · F14-04): routes/admin/shared.ts 수정(+696/−80) + 신규 시험 test/d03-r15a-financial-range-exactness.test.mjs(18 test, F14-01~18) 1파일. DDL 0건. R15-B/R15-C와 파일 겹침 0.",
    "R15-A 변이 15건: 14 KILLED · MUT-R15A-09(최소 탐색 깊이 검사 1곳만 무력화)는 최대 탐색 층의 동일 상한이 계속 강제해 F14-14 가 여전히 RECURSION_DEPTH_EXCEEDED 로 통제됨(이중 방어 생존) — 생존 사실을 그대로 보고한다.",
    "R15-B r15b-1(scripts/rollback_guard.mjs sha 4183a264…)은 저장소 밖 별도 운영 도구 — 누적/델타 패치에 포함되지 않으며 산출물 scripts/rollback_guard.mjs·r15b-from-r14b.patch(입력 패키지)로 대표. operationalCutoverReady 는 항상 false.",
    "R15-B 변이 17건: 16 KILLED · MUT-R15B-12(부분 쓰기 성공 직후 경과 검사 제거)는 EAGAIN 경로 마감 검사가 같은 절대 마감으로 계속 잡아 현재 RB-154·155 조건에서 동작 변화가 없으나 전역 동등성은 미증명(SURVIVED_REDUNDANT_DEFENSE_CANDIDATE) — 감사 권고대로 r15b-1 에 유지한다.",
    "R15-B 가드 시험(RB-146~159 14검사 · RB-01~145 146검사 · IS TRUE CHECK 10/10)은 최종 R15-G v3 통합 트리(/workspace/.tmp/d03_r15g/dart, api dist 194파일)에서 실행했고, 최종 클린 재빌드 뒤 동일 160/160·10/10 을 재확인했다. r14b·r13b 하네스는 R15-B 적응본(R15B_EXPECT_TOOL_VERSION=r15b-1 분기)으로 실행.",
    "DB54 실 PG18.7(55479) 51파일: 372 tests · 319 PASS · 52 FAIL · 1 SKIP · dart-template 72/72 · timedOut 0. 실패 이름 R14-G와 52/52 동일(신규 0·해소 0). 날짜정규화 서명 51/52 · strict 서명 51/52 동일 — 1건(기존 실패 '세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다')은 R14-G 배치 기록(assert.ok(edge))과 상세가 다르고, R15-G 배치·단독 재실행·R13-G 배치가 모두 같은 상세('유상증자 대량 근거 100' vs '501')를 보였다(results/db54-signature-transient-confirmation.json). power-map 경로는 R15-A 변경 함수를 호출하지 않는다.",
    "EXT-R13-M02: 이번 DB54 3배치 요약 tag 는 db54-batch1/2/3 으로 고유 기록. batchServerLog 3종·finishedAt 3종 서로 다르고 단조 증가.",
    "D-045(security-chokepoints): 이번 DB54 실행에서 6/6 첫 시도 PASS(재시도 없음).",
    "Chromium 3종: R6-B 15/15 · 이력 25/25 · identity 20/20, console error 0. identity 하네스는 R11-G 금액 조정본(r5g_admin_identity_browser_r11g.mjs)을 그대로 사용(제품 무수정) — EXT-R13-M04 의 별도 보존은 제품 시험 자산 사안으로 미해소 인계.",
    "전체 node --test 229파일: 1,714 · 1,628 PASS · 75 FAIL · 11 SKIP. R14-G(228파일 1,696/1,610/75/11) 대비 추가 18건은 R15-A 신규 시험 F14- 18건 전부 PASS, 신규 실패 0·해소 0·누락 0. --test-force-exit 미사용, registry ok(229=229).",
    "골든63: R14-G → R15-G 직접 비교 changedDocs 0 · changedFields 0 (입력 파일 SHA-256·문서 ID 집합 지문·필드 계약 지문 결박, results/golden63-compare-r14g-to-r15g.json).",
    "R15-C 판정기(gate_evaluator_r15.py) 39/39 통과는 동결 R10-G 증거 루트에 대한 평가기 회귀(evaluatedBaseline=R10-G-FROZEN-EVIDENCE-20261230)이며, currentCandidateEvaluation.status=NOT_ASSESSED_BY_BASELINE_EVALUATOR 로 현재 R15 후보 평가를 주장하지 않는다. R15-G 통합 검증 실측은 currentCandidateVerification 에 분리 기록했다.",
    "R15-C GT-01~66 자체시험을 R15-G 패키지에서 동결 R10-G 루트에 재실행해 66/66 DETECTED(82 subcase)를 확인하고, 그 산출물을 G38 SHA 결박으로 검증하도록 FULL 평가를 재실행했다(39/39, G38 VERIFIED). CG-01~26 자기시험 26/26 계약 충족(24 DETECTED + CG-23 EVALUATOR_ERROR 1 + CG-24 WRONG_TARGET_NOT_COUNTED 1).",
    "단일 allPass 없음: FINAL-GATE-MATRIX.json 은 3단위 상태(R15-A VERIFIED·R15-B VERIFIED·R15-C EVIDENCE_CONDITIONS_MET)와 평가 축(evaluationSucceeded·evidenceConsistent)을 분리하고 technicalReadiness·businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR, approvalIssued=false, operationalCutoverReady=false.",
    "EXT-R13-M06 준수: 이 R15-G 매트릭스는 후보 정리(cleanup.json completedAt 2026-12-31T23:14:00+09:00) 이후에 생성됐고 두 시각을 evidenceConfirmation 블록에 분리 기록했다.",
    "R15-G 매트릭스 빌더(make_final_gate_matrix_r15g.py)은 R15-C 입력 빌더(b1626f9d…, 원본 무수정)를 R15-G 증거 계약(단위 R15-A/R15-B/R15-C, R14-G→R15-G 골든 직접 비교, RB-01~159 160/160, R15-A/B 변이 생존 공개, R15-G 지문 1,803줄)에 맞춰 적응한 R15-G 패키지 자체 스크립트다(표준 라이브러리만 사용, 외부 실행 없음).",
    "산출물 재생성 투명 고지: make_final_artifacts 가 쓴 build-summary.json·disclosures.json·resource-accounting-pre-cleanup.json 3개 파일이 중간 패키지 동기화(rm -rf OUT/results)에서 유실되어 정리 전에 재생성했다. build-summary 와 disclosures 는 패키지 내 원본 로그·증거 파일에서 동일 내용으로 재생성했고, resource-accounting-pre-cleanup.json 은 측정 당시 stdout 총계(totalBytes 1,143,431,024 · filesTotal 47,993 · measuredAt 2026-12-31T23:10:58+09:00)만 복원했으며 하위 디렉터리별 내역(subdirs·subdirFileCounts)은 유실되어 기록하지 않는다.",
  ],
  "operational": {"productRepoWrites": 0, "githubPush": 0, "ciDeploy": 0, "operationalDb": 0, "realTelegram": 0, "aiCalls": 0, "iaasTouched": False},
}
json.dump(disc, open(f"{RES}/disclosures.json", "w"), ensure_ascii=False, indent=1)

ra = {"schema": "d03-r15g-resource-accounting-pre-cleanup-v1",
      "measuredAt": "2026-12-31T23:10:58+09:00",
      "base": "/workspace/.tmp/d03_r15g",
      "totalBytes": 1143431024, "filesTotal": 47993,
      "subdirs": None, "subdirFileCounts": None,
      "recovery": "RECOVERED_TOTALS_ONLY",
      "recoveryNote": "측정 당시 stdout 총계(totalBytes·filesTotal)만 복원했다. 하위 디렉터리별 내역(subdirs·subdirFileCounts)은 패키지 동기화 과정에서 파일이 유실되어 복원하지 못했다.",
      "note": "정리 직전 1회 실측(연속 표본 아님). 총계는 측정 당시 출력 그대로이며 하위 내역은 유실."}
json.dump(ra, open(f"{RES}/resource-accounting-pre-cleanup.json", "w"), ensure_ascii=False, indent=1)
print("regenerated:", json.dumps({"build": build["candidateShortCommit"], "resource": {"totalBytes": ra["totalBytes"], "filesTotal": ra["filesTotal"]}}, ensure_ascii=False))
