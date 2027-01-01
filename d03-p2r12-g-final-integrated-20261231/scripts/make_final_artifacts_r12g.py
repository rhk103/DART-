#!/usr/bin/env python3
"""D-03 P2-R12-G — build-summary · disclosures · resource-accounting-pre-cleanup."""
import hashlib, json, os, subprocess
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
BASE = "/workspace/.tmp/d03_r12g"
RES = f"{BASE}/results"; LOGS = f"{BASE}/logs"
OUT = "/workspace/downloads/d03-p2r12-g-final-integrated-20261231"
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
commit = subprocess.check_output(["git", "-C", tree, "rev-parse", "r12a"], text=True).strip()
ctree = subprocess.check_output(["git", "-C", tree, "rev-parse", "r12a^{tree}"], text=True).strip()
fp = json.load(open(f"{RES}/fingerprint-separation.json"))
build = {
  "schema": "d03-r12g-build-summary-v1",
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
sign = json.load(open(f"{RES}/db54-failure-signatures-vs-r11g.json"))
disc = {
  "schema": "d03-r12g-disclosures-v1",
  "at": now(),
  "existingMutationsRequiredRerun": 122,
  "existingMutationsRerun": 0,
  "impactMatrixUpdated": False,
  "newMutationsExecuted": 36,
  "newMutationsByTrack": {"r12a": 22, "r12b": 14},
  "timerUnrefHarness": {"globalTimeoutUnref": True, "allowlistImplemented": False,
                        "note": "R7-G~R11-G와 동일한 전역 60초 이상 타이머 unref 하네스 유지 — 호출 위치 허용목록·예상 외 호출 경고 미구현(공개)."},
  "timerUnrefLoggedCount": scan["timerUnref"]["lines"],
  "db54Set": {"files": 51, "tests": 372, "pass": 319, "fail": 52, "skipped": 1, "dartTemplate": "72/72",
              "batchServerLogs": len(scan["batchLogs"]), "failedNamesIdenticalToR11G": True,
              "strictSame": sign["sameStrictCount"], "dateNormalizedSame": sign["sameDateNormalizedCount"]},
  "disclosures": [
    "EXT-R7-16 / EXT-R7-19: 기존 변이 122건 재실행 미실행, 기존 127건 영향도 매트릭스 미갱신 — 이번 R12-G 신규 변이 36건(R12-A 22 + R12-B 14)만 전수 재실행.",
    "EXT-R7-17 / EXT-R7-20: 전역 타이머 unref 하네스 유지, 호출 위치 허용목록·예상 외 경고 미구현 — DB54 타이머 unref 실측 70줄(setTimeout 42 + setInterval 28).",
    "R12-A(EXT-R11-01·07·02): routes/admin/shared.ts·reports.ts·power-map.ts 3파일 수정 + 신규 시험 test/d03-r12a-amount-binding-zk.test.mjs 1파일. 금액 서술기·비율 의미 필드 추가, 이력 행 id 결박 fail-closed 공통 경계. DDL 0건. R12-B/R12-C와 파일 겹침 0.",
    "R12-B r12b-1(scripts/rollback_guard.mjs)은 저장소 밖 별도 운영 도구 — 누적/델타 패치에 포함되지 않으며 산출물 scripts/rollback_guard.mjs·r12b-from-r11b.patch(입력 패키지)로 대표. operationalCutoverReady 는 항상 false, rc 6 은 'COMMITTED·운영 증거 미완성 — 재실행 금지·재대조·기동 불허' 계약.",
    "R12-B 가드 회귀(RB-01~106 107검사·IS TRUE CHECK 10/10)는 최종 R12-G v3 통합 트리(/workspace/.tmp/d03_r12g/dart)에서 실행했고, 최종 클린 재빌드 뒤 동일 107/107·10/10을 재확인했다.",
    "DB54 실 PG18.7(55470) 51파일: 372 tests · 319 PASS · 52 FAIL · 1 SKIP · dart-template 72/72 · timedOut 0. 실패 이름 R11-G와 52/52 동일(신규 0·해소 0). 날짜정규화 서명 52/52 동일, strict 서명 51/52 동일 — 차이 1건은 admin-events-api CSV 다운로드 파일명의 날짜 토큰뿐(2026-12-31 vs R11-G 2026-12-30).",
    "D-045(security-chokepoints): 이번 DB54 실행에서 6/6 첫 시도 PASS(재시도 없음) — R11-G 당시 1차 실행 1회 실패 후 재시도 6/6 PASS 로 기록된 비결정 실패가 이번에는 발생하지 않았다. 최초 시도 결과가 state.json 에 그대로 기록됨.",
    "Chromium 3종: R6-B 15/15 · 이력 25/25 · identity 20/20, console error 0. identity 하네스는 R11-G에서 금액 1곳을 조달금액 2,000,000,000 이내(1,000,000,000/50%)로 조정한 사본(r5g_admin_identity_browser_r11g.mjs)을 그대로 사용(제품 무수정).",
    "전체 node --test 226파일: 1,654 · 1,568 PASS · 75 FAIL · 11 SKIP. R11-G(225파일 1,635/1,549/75/11) 대비 추가 19건은 R12-A 신규 시험 ZK 19건 전부 PASS, 신규 실패 0·해소 0·누락 0. --test-force-exit 미사용, registry ok(226=226).",
    "골든63: R11-G 기준 changedDocs 0 · changedFields 0.",
    "R12-C 판정기(gate_evaluator_r12.py) 39/39 통과는 동결 R10-G 증거 루트에 대한 평가기 회귀(evaluatedBaseline=R10-G-FROZEN-EVIDENCE-20261230, evaluationSubject=EVALUATOR_REGRESSION_ON_FROZEN_BASELINE_EVIDENCE)이며, currentCandidateEvaluation.status=NOT_ASSESSED_BY_BASELINE_EVALUATOR 로 현재 R12 후보 평가를 주장하지 않는다(EXT-R11-06). R12-G 통합 검증 실측은 currentR12CandidateVerification 에 분리 기록했다.",
    "R12-C GT-01~46 자체시험을 R12-G 패키지에서 동결 R10-G 루트에 재실행해 46/46 DETECTED(62 subcase)를 확인하고, 그 산출물을 G38 SHA 결박으로 검증하도록 FULL 평가를 재실행했다(39/39, G38 VERIFIED).",
    "단일 allPass 없음: FINAL-GATE-MATRIX.json 은 3단위 상태(R12-A VERIFIED·R12-B VERIFIED·R12-C EVIDENCE_CONDITIONS_MET)와 평가 축(evaluationSucceeded·evidenceConsistent)을 분리하고 technicalReadiness·businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR, approvalIssued=false, operationalCutoverReady=false.",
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
ra = {"schema": "d03-r12g-resource-accounting-pre-cleanup-v1", "measuredAt": now(), "base": BASE,
      "totalBytes": total, "subdirs": subdirs, "subdirFileCounts": subcounts, "filesTotal": files_total,
      "note": "정리 직전 1회 실측(연속 표본 아님)."}
json.dump(ra, open(f"{OUT}/results/resource-accounting-pre-cleanup.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({"build": {"commit": commit[:7], "tree": ctree, "first": build["firstFingerprintCombined"][:12], "final": build["finalFingerprintCombined"][:12]},
                  "resource": {"totalBytes": total, "filesTotal": files_total}, "timerUnref": scan["timerUnref"]["lines"]}, ensure_ascii=False))
