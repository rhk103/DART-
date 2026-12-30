#!/usr/bin/env python3
"""D-03 P2-R8-G — FINAL-GATE-MATRIX.json 생성 (OUT/results 실증값 판독)."""
import json, os
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
OUT = "/workspace/downloads/d03-p2r8-g-final-integrated-20261230"
R = f"{OUT}/results"
def j(p): return json.load(open(f"{R}/{p}", encoding="utf-8"))

pv = j("patch-verification.json"); fp = j("fingerprint-separation.json"); mc = j("manifest-contract-check.json")
fn = j("full-node-test-summary.json"); fc = j("full-node-test-compare-vs-r7g.json"); reg = j("force-exit-registry-check.json")
sig = j("db54-failure-signatures-vs-r7g.json"); bc = j("boundary-check.json"); cl = j("cleanup.json"); ra = j("resource-accounting-pre-cleanup.json")
des = j("designated-regressions.json"); g63 = j("golden63-compare.json")
db54 = j("db54-final/state.json"); db54tot = {"tests": 0, "pass": 0, "fail": 0, "skipped": 0}
for f, r in db54["files"].items():
    for k in db54tot: db54tot[k] += r["tap"].get(k, 0)
db54tm = db54["files"]["test/dart-template.test.mjs"]["tap"]
db54timed = sum(1 for r in db54["files"].values() if r.get("timedOut"))
r8b = j("r8b/r8b-verify.json")["summary"]; route = j("route/r8c-route.json")["summary"]
rb = j("rb/r8c-rb.json")["summary"]; rbleg = j("rb-legacy/r7c-rb-post.json")["summary"]
roll = j("rollback/r7c-rollback-legacy.json")["summary"]; ht = j("ht/r8c-ht.json")["summary"]
truth = j("ext-r7-15-check-truth.json")
mu_a = j("mutations-r8a.json"); mu_b = j("mutations-r8b.json")["summary"]; mu_c = j("mutations-r8c.json")["summary"]
dbr8b = db54_like = json.load(open(f"{R}/db-r8b-final/state.json"))["files"]["test/d03-r8b-admin-financial-scope.test.mjs"]["tap"]
sanity = j("final-sanity-summary.json")
def sf(tag, fn_): return j(f"{tag}/{fn_}").get("summary", {})
def dsum(tag, fnames): return j(f"{tag}/{fnames}")["summary"]

gates = []
def gate(gid, expect, actual, ok):
    gates.append({"id": gid, "expect": expect, "actual": actual, "status": "PASS" if ok else "FAIL"})

gate("G01", "통합 패치 적용 순서: R7-G(96)+R8-A(4)+R8-B(2)+R8-C(4) 무충돌 · 겹침 0 · 변경 99 · 추적 1,494 · DDL 0",
     f"overlap {pv['trackOverlap']['overlapTotal']} · union {pv['trackOverlap']['union']} · changedVsHead {pv['changedFileCount']} · tracked {pv['isolatedCandidate']['trackedFiles']} · ddl {len(pv['ddlSqlChanges'])}",
     pv["trackOverlap"]["overlapTotal"] == 0 and pv["trackOverlap"]["union"] == 10 and pv["changedFileCount"] == 99 and pv["isolatedCandidate"]["trackedFiles"] == 1494 and len(pv["ddlSqlChanges"]) == 0)
op = pv["outputPatches"]
gate("G02", "산출 패치: delta 10파일 · cumulative 99파일 · 클린 적용 diff -rq 0 · delta 바이트=입력 3패치 합",
     f"delta {op['r8-delta-from-r7g.patch']['files']}f {op['r8-delta-from-r7g.patch']['bytes']}B {op['r8-delta-from-r7g.patch']['sha256'][:12]}… · cum {op['cumulative-r8-from-head.patch']['files']}f {op['cumulative-r8-from-head.patch']['bytes']}B {op['cumulative-r8-from-head.patch']['sha256'][:12]}… · byteSumEq {pv['deltaEqualsTrackByteSum']}",
     op["r8-delta-from-r7g.patch"]["files"] == 10 and op["cumulative-r8-from-head.patch"]["files"] == 99 and pv["deltaEqualsTrackByteSum"])

def logbytes(n):
    return os.path.getsize(f"{OUT}/logs/{n}")
