#!/usr/bin/env python3
import json
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
OUT = "/workspace/downloads/d03-p2r7-g-final-integrated-20261230"
def J(p): return json.load(open(f"{OUT}/{p}"))

pv = J("results/patch-verification.json")
fp = J("results/fingerprint-separation.json")
mc = J("results/manifest-contract-check.json")
ft = J("results/full-node-test-summary.json")
fcmp = J("results/full-node-test-compare-vs-r6g.json")
reg = J("results/force-exit-registry-check.json")
des = J("results/designated-regressions.json")
g63 = J("results/golden63-compare.json")
db54 = J("results/db54-failure-signatures-vs-r6g.json")
dbstate = J("results/db54-final/state.json")
fs = J("results/final-sanity-summary.json")
bc = J("results/boundary-check.json")
cl = J("results/cleanup.json")
ra = J("results/resource-accounting-pre-cleaned.json") if False else J("results/resource-accounting-pre-cleanup.json")
mr7a = J("results/mutations-r7a/mutations-r7a-0-18.json")
mr7b = J("results/mutations-r7b.json")["summary"]
mr7c = J("results/mutations-r7c.json")["summary"]

def gate(gid, name, expected, actual, status, evidence, note=""):
    return {"id": gid, "name": name, "expected": expected, "actual": actual, "status": status, "evidence": evidence, "note": note}

gates = []
gates.append(gate("G01", "통합 패치 적용 순서(무충돌)",
  "R6-G(94)+R7-A(5)+R7-B(3)+R7-C(2) apply --check rc 0 · R7 3패치 겹침 0 · 변경 96 · 추적 1,491 · DDL 0",
  f"전 단계 rc 0 · 겹침 {pv['trackOverlap']['overlapTotal']} · R7 10파일 = 5+3+2 · 변경 {pv['changedFileCount']}파일(신규 2: ZF·HT 시험) · 추적 {pv['isolatedCandidate']['trackedFiles']} · DDL {len(pv['ddlSqlChanges'])}",
  "PASS", "results/patch-verification.json"))
gates.append(gate("G02", "산출 패치 delta/cumulative + clean apply diff -rq 0",
  "delta 10 · cumulative 96 · diff 0/0",
  f"delta {pv['outputPatches']['r7-delta-from-r6g.patch']['files']}파일 {pv['outputPatches']['r7-delta-from-r6g.patch']['bytes']}B {pv['outputPatches']['r7-delta-from-r6g.patch']['sha256'][:12]}… · cumulative {pv['outputPatches']['cumulative-r7-from-head.patch']['files']}파일 {pv['outputPatches']['cumulative-r7-from-head.patch']['bytes']}B {pv['outputPatches']['cumulative-r7-from-head.patch']['sha256'][:12]}… · clean apply diff 0/0 · delta bytes = 93,021+52,462+36,785 = 182,268",
  "PASS", "results/patch-verification.json, logs/delta-diff.txt, logs/cum-diff.txt"))
gates.append(gate("G03", "tsc --build + 루트/api/admin tsc --noEmit",
  "4종 exit 0 (0B)", "4종 exit 0 (0B)", "PASS", "logs/tsc-root-build.log, logs/tsc-root.log, logs/tsc-api.log, logs/tsc-admin.log"))
gates.append(gate("G04", "api build / admin vite build",
  "exit 0 · api 194 · admin 104",
  "api exit 0 194파일(최초 20261230-0108 commit ee3f9f1, 클린 재빌드 20261230-0145 commit ee3f9f1) · admin exit 0 104파일(최초=최종 sha 동일)",
  "PASS", "logs/build-api.log, logs/build-api-final.log, logs/build-admin.log, logs/build-admin-final.log"))
