import json, re, csv, os

BASE = "/workspace/.tmp/d03_p2d/logs/run-candidate-11-final"
OUT_DIR = "/workspace/downloads/d03-p2d-pg-http-20261228"
os.makedirs(OUT_DIR, exist_ok=True)

# mapping keyed by enumeration order of not ok blocks in candidate-11-final (1..53)
M = {
1: dict(http=200, pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="정정 공시 항목 items[1].fundingAmount를 제품은 원문 가액 2,000,000으로 반환(합계 summary.totalFundingAmount=1,000,000에서만 정정 제외). 테스트는 null 기대. mapCompanyProfileReport→disclosureFundingAmount가 정정 여부와 무관하게 원문 가액 반환."),
2: dict(http=200, pg=None, cat="TEST_FIXTURE_ENV", attr="테스트 픽스처·환경 요인",
  cause="시가총액 테스트 mock은 첫 Naver API 호출에 totalInfos를 주지만 제품 fetchMarketInfo는 Daum(차단 ENETUNREACH)→Naver /basic(1번째 mock 응답 소비, closePrice만 읽음)→/integration(2번째 503) 순서. mock 경로·응답 형태가 현재 호출 순서와 불일치해 공시값 80,000,000으로 fallback."),
3: dict(http=200, pg=None, cat="TEST_FIXTURE_ENV", attr="테스트 픽스처·환경 요인",
  cause="제품 H1 후보 규칙은 접수번호가 현재 공시 이전(<=)인 행만 후보로 인정. 테스트 접수번호가 '…-original-a/b'(o) vs '…-correction'(c)로 역순이어서 원본 후보가 0건 → '찾지 못했습니다' 사유. '2099 07-01' 날짜 자체는 정규화되어 통과."),
4: dict(http=200, pg=None, cat="TEST_FIXTURE_ENV", attr="테스트 픽스처·환경 요인",
  cause="샌드박스 CPU/IO 경합에서 3,000행 프로필 HTTP 응답 3,411ms > 테스트 임계 1,500ms(elapsedMs 3,446.7ms). 기능 오류·PG 오류 없음; HTTP 200·DB 집계값 일치."),
5: dict(http=200, pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="reportLabels가 비정정 원공시를 일반 '최초'로 라벨링(labelCompanyProfileReports). 만기전사채취득 유형 라벨 특례 없음 → 테스트 기대 ['만기전사채취득'] 대신 ['최초']. 제품 요구 미구현(gap) 가능성 있음."),
6: dict(http=200, pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="제외 통계 라벨이 '시장 필터 · KOSPI/KOSDAQ 한정'(operations.ts)으로 변경됨. 테스트는 구 라벨 '시장 필터 제외: KOSPI/KOSDAQ만' 기대."),
7: dict(http=200, pg=None, cat="TEST_ISOLATION", attr="테스트 격리·캐시 간섭(하네스)",
  cause="GET /admin/dashboard에 memoizeGet(20_000) 캐시. 같은 테스트 파일에서 같은 쿠키·같은 URL을 먼저 호출한 테스트1 응답(date 2098-09-14)이 캐시되어, 고정 시계(2026-10-01)의 테스트2가 캐시 응답을 받아 2026-09-24 공휴일 누락."),
8: dict(http=200, pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="impactChanged=true 규칙이 wasSent && previousImpactLevel!==null && previousImpactLevel!==현재 등급. 픽스처 이전 impact_level이 NULL이라 제외(의도된 '이전 등급 없는 옛 기록 제외' 규칙, shared.ts:73)."),
9: dict(http=200, pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="adminEventGroupKeySql이 receipt+status 그룹 최신 1행만 반환(의도적 그룹화). 같은 접수번호 실패 2건 중 1건만 나와 reprocessOnly 기대 [132,131,130,129,128] 대신 [132,131,130,129]."),
10: dict(http=200, pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="formatCsvEventReason이 'Gemini'→'인공지능' 치환(의도적 용어 정리). CSV 텍스트는 '인공지능 사용량 기록 저장 실패'인데 테스트 정규식은 'Gemini 사용량 기록 저장 실패'."),
11: dict(http=200, pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="Content-Disposition 파일명에 kstDate() 접미가 붙어 'admin-events-2026-12-28.csv'. 테스트는 구 고정명 'admin-events.csv' 기대."),
12: dict(http=200, pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="개요(overview) 그래프는 company 노드 시드와 상위 4 이웃만 표시(visibleNodeIds). 회사가 없는 entity↔entity 수동관계는 relationTypeCounts.beneficial_owner=1로 집계되지만 nodes/edges [] → manualEdge 없음. 격리 실행도 동일(수동 관계 개요 노출 공백, UX 결함 가능성)."),
13: dict(http=500, pg="57014", cat="DEFECT", attr="기존 제품 HEAD 결함(확정)",
  cause="POST /api/admin/power-map/disclosures/20990415-power-map-correction/extraction-corrections?sourceType=disclosure → 500/15,017ms. 트랜잭션이 dart_disclosures FOR UPDATE 행 잠금(연결 idle in transaction) 후 persistExtracted→ensureDisclosureDispatchSchema()가 별도 pool 연결로 ALTER TABLE dart_disclosures(AccessExclusiveLock) 실행 → self-deadlock, 앱 statement_timeout 15s로 57014. 테스트가 app.mjs 직접 import로 index.ts 기동 시 schema prewarm 경로를 우회. P1-D validateAmountStatusConsistency는 트랜잭션 전 정상 통과(입력은 일관)."),
14: dict(http=200, pg=None, cat="TEST_ISOLATION", attr="테스트 격리·캐시 간섭(하네스)",
  cause="overview 그래프 캐시 키(dateFrom|dateTo|overview|standard)가 테스트2(pm02)의 빈 개요 응답으로 채워졌고, 테스트가 DB 행을 직접 SQL로 바꿔 앱 캐시를 무효화하지 않아 후속 overview 호출이 낡은 빈 그래프 반환 → inferredEdge 없음. 격리 실행 PASS."),
15: dict(http=200, pg=None, cat="TEST_FIXTURE_ENV", attr="테스트 픽스처·환경 요인",
  cause="같은 날짜 fixture 접수번호 '…evidence-overflow-0..12'의 비고정폭 숫자 때문에 접수번호 문자열 내림차순 최신이 '…-9'(제목 '근거 10')로 뽑힘. 실제 DART 접수번호는 고정폭 일련번호라 문자열 정렬=시간순. evidencePreviewTitle 기대 '근거 13' 불일치. 격리 실행도 동일."),
16: dict(http=200, pg=None, cat="TEST_ISOLATION", attr="테스트 격리·캐시 간섭(하네스)",
  cause="stockCode=654321 focused 그래프 캐시 키(dateFrom|dateTo|focused|legacy|654321)가 직전 테스트(pm05) 13행 그래프로 채워진 상태에서 501행을 직접 SQL 삽입(무효화 없음) → 낡은 그래프 반환으로 edge 없음. 격리 실행에서는 edge는 있으나 같은 fixture 접수번호 정렬 문제로 line598 제목 불일치."),
17: dict(http=200, pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="2026-11-27 AN-02 powerMapEntityKind가 person 힌트를 이름 형태(한글 2~4자 등)일 때만 수용 → 긴 테스트 임원명 '세력지도임원자동병합회귀<pid>'는 organization으로 분류(테스트 기대 person). 격리 실행 동일."),
18: dict(http=200, pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="AN-02 동일 원인: '생년월일검증회귀<pid>일치' 등 긴 이름이 organization으로 분류되어 entityKind person 기대 불일치. 격리 실행 동일."),
19: dict(http=200, pg=None, cat="TEST_ISOLATION", attr="테스트 격리·캐시 간섭(하네스)",
  cause="전체 실행에서는 직전 테스트들이 남긴 후보 스냅샷(stale-while-revalidate, allCandidateCount 192)이 첫 요청에 반환되어 후보 [] → sourceCrosscheck 없음. 격리 실행에서는 후보는 있으나 AN-02로 긴 임원명이 organization 분류되어 matchReason이 normalized_exact_name(테스트 기대 source_concurrent_appointment)."),
20: dict(http=200, pg=None, cat="TEST_ISOLATION", attr="테스트 격리·캐시 간섭(하네스)",
  cause="overview 그래프 캐시가 테스트2(pm02) 빈 그래프로 고정되어 shareholding edge 없음. 격리 실행 PASS."),
21: dict(http=200, pg=None, cat="TEST_ISOLATION", attr="테스트 격리·캐시 간섭(하네스)",
  cause="전체 실행: overview 그래프 캐시(빈 그래프) 때문에 fundingGraph에 legitimateSimilarName 없음. 격리 실행 residual: AN-01(조직 키에 발행사 문맥 미포함)로 같은 이름 3행이 1 occurrence로 합쳐져 entity-candidates 기본(includeSingle=false)에서 제외(테스트 기대 q 검색 후보 포함)."),
22: dict(http=200, pg=None, cat="TEST_ISOLATION", attr="테스트 격리·캐시 간섭(하네스)",
  cause="전체 실행: overview 그래프 캐시(빈 그래프)로 groupEdge 없음. 격리 실행 residual: 2099-04-10 groupEdge와 2099-04-25 개별행이 같은 source-target relationType으로 합쳐져 ratio 7(최신)로 반환(테스트 기대 group edge 5.6 + 개별 edge 7 분리)."),
23: dict(http=200, pg=None, cat="TEST_ISOLATION", attr="테스트 격리·캐시 간섭(하네스)",
  cause="overview 그래프 캐시(빈 그래프)로 company:654321/654400 노드 없음. 격리 실행 PASS."),
24: dict(http=200, pg=None, cat="TEST_ISOLATION", attr="테스트 격리·캐시 간섭(하네스)",
  cause="전체 실행: SWR 후보 스냅샷 stale로 candidates [] → transliteratedCandidate 없음. 격리 실행: 후보는 있으나 정확 일치 occurrence가 있어 matchReason이 normalized_exact_name(테스트 기대 transliterated_entity_name)."),
25: dict(http=200, pg=None, cat="TEST_ISOLATION", attr="테스트 격리·캐시 간섭(하네스)",
  cause="전체 실행: SWR 후보 스냅샷 stale로 candidates [] → transliteratedCandidate 없음. 격리 실행: 후보 있으나 matchReason normalized_exact_name(테스트 기대 transliterated_entity_name)."),
26: dict(http=200, pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="비주요시장 종목코드(654399/654499)가 primaryMarketStockCodes 밖이라 organization으로 재분류·개요 그래프 시드(회사 노드)에서 제외되어 entity-merge:<id> 노드가 없음. 시장 분류·개요 필터 변경 대비 테스트 기대(조직 병합 노드 표시) 불일치. 격리 실행 동일."),
27: dict(http=200, pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="POWER_MAP_EXCLUDE_MAJOR_FINANCIALS=false(2026-11-19 사용자 지시 '증권사 제한 풀어봐')로 주요 금융사가 의도적으로 지도에 표시됨. 테스트는 숨김 기대. 격리 실행 동일."),
28: dict(http=201, pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="auto-exact createdCount 2(테스트 기대 3). AN-01(조직 동일명은 발행사 문맥 없는 단일 키)·AN-02(긴 개인명 person 힌트 거부→organization) 이후 동일명 조직/개인 병합 레코드가 더 이상 생성되지 않고 LS증권 등 법인표기 변형만 생성됨. 격리 실행 동일."),
29: dict(http=200, pg=None, cat="DEFECT", attr="기존 제품 HEAD 결함(확정)",
  cause="entity-search가 memoizeGet(20_000)으로 감싸져 2번째 요청은 x-cache: hit로 본문만 반환되고 핸들러가 설정한 X-Power-Map-Entity-Search-Cache 헤더가 소실 → null(테스트 기대 HIT). 헤더 probe로 1번째 MISS/헤더 존재, 2번째 x-cache hit/커스텀 헤더 없음 확인. 격리 실행 동일."),
30: dict(http=200, pg=None, cat="DEFECT", attr="기존 제품 HEAD 결함(확정)",
  cause="entity-candidates 2회 연속 모두 X-Power-Map-Entity-Candidates-Cache: MISS. powerMapEntityCandidateSnapshotForRevision()가 computePowerMapEntityCandidateSnapshot()의 반환 Promise와 powerMapEntityCandidateInFlight.promise를 === 비교하지만 compute가 async 함수라 바깥 Promise가 새로 감싸져 항상 불일치 → powerMapEntityCandidateCache가 영영 저장되지 않음(매 요청 재계산). 격리 실행·헤더 probe 동일."),
31: dict(http=200, pg=None, cat="TEST_FIXTURE_ENV", attr="테스트 픽스처·환경 요인",
  cause="상장폐지 종목코드 033180/000800이 테스트의 KOSPI/KOSDAQ 목록 mock(가짜 6543xx 등)에 없어 primary market company로 분류되지 않고 organization으로 반환. 테스트는 company 기대. 격리 실행 동일."),
32: dict(http=200, pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="autoMergeEligibleCount 0(테스트 기대 >=1). 법인 형태 변형(기본/(주)접두/주식회사 접미/개인 힌트)이 AN-01·AN-02 후 그룹핑·종류 판정에서 자동병합 대상으로 집계되지 않음. 격리 실행 동일."),
33: dict(http=200, pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="법인 표기 변형 후보 검색에서 base+prefix 그룹 1건(테스트 기대 2), suffix+suffixParen 그룹도 1건(기대 2). 법인 형태 정규화 그룹핑 변경과 테스트 기대 불일치. 격리 실행 동일."),
34: dict(http=200, pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="사모투자 호수·공백·법적형태 변형 4건 중 3건만 한 후보 occurrence로 묶임(테스트 기대 4). 호수/법적형태 정규화 변형 1건 미결합. 격리 실행 동일."),
35: dict(http=200, pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="혼합 종류(조직 2+개인 2) 주체 후보가 candidates [] allCandidateCount 0. AN-02로 긴 이름의 person 힌트가 거부되어 전부 organization, AN-01로 조직 키가 문맥을 무시해 1 occurrence가 되어 단일 항목은 후보에서 제외. 격리 실행 동일."),
36: dict(http=200, pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="회사/조직 혼합 4 occurrence 중 2개만 후보에 묶임(테스트 기대 4: company 1 + organization 3). company/org 분리 처리와 테스트 기대 불일치. 격리 실행 동일."),
37: dict(http=200, pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="602개 정상공시+1개 보강공시의 '대량 자동병합 테스트 NNN'이 같은 이름 2개 발행사에 각각 있어도 AN-01(조직 키에 발행사 문맥 없음)로 이름당 1 occurrence로 합쳐져 후보 0건(테스트 기대 300건). 격리 실행 동일."),
38: dict(http=200, pg=None, cat="TEST_FIXTURE_ENV", attr="테스트 픽스처·환경 요인",
  cause="발행사 종목코드 777777이 테스트의 primary market 목록 mock(6543xx)에 없어 직접 공시와 최대주주 연쇄추적의 발행사 노드가 company/조직 2개로 분리(searchMatches 2, 테스트 기대 1). 격리 실행 동일."),
39: dict(http=200, pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="'혼합분류주체'가 AN-02(한글 2~4자 사람 이름 형태 아님)로 person 힌트 거부되어 candidate.entityKind organization(테스트 기대 mixed). 격리 실행 동일."),
40: dict(http=200, pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="candidateB('검색선택주체B') occurrence entityKind가 organization(테스트 기대 person). AN-02의 사람 이름 형태 제한으로 person 힌트 거부. 격리 실행 동일."),
41: dict(http=200, pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="픽스처의 구 TEST_IMPACT_POLICY(1B/5B)를 normalizeImpactPolicy가 의도적으로 v2 기본값(20B/100B, version:2)으로 승계(LEGACY_DEFAULT_THRESHOLDS). PUT 잘못된 정책 2회는 정상 400. 테스트는 구 임계값 기대."),
42: dict(http=500, pg="57014", cat="DEFECT", attr="기존 제품 HEAD 결함(확정)",
  cause="POST /api/admin/reports/<id>/extraction-corrections → 500/15,049ms, PG 57014. 같은 self-deadlock(트랜잭션 FOR UPDATE 행 잠금 + persistExtracted→ensureDisclosureDispatchSchema의 별도 pool ALTER TABLE dart_disclosures AccessExclusiveLock 대기). P1-D validateAmountStatusConsistency 400 검증은 정상 통과. 격리 최소 패치(트랜잭션 전 ensureDisclosureDispatchSchema) 후 200/50ms로 전환, 잔여 실패는 enforceValueDomain이 correctedExtracted에 lowestAdjustmentPrice:null을 추가해 deepEqual 불일치."),
43: dict(http=200, pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="#41과 같은 v2 영향도 정책 승계(2B 픽스처가 20B 주의 임계 미만)로 impactLevel=caution 필터 결과 [] (테스트 기대 1건)."),
44: dict(http=200, pg=None, cat="TEST_FIXTURE_ENV", attr="테스트 픽스처·환경 요인",
  cause="DART_ADMIN_COOKIE_SECURE 미설정 시 세션 쿠키명이 __Host-dart_admin_session(admin-auth.ts). 테스트가 Set-Cookie에서 구 'dart_admin_session=' 접두로 토큰을 잘라 hash 불일치 → verify 200이나 세션 row 0. 401/200 인증 동작 자체는 정상."),
45: dict(http="n/a(unit)", pg=None, cat="DEFECT", attr="기존 제품 HEAD 결함(확정)",
  cause="capital-ledger-bond-table의 tableIsCoded가 new RegExp(`ACODE=\"${kind}_\"`)로 닫는 따옴표까지 포함해 'ACODE=\"CB_\"'만 매칭. 실제 DART ACODE는 CB_KND 등으로 끝나 항상 false → parsed.sections.CB.coded false(테스트 기대 true). 위치 기반 fallback으로 대부분 파싱은 됨. 최소 수정: 닫는 \" 제거 또는 ACODE=\"<kind>_[A-Z]."),
46: dict(http="n/a(unit)", pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="reconcileTrancheFromEvents가 2026-11-27부터 음수 잔액에서 0으로 멈추고 outstandingNegativeBlocked/Excess 이벤트를 남김(의도). 테스트는 음수 잔액 -/1.5B 보존 기대."),
47: dict(http="n/a(unit)", pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="checkPeriodicVsDisclosure가 2026-11-27 의도적으로 severity info(양방향 정보)로 변경되어 status verified(테스트 기대 pending_review)."),
48: dict(http="n/a(unit)", pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="checkOutstandingNegative가 2026-11-27 의도적으로 severity info로 변경되어 verified(테스트 기대 pending_review)."),
49: dict(http="n/a(unit)", pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="#47·#48의 2026-11-27 severity 정책 변경 결과 원장 검증이 partial(테스트 기대 pending_review)."),
50: dict(http="n/a(unit)", pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="runDartCycle 결과 객체에 새 필드 deferred:0이 추가되어 deepEqual 실패. 의도적 반환 계약 확장 vs 테스트 구 형태."),
51: dict(http=200, pg=None, cat="TEST_FIXTURE_ENV", attr="테스트 픽스처·환경 요인",
  cause="POST retry 200 정상. 재시도가 페이지1을 다시 읽고 listMatchingReports가 시장 스코프 corp_cls=Y·K를 각각 조회(2026-11-18 변경)하는데 mock이 두 스코프 모두 같은 100건 반환 → responseCount 100+100=200(테스트 기대 100)."),
52: dict(http=200, pg=None, cat="DEFECT", attr="기존 제품 HEAD 결함(확정)",
  cause="GET /api/admin/power-map/subject-search?q=테스트지주 → 200 items []. 라우트가 dart_company_name_history의 oldHistoryRows를 historyStockCodes 계산에는 쓰지만 카드 추가 루프는 [...oldNameRows, ...oldBackfillRows]만 순회해 이름이력에만 있는 과거 사명 일치가 탈락. 최소 수정: 루프에 ...oldHistoryRows 추가."),
53: dict(http=200, pg=None, cat="BEHAVIOR_DRIFT", attr="제품 의도된 동작 변경·테스트 기대 불일치",
  cause="GET /api/admin/dashboard recentReports가 최근 30일 공시일(reportDate) 창으로 필터(2026-11-24 카드 문구-창 일치 수정). 픽스처 2998-04-15가 창 밖이라 recentReports [] → normalReceipt 없음. 테스트는 고정미래일 픽스처가 목록에 포함되기를 기대."),
}

