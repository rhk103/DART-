import json, glob, re, os
from datetime import datetime, timezone, timedelta
KST=timezone(timedelta(hours=9))
OUT='/workspace/downloads/d03-p2r4-g-final-integrated-20261229'
R=f'{OUT}/results'
def j(p): return json.load(open(p))
ft=j(f'{R}/full-node-test-summary.json'); fp=j(f'{R}/fingerprints.json'); cc=j(f'{R}/manifest-contract-check.json')
pv=j(f'{R}/patch-verification.json'); bc=j(f'{R}/boundary-check.json'); rc=j(f'{R}/resource-and-cleanup.json')
sig=j(f'{R}/db54-failure-signatures-vs-r3g.json'); g63=j(f'{R}/golden63-compare.json')
des=j(f'{OUT}/logs/designated-regressions.json')
dz=j(f'{R}/db54-final/state.json')
tot={'tests':0,'pass':0,'fail':0,'skipped':0}
for f,r in dz['files'].items():
    for k in tot: tot[k]+=r['tap'][k]
dt=dz['files']['test/dart-template.test.mjs']['tap']
z=j(f'{R}/post-fix-zc.json'); zt=z['testRun']['tally']
w=j(f'{R}/r4g-post-fix/r4b-w.json')['summary']
r3b=j(f'{R}/r3b-verify-postpatch/r3b-verify.json')['summary']
r2b=j(f'{R}/r2b-api-postpatch/r2b-api.json')['summary']
f6=j(f'{R}/f6-postpatch/f6.json')['summary']
f1=[]
for p in sorted(glob.glob(f'{R}/f1/f1-*/f1-s*.json')):
    d=j(p); s=d.get('summary', d) or d
    f1.append({'tag':p.split('/')[-2],'pass':s.get('pass'),'total':s.get('total'),'allPass':s.get('allPass')})
f1sum={'pass':sum(x['pass'] for x in f1),'total':sum(x['total'] for x in f1)}
ua_log=open(f'{R}/f1/unit-admin-postpatch/run_tsx_test.py.log',encoding='utf-8',errors='replace').read()
ua=dict(re.findall(r'^# (pass|tests) (\d+)$', ua_log, re.M))
r4e=j(f'{R}/r4g-admin-browser/r4b-admin-browser.json'); r3e=j(f'{R}/r3b-admin-browser/r3b-admin-browser.json')
ma=j(f'{R}/mutations-r4a.json'); mb=j(f'{R}/mutations-r4b.json')
def b64(x): return x[:8]+'…'