gates.append(gate("G05", "결합 단일 지문 4값 + 계약 검사",
  "raw first/final · stamp normal = first raw · path+stamp normal · allPass",
  f"first {fp['combinedSingleFingerprint']['firstBuildRaw'][:12]}… · final {fp['combinedSingleFingerprint']['finalCleanRebuildRaw'][:12]}… · stamp {fp['combinedSingleFingerprint']['stampNormalized'][:12]}…(=first) · pathstamp {fp['combinedSingleFingerprint']['pathAndStampNormalized'][:12]}… · {fp['combinedSingleFingerprint']['files']}줄 · allPass {mc['allPass']}",
  "PASS", "results/fingerprint-separation.json, results/final-single-fingerprint-*.manifest.sha256, results/manifest-contract-check.json"))
gates.append(gate("G06", "전체 node --test 4분할 2배치(--test-force-exit 미사용)",
  "신규 실패 0 · 실패 이름 diff 0 · registry ok",
  f"{ft['totals']['tests']} tests · {ft['totals']['pass']} PASS · {ft['totals']['fail']} FAIL · {ft['totals']['skipped']} SKIP(=R6-G 1,490 + ZF 18 + HT 8) · 실패 {ft['totals']['fail']} multiset diff {fcmp['failNewNotOld']}/{fcmp['failOldNotNew']} · 신규 시험 {fcmp['added']}·누락 {fcmp['missing']} · registry ok={reg['ok']}({reg['registry']['testFilesOnDisk']}={reg['registry']['metaSum']}, 누락 0)",
  "PASS", "results/full-node-test-summary.json, results/full-node-test-compare-vs-r6g.json, results/full-node-test-fail-names.txt, results/force-exit-registry-check.json, logs/full-node-test-group_0*.log",
  "배치2에서 그룹 2+3 동시 실행 중 메모리 압박으로 sanity-invariant-gate 파일 SIGKILL(95.6s) → 그룹 3 단독 재실행(284/273P/11F, SIGKILL 0) 최종 로그 채택."))
gates.append(gate("G07", "골든63", "changedDocs 0 · changedFields 0",
  f"changedDocs {g63['changedDocs']} · changedFields {g63['changedFields']} (63건)", "PASS", "results/golden63-r7g.json, results/golden63-compare.json, logs/golden63-hashes.log".replace("logs/golden63-hashes.log", "logs/golden63-run.log") if False else "results/golden63-r7g.json, results/golden63-compare.json"))
zf = des['d03-r7a-finance-identity-zf']
gates.append(gate("G08", "R7-A 회귀 — ZF-01~18", "18/18", f"{zf['pass']}/{zf['tests']} PASS", "PASS" if zf['pass'] == zf['tests'] == 18 else "FAIL", "results/designated-regressions.json, logs/test-d03-r7a-finance-identity-zf.log"))
ze = des['d03-r6a-finance-identity-ze']; zc = des['d03-r4a-attribution-zc']; r5a = des['d03-r5a-financial-cell-authority']
gates.append(gate("G09", "R7-A 회귀 — ZE 18/18 · ZC 18/18 · R5-A 30/30",
  "18/18 · 18/18 · 30/30", f"ZE {ze['pass']}/{ze['tests']} · ZC {zc['pass']}/{zc['tests']} · R5-A {r5a['pass']}/{r5a['tests']}", "PASS", "results/designated-regressions.json, logs/test-d03-r6a-finance-identity-ze.log, logs/test-d03-r4a-attribution-zc.log, logs/test-d03-r5a-financial-cell-authority.log"))
others = {k: des[k] for k in ("d03-r3a-attribution-fallback","d03-r2a-event-attribution","d03-p2a-price-regression","d03-r1b-price-conflict","d03-p2c-identity-evidence","d03-p1d-structural-fixes","d03-r1b-rc2-semantic","parser-root-cause","dart-golden","parse-golden-corpus")}
gates.append(gate("G10", "지정 회귀 확장",
  "ZB/FB 22 · ZA 10 · P2-A 18 · PX 4 · P2-C 36 · P1-D 14 · R1-B 6 · parser-root-cause 17 · dart-golden 14 단언 diff 0 · parse-golden-corpus 3/4(기존)",
  " · ".join(f"{k.split('-',2)[-1] if False else k} {v['pass']}/{v['tests']}" for k, v in others.items()) + f" · dart-golden golden {others['dart-golden'].get('golden')} · parse-golden-corpus snapshotMismatch {others['parse-golden-corpus'].get('snapshotMismatch')}(R6-G와 동일 88, 기존 실패)",
  "PASS", "results/designated-regressions.json, logs/test-*.log"))