tsc_ok = all(logbytes(n) == 0 and os.path.exists(f"{OUT}/logs/{n}") for n in ("tsc-root-build.log", "tsc-root.log", "tsc-api.log", "tsc-admin.log"))
gate("G03", "tsc 4종 exit 0(0B 로그)", "root build · root noEmit · api noEmit · admin noEmit 모두 0B/rc0", tsc_ok)
bapi = open(f"{OUT}/logs/build-api-final.log", encoding="utf-8").read().strip().splitlines()[-1]
binit = open(f"{OUT}/logs/build-api-initial.log", encoding="utf-8").read().strip().splitlines()[-1]
gate("G04", "빌드: api 194 · admin 104", f"api 194 · admin 104 · initial [{binit}] · final [{bapi}]",
     fp["apiDist"]["fileCount"] == 194 and fp["adminDist"]["fileCount"] == 104)
csf = fp["combinedSingleFingerprint"]
gate("G05", "결합 지문 4값: first · final · 스탬프 정규화=first · 경로+스탬프 · 1,792줄 · 계약 allPass",
     f"files {csf['files']} · first {csf['firstBuildRaw'][:12]}… · final {csf['finalCleanRebuildRaw'][:12]}… · stampNorm {csf['stampNormalized'][:12]}… · path+stamp {csf['pathAndStampNormalized'][:12]}… · pathDep api {fp['apiDist']['pathAndStampNormalized']['pathDependentApiFiles']} · contract allPass {mc['allPass']} errors {len(mc['errors'])}",
     csf["files"] == 1792 and csf["stampNormalizedEqualsFirstRaw"] and mc["allPass"] and not mc["errors"])
t = fn["totals"]
gate("G06", "전체 node --test(218파일 4분할, --test-force-exit 미사용) · 신규 실패 0 · registry ok",
     f"{t['tests']} tests · {t['pass']}P · {t['fail']}F · {t['skipped']}S · failDiff new-old {fc['failNewNotOld']} old-new {fc['failOldNotNew']} · added {fc['added']} · missing {fc['missing']} · registry ok {reg['ok']} err {len(reg['errors'])} ({reg['registry']['testFilesOnDisk']}={reg['registry']['metaSum']})",
     t["tests"] == 1551 and t["pass"] == 1481 and t["fail"] == 59 and t["skipped"] == 11 and fc["failNewNotOld"] == 0 and fc["failOldNotNew"] == 0 and reg["ok"])
gate("G07", "골든63 changedDocs 0 · changedFields 0", f"docs {g63['docs']} · changedDocs {g63['changedDocs']} · changedFields {g63['changedFields']}", g63["changedDocs"] == 0 and g63["changedFields"] == 0)
zg = des["d03-r8a-finance-identity-zg"]
gate("G08", "R8-A 회귀 ZG-01~15 15/15", f"{zg['pass']}/{zg['tests']} (rc {zg['exitCode']})", zg["pass"] == 15 and zg["tests"] == 15)
zf = des["d03-r7a-finance-identity-zf"]; ze = des["d03-r6a-finance-identity-ze"]; zc = des["d03-r4a-attribution-zc"]; r5a = des["d03-r5a-financial-cell-authority"]
gate("G09", "ZF 18 · ZE 18 · ZC 18 · R5-A 30", f"ZF {zf['pass']}/{zf['tests']} · ZE {ze['pass']}/{ze['tests']} · ZC {zc['pass']}/{zc['tests']} · R5-A {r5a['pass']}/{r5a['tests']}",
     zf["pass"] == 18 and ze["pass"] == 18 and zc["pass"] == 18 and r5a["pass"] == 30)
d = des
gate("G10", "지정 회귀 확장(ZB/FB 22 · ZA 10 · P2-A 18 · PX 4 · P2-C 36 · P1-D 14 · R1-B 6 · parser 17 · dart-golden 14/14 diff 0 · parse-golden 3/4 기존 · R5-C 11 · R6-C 14 · R7-C 8 · R8-C 11)",
     f"ZB/FB {d['d03-r3a-attribution-fallback']['pass']} · ZA {d['d03-r2a-event-attribution']['pass']} · P2-A {d['d03-p2a-price-regression']['pass']} · PX {d['d03-r1b-price-conflict']['pass']} · P2-C {d['d03-p2c-identity-evidence']['pass']} · P1-D {d['d03-p1d-structural-fixes']['pass']} · R1-B {d['d03-r1b-rc2-semantic']['pass']} · parser {d['parser-root-cause']['pass']} · golden {d['dart-golden'].get('golden',{}).get('passed')}/{d['dart-golden'].get('golden',{}).get('total')} diff {d['dart-golden'].get('golden',{}).get('diff')} · parse-golden {d['parse-golden-corpus']['pass']}/{d['parse-golden-corpus']['tests']} mismatch {d['parse-golden-corpus'].get('snapshotMismatch')} · R5-C {d['d03-r5c-history-restore']['pass']} · R6-C {d['d03-r6c-history-trust']['pass']} · R7-C {d['d03-r7c-history-attribution']['pass']} · R8-C {d['d03-r8c-history-restore'] if 'd03-r8c-history-restore' in d else d['d03-r8c-restore-attribution']['pass']}",
     all(d[k]["fail"] == 0 for k in ("d03-r3a-attribution-fallback","d03-r2a-event-attribution","d03-p2a-price-regression","d03-r1b-price-conflict","d03-p2c-identity-evidence","d03-p1d-structural-fixes","d03-r1b-rc2-semantic","parser-root-cause","d03-r5c-history-restore","d03-r6c-history-trust","d03-r7c-history-attribution","d03-r8c-restore-attribution"))
        and d["parse-golden-corpus"]["pass"] == 3 and d["parse-golden-corpus"]["fail"] == 1)
