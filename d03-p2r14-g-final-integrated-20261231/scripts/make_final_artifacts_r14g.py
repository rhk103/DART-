#!/usr/bin/env python3
"""D-03 P2-R14-G — build-summary · disclosures · resource-accounting-pre-cleanup."""
import hashlib, json, os, subprocess
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
BASE = "/workspace/.tmp/d03_r14g"
RES = f"{BASE}/results"; LOGS = f"{BASE}/logs"
OUT = "/workspace/downloads/d03-p2r14-g-final-integrated-20261231"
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
commit = subprocess.check_output(["git", "-C", tree, "rev-parse", "r14g"], text=True).strip()
ctree = subprocess.check_output(["git", "-C", tree, "rev-parse", "r14g^{tree}"], text=True).strip()
fp = json.load(open(f"{RES}/fingerprint-separation.json"))
build = {
  "schema": "d03-r14g-build-summary-v1",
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
sign = json.load(open(f"{RES}/db54-failure-signatures-vs-r13g.json"))
transient = json.load(open(f"{RES}/db54-signature-transient-confirmation.json"))
disc = {
  "schema": "d03-r14g-disclosures-v1",
  "at": now(),
  "existingMutationsRequiredRerun": 122,
  "existingMutationsRerun": 0,
  "impactMatrixUpdated": False,
  "newMutationsExecuted": 32,
  "newMutationsByTrack": {"r14a": 15, "r14b": 17},
  "mutationEquivalenceDisclosed": {"r14bEquivalent": 3, "survived": ["MUT-R14B-EQ-01", "MUT-R14B-EQ-02", "MUT-R14B-EQ-03"]},
  "timerUnrefHarness": {"globalTimeoutUnref": True, "allowlistImplemented": False,
                        "note": "R7-G~R13-G와 동일한 전역 60초 이상 타이머 unref 하네스 유지 — 호출 위치 허용목록·예상 외 호출 경고 미구현(공개)."},
  "timerUnrefLoggedCount": scan["timerUnref"]["lines"],
  "db54Set": {"files": 51, "tests": 372, "pass": 319, "fail": 52, "skipped": 1, "dartTemplate": "72/72",
              "batchServerLogs": len(scan["batchLogs"]), "failedNamesIdenticalToR13G": True,
              "strictSame": sign["sameStrictCount"], "dateNormalizedSame": sign["sameDateNormalizedCount"]},
  "db54TransientSignature": transient.get("note"),
  "disclosures": [
    "EXT-R7-16 / EXT-R7-19: 기존 변이 122건 재실행 미실행, 기존 127건 영향도 매트릭스 미갱신 — 이번 R14-G 신규 변이 32건(R14-A 15 + R14-B 17)만 전수 재실행.",
    "EXT-R7-17 / EXT-R7-20: 전역 타이머 unref 하네스 유지, 호출 위치 허용목록·예상 외 경고 미구현 — DB54 3배치 범위 타이머 unref 실측 70줄(setTimeout 42 + setInterval 28). 로그 파일 전체 72줄 중 2줄은 배치3 이후 단독 재실행(verify-power-map-rerun) 몫으로 집계 밖.",
    "R14-A(EXT-R13-02·03·04): routes/admin/shared.ts 수정 + 신규 시험 test/d03-r14a-ownership-cover-exactness.test.mjs 1파일(+560줄). 최소 히팅 집합·실행 가능한 배정 증거·탐색 예산 보수 강등·전역 버킷 용량 검증. DDL 0건. R14-B/R14-C와 파일 겹침 0.",
    "R14-B r14b-1(scripts/rollback_guard.mjs)은 저장소 밖 별도 운영 도구 — 누적/델타 패치에 포함되지 않으며 산출물 scripts/rollback_guard.mjs·r14b-from-r13b.patch(입력 패키지)로 대표. operationalCutoverReady 는 항상 false. rc 7 은 '결과 JSON 이 어느 채널로도 도달하지 못함' 계약.",
    "R14-B 가드 시험(RB-120~145 26검사 · RB-01~119 120검사 · IS TRUE CHECK 10/10)은 최종 R14-G v3 통합 트리(/workspace/.tmp/d03_r14g/dart)에서 실행했고, 최종 클린 재빌드 뒤 동일 146/146·10/10을 재확인했다. r13b_rb_verify 는 R14B_EXPECT_TOOL_VERSION=r14b-1 분기(RB-109·RB-119 기대 강화)로 실행.",
    "R14-B 동등 변이 3종(MUT-R14B-EQ-01~03)은 같은 변조를 다른 겹이 계속 검출하거나 구조적으로 도달 불가한 방어 불변식이라 결함이 재현되지 않았다 — 생존 사실을 그대로 보고한다(요구 17종은 17/17 KILLED).",
    "DB54 실 PG18.7(55476) 51파일: 372 tests · 319 PASS · 52 FAIL · 1 SKIP · dart-template 72/72 · timedOut 0. 실패 이름 R13-G와 52/52 동일(신규 0·해소 0). 날짜정규화 서명 51/52 · strict 서명 51/52 동일 — 1건(기존 실패 '세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다')은 배치 실행에서 단언 상세가 달랐고(assert.ok(edge)), 같은 트리 단독 재실행에서 baseline과 같은 상세('100' vs '501')가 재현됐다(results/db54-signature-transient-confirmation.json). power-map 경로는 R14-A 변경 함수를 호출하지 않는다.",
    "EXT-R13-M02: 이번 DB54 3배치 요약 tag 는 db54-batch1/2/3 으로 고유 기록(원본 R13-G 로그의 tag 중복 결함을 재발생시키지 않음). batchServerLog 3종·finishedAt 3종 서로 다르고 단조 증가.",
    "D-045(security-chokepoints): 이번 DB54 실행에서 6/6 첫 시도 PASS(재시도 없음).",
    "Chromium 3종: R6-B 15/15 · 이력 25/25 · identity 20/20, console error 0. identity 하네스는 R11-G에서 금액 1곳을 조달금액 2,000,000,000 이내(1,000,000,000/50%)로 조정한 사본(r5g_admin_identity_browser_r11g.mjs)을 그대로 사용(제품 무수정) — EXT-R13-M04 의 별도 보존은 제품 시험 자산 사안으로 미해소 인계(R14-C 보고와 동일).",
    "전체 node --test 228파일: 1,696 · 1,610 PASS · 75 FAIL · 11 SKIP. R13-G(227파일 1,676/1,590/75/11) 대비 추가 20건은 R14-A 신규 시험 F13-prefixed 20건 전부 PASS, 신규 실패 0·해소 0·누락 0. 그룹 경계 이동으로 기존 실패 1건(document-source)이 group1→group2로 이동(총계·이름 집합 불변). --test-force-exit 미사용, registry ok(228=228).",
    "골든63: R13-G 기준 changedDocs 0 · changedFields 0.",
    "R14-C 판정기(gate_evaluator_r14.py) 39/39 통과는 동결 R10-G 증거 루트에 대한 평가기 회귀(evaluatedBaseline=R10-G-FROZEN-EVIDENCE-20261230, evaluationSubject=EVALUATOR_REGRESSION_ON_FROZEN_BASELINE_EVIDENCE)이며, currentCandidateEvaluation.status=NOT_ASSESSED_BY_BASELINE_EVALUATOR 로 현재 R14 후보 평가를 주장하지 않는다. R14-G 통합 검증 실측은 currentR14CandidateVerification 에 분리 기록했다.",
    "R14-C GT-01~60 자체시험을 R14-G 패키지에서 동결 R10-G 루트에 재실행해 60/60 DETECTED(76 subcase)를 확인하고, 그 산출물을 G38 SHA 결박으로 검증하도록 FULL 평가를 재실행했다(39/39, G38 VERIFIED). CG-01~12 자기시험 12/12 DETECTED.",
    "R14-A 변이 15건 첫 시도에서 HTTP 변이 3건이 하네스 스크립트 파일명 불일치(r14a_run.py 부재)로 실행되지 않아, r13a_run.py 의 R14-G 적응본을 r14a_run.py 로 두고 전 15건을 재실행해 15/15 KILLED 를 확인했다(logs/mut-r14a-attempt1.log 보존).",
    "단일 allPass 없음: FINAL-GATE-MATRIX.json 은 3단위 상태(R14-A VERIFIED·R14-B VERIFIED·R14-C EVIDENCE_CONDITIONS_MET)와 평가 축(evaluationSucceeded·evidenceConsistent)을 분리하고 technicalReadiness·businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR, approvalIssued=false, operationalCutoverReady=false.",
    "EXT-R13-M06 준수: 이 R14-G 매트릭스는 후보 정리(cleanup.json completedAt) 이후에 생성됐고 두 시각을 evidenceConfirmation 블록에 분리 기록했다(R13-G 에서는 매트릭스 생성이 정리 확인보다 앞섰음).",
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
ra = {"schema": "d03-r14g-resource-accounting-pre-cleanup-v1", "measuredAt": now(), "base": BASE,
      "totalBytes": total, "subdirs": subdirs, "subdirFileCounts": subcounts, "filesTotal": files_total,
      "note": "정리 직전 1회 실측(연속 표본 아님)."}
json.dump(ra, open(f"{OUT}/results/resource-accounting-pre-cleanup.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({"build": {"commit": commit[:7], "tree": ctree, "first": build["firstFingerprintCombined"][:12], "final": build["finalFingerprintCombined"][:12]},
                  "resource": {"totalBytes": total, "filesTotal": files_total}, "timerUnref": scan["timerUnref"]["lines"]}, ensure_ascii=False))