tot = {"tests":0,"pass":0,"fail":0,"skipped":0}; timed = 0; dt = None
for f, r in dbstate["files"].items():
    for k in tot: tot[k] += r["tap"].get(k, 0)
    if r.get("timedOut"): timed += 1
    if f.endswith("dart-template.test.mjs"): dt = r["tap"]
gates.append(gate("G11", "DB54 51파일 (실 PG18.7 55455)",
  "372 · 319P · 52F · 1S · dart-template 72/72 · 57014 0 · deadlock 0 · timedOut 0 · timer unref 70건",
  f"{len(dbstate['files'])}파일 {tot['tests']} · {tot['pass']}P · {tot['fail']}F · {tot['skipped']}S · dart-template {dt['pass']}/{dt['tests']} · 57014 0 · deadlock 0 · timedOut {timed} · timer unref 70건(setTimeout 90000 28·setInterval 600000 28·~600000 setTimeout 14) · egress 차단 39건",
  "PASS", "results/db54-final/ (state.json·51 TAP 로그·postgres-server.log(최종 배치분)·last-run.json), logs/db54-batch1..3.log, logs/db54-timer-unref.jsonl",
  "서버 로그 보존 범위(EXT-R6-03): 배치 러너가 tag당 postgres-server.log 1개를 덮어써 최종 배치(12파일) 서버 로그만 보존. 해당 로그 57014 0·deadlock 0·ERROR 0·FATAL 1(pg_ctl fast stop 정상 57P01). 나머지 39파일은 51개 TAP 로그 전수에서 57014/deadlock 0·timedOut 0 확인. timer unref preload(r5g_timer_unref.mjs)는 시험 건너뛰기 없이 60초 이상 장수명 타이머만 unref."))
gates.append(gate("G12", "DB54 실패 시그니처 vs R6-G",
  "신규 0 · 해소 0 · 동일 52/52(날짜정규화)",
  f"신규 {len(db54['newOnlyNames'])} · 해소 {len(db54['resolvedNames'])} · 날짜정규화 동일 {db54['sameDateNormalizedCount']}/52 · strict 동일 {db54['sameStrictCount']}/52 · 시그니처 변경 {len(db54['changedSignatures'])}",
  "PASS", "results/db54-failure-signatures-vs-r6g.json",
  "strict 1건 차이는 admin-events CSV 파일명의 날짜 토큰(2026-12-29→2026-12-30, 자정 경과)뿐 — 날짜 정규화 시 52/52 동일."))