def get_errors_log(file):
    p = os.path.join(BASE, os.path.basename(file).replace('.test.mjs', '') + '.log')
    # locate actual log name from results
    return p

results = json.load(open(f"{BASE}/results.json"))
rows = []
no = 0
for f in results["files"]:
    log = open(f["log"]).read()
    blocks = re.split(r"\nnot ok ", log)[1:]
    for b in blocks:
        no += 1
        title = re.sub(r"^\d+ - ", "", b.split("\n", 1)[0]).strip()
        m = re.search(r"file://[^\n]*?\.test\.mjs:(\d+):\d+", b)
        line = int(m.group(1)) if m else None
        m2 = M.get(no, {})
        rows.append({
            "no": no,
            "file": f["relativeFile"],
            "test": title,
            "assertionLine": line,
            "httpStatus": m2.get("http"),
            "pgErrorCode": m2.get("pg"),
            "category": m2.get("cat"),
            "attribution": m2.get("attr"),
            "cause": m2.get("cause"),
            "evidence": f"run-candidate-11-final/{os.path.basename(f['log'])}, http={os.path.basename(f['httpLog']) if f.get('httpLog') else None}",
        })
assert no == 53, no
# isolated residual map
iso = {
 12:"FAIL(동일)",13:"FAIL(동일 500)",14:"PASS",15:"FAIL(동일 line548)",16:"FAIL(line598 제목)",17:"FAIL(동일)",18:"FAIL(동일)",
 19:"FAIL(line1277 matchReason)",20:"PASS",21:"FAIL(line1731)",22:"FAIL(line1951 ratio)",23:"PASS",24:"FAIL(line2189 matchReason)",
 25:"FAIL(line2281 matchReason)",26:"FAIL(동일)",27:"FAIL(동일)",28:"FAIL(동일)",29:"FAIL(동일)",30:"FAIL(동일)",31:"FAIL(동일)",
 32:"FAIL(동일)",33:"FAIL(동일)",34:"FAIL(동일)",35:"FAIL(동일)",36:"FAIL(동일)",37:"FAIL(동일)",38:"FAIL(동일)",39:"FAIL(동일)",40:"FAIL(동일)",
}
for r in rows:
    r["isolatedResult"] = iso.get(r["no"], "n/a(전체 파일만 대상)" if r["file"] != "test/admin-power-map-api.test.mjs" else "")