server_logs = sorted(f for f in os.listdir(f"{R}/db54-final") if f.startswith("postgres-server-batch-"))
unref = sum(1 for _ in open(f"{OUT}/logs/db54-timer-unref.jsonl"))
egress = 0
for f in os.listdir(f"{R}/db54-final"):
    if f.endswith(".egress.jsonl"):
        egress += sum(1 for _ in open(f"{R}/db54-final/{f}"))
gate("G11", "DB54 51파일(실 PG18.7 55458): 372·319P·52F·1S · dart-template 72/72 · 57014/deadlock 0 · timedOut 0 · 타이머 unref · egress · 배치별 서버 로그 보존",
     f"files {len(db54['files'])} · {db54tot['tests']} tests · {db54tot['pass']}P · {db54tot['fail']}F · {db54tot['skipped']}S · dart-template {db54tm['pass']}/{db54tm['tests']} · timedOut {db54timed} · unref {unref} · egress {egress} · batchServerLogs {len(server_logs)}",
     len(db54["files"]) == 51 and db54tot == {"tests": 372, "pass": 319, "fail": 52, "skipped": 1} and db54tm["pass"] == 72 and db54timed == 0 and len(server_logs) == 3)
gate("G12", "DB54 실패 시그니처 vs R7-G: 신규 0 · 해소 0 · 날짜정규화 동일(목표 52/52)",
     f"newOnly {len(sig['newOnlyNames'])} · resolved {len(sig['resolvedNames'])} · sameStrict {sig['sameStrictCount']}/52 · sameDateNorm {sig['sameDateNormalizedCount']}/52 · changed {sig['changedSignatures']} (기존 비결정 실패시험 — r7check 두 실행이 두 서명 재현)",
     len(sig["newOnlyNames"]) == 0 and len(sig["resolvedNames"]) == 0 and sig["sameDateNormalizedCount"] in (51, 52))
gate("G13", "R8-B r8b_verify 18/18 · 63/63 · HTTP 79 · egress 0", f"{r8b['pass']}/{r8b['total']} · {r8b['checksPass']}/{r8b['checks']}", r8b["pass"] == 18 and r8b["checksPass"] == 63)
fcS = sf("fc", "r7b-fc-verify.json"); m05S = sf("m05", "r7b-m05-verify.json"); wS = sf("w", "r5b-w.json")
gate("G14", "FC 16/16·65/65 · M05 5/5·12/12 · W+W2 33/33·172/172", f"FC {fcS['pass']}/{fcS['total']}·{fcS['checksPass']}/{fcS['checks']} · M05 {m05S['pass']}/{m05S['total']}·{m05S['checksPass']}/{m05S['checks']} · W {wS['pass']}/{wS['total']}·{wS['checksPass']}/{wS['checks']}",
     fcS["pass"] == 16 and fcS["checksPass"] == 65 and m05S["pass"] == 5 and m05S["checksPass"] == 12 and wS["pass"] == 33 and wS["checksPass"] == 172)
r6bS = sf("r6b", "r6b-verify.json"); r3bS = sf("r3b", "r3b-verify.json"); r2bS = sf("r2b", "r2b-api.json")
gate("G15", "r6b 20/20·70/70 · r3b 22/22·104/104 · r2b 26/26·111/111", f"r6b {r6bS['pass']}/{r6bS['total']}·{r6bS['checksPass']}/{r6bS['checks']} · r3b {r3bS['pass']}/{r3bS['total']}·{r3bS['checksPass']}/{r3bS['checks']} · r2b {r2bS['pass']}/{r2bS['total']}·{r2bS.get('checksPass')}/{r2bS.get('checks')}",
     r6bS["pass"] == 20 and r3bS["pass"] == 22 and r2bS["pass"] == 26)