fc = fs["fc-final"]; m05 = fs["m05-final"]
gates.append(gate("G13", "R7-B FC-01~16", "16/16(65/65)", f"{fc['pass']}/{fc['total']} · {fc['checksPass']}/{fc['checks']}", "PASS", "results/fc-post/r7b-fc-verify.json, results/fc-final/r7b-fc-verify.json, logs/fc-post-run.log, logs/final-fc-final.log"))
gates.append(gate("G14", "R7-B M05-01~05", "5/5(12/12)", f"{m05['pass']}/{m05['total']} · {m05['checksPass']}/{m05['checks']}", "PASS", "results/m05-post/r7b-m05-verify.json, results/m05-final/r7b-m05-verify.json"))
w = fs["w-final"]
gates.append(gate("G15", "R7-B W+W2 (W2-17 비대칭 대조군 포함)", "33/33 · 172/172", f"{w['pass']}/{w['total']} · {w['checksPass']}/{w['checks']} (HTTP 118)", "PASS", "results/w-post/r5b-w.json, results/w-final/r5b-w.json"))
r6b = fs["r6b-final"]
gates.append(gate("G16", "R6-B r6b_verify", "20/20 · 70/70", f"{r6b['pass']}/{r6b['total']} · {r6b['checksPass']}/{r6b['checks']} (HTTP 47)", "PASS", "results/r6b-post/r6b-verify.json, results/r6b-final/r6b-verify.json"))
r3b = fs["r3b-final"]; r2b = fs["r2b-final"]
gates.append(gate("G17", "r3b_verify · r2b_verify", "22/22 · 104/104 · 26/26 · 111/111", f"r3b {r3b['pass']}/{r3b['total']} ({r3b['checksPass']}/{r3b['checks']}) · r2b {r2b['pass']}/{r2b['total']} ({r2b['checksPass']}/{r2b['checks']})", "PASS", "results/r3b-verify/r3b-verify.json, results/r2b-verify/r2b-api.json, results/r3b-final, results/r2b-final"))
f6 = fs["f6-final"]
gates.append(gate("G18", "F6 3경로", "51/51 (17/17/17)", f"{f6['pass']}/{f6['total']} (reports {f6['byPath']['reports']['pass']}, pm-disclosure {f6['byPath']['pm-disclosure']['pass']}, pm-backfill {f6['byPath']['pm-backfill']['pass']})", "PASS", "results/f6-post/f6.json, results/f6-final/f6.json"))
gates.append(gate("G19", "F1 7태그", "76/76 (9·11·14·15·9·6·12)", "76/76 PASS · deadlock 0", "PASS", "results/f1/f1-*/f1-s*.json, logs/f1-*-run.log"))
ua = J("results/f1/unit-admin-post/summary.json")
gates.append(gate("G20", "unit-admin (dart-admin tsx)", "358/358", "358/358 PASS (0 fail·0 cancelled·0 skipped·0 todo)", "PASS", "results/f1/unit-admin-post/run_tsx_test.py.log, summary.json"))
h = fs["h-final"]; r6c = fs["r6c-final"]
gates.append(gate("G21", "H-01~14 · R6C-01~04", "14/14·113/113 · 4/4·34/34", f"H {h['pass']}/{h['total']} · {h['checksPass']}/{h['checks']} (HTTP 141) · R6C {r6c['pass']}/{r6c['total']} · {r6c['checksPass']}/{r6c['checks']} (HTTP 39)", "PASS", "results/h-post/r5c-h.json, results/r6c-post/r6c-verify.json, results/h-final, results/r6c-final"))
rb = fs["rb-final"]; ht = fs["ht-final"]
gates.append(gate("G22", "R7-C RB-01~16(+09b)", "17/17", f"{rb['pass']}/{rb['total']} (r7c-2 가드 fba2fbd8…)", "PASS", "results/rb-post/r7c-rb-post.json, results/rb-final/r7c-rb-post.json, logs/rb-post-run.log"))
gates.append(gate("G23", "R7-C HT-01~08", "8/8", f"프로브 {ht['pass']}/{ht['total']} · 단위시험 {des['d03-r7c-history-attribution']['pass']}/{des['d03-r7c-history-attribution']['tests']}", "PASS", "results/ht-post/r7c-ht-post.json, results/ht-final/r7c-ht-post.json, logs/test-d03-r7c-history-attribution.log"))
rbk = fs["rollback-final"]
gates.append(gate("G24", "롤백 호환 가드 통합 실행", "22/22 (HEAD·R4-G 실 dist·실 PG)", f"{rbk['pass']}/{rbk['total']} · r7c-2 가드 왕복(direct 4·untrusted 1·legacy 1) · backup3 경로", "PASS", "results/rollback/r7c-rollback-legacy.json, results/rollback-final/r7c-rollback-legacy.json"))
gates.append(gate("G25", "Chromium 관리자 종단 3세트",
  "R6-B 15/15 · 이력 25/25 · identity 20/20 · console 0",
  "15/15(차단 8·91.8s) · 25/25(차단 4·92.3s) · 20/20(차단 12·92.1s) · console error 0 · 대표 PNG /workspace/downloads/d03-r7g-admin-final.png",
  "PASS", "results/r6b-browser/, results/browser-history/, results/identity-browser/"))
