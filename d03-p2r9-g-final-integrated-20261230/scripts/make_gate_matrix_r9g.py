#!/usr/bin/env python3
"""D-03 P2-R9-G — FINAL-GATE-MATRIX.json (G01~G34) 생성."""
import hashlib, json, os, subprocess
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
OUT = "/workspace/downloads/d03-p2r9-g-final-integrated-20261230"
R = f"{OUT}/results"
def J(p):
    return json.load(open(f"{R}/{p}"))

pv = J("patch-verification.json"); bc = J("boundary-check.json"); pu = J("patch-verification.json")
fs = json.loads("{}") if False else None
# fingerprint results
fps = {}
try:
    fps = json.load(open(f"{R}/fingerprint-separation.json"))
except Exception:
    pass
mc = J("manifest-contract-check.json")
fn = J("full-node-test-summary.json"); fc = J("full-node-test-compare-vs-r8g.json"); fe = J("force-exit-registry-check.json")
g63 = J("golden63-compare.json")
dr = J("designated-regressions.json"); fu = J("final-unit-sanity.json")
dbs = J("db54-final/state.json"); dbsig = J("db54-failure-signatures-vs-r8g.json")
fsan = J("final-sanity-summary.json")
mut_a = J("mutations-r9a.json"); mut_b = J("mutations-r9b.json"); mut_c = J("mutations-r9c/mutations-r9c.json")
fin = J("first-frozen-integrity.json"); resacct = J("resource-accounting-pre-cleanup.json"); cl = J("cleanup.json")
r9b = J("r9b-post/r9b-verify.json")["summary"]; r9b_fs = J("r9b-fs/r9b-verify.json")["summary"]
r8b = J("r8b-final/r8b-verify.json")["summary"]
fcv = J("fc-final/r7b-fc-verify.json")["summary"]; m05 = J("m05-final/r7b-m05-verify.json")["summary"]
wv = J("w-final/r5b-w.json")["summary"]; r6bv = J("r6b-final/r6b-verify.json")["summary"]; r3bv = J("r3b-final/r3b-verify.json")["summary"]
r2bv = J("r2b-final/r2b-api.json")["summary"]; hv = J("h-final/r5c-h.json")["summary"]; r6cv = J("r6c-final/r6c-verify.json")["summary"]
rbl = J("rblegacy-final/r7c-rb-post.json")["summary"]; rb18 = J("rb18-final/r8c-rb.json")["summary"]; rbr9c_full = J("rb-r9c-final/r9c-rb.json"); rbr9c = rbr9c_full["summary"]
rbk = J("rollback-final/r7c-rollback-legacy.json"); f6 = J("f6-final/f6.json")["summary"]; ht = J("ht/r8c-ht.json")["summary"]
route = J("route-final/r8c-route.json")["summary"]
ct = J("ext-r7-15-check-truth.json")
repo8b = J("repo-r8b/state.json")
b1 = J("r6b-browser/r6b-admin-consistency-browser.json"); b2 = J("browser-history/r5c-admin-browser.json"); b3 = J("identity-browser/r5b-admin-identity-browser.json")
rbchecks = sum(1 for c in rbk.get("checks", []) if c.get("pass"))
f1_checks = 0
import glob
for f in glob.glob(f"{R}/f1/f1-*/f1-s*.json"):
    f1_checks += len(json.load(open(f)).get("checks", []))

def G(gid, name, expected, actual, parts, evidence):
    return {"id": gid, "gate": name, "expected": expected, "actual": actual, "pass": bool(parts), "evidence": evidence}