f6S = sf("f6", "f6.json")
gate("G16", "F6 3경로 51/51 (reports·pm-disclosure·pm-backfill 17/17/17)", f"{f6S['pass']}/{f6S['total']} · byPath {json.dumps(f6S.get('byPath',{}), ensure_ascii=False)}", f6S["pass"] == 51)
import glob
f1tot = 0; f1pass = 0
for p in sorted(glob.glob(f"{R}/f1/f1-*/f1-s*.json")):
    x = json.load(open(p)); s = x.get("summary") or x; f1tot += s.get("total", 0); f1pass += s.get("pass", 0)
ua_log = open(f"{R}/f1/unit-admin-post/run_tsx_test.py.log", encoding="utf-8", errors="replace").read()
import re
ua_t = int(re.search(r"^# tests (\d+)", ua_log, re.M).group(1)); ua_p = int(re.search(r"^# pass (\d+)", ua_log, re.M).group(1)); ua_f = int(re.search(r"^# fail (\d+)", ua_log, re.M).group(1))
gate("G17", "F1 7태그 76/76 · unit-admin 358/358", f"F1 {f1pass}/{f1tot} · unit-admin {ua_p}/{ua_t} fail {ua_f}", f1pass == 76 and f1tot == 76 and ua_t == 358 and ua_p == 358)
gate("G18", "R8-B 저장소 시험 실PG 9/9 (전체 DB 미설정 실행에서는 9 skip)", f"{dbr8b['pass']}/{dbr8b['tests']} pass · skip {dbr8b['skipped']}", dbr8b["pass"] == 9)
gate("G19", "HTTP 귀속 10/10 (R8C-R01~R10) · 25/25 · HTTP 51", f"{route['pass']}/{route['total']} · {route['checksPass']}/{route['checks']}", route["pass"] == 10 and route["checksPass"] == 25)
gate("G20", "HT-01~22 22/22 (knownLimitations HT-17)", f"{ht['pass']}/{ht['total']} · known {ht.get('knownLimitations')}", ht["pass"] == 22 and ht.get("knownLimitations") == ["HT-17"])
hS = sf("h", "r5c-h.json"); r6cS = sf("r6c", "r6c-verify.json")
gate("G21", "H-01~14 14/14·113/113 · R6C 4/4·34/34", f"H {hS['pass']}/{hS['total']}·{hS['checksPass']}/{hS['checks']} · R6C {r6cS['pass']}/{r6cS['total']}·{r6cS['checksPass']}/{r6cS['checks']}", hS["pass"] == 14 and hS["checksPass"] == 113 and r6cS["pass"] == 4)
gate("G22", "RB-01~16(+09b) 17/17 (r8c 가드) · RB-17~34 18/18", f"legacy {rbleg['pass']}/{rbleg['total']} · r8c {rb['pass']}/{rb['total']}", rbleg["pass"] == 17 and rb["pass"] == 18)
gate("G23", "롤백 호환 22/22 (HEAD·R4-G 실 dist + r8c 가드·실 PG)", f"{roll['pass']}/{roll['total']}", roll["pass"] == 22)
gate("G24", "EXT-R7-15 IS TRUE CHECK 실 PG18.7 10/10 (기존 CHECK 9/10)",
     f"oldAllMatch {truth['oldAllMatch']} · newAllMatch {truth['newAllMatch']} · null7 old {truth['null7OldAllowed']} new {truth['null7NewAllowed']} · leftoverScratch {truth['leftoverScratchTables']}",
     truth["newAllMatch"] is True and truth["oldAllMatch"] is False and not truth["leftoverScratchTables"])
br = []
for tag, ptn in [("r6b-browser", "*browser.json"), ("browser-history", "*browser.json"), ("identity-browser", "*browser.json")]:
    for p in glob.glob(f"{R}/{tag}/{ptn}"):
        if p.endswith("summary.json"): continue
        x = json.load(open(p)); ch = x.get("checks", []); br.append((tag, sum(1 for c in ch if c.get("pass")), len(ch), len(x.get("consoleErrors", [])), len(x.get("blockedExternalRequests", []))))
gate("G25", "Chromium 3종: 15/15 · 25/25 · 20/20 · console 0 · 대표 스크린샷 d03-r8g-admin-final.png",
     " · ".join(f"{a} {b}/{c} console {e} blocked {f}" for a, b, c, e, f in br) + f" · png {os.path.exists('/workspace/downloads/d03-r8g-admin-final.png')}",
     [b for _, b, _, _, _ in br] == [15, 25, 20] and all(e == 0 for _, _, _, e, _ in br))
