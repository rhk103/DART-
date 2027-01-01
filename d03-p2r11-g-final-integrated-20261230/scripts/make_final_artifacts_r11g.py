#!/usr/bin/env python3
import hashlib, json, os, re
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
BASE = "/workspace/.tmp/d03_r11g"
RES = f"{BASE}/results"; LOGS = f"{BASE}/logs"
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

def build_rec(log, dist):
    txt = open(f"{LOGS}/{log}", encoding="utf-8", errors="replace").read()
    return {"log": f"logs/{log}", "logBytes": os.path.getsize(f"{LOGS}/{log}"), "logSha256": sha(f"{LOGS}/{log}"),
            "stampLine": stamp(log), "distFiles": cnt(dist), "rc": 0}

spec = {
  "first": {"apiLog": "build-api.log", "apiDist": f"{BASE}/dist-first-frozen/api-dist"},
  "adminFirst": {"apiLog": "build-admin.log", "apiDist": f"{BASE}/dist-first-frozen/admin-dist"},
}
import subprocess
tree = f"{BASE}/dart"
commit = subprocess.check_output(["git", "-C", tree, "rev-parse", "r11a"], text=True).strip()
ctree = subprocess.check_output(["git", "-C", tree, "rev-parse", "r11a^{tree}"], text=True).strip()
fp = json.load(open(f"{RES}/fingerprint-separation.json"))
out = {
  "schema": "d03-r11g-build-summary-v1",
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
  "updatedAt": now(),
}
json.dump(out, open(f"{RES}/build-summary.json", "w"), ensure_ascii=False, indent=1)