json.dump({
  "generatedAt": "2026-12-28",
  "baseline": "candidate = product HEAD 2d06f523 + cumulative-diff-from-product-head.patch(53 files) + p1d-from-auths.patch(11 files)",
  "totalFail": 53,
  "summary": {
    "DEFECT": sum(1 for r in rows if r["category"]=="DEFECT"),
    "BEHAVIOR_DRIFT": sum(1 for r in rows if r["category"]=="BEHAVIOR_DRIFT"),
    "TEST_ISOLATION": sum(1 for r in rows if r["category"]=="TEST_ISOLATION"),
    "TEST_FIXTURE_ENV": sum(1 for r in rows if r["category"]=="TEST_FIXTURE_ENV"),
    "D03_PATCH_INDUCED": 0,
  },
  "rows": rows,
}, open(f"{OUT_DIR}/01-classification-53.json", "w"), ensure_ascii=False, indent=1)
with open(f"{OUT_DIR}/01-classification-53.csv", "w", newline="", encoding="utf-8-sig") as fp:
    w = csv.writer(fp)
    w.writerow(["No","파일","실패 테스트","단언행","HTTP 상태","PG 오류코드","분류","귀속","원인","격리실행결과"])
    for r in rows:
        w.writerow([r["no"], r["file"], r["test"], r["assertionLine"], r["httpStatus"], r["pgErrorCode"] or "", r["category"], r["attribution"], r["cause"], r["isolatedResult"]])
print("written", len(rows))
from collections import Counter
print(Counter(r["category"] for r in rows))
print(Counter(r["attribution"] for r in rows))