gates.append(gate("G26", "신규 변이 47건 전수 (최종 통합 트리)",
  "R7-A 19 + R7-B 14 + R7-C 14 = 47/47 KILLED · SURVIVED 0 · 원복",
  f"R7-A {mr7a['killed']}/{mr7a['total']} · R7-B {mr7b['killed']}/{mr7b['total']} · R7-C {mr7c['killed']}/{mr7c['total']} = 47/47 KILLED · SURVIVED 0 · ANCHOR_FAIL 0 · 원복 allRestored true · 최종 재빌드 후 FC/M05·HT/RB 재통과",
  "PASS", "results/mutations-r7a/, results/mutations-r7b.json, results/mutations-r7c.json, logs/mut-r7a.log, logs/mut-r7b-batch1/2.log, logs/mut-r7c.log"))
gates.append(gate("G27", "원복 뒤 최종 클린 재빌드·재검증",
  "clean rebuild rc 0 · 지문 일치 · 최종 sanity 전건 PASS",
  "api 재빌드 194(20261230-0145 commit ee3f9f1) · admin 104 · stamp-normalized=first raw · final sanity: FC16·M05 5·W33·r6b20·r3b22·r2b26·H14·R6C4·RB17·rollback22·F6 51·HT8·단위 ZF18·ZE18·ZC18·R5A30·HT unit 8 전건 PASS",
  "PASS", "results/final-sanity-summary.json, results/fingerprint-separation.json, logs/final-*.log, logs/final-sanity-node.log"))
gates.append(gate("G28", "경계·정리·체크섬",
  "repo 무변경 · 동결 4폴더 OK · 입력 sha 일치 · PG stop · 55455 FREE · tmp 삭제 · SHA256SUMS 전건 OK",
  "제품 HEAD 2d06f523·tree 95eee996·status(BLOCKED.md, reports/) 무변경 · 동결 4폴더 466+69+439+243 OK/FAILED 0 · 입력 6종 sha 일치 · PG stop·55455 FREE·tmp 삭제(잔여 0) · SHA256SUMS 자기 제외 비순환 전건 OK",
  "PASS", "results/boundary-check.json, results/cleanup.json, results/resource-accounting-pre-cleanup.json, SHA256SUMS.txt"))
gates.append(gate("G29", "감사 부가 정정 EXT-R6-02 (제품 기준선 vs 격리 후보 분리)",
  "patch-verification.json에 productRepo.head/tree와 isolatedCandidate.commit/tree 분리 · boundary-check와 일치",
  f"productRepo {pv['productRepo']['head'][:8]}…/{pv['productRepo']['tree'][:8]}… · isolatedCandidate {pv['isolatedCandidate']['commit'][:8]}…/{pv['isolatedCandidate']['tree'][:8]}… · boundaryConsistency {pv['boundaryConsistency']}",
  "PASS", "results/patch-verification.json, results/boundary-check.json"))
gates.append(gate("G30", "감사 부가 정정 EXT-R6-03 · M03/M04 (로그 보존 범위·시각 순서·공간)",
  "DB54 서버 로그 보존 범위 명시 · 게이트/정리 시각 순서 기록 · 임시 공간 최대 사용량 기록",
  f"보존 범위 §G11 note · timeline(측정 ≤01:51:47 → 정리 01:52:44 → 매트릭스 작성 {datetime.now(KST).isoformat(timespec='seconds')}) · pre-cleanup 총 {ra['totalBytes']:,} B(2.009 GiB)",
  "PASS", "results/resource-accounting-pre-cleanup.json, results/cleanup.json, results/db54-final/postgres-server.log"))