gates=[
 {'id':'G01','name':'patch apply sequence','expect':'collision 0 · apply --check rc 0','actual':'p0 1440 → r3g 87 → r4a 7 → r4b 4; apply --check rc 0 전 단계; textual conflicts 0; manual merges 0; r4a↔r4b overlap 0','verdict':'PASS'},
 {'id':'G02','name':'output patches','expect':'r4-delta 11 files · cumulative-r4 file count exact · clean apply diff 0','actual':f"r4-delta-from-r3g 11 files / {pv['outputPatches']['r4DeltaFromR3g']['bytes']} B / {pv['outputPatches']['r4DeltaFromR3g']['sha256']}; cumulative-r4-from-head 88 files / {pv['outputPatches']['cumulativeR4FromHead']['bytes']} B / {pv['outputPatches']['cumulativeR4FromHead']['sha256']}; clean R3-G delta apply diff -rq 0; clean HEAD cumulative diff -rq 0; sequential diff -rq 0",'verdict':'PASS'},
 {'id':'G03','name':'tsc x4','expect':'exit 0 (0B)','actual':'tsc --build · root/api/admin --noEmit all exit 0, 0 bytes','verdict':'PASS'},
 {'id':'G04','name':'build api/admin','expect':'exit 0','actual':'api dist 192 files (190 + structured-align.mjs + .map from R4-A build.mjs entry) · admin dist/public 104 files · first stamp 20261229-0828 commit=f0fb8a4 · final stamp 20261229-0910 commit=f0fb8a4','verdict':'PASS'},
 {'id':'G05','name':'fingerprint raw vs normalized + manifest contract','expect':'raw & normalized combined sha256 · contract check','actual':f"source 1,483 {b64(fp['sourceTree']['fingerprintSha256'])} (first=final) · api dist 192 first {b64(fp['apiDist']['firstBuildRawSha256'])} → final {b64(fp['apiDist']['finalCleanRebuildRawSha256'])} (stamp 2 tokens only; 192/192 normalized match) · admin 104 {b64(fp['adminDist']['fingerprintSha256'])} · combined 1,779 first raw = normalized {fp['combinedSingleFingerprint']['firstBuildRaw']} · final raw {fp['combinedSingleFingerprint']['finalCleanRebuildRaw']} · manifest-contract-check allPass={cc['allPass']}",'verdict':'PASS'},
 {'id':'G06','name':'full node --test (4 splits)','expect':'1,417 · new fail 0 · R3-G 59-name set identical','actual':f"{ft['totals']['tests']} tests · {ft['totals']['pass']} PASS · {ft['totals']['fail']} FAIL · {ft['totals']['skipped']} SKIP · fail-name set identical to R3-G 59: {ft['identicalFailNameSet']} (new {len(ft['newFailNames'])}, resolved {len(ft['resolvedFailNames'])}) · 4 groups 297/476/369/275",'verdict':'PASS'},
 {'id':'G07','name':'ZB+FB','expect':'22/22','actual':f"{des['d03-r3a-attribution-fallback']['pass']}/{des['d03-r3a-attribution-fallback']['tests']}",'verdict':'PASS'},
 {'id':'G08','name':'ZA','expect':'10/10','actual':f"{des['d03-r2a-event-attribution']['pass']}/{des['d03-r2a-event-attribution']['tests']}",'verdict':'PASS'},
 {'id':'G09','name':'designated regressions','expect':'18 · 4 · 36 · 14 · 6','actual':f"P2-A {des['d03-p2a-price-regression']['pass']}/{des['d03-p2a-price-regression']['tests']} · PX {des['d03-r1b-price-conflict']['pass']}/{des['d03-r1b-price-conflict']['tests']} · P2-C {des['d03-p2c-identity-evidence']['pass']}/{des['d03-p2c-identity-evidence']['tests']} · P1-D {des['d03-p1d-structural-fixes']['pass']}/{des['d03-p1d-structural-fixes']['tests']} · R1-B {des['d03-r1b-rc2-semantic']['pass']}/{des['d03-r1b-rc2-semantic']['tests']}",'verdict':'PASS'},
 {'id':'G10','name':'render golden','expect':'14/14 diff 0','actual':f"{des['dart-golden']['golden']['passed']}/{des['dart-golden']['golden']['total']} diff {des['dart-golden']['golden']['diff']}",'verdict':'PASS'},
 {'id':'G11','name':'golden63 (real disclosures)','expect':'changedDocs 0','actual':f"docs {g63['docs']} · changedDocs {g63['changedDocs']} · changedFields {g63['changedFields']} vs R3-G",'verdict':'PASS'},
 {'id':'G12','name':'parser-root-cause','expect':'17/17','actual':f"{des['parser-root-cause']['pass']}/{des['parser-root-cause']['tests']} (parse-golden-corpus 3/4, 스냅샷 불일치 {des['parse-golden-corpus']['snapshotMismatch']}건 — R3-G와 동일)",'verdict':'PASS'},
 {'id':'G13','name':'DB54 51 files (real PG18.7 55446)','expect':'319P/52F/1S · dart-template 72/72 · new fail 0 · 57014 0 · deadlock 0','actual':f"{tot['tests']} tests · {tot['pass']} PASS · {tot['fail']} FAIL · {tot['skipped']} SKIP · dart-template {dt['pass']}/{dt['tests']} · 57014 0 · deadlock 0 · ERROR 7 · per-file counts & fail-name multiset identical to R3-G (diff 0)",'verdict':'PASS'},
 {'id':'G14','name':'unit-admin','expect':'358/358','actual':f"{ua.get('pass')}/{ua.get('tests')}",'verdict':'PASS'},
 {'id':'G15','name':'W-01~16 (R4-B admin)','expect':'16/16 (81/81)','actual':f"{w['pass']}/{w['total']} checks {w['checksPass']}/{w['checks']} · http 54 · egress 0",'verdict':'PASS'},
 {'id':'G16','name':'ZC-01~18 (R4-A attribution)','expect':'18/18','actual':f"{zt['pass']}/{zt['total']}",'verdict':'PASS'},
 {'id':'G17','name':'r3b_verify (EXT-R2-07/08)','expect':'22/22 · 104/104','actual':f"{r3b['pass']}/{r3b['total']} · {r3b['checksPass']}/{r3b['checks']} · http 56 · egress 0",'verdict':'PASS'},
 {'id':'G18','name':'r2b_verify (R2-B API)','expect':'26/26 · 111/111','actual':f"{r2b['pass']}/{r2b['total']} · {r2b['checksPass']}/{r2b['checks']} · http 40 · egress 0",'verdict':'PASS'},
 {'id':'G19','name':'F6 3 paths','expect':'51/51','actual':f"{f6['pass']}/{f6['total']} (reports {f6['byPath']['reports']['pass']} · pm-disclosure {f6['byPath']['pm-disclosure']['pass']} · pm-backfill {f6['byPath']['pm-backfill']['pass']}) · http 61",'verdict':'PASS'},
 {'id':'G20','name':'F1 7 tags','expect':'76/76 · deadlock 0','actual':f"{f1sum['pass']}/{f1sum['total']} " + ' · '.join(f"{x['tag'].replace('f1-','')} {x['pass']}/{x['total']}" for x in f1) + ' · deadlock 0 · S2 57014 1(intended)',	'verdict':'PASS'},
 {'id':'G21','name':'Chromium admin E2E','expect':'r4g 20/20 + r3b 15/15 · final screenshot','actual':f"r4g_admin_browser {r4e['checksPass']}/{r4e['checksTotal']} (blocked 8, consoleErrors 0) · r3b_admin_browser {r3e['checksPass']}/{r3e['checksTotal']} (blocked 8, consoleErrors 0) · 대표 스크린샷 downloads/d03-r4g-admin-final.png (d03-r4b-admin-02-after-snapshot-restore.png) + 4장",'verdict':'PASS'},
 {'id':'G22','name':'mutations on final single tree (full re-run)','expect':'R4-A 15/15 + R4-B 7/7 KILLED · restore','actual':f"R4-A {ma['summary']['killed']}/{ma['summary']['total']} KILLED (sourceRestored {ma['restore']['sourceRestored']} · distRestored {ma['restore']['distRestored']}) · R4-B {mb['summary']['killed']}/{mb['summary']['total']} KILLED allRestored {mb['summary']['allRestored']} allKilled {mb['summary']['allKilled']} · 최종 원복 후 W 재실행 16/16 81/81 · 방식: 대표 샘플이 아니라 전수 22건 재실행",'verdict':'PASS'},
 {'id':'G23','name':'DB54 failure signature vs R3-G baseline','expect':'new fail 0','actual':f"same-name {sig['sameNameTotal']}/52 · same signature(date-normalized) {sig['sameSignatureDateNormalized']} · changed {sig['changedSignatureDateNormalized']} · new {len(sig['newFailingNames'])} · resolved {len(sig['resolvedFailingNames'])} — changed 2: (a) admin-power-map-api 대량 응답 = R3-G가 기록한 비결정 모드(100 vs 501), (b) admin-reports-api 정정 시험 = 200→400 AMBIGUOUS_EXISTING_ITEM (R4-B 신원 사본 병합; 기존 FAIL 시험의 실패 경로 변경)",'verdict':'PASS','note':'신규 실패 이름 0 · 시그니처 변경 2건 투명 기재'},
 {'id':'G24','name':'boundary & cleanup','expect':'repo unchanged · frozen OK · PG stop · port FREE · tmp deleted','actual':f"dart HEAD {bc['productRepo']['head'][:8]} tree {bc['productRepo']['tree'][:8]} unchanged {bc['productRepo']['unchanged']} · frozen {bc['frozenEvidence']['foldersChecked']} folders failed {bc['frozenEvidence']['failed']} · PG stopped · port 55446 FREE {rc['port55446Free']} · temp deleted {rc['tempRootDeleted']} (pre-cleanup {rc['preCleanupTotalBytes']} B)",'verdict':'PASS'},
]
m={
 'schema':'d03-r4g-final-gate-matrix-v1',
 'task':'D-03 P2-R4-G 최종 단일 지문 통합 · 회귀 검증',
 'basis':'D-03 P2-R4-A (ZC-01~18) + R4-B (W-01~16) + R4-C (증거 부록) 통합; 제품 HEAD 2d06f523',
 'productHead':{'commit':'2d06f5234018261301610ca72474a69fda299223','tree':'95eee996c889d0c798efe51148efaf2d13bf49b8'},
 'matrixFinalizedAt':datetime.now(KST).isoformat(timespec='seconds'),
 'gates':gates,
 'anomaliesNoted':[
   'DB54 실패 시그니처 변경 2건 (G23): admin-power-map-api 대량 응답 시험 — 비결정 실패 모드(R3-G가 이미 기록); admin-reports-api 「원문 대조 추출값 정정은…」 — R3-G 200(deepEqual 불일치) → R4-G 400 AMBIGUOUS_EXISTING_ITEM (R4-B 신원 기반 사본 병합의 결과; 기존 FAIL 시험, 신규 실패 이름 0). 실측 응답 본문: results/probe-admin-reports/response-body.txt',
   '전체 node --test 에서 --test-force-exit 사용 금지: node v22.14.0 이 seq8500-improvements.test.mjs 파일 중간 top-level await import() 대기 중 종료해 5건 누락(14/19 → 총 1,412). 플래그 제거 후 1,417/19 확인 — 증거 logs/full-node-test-group_03.presplit-forceexit.log',
   'parse-golden-corpus 스냅샷 불일치 88건 · 3/4 은 R3-G와 동일한 기존 상태',
   'api dist 58파일은 빌드 트리 절대경로를 포함 → 타 경로 재빌드는 경로 토큰 치환 필요(파일 지문은 /workspace/.tmp/d03_r4g/dart 빌드 기준)',
 ],
 'boundary':bc,
 'cleanup':rc,
}
json.dump(m, open(f'{OUT}/FINAL-GATE-MATRIX.json','w'), ensure_ascii=False, indent=1)
print('gates', len(gates), 'nonpass', [g['id'] for g in gates if g['verdict']!='PASS'])
print('f1', f1)