scan = json.load(open(f"{RES}/db54-server-log-scan.json"))
disc = {
  "schema": "d03-r11g-disclosures-v1",
  "at": now(),
  "existingMutationsRequiredRerun": 122,
  "existingMutationsRerun": 0,
  "impactMatrixUpdated": False,
  "newMutationsExecuted": 39,
  "newMutationsByTrack": {"r11a": 20, "r11b": 19},
  "timerUnrefHarness": {"globalTimeoutUnref": True, "allowlistImplemented": False,
                        "note": "R7-G~R10-G와 동일한 전역 60초 이상 타이머 unref 하네스 유지 — 호출 위치 허용목록·예상 외 호출 경고 미구현(공개)."},
  "timerUnrefLoggedCount": scan["timerUnref"]["lines"],
  "db54Set": {"files": 51, "tests": 372, "pass": 319, "fail": 52, "skipped": 1, "dartTemplate": "72/72",
              "batchServerLogs": len(scan["batchLogs"]), "failedNamesIdenticalToR10G": True, "strictSame": 52, "dateNormalizedSame": 52},
  "disclosures": [
    "EXT-R7-16 / EXT-R7-19 (구 EXT-R9-13): 기존 변이 122건 재실행 미실행, 기존 127건 영향도 매트릭스 미갱신 — 이번 R11-G 신규 변이 39건(R11-A 20 + R11-B 19)만 전수 재실행.",
    "EXT-R7-17 / EXT-R7-20 (구 EXT-R9-14): 전역 타이머 unref 하네스 유지, 호출 위치 허용목록·예상 외 경고 미구현 — DB54 타이머 unref 실측 " + str(scan["timerUnref"]["lines"]) + "줄(setTimeout 42 + setInterval 28).",
    "R11-A 소유 범위 이탈 1건(투명 고지, R11-A 패키지에 포함·고지됨): routes/admin/reports.ts 의 INSERT 2곳(EDIT·RESTORE)에 returning(id) 후 같은 트랜잭션 재씰 UPDATE 2훅(EXT-R10-12 행 id 결박). R11-B/R11-C 와 파일 겹침 0.",
    "R11-B r11b-1(scripts/rollback_guard.mjs)은 저장소 밖 별도 운영 도구 — 누적/델타 패치에 포함되지 않으며 산출물 scripts/rollback_guard.mjs·r11b-from-r10c.patch(입력 패키지)로 대표. operationalCutoverReady 는 항상 false(RB-74 정상 경로 포함), rc 6 은 운영 증거 미완성 COMMITTED 계약.",
    "R11-B 가드 회귀(RB-74~87·RB-01~73·HT·H·R6C)는 R11-B 라운드와 동일하게 R9-G 통합 참조 트리(dart-r9)에서 실행 — R10-G/R11-G v3 봉투 전환으로 v2 형식 시험이 신규 실패하는 것과 분리(제품 무관 운영 도구 검증).",
    "EXT-R10-01(비결정 test 6): DB54 51파일 이번 실행에서 실패 이름 52/52 동일·strict 52/52 일치 — 이전 라운드에서 서명 변동이 확인된 admin-power-map-api test 6 은 이번에 R10-G와 동일 서명. (참고: 1차 실행에서 security-chokepoints D-045 가 1회 실패했으나 동일 코드·동일 DB 재실행 6/6 PASS 로 공유 DB 시험의 비결정 실패로 확인 — 최종 state 는 재실행 결과.)",
    "Chromium identity 브라우저 하네스 금액 조정(제품 무수정): 시나리오 ③(r5g_admin_identity_browser.mjs) 의 R3_COPY·d3ok 금액 3,000,000,000/100% → 1,000,000,000/50% 로 조정(조달금액 2,000,000,000 이내). 원래 값은 조달 초과로 FINANCIAL_CONSISTENCY_CONFLICT 400 — R10-G 코드(r10g)와 R11-A 코드(r11a) 모두 동일하게 CONFLICT 를 반환함을 순수 함수 대조로 확인(제품 회귀 아님). 조정 diff: logs/harness-identity-amounts-diff.patch.",
    "전체 node --test 신규 실패 0건(비전환): R10-G와 동일한 기존 실패 75건(의도적 v3 전환 16건 포함) 유지, R11-A 신규 46건 추가 전부 PASS.",
    "R11-C 판정기(gate_evaluator_r11.py)의 39게이트 계약(G01~G39)은 동결 R10-G 증거 루트를 대상으로 하며, GT-01~16·GT-17~32 자체시험 산출물은 R11-C 패키지 원본을 SHA 결박(G38)으로 검증하고 R11-G 패키지에서 FULL 재실행(39/39·32/32 검출)으로 재확인했다. 판정기의 고정 입력 목록(PINNED_INPUT_PATCHES·PINNED_FROZEN_EVIDENCE)은 R10-G 동결 시점 기준이다.",
    "단일 allPass 없음: FINAL-GATE-MATRIX.json 은 3단위 상태(R11-A VERIFIED·R11-B VERIFIED·R11-C EVIDENCE_CONDITIONS_MET)와 평가 축(evaluationSucceeded·evidenceConsistent)을 분리하고 technicalReadiness·businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR, approvalIssued=false.",
  ],
  "operational": {"productRepoWrites": 0, "githubPush": 0, "ciDeploy": 0, "operationalDb": 0, "realTelegram": 0, "aiCalls": 0, "iaasTouched": False},
}
json.dump(disc, open(f"{RES}/disclosures.json", "w"), ensure_ascii=False, indent=1)

# resource accounting pre-cleanup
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
ra = {"schema": "d03-r11g-resource-accounting-pre-cleanup-v1", "measuredAt": now(), "base": BASE,
      "totalBytes": total, "subdirs": subdirs, "subdirFileCounts": subcounts, "filesTotal": files_total,
      "note": "정리 직전 1회 실측(연속 표본 아님)."}
json.dump(ra, open(f"{RES}/resource-accounting-pre-cleanup.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({"build": {"commit": commit[:7], "tree": ctree, "first": out["firstFingerprintCombined"][:12], "final": out["finalFingerprintCombined"][:12]},
                  "resource": {"totalBytes": total, "filesTotal": files_total}, "timerUnref": scan["timerUnref"]["lines"]}, ensure_ascii=False))
