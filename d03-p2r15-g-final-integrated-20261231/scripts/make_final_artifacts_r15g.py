#!/usr/bin/env python3
"""D-03 P2-R15-G — build-summary · disclosures · resource-accounting-pre-cleanup."""
import hashlib, json, os, subprocess
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
BASE = "/workspace/.tmp/d03_r15g"
RES = f"{BASE}/results"; LOGS = f"{BASE}/logs"
OUT = "/workspace/downloads/d03-p2r15-g-final-integrated-20261231"
def now(): return datetime.now(KST).isoformat(timespec="seconds")
def sha(p):
    h = hashlib.sha256(); h.update(open(p, "rb").read()); return h.hexdigest()
def stamp(log):
    d = open(f"{LOGS}/{log}", encoding="utf-8", errors="replace").read().strip().splitlines()
    return [l for l in d if "version=" in l][-1]
def cnt(dirpath):
    n = 0
    for dp, _, fns in os.walk(dirpath): n += len(fns)
    return n

tree = f"{BASE}/dart"
commit = subprocess.check_output(["git", "-C", tree, "rev-parse", "r15g"], text=True).strip()
ctree = subprocess.check_output(["git", "-C", tree, "rev-parse", "r15g^{tree}"], text=True).strip()
fp = json.load(open(f"{RES}/fingerprint-separation.json"))
build = {
  "schema": "d03-r15g-build-summary-v1",
  "at": now(),
  "api": {"rc": 0, "log": "logs/build-api.log", "logBytes": os.path.getsize(f"{LOGS}/build-api.log"), "logSha256": sha(f"{LOGS}/build-api.log"),
          "distFiles": cnt(f"{BASE}/dist-first-frozen/api-dist"), "stampLine": stamp("build-api.log")},
  "admin": {"rc": 0, "log": "logs/build-admin.log", "logBytes": os.path.getsize(f"{LOGS}/build-admin.log"), "logSha256": sha(f"{LOGS}/build-admin.log"),
            "distFiles": cnt(f"{BASE}/dist-first-frozen/admin-dist"), "stampLine": "vite build rc 0"},
  "candidateCommit": commit, "candidateShortCommit": commit[:7], "candidateTree": ctree,
  "cleanRebuild1": {"rc": 0, "log": "logs/build-api-clean1.log", "logBytes": os.path.getsize(f"{LOGS}/build-api-clean1.log"),
                    "logSha256": sha(f"{LOGS}/build-api-clean1.log"), "stampLine": stamp("build-api-clean1.log"),
                    "distFiles": cnt(f"{tree}/artifacts/api-server/dist")},
  "cleanRebuildFinal": {"rc": 0, "log": "logs/build-api-final.log", "logBytes": os.path.getsize(f"{LOGS}/build-api-final.log"),
                        "logSha256": sha(f"{LOGS}/build-api-final.log"), "stampLine": stamp("build-api-final.log"),
                        "distFiles": cnt(f"{tree}/artifacts/api-server/dist")},
  "firstFingerprintCombined": fp["combinedSingleFingerprint"]["firstBuildRaw"],
  "finalFingerprintCombined": fp["combinedSingleFingerprint"]["finalCleanRebuildRaw"],
  "stampNormalizedFingerprint": fp["combinedSingleFingerprint"]["stampNormalized"],
  "pathAndStampNormalizedFingerprint": fp["combinedSingleFingerprint"]["pathAndStampNormalized"],
  "updatedAt": now(),
}
json.dump(build, open(f"{OUT}/results/build-summary.json", "w"), ensure_ascii=False, indent=1)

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
    "EXT-R13-M06 준수: 이 R15-G 매트릭스는 후보 정리(cleanup.json completedAt) 이후에 생성됐고 두 시각을 evidenceConfirmation 블록에 분리 기록했다.",
    "R15-G 매트릭스 빌더(make_final_gate_matrix_r15g.py)은 R15-C 입력 빌더(b1626f9d…, 원본 무수정)를 R15-G 증거 계약(단위 R15-A/R15-B/R15-C, R14-G→R15-G 골든 직접 비교, RB-01~159 160/160, R15-A/B 변이 생존 공개, R15-G 지문 1,803줄)에 맞춰 적응한 R15-G 패키지 자체 스크립트다(표준 라이브러리만 사용, 외부 실행 없음).",
  ],
  "operational": {"productRepoWrites": 0, "githubPush": 0, "ciDeploy": 0, "operationalDb": 0, "realTelegram": 0, "aiCalls": 0, "iaasTouched": False},
}
json.dump(disc, open(f"{OUT}/results/disclosures.json", "w"), ensure_ascii=False, indent=1)

def dsize(path):
    tot = 0; files = 0
    for dp, _, fns in os.walk(path):
        for f in fns:
            p = os.path.join(dp, f)
            try:
                if not os.path.islink(p): tot += os.stat(p).st_size
                files += 1
            except OSError: pass
    return tot, files

total = 0; files_total = 0; subdirs = {}; subcounts = {}
for n in sorted(os.listdir(BASE)):
    p = os.path.join(BASE, n)
    if os.path.isdir(p) and not os.path.islink(p):
        s, f = dsize(p); subdirs[n] = s; subcounts[n] = f; total += s; files_total += f
    elif os.path.isfile(p):
        total += os.path.getsize(p); files_total += 1
ra = {"schema": "d03-r15g-resource-accounting-pre-cleanup-v1", "measuredAt": now(), "base": BASE,
      "totalBytes": total, "subdirs": subdirs, "subdirFileCounts": subcounts, "filesTotal": files_total,
      "note": "정리 직전 1회 실측(연속 표본 아님)."}
json.dump(ra, open(f"{OUT}/results/resource-accounting-pre-cleanup.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({"build": {"commit": commit[:7], "tree": ctree, "first": build["firstFingerprintCombined"][:12], "final": build["finalFingerprintCombined"][:12]},
                  "resource": {"totalBytes": total, "filesTotal": files_total}, "timerUnref": scan["timerUnref"]["lines"]}, ensure_ascii=False))