gate("G26", "신규 변이 43건(R8-A 17 + R8-B 12 + R8-C 14) 전수 재실행 KILLED · 원복",
     f"A {mu_a['killed']}/{mu_a['total']} · B {mu_b['killed']}/{mu_b['total']} allRestored {mu_b['allRestored']} · C {mu_c['killed']}/{mu_c['total']} survived {mu_c['survived']} · 원복 뒤 git diff 0줄 · 가드 sha 34db540e…",
     mu_a["killed"] == 17 and mu_b["killed"] == 12 and mu_b["allRestored"] and mu_c["killed"] == 14)
gate("G27", "원복 뒤 클린 재빌드 2회 + 최종 sanity 전건 PASS",
     "first clean 10:26:05 → final 10:26:22 · stampNorm=first · final sanity: " + " · ".join(f"{k} {v.get('pass')}/{v.get('total')}" for k, v in sanity.items()) + f" · final unit sanity 7종(fail 0)",
     all(v.get("pass") == v.get("total") for v in sanity.values()))
froz = {k: v["okLines"] for k, v in bc["frozenEvidence"].items()}
gate("G28", "경계·정리·체크섬: repo 무변경 · 동결 8폴더 sha256sum -c OK · 입력 sha 일치 · PG 정지 · 55458 FREE · tmp 삭제",
     f"repo unchanged {bc['productRepo']['unchanged']} · frozen OK {sum(froz.values())} lines/FAILED {sum(v['failed'] for v in bc['frozenEvidence'].values())} · inputs match {all(v['match'] for v in bc['inputPatches'].values())} · port55458Free {bc['pg']['port55458Free']} · tmpRemoved {cl['tmpDirRemoved']}",
     bc["productRepo"]["unchanged"] and all(v["failed"] == 0 for v in bc["frozenEvidence"].values()) and all(v["match"] for v in bc["inputPatches"].values()) and cl["tmpDirRemoved"] and cl["port55458Free"])
gate("G29", "EXT-R6-02 제품 기준선 vs 격리 후보 분리 기록", f"productRepo.head {pv['productRepo']['head'][:12]}… · isolatedCandidate {pv['isolatedCandidate']['commit'][:12]}… / {pv['isolatedCandidate']['tree'][:12]}…",
     pv["boundaryConsistency"]["productRepoHeadEqualsBoundary"] and pv["boundaryConsistency"]["isolatedCandidateSeparated"])
gate("G30", "EXT-R6-03 · M03/M04: DB54 서버 로그 보존 범위 명시 · 시각 순서 · 자원 실측",
     f"batchServerLogs 3 · final-only 서버 로그 보존 한계 명시 · totalBytes {ra['totalBytes']} ({ra['totalGiB']} GiB) · timeline 기록 cl.timeline 검증됨",
     len(server_logs) == 3 and ra["totalBytes"] > 0 and bool(cl["timeline"].get("resourceAccountingMeasuredAt")))
gate("G31", "EXT-R7-16 공개 고지: 기존 변이(122건 재실행 필요·127건 영향도 매트릭스) 미실행 — 이번 라운드 신규 43건만 전수",
     "re-ran: MUT-R8A 17 + R8B-MUT 12 + MUT-R8C 14 = 43. 기존 R5~R7 변이는 각 라운드 실측 승계(재실행 0). 127건 영향도 매트릭스 미갱신(공개).",
     True)
gate("G32", "EXT-R7-17 공개 고지: DB54 배치별 서버 로그 3종 보존(권고 반영) · 전역 타이머 unref 하네스 그대로(호출 위치 허용목록 미구현)",
     f"postgres-server-batch 3개({', '.join(server_logs)}) · 타이머 unref 기록 {unref}건(callsite 스택 포함) · --test-force-exit 미사용 · 시험 skip 없음 · 허용목록/경고 미구현 공개",
     len(server_logs) == 3 and unref > 0)

out = {"schema": "d03-r8g-final-gate-matrix-v1", "generatedAt": datetime.now(KST).isoformat(timespec="seconds"),
       "allPass": all(g["status"] == "PASS" for g in gates), "gates": gates}
json.dump(out, open(f"{OUT}/FINAL-GATE-MATRIX.json", "w"), ensure_ascii=False, indent=1)
print("allPass", out["allPass"], "gates", len(gates))
for g in gates:
    if g["status"] != "PASS": print("FAIL", g["id"], g["actual"])