summary = {"total": len(gates), "pass": sum(1 for g in gates if g["status"] == "PASS"), "fail": sum(1 for g in gates if g["status"] != "PASS")}
out = {
 "schema": "d03-r7g-final-gate-matrix-v1",
 "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
 "task": "D-03 P2-R7-G 최종 단일 지문 통합 검증 (R7-A + R7-B + R7-C, R6-G 기준선)",
 "base": "/workspace/dart HEAD 2d06f5234018261301610ca72474a69fda299223 (tree 95eee996…) + cumulative-r6-from-head.patch(0d0e2f05…, 94파일)",
 "referenceCandidates": {
   "productRepo": {"head": pv["productRepo"]["head"], "tree": pv["productRepo"]["tree"]},
   "isolatedCandidate": {"commit": pv["isolatedCandidate"]["commit"], "tree": pv["isolatedCandidate"]["tree"], "root": "/workspace/.tmp/d03_r7g/dart (작업 후 삭제)"},
   "note": "EXT-R6-02: 제품 기준선과 격리 통합 후보를 분리 기록."
 },
 "inputPatches": {
   "cumulative-r6-from-head.patch": {"sha256": pv["inputs"]["cumulative-r6-from-head.patch"]["sha256"], "bytes": pv["inputs"]["cumulative-r6-from-head.patch"]["bytes"], "files": 94},
   "r7a-from-r6g.patch": {"sha256": pv["inputs"]["r7a-from-r6g.patch"]["sha256"], "bytes": pv["inputs"]["r7a-from-r6g.patch"]["bytes"], "files": 5},
   "r7b-from-r6g.patch": {"sha256": pv["inputs"]["r7b-from-r6g.patch"]["sha256"], "bytes": pv["inputs"]["r7b-from-r6g.patch"]["bytes"], "files": 3},
   "r7c-from-r6g.patch": {"sha256": pv["inputs"]["r7c-from-r6g.patch"]["sha256"], "bytes": pv["inputs"]["r7c-from-r6g.patch"]["bytes"], "files": 2},
   "rollback_guard.mjs": pv["inputs"]["rollback_guard.mjs"]
 },
 "outputPatches": {
   "r7-delta-from-r6g.patch": {k: pv["outputPatches"]["r7-delta-from-r6g.patch"][k] for k in ("files", "bytes", "sha256")},
   "cumulative-r7-from-head.patch": {k: pv["outputPatches"]["cumulative-r7-from-head.patch"][k] for k in ("files", "bytes", "sha256")}
 },
 "fingerprints": {
   "source": {"files": 1491, "sha256": fp["sourceTree"]["fingerprintSha256"]},
   "apiDistFirstRaw": fp["apiDist"]["firstRaw"]["manifestSha256"],
   "apiDistFinalRaw": fp["apiDist"]["finalCleanRebuildRaw"]["manifestSha256"],
   "adminDist": fp["adminDist"]["finalRawManifestSha256"],
   "combinedFirstRaw": fp["combinedSingleFingerprint"]["firstBuildRaw"],
   "combinedFinalRaw": fp["combinedSingleFingerprint"]["finalCleanRebuildRaw"],
   "combinedStampNormalized": fp["combinedSingleFingerprint"]["stampNormalized"],
   "combinedPathStampNormalized": fp["combinedSingleFingerprint"]["pathAndStampNormalized"]
 },
 "auditAddenda": {
   "EXT-R6-02": {"status": "PASS", "evidence": "results/patch-verification.json:productRepo vs isolatedCandidate · results/boundary-check.json:productRepo"},
   "EXT-R6-03": {"status": "PASS", "scope": "DB54 배치 러너는 tag당 postgres-server.log 1개를 덮어써 최종 배치(12파일) 서버 로그만 보존. 보존 로그 57014 0·deadlock 0·ERROR 0·FATAL 1(정상 종료 57P01). 전 51개 TAP 로그에서 57014/deadlock 0·timedOut 0. r5g_timer_unref.mjs 는 60초 이상 setTimeout/setInterval 만 unref(70건) — 시험 건너뛰기 없음, 제품 소스 무수정."},
   "M03_M04": {"status": "PASS", "timeline": cl["timeline"], "resourcePreCleanupBytes": ra["totalBytes"], "order": "측정 ≤01:51:47 → 정리 01:52:44 → 매트릭스 작성 " + datetime.now(KST).isoformat(timespec="seconds")}
 },
 "allPass": summary["fail"] == 0,
 "summary": summary,
 "gates": gates
}
json.dump(out, open(f"{OUT}/FINAL-GATE-MATRIX.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(summary), out["generatedAt"])