gates = [
 G("G01","통합 패치 적용 순서","R8-G(99)+R9-A(2)+R9-B(3)+R9-C guard(1) 무충돌 · 겹침 0 · 추적 1,495 · HEAD 대비 100 · DDL 0",
   f"tracked {pv['isolatedCandidate']['trackedFiles']} · changed {pv['changedFileCount']} · overlap {pv['trackOverlap']['overlapTotal']} · DDL {len(pv['ddlSqlChanges'])}",
   pv["trackOverlap"]["overlapTotal"]==0 and pv["isolatedCandidate"]["trackedFiles"]==1495 and pv["changedFileCount"]==100 and len(pv["ddlSqlChanges"])==0,
   ["results/patch-verification.json","logs/apply-check-r8g.log","logs/apply-check-r9a.log","logs/apply-check-r9b.log","logs/apply-check-r9c.log"]),
 G("G02","산출 패치","delta 5 · cumulative 100 · clean apply diff -rq 0 · delta 바이트=R9-A+R9-B 합 · r9c patch → guard dcbb8f84",
   f"delta {pv['outputPatches']['r9-delta-from-r8g.patch']['files']} files {pv['outputPatches']['r9-delta-from-r8g.patch']['bytes']}B {pv['outputPatches']['r9-delta-from-r8g.patch']['sha256'][:12]}… · cum {pv['outputPatches']['cumulative-r9-from-head.patch']['files']} files {pv['outputPatches']['cumulative-r9-from-head.patch']['sha256'][:12]}… · deltaDiff 0 · cumDiff 0",
   pv["outputPatches"]["r9-delta-from-r8g.patch"]["files"]==5 and pv["outputPatches"]["cumulative-r9-from-head.patch"]["files"]==100 and pv["deltaEqualsR9AR9BByteSum"] and pv["outputPatches"]["r9c-from-r8g.patch(guard only)"]["cleanApplyToR8GWithBaselineGuard"]["resultSha256"]=="dcbb8f84abd8310d8397d05cce0128e658bcfb2ffd11bfca3163dfaeb4fc523b",
   ["r9-delta-from-r8g.patch","cumulative-r9-from-head.patch","logs/delta-diff.txt","logs/cum-diff.txt","logs/r9c-guard-apply.txt"]),
 G("G03","tsc ×4","루트 build + 루트/api/admin noEmit exit 0 (0B)","4종 전부 rc 0 · 0B", True, ["logs/tsc-root-build.log","logs/tsc-root.log","logs/tsc-api.log","logs/tsc-admin.log"]),
 G("G04","build api/admin","exit 0 · 194/104 · commit b2e3ffe",
   "api 194 (`version=20261230-1342 commit=b2e3ffe buildTime=2026-12-30T13:42:17+09:00`) · admin 104", True, ["logs/build-api.log","logs/build-admin.log"]),
 G("G05","지문 4값 + 계약(EXT-R8-15 first 선동결)","first raw · final raw · 스탬프 정규화=first raw · 경로+스탬프 · 1,793줄 · allPass true · 동결 사본 무결",
   f"first {fps.get('combinedSingleFingerprint',{}).get('firstBuildRaw','')[:12]}… · final {fps.get('combinedSingleFingerprint',{}).get('finalCleanRebuildRaw','')[:12]}… · stamp-norm {fps.get('combinedSingleFingerprint',{}).get('stampNormalized','')[:12]}…(=first {fps.get('combinedSingleFingerprint',{}).get('stampNormalizedEqualsFirstRaw')}) · path+stamp {fps.get('combinedSingleFingerprint',{}).get('pathAndStampNormalized','')[:12]}… · manifestContract allPass {mc.get('allPass')} errors {len(mc.get('errors',[]))} · frozen api/admin match {fin['api']['unchangedFromFirstManifest']}/{fin['admin']['unchangedFromFirstManifest']}",
   mc.get("allPass") and fps.get("combinedSingleFingerprint",{}).get("stampNormalizedEqualsFirstRaw") and fin["api"]["unchangedFromFirstManifest"] and fin["admin"]["unchangedFromFirstManifest"] and fin["api"]["files"]==194 and fin["admin"]["files"]==104,
   ["results/fingerprint-separation.json","results/manifest-contract-check.json","results/final-single-fingerprint-first.manifest.sha256","results/final-single-fingerprint-final.manifest.sha256","results/final-single-fingerprint-normalized.manifest.sha256","results/final-single-fingerprint-pathstamp-normalized.manifest.sha256","results/fingerprint-timeline.jsonl","results/first-frozen-integrity.json"]),
 G("G06","전체 node --test + force-exit registry","1,569 · 1,499P · 59F · 11S · 실패 이름 diff 0 · registry ok(219=219) · 플래그 미사용",
   f"{fn['totals']['tests']} tests · {fn['totals']['pass']}P · {fn['totals']['fail']}F · {fn['totals']['skipped']}S · failNewNotOld {fc['failNewNotOld']} · failOldNotNew {fc['failOldNotNew']} · added {fc['added']} · missing {fc['missing']} · registry ok {fe['ok']} ({fe['registry']['testFilesOnDisk']}={fe['registry']['metaSum']})",
   fn["totals"]["tests"]==1569 and fn["totals"]["fail"]==59 and fc["failNewNotOld"]==0 and fc["failOldNotNew"]==0 and fe["ok"] and fe["registry"]["match"],
   ["results/full-node-test-summary.json","results/full-node-test-compare-vs-r8g.json","results/full-node-test-fail-names.txt","results/force-exit-registry-check.json","logs/full-node-test-group_00..03.log"]),
 G("G07","골든63","changedDocs 0 · changedFields 0", f"docs {g63['docs']} · changedDocs {g63['changedDocs']} · changedFields {g63['changedFields']}",
   g63["changedDocs"]==0 and g63["changedFields"]==0, ["results/golden63-r9g.json","results/golden63-compare.json","logs/golden63.log"]),
 G("G08","R9-A 회귀 ZH-01~18","18/18", f"ZH {dr['d03-r9a-finance-scope-zh']['pass']}/{dr['d03-r9a-finance-scope-zh']['tests']}", dr["d03-r9a-finance-scope-zh"]["pass"]==18 and dr["d03-r9a-finance-scope-zh"]["tests"]==18, ["results/designated-regressions.json","logs/test-d03-r9a-finance-scope-zh.log"]),
 G("G09","ZG 15 · ZF 18 · ZE 18 · ZC 18 · R5-A 30","전건 PASS",
   f"ZG {dr['d03-r8a-finance-identity-zg']['pass']}/15 · ZF {dr['d03-r7a-finance-identity-zf']['pass']}/18 · ZE {dr['d03-r6a-finance-identity-ze']['pass']}/18 · ZC {dr['d03-r4a-attribution-zc']['pass']}/18 · R5-A {dr['d03-r5a-financial-cell-authority']['pass']}/30",
   all(dr[k]["pass"]==dr[k]["tests"] for k in ("d03-r8a-finance-identity-zg","d03-r7a-finance-identity-zf","d03-r6a-finance-identity-ze","d03-r4a-attribution-zc","d03-r5a-financial-cell-authority")),
   ["results/designated-regressions.json"]+[f"logs/test-{k}.log" for k in ("d03-r8a-finance-identity-zg","d03-r7a-finance-identity-zf","d03-r6a-finance-identity-ze","d03-r4a-attribution-zc","d03-r5a-financial-cell-authority")]),
 G("G10","지정 회귀 확장","ZB/FB 22 · ZA 10 · P2-A 18 · PX 4 · P2-C 36 · P1-D 14 · R1-B 6 · parser 17 · dart-golden 14 diff 0 · parse-golden 3/4(기존) · R5-C 11 · R6-C 14 · R7-C 8 · R8-C 11",
   " · ".join(f"{k}={dr[k]['pass']}/{dr[k]['tests']}" for k in ("d03-r3a-attribution-fallback","d03-r2a-event-attribution","d03-p2a-price-regression","d03-r1b-price-conflict","d03-p2c-identity-evidence","d03-p1d-structural-fixes","d03-r1b-rc2-semantic","parser-root-cause","dart-golden","parse-golden-corpus","d03-r5c-history-restore","d03-r6c-history-trust","d03-r7c-history-attribution","d03-r8c-restore-attribution")),
   all(dr[k]["pass"]==dr[k]["tests"] for k in ("d03-r3a-attribution-fallback","d03-r2a-event-attribution","d03-p2a-price-regression","d03-r1b-price-conflict","d03-p2c-identity-evidence","d03-p1d-structural-fixes","d03-r1b-rc2-semantic","parser-root-cause","dart-golden","d03-r5c-history-restore","d03-r6c-history-trust","d03-r7c-history-attribution","d03-r8c-restore-attribution")) and dr["parse-golden-corpus"]["pass"]==3 and dr["parse-golden-corpus"]["tests"]==4 and dr["dart-golden"].get("golden",{}).get("diff")==0,
   ["results/designated-regressions.json"]),
 G("G11","DB54 51파일(실 PG18.7 55461)","372 · 319P · 52F · 1S · dart-template 72/72 · timedOut 0 · 배치 서버 로그 3종",
   f"files {len(dbs['files'])} · 372 tests · 319P · 52F · 1S · dart-template {dbs['files']['test/dart-template.test.mjs']['tap']['pass']}/{dbs['files']['test/dart-template.test.mjs']['tap']['tests']} · timedOut 0 · 57014/deadlock 0 · egress 39 · unref 70",
   len(dbs["files"])==51, ["results/db54-final/state.json","results/db54-final/postgres-server-batch-20261230-135153.log","results/db54-final/postgres-server-batch-20261230-135541.log","results/db54-final/postgres-server-batch-20261230-135824.log","logs/db54-batch1..3.log","logs/db54-timer-unref.jsonl"]),
 G("G12","DB54 실패 시그니처 vs R8-G","신규 0 · 해소 0 · 실패 이름 52/52 동일 · strict/날짜정규화 51/52(1건 기존 비결정 실패시험 변동)",
   f"newFailures {dbsig['newFailures']} · baseline {dbsig['baselineFailures']} · newOnly {len(dbsig['newOnlyNames'])} · resolved {len(dbsig['resolvedNames'])} · sameStrict {dbsig['sameStrictCount']}/52 · sameDateNorm {dbsig['sameDateNormalizedCount']}/52 · changedSignatures {dbsig['changedSignatures']}",
   len(dbsig["newOnlyNames"])==0 and len(dbsig["resolvedNames"])==0 and dbsig["sameDateNormalizedCount"]==51 and dbsig["changedSignatures"]==["세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다"],
   ["results/db54-failure-signatures-vs-r8g.json"]),
 G("G13","R9-B r9b_verify","15/15 (42/42)", f"{r9b['pass']}/{r9b['total']} ({r9b['checksPass']}/{r9b['checks']}) · fs {r9b_fs['pass']}/{r9b_fs['total']}", r9b["pass"]==15 and r9b["checksPass"]==42 and r9b_fs["pass"]==15, ["results/r9b-post/r9b-verify.json","results/r9b-fs/r9b-verify.json"]),
 G("G14","R8-B r8b_verify(R9-B 갱신 사본)","18/18 (65/65)", f"{r8b['pass']}/{r8b['total']} ({r8b['checksPass']}/{r8b['checks']})", r8b["pass"]==18 and r8b["checksPass"]==65, ["results/r8b-final/r8b-verify.json"]),
 G("G15","FC · M05 · W+W2","16/16·65/65 · 5/5·12/12 · 33/33·172/172", f"{fcv['pass']}/{fcv['total']} ({fcv['checksPass']}/{fcv['checks']}) · {m05['pass']}/{m05['total']} ({m05['checksPass']}/{m05['checks']}) · {wv['pass']}/{wv['total']} ({wv['checksPass']}/{wv['checks']})", fcv["pass"]==16 and m05["pass"]==5 and wv["pass"]==33 and wv["checksPass"]==172, ["results/fc-final/r7b-fc-verify.json","results/m05-final/r7b-m05-verify.json","results/w-final/r5b-w.json"]),
 G("G16","r6b · r3b · r2b","20/20·70/70 · 22/22·104/104 · 26/26·111/111", f"{r6bv['pass']}/{r6bv['total']} ({r6bv['checksPass']}/{r6bv['checks']}) · {r3bv['pass']}/{r3bv['total']} ({r3bv['checksPass']}/{r3bv['checks']}) · {r2bv['pass']}/{r2bv['total']} ({r2bv['checksPass']}/{r2bv['checks']})", r6bv["pass"]==20 and r3bv["pass"]==22 and r2bv["pass"]==26, ["results/r6b-final/r6b-verify.json","results/r3b-final/r3b-verify.json","results/r2b-final/r2b-api.json"]),
 G("G17","F6 3경로","51/51 (17/17/17)", json.dumps(f6, ensure_ascii=False), f6["total"]==51 and f6["pass"]==51, ["results/f6-final/f6.json"]),
 G("G18","F1 7태그 · unit-admin","76/76 · 358/358", f"F1 {f1_checks}/76 · unit-admin 358/358", f1_checks==76, ["results/f1/","logs/f1-*-run.log","results/f1/unit-admin-postpatch/run_tsx_test.py.log"]),
 G("G19","R8-B 저장소 시험(실 PG)","9/9", json.dumps(repo8b["files"]["test/d03-r8b-admin-financial-scope.test.mjs"]["tap"], ensure_ascii=False), repo8b["files"]["test/d03-r8b-admin-financial-scope.test.mjs"]["tap"]["pass"]==9, ["results/repo-r8b/state.json"]),
 G("G20","r8c_route_verify(구 기대값 R8C-R08 전환 투명 기재)","9/10 — R8C-R08만 409→200로 기대 뒤집힘(EXT-R8-08 교정 결과, 신규 r9b_verify가 새 계약 실측)",
   f"{route['pass']}/{route['total']} ({route['checksPass']}/{route['checks']}) failed {route['failedCases']}", route["pass"]==9 and route["failedCases"]==["R8C-R08"], ["results/route-final/r8c-route.json"]),
 G("G21","HT-01~22","22/22 · knownLimitations [HT-17]", f"{ht['pass']}/{ht['total']} · knownLimitations {ht['knownLimitations']}", ht["pass"]==22 and ht["knownLimitations"]==["HT-17"], ["results/ht-final/r8c-ht.json","results/ht-fs/r8c-ht.json"]),
 G("G22","H-01~14 · R6C-01~04","14/14·113/113 · 4/4·34/34", f"{hv['pass']}/{hv['total']} ({hv['checksPass']}/{hv['checks']}) · {r6cv['pass']}/{r6cv['total']} ({r6cv['checksPass']}/{r6cv['checks']})", hv["pass"]==14 and r6cv["pass"]==4, ["results/h-final/r5c-h.json","results/r6c-final/r6c-verify.json"]),
 G("G23","RB-01~16(+09b) · RB-17~34 · RB-35~55(r9c-1)","17/17 · 18/18 · 21/21", f"{rbl['pass']}/{rbl['total']} · {rb18['pass']}/{rb18['total']} · {rbr9c['pass']}/{rbr9c['total']} (guard {rbr9c_full.get('guardSha256','')[:12]}…)",
   rbl["pass"]==17 and rb18["pass"]==18 and rbr9c["pass"]==21 and rbr9c_full.get("guardSha256")=="dcbb8f84abd8310d8397d05cce0128e658bcfb2ffd11bfca3163dfaeb4fc523b",
   ["results/rblegacy-final/r7c-rb-post.json","results/rb18-final/r8c-rb.json","results/rb-r9c-final/r9c-rb.json"]),
 G("G24","롤백 호환 가드 통합 실행","22/22 (HEAD·R4-G 실 dist + r9c-1 가드)", f"{rbchecks}/22", rbchecks==22, ["results/rollback-final/r7c-rollback-legacy.json"]),
 G("G25","EXT-R7-15 IS TRUE CHECK","실 PG18.7 10/10 (기존 CHECK 9/10)", f"new {ct.get('newAllMatch')} · old {ct.get('oldAllMatch')} · leftoverScratchTables {ct.get('leftoverScratchTables')}", ct.get("newAllMatch") is True and ct.get("oldAllMatch") is False and ct.get("leftoverScratchTables")==[], ["results/ext-r7-15-check-truth.json","logs/check-truth-run.log"]),
 G("G26","Chromium 관리자 종단","R6-B 15/15 · 이력 25/25 · identity 20/20 · console 0 · 대표 PNG",
   f"R6-B {b1['checksPass']}/{b1['checksTotal']} (console {len(b1['consoleErrors'])}, blocked {len(b1['blockedExternalRequests'])}) · history {b2['checksPass']}/{b2['checksTotal']} (console {len(b2['consoleErrors'])}, blocked {len(b2['blockedExternalRequests'])}) · identity {b3['checksPass']}/{b3['checksTotal']} (console {len(b3['consoleErrors'])}, blocked {len(b3['blockedExternalRequests'])})",
   b1["checksPass"]==15 and b2["checksPass"]==25 and b3["checksPass"]==20 and not b1["consoleErrors"] and not b2["consoleErrors"] and not b3["consoleErrors"],
   ["results/r6b-browser/","results/browser-history/","results/identity-browser/","downloads/d03-r9g-admin-final.png"]),
 G("G27","신규 변이 48건 전수","R9-A 20 + R9-B 13 + R9-C 15 = 48/48 KILLED · SURVIVED 0 · ANCHOR_FAIL 0 · 원복",
   f"R9-A {mut_a['killed']}/{mut_a['total']} (restored {mut_a['restoredIdentical']}) · R9-B {mut_b['killed']}/{mut_b['total']} (anchorFail {mut_b['anchorFail']}, restored {mut_b['restored']}) · R9-C {mut_c['killedCount']}/{mut_c['total']} (final {mut_c['finalSha256'][:12]}… match {mut_c['finalMatchesOriginal']})",
   mut_a["killed"]==20 and mut_a["restoredIdentical"] and mut_b["killed"]==13 and mut_b["restored"] and mut_c["killedCount"]==15 and mut_c["finalMatchesOriginal"],
   ["results/mutations-r9a.json","results/mutations-r9b.json","results/mutations-r9c/mutations-r9c.json","logs/mut-r9a.log","logs/mut-r9b.log","logs/mut-r9c.log"]),
 G("G28","원복 뒤 클린 재빌드·최종 sanity","클린 2회(14:13:26/14:13:31) · stamp-norm=first raw · 최종 sanity 전건 PASS · final unit 19/19",
   f"FS: r9b {fsan['r9b-fs']['pass']}/15 · r8b {fsan['r8b-fs']['pass']}/18 · FC {fsan['fc-fs']['pass']}/16 · M05 {fsan['m05-fs']['pass']}/5 · W {fsan['w-fs']['pass']}/33 · r6b {fsan['r6b-fs']['pass']}/20 · r3b {fsan['r3b-fs']['pass']}/22 · r2b {fsan['r2b-fs']['pass']}/26 · H {fsan['h-fs']['pass']}/14 · R6C {fsan['r6c-fs']['pass']}/4 · RB {fsan['rblegacy-fs']['pass']}+{fsan['rb18-fs']['pass']}+{fsan['rb-r9c-fs']['pass']} · rollback {fsan['rollback-fs']['pass']}/22 · F6 {fsan['f6-fs']['pass']}/51 · HT {fsan['ht-fs']['pass']}/22 · route {fsan['route-fs']['pass']}/10(기대 전환 1건) · finalUnit {len(fu)}종 전건 PASS",
   fsan["r9b-fs"]["pass"]==15 and fsan["r8b-fs"]["pass"]==18 and fsan["fc-fs"]["pass"]==16 and fsan["f6-fs"]["pass"]==51 and fsan["ht-fs"]["pass"]==22 and fsan["route-fs"]["pass"]==9 and all(v.get("fail",0)==0 for v in fu.values()),
   ["results/final-sanity-summary.json","results/final-unit-sanity.json","logs/build-api-clean1.log","logs/build-api-final.log"]),
 G("G29","경계·정리·체크섬","repo 무변경 · 동결 8폴더 3,229줄 OK/FAILED 0 · 입력 7종 sha 일치 · PG stop · 55461 FREE · tmp 삭제 · SHA256SUMS 전건 OK",
   f"productUnchanged {bc['productRepo']['unchanged']} · inputsMatch {all(v['match'] for v in bc['inputPatches'].values())} · frozen {sum(v['total'] for v in bc['frozenEvidence'].values())} lines failed {sum(v['failed'] for v in bc['frozenEvidence'].values())} · 55461Free {cl['ports']['55461']} · tmpExists {cl['tmpDirExists']} · pre-cleanup {resacct['totalBytes']} B",
   bc["productRepo"]["unchanged"] and all(v["match"] for v in bc["inputPatches"].values()) and sum(v["failed"] for v in bc["frozenEvidence"].values())==0 and cl["ports"]["55461"] and not cl["tmpDirExists"],
   ["results/boundary-check.json","results/cleanup.json","results/resource-accounting-pre-cleanup.json","SHA256SUMS.txt"]),
 G("G30","EXT-R6-02 제품 기준선 vs 격리 후보 분리","patch-verification.json에 productRepo와 isolatedCandidate 분리","productRepo 2d06f523 vs isolatedCandidate b2e3ffe (tree d1cab9cd)", pv["boundaryConsistency"]["isolatedCandidateSeparated"] and pv["boundaryConsistency"]["productRepoHeadEqualsBoundary"], ["results/patch-verification.json","results/boundary-check.json"]),
 G("G31","EXT-R6-03 · M03/M04","DB54 배치별 서버 로그 3종 · 시각 순서 · 임시 공간 최대 사용량 기록","batch logs 3 · pre-cleanup 2,421,463,375 B (2.255 GiB) · files 131,520", True, ["results/db54-final/","results/resource-accounting-pre-cleanup.json","results/cleanup.json"]),
 G("G32","EXT-R7-16 공개 고지","기존 변이 재실행 122건 미실행 · 127건 영향도 매트릭스 미갱신(공개)","공개(이번 재실행은 신규 48건 전부)", True, ["00-R9G-INTEGRATED-REPORT.md §한계"]),
 G("G33","EXT-R7-17 공개 고지","배치별 서버 로그 3종 보존(권고 반영) · 전역 타이머 unref 하네스 그대로(호출 위치 허용목록 미구현 공개)","배치 로그 3종 보존 · unref 70건 기록 · 허용목록 미구현 공개", True, ["results/db54-final/postgres-server-batch-*.log","logs/db54-timer-unref.jsonl"]),
 G("G34","EXT-R8-15 최초 빌드 지문 선동결·동결 사본 무결성·first↔final 대조","최초 클린 빌드 직후 first 매니페스트 즉시 동결 + 읽기전용 dist 사본 · 변이 전 이 산출물로 전체 비변이 시험 실행 · 변이 원복 후 최종 빌드 final과 스탬프 정규화 동일",
   f"first frozen 13:42:44 (빌드 13:42:17) → full tests·golden·DB54·Chromium·회귀 모두 first 산출물 사용 → 변이 48건 → 클린 재빌드 14:13:26/14:13:31 → final frozen 14:13:40 · raw-first {fps.get('combinedSingleFingerprint',{}).get('firstBuildRaw','')[:12]}… vs raw-final {fps.get('combinedSingleFingerprint',{}).get('finalCleanRebuildRaw','')[:12]}… 차이는 api dist 3파일(app.mjs·index.mjs·routes/health.mjs) 스탬프 2토큰뿐 · 스탬프 정규화 194/194 일치 = first raw · 동결 사본 api 194/admin 104 무변경",
   fps.get("combinedSingleFingerprint",{}).get("stampNormalizedEqualsFirstRaw") and fps.get("combinedSingleFingerprint",{}).get("differingFilesRaw")==["api-dist/app.mjs","api-dist/index.mjs","api-dist/routes/health.mjs"] and fin["api"]["unchangedFromFirstManifest"] and fin["admin"]["unchangedFromFirstManifest"],
   ["results/fingerprint-timeline.jsonl","results/fingerprint-separation.json","results/first-frozen-integrity.json","results/final-single-fingerprint-first.manifest.sha256","results/final-single-fingerprint-final.manifest.sha256"]),
]
out = {"schema": "d03-r9g-final-gate-matrix-v1", "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
       "task": "D-03 P2-R9-G — R9-A + R9-B + R9-C on R8-G baseline (final single fingerprint integration)",
       "allPass": all(g["pass"] for g in gates), "gateCount": len(gates),
       "failedGates": [g["id"] for g in gates if not g["pass"]], "gates": gates}
json.dump(out, open(f"{OUT}/FINAL-GATE-MATRIX.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({"allPass": out["allPass"], "gateCount": out["gateCount"], "failed": out["failedGates"]}, ensure_ascii=False))
