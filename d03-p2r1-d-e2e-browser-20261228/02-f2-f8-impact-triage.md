# 🧭 D-03 P2-R1-D — `F2~F5 · F7~F8` 읽기 전용 영향도 분류표

- 작성: 2026-12-28 (Asia/Seoul)
- 성격: **읽기 전용 영향도 판정**. 이번 R1D 라운드에서 `F2~F5 · F7~F8` **코드 수정은 수행하지 않았다**(브리프 고정 경계).
- 기준 트리: `/workspace/.tmp/d03_r1d/dart` = 제품 HEAD `2d06f523` + P2G 통합(`77f803c`) + R1A F6(`b705f4d`) + FIND-07 A안(`4526c61`).
- 무변경 근거: `r1d-from-p2g.patch`(6파일) hunk는 `routes/admin/power-map.ts`(import 1 + `extraction-corrections` 라우트 내부), `routes/admin/reports.ts`(정정 라우트), `routes/admin/shared.ts`(`prepareCorrection`), 관리자 화면 3파일뿐이다. `capital-ledger-bond-table.ts` · `company-profile.ts` · `lib/response-cache.ts` 는 패치에 없다. `power-map.ts`의 F2/F3/F5/F7 코드 블록(2454~2578, 3060, 2695, 1746~1809)은 R1D 패치 hunk(4157~4254) 밖이다.
- 각 항목은 P2-D 보고(`downloads/d03-p2d-pg-http-20261228/00-P2D-REAL-PG18-HTTP-VERIFICATION-REPORT.md` §6)의 재현 결과를 전제로, R1D 트리 코드를 직접 읽어 영향 축을 판정했다.

## 0. 판정 기준

| 축 | 정의 |
|---|---|
| **금융정보 지속성** | DB에 저장되는 금융 수치·추출값·원장(`dart_disclosures.extracted`, `dart_power_map_*`, `company_*` 원장 등)의 생성·변경·보존에 미치는 영향 |
| **신원** | 주체(회사·개인) 식별·병합·검색 결과의 정확성·완전성에 미치는 영향 |
| **업무 의미** | 관리자·운영자의 해석·판단(공시 금액 해석, 세력지도 관계, 화면 라벨)에 생기는 왜곡·누락 |

등급: **없음** / **낮음** / **중간** / **높음**(잠재 위험 포함, 괄호로 성격 명시).

## 1. 요약 매트릭스

| ID | P2-D 심각도 | 위치(R1D 트리) | 한 줄 현상 | 금융정보 지속성 | 신원 | 업무 의미 | 종합 | 수정 |
|---|---|---|---|---|---|---|---|---|
| **F2** | 높음(성능) | `routes/admin/power-map.ts:2454,2507,2559-2570` | 비동기 래핑 때문에 `powerMapEntityCandidateCache` 영구 미저장 → 후보 스냅샷 캐시·워밍업 무효(매 revision 재계산) | **없음**(메모리 캐시만; DB 저장값·원장 무변경) | **없음**(후보 계산 입력·알고리즘 동일, 결과 동일) | **중간**(응답 지연·부하/메모리 위험, `X-…-Cache` 항상 MISS) | 성능 결함 | 보류(설계만) |
| **F3** | 중간 | `routes/admin/power-map.ts:2891-2947,3060` | `subject-search` 카드 루프가 `oldNameRows·oldBackfillRows`만 순회하고 `oldHistoryRows` 누락 → 이름 이력에만 있는 과거 사명 검색 시 `items: []` | **없음**(조회 전용) | **중간**(과거 사명으로 주체를 찾지 못함 — 검색 완전성 결함, 병합·저장 데이터는 불변) | **중간**(개명 기업 추적 누락, `historyStockCodes`에는 포함되어 후속 처리와 불일치) | 기능·검색 결함 | 보류(설계만) |
| **F4** | 중간 | `dart-bot/capital-ledger-bond-table.ts:589-611` | `new RegExp(\`ACODE="${kind}_"\`)`가 닫는 따옴표까지 포함해 `ACODE="CB_"`만 매칭 → 실제 `ACODE="CB_KND"` 등과 불일치, `tableIsCoded` 항상 false | **중간(잠재)** — 코드 표가 위치 기반 fallback으로 파싱됨. 헤더 라벨이 없는 코드 표는 `isOutstandingBondTable(rows,false)`에서 누락될 수 있어 미상환 사채·권면/잔액 파싱 결과에 의존 | **없음** | **중간**(`parsed.sections.CB.coded=false`, 표 인식·해석 경로 변경; 테스트 기대 불일치) | 파서 정합성 결함 | 보류(설계만) |
| **F5** | 낮음(계측) | `routes/admin/power-map.ts:2695` + `lib/response-cache.ts:73-95` | `memoizeGet(20_000)` 캐시 히트가 상태·본문만 반환해 핸들러가 설정한 `X-Power-Map-Entity-Search-Cache` 헤더 소실 | **없음** | **없음**(같은 본문 반환) | **낮음**(계측·진단 헤더만 누락, `x-cache: hit`로 대체 가능) | 계측 결함 | 보류(설계만) |
| **F7** | 중간(UX) | `routes/admin/power-map.ts:1570-1572,1746-1809` | 개요 그래프가 company 시드 + 상위 4 이웃 + 지배체인 엣지만 표시 → 회사 무관 entity↔entity 수동관계는 `relationTypeCounts`에 집계되지만 `nodes`/`edges`에 없음 | **없음**(그래프 응답 필터만; 저장 데이터 무변경) | **중간(표시)** — 수동관계가 지도에서 보이지 않아 주체 간 관계(신원 연결)를 놓칠 수 있음(저장·병합은 정상) | **중간**(관계 1건이 있는데 지도는 빈 화면으로 보여 "관계 없음" 오해) | 표시·UX 결함 | 보류(설계만) |
| **F8** | 낮음 | `routes/company-profile.ts:531-565` | `labelCompanyProfileReports`가 비정정 원공시를 `최초`/`원공시 N`으로만 라벨링 → `만기전사채취득` 등 유형 라벨 특례 없음 | **없음**(표시 라벨만) | **없음** | **낮음**(기업 프로필 공시 목록에서 만기전사채취득이 '최초'로 표기 — 유형 오해 가능, 금액·수치 무변경) | 표시 라벨 결함 | 보류(설계만) |

## 2. 항목별 상세 근거

### F2 — 후보 스냅샷 캐시 영구 미저장 (성능)

- **코드 근거 (R1D 트리)**
  - `routes/admin/power-map.ts:2454` `async function computePowerMapEntityCandidateSnapshot(...)`: 내부에서 만든 `calculation`(withPowerMapHeavyLock Promise)을 반환하지만, `async` 함수라 **바깥 Promise가 새로 래핑**된다.
  - `:2507` `powerMapEntityCandidateInFlight = { revision: inputs.revision, promise: calculation };` — 여기 `calculation`은 **안쪽** Promise.
  - `:2559` `calculation = computePowerMapEntityCandidateSnapshot(inputs);` — 호출부가 받는 것은 **바깥** Promise.
  - `:2563` `if (powerMapEntityCandidateInFlight?.promise === calculation)` — 항상 불일치 → `powerMapEntityCandidateCache` 저장 안 됨(`:2564-2568`). `catch` 쪽 `:2567` 동일.
- **영향 판정**
  - 금융정보 지속성: **없음** — 메모리 캐시 변수만의 문제. `extracted`·세력지도·원장 어느 쓰기도 이 블록을 지나지 않는다.
  - 신원: **없음** — 스냅샷 입력(`loadPowerMapEntityCandidateRevisionInputs`, `:2408-2451`)과 계산(`compute…`)은 동일하며, revision(최신 공시·병합·제외·종류 오버라이드)에 따라 동일한 결과를 재계산한다. 같은 revision의 동시 요청은 `inFlight.promise`로 합쳐질 수 있어 **잘못된 병합 결과**를 만들지는 않는다.
  - 업무 의미: **중간** — ① 워밍업(`warmPowerMapEntityCandidateSnapshot`)이 캐시를 채우지 못해 첫 `entity-candidates` 진입이 전체 스캔을 기다림, ② `X-Power-Map-Entity-Candidates-Cache`가 항상 MISS(계측·캐시 TTL 무력), ③ 운영 규모에서 반복 재계산 부하·메모리 위험. 관리자 판단에 쓰이는 값 자체는 같다.
- **수정 방향(미적용, 설계만)**: `computePowerMapEntityCandidateSnapshot`의 `async` 제거(내부 Promise 그대로 반환) 또는 저장 조건을 `await calculation` 뒤 참조 비교에서 `inFlight.revision === inputs.revision` 등으로 교정.

### F3 — `subject-search` 과거 사명 누락 (신원 검색)

- **코드 근거 (R1D 트리)**
  - `routes/admin/power-map.ts:2891` `const [oldNameRows, oldBackfillRows, oldHistoryRows] = await Promise.all([...])`
  - `:2910-2913` `historyStockCodes`에는 `oldHistoryRows.map(row => row.stockCode…)`가 **포함**되어 관련 공시·이력 조회(`:2923-2947`)는 이뤄진다.
  - `:3060` `for (const row of [...oldNameRows, ...oldBackfillRows]) {` — **카드 추가 루프에서 `oldHistoryRows` 누락**. 이름 이력(`dart_company_name_history`)에만 존재하는 과거 사명이 일치해도 카드가 만들어지지 않는다.
- **영향 판정**
  - 금융정보 지속성: **없음** — GET 조회 전용.
  - 신원: **중간** — 과거 사명(개명 기업)으로 주체 검색 시 결과 0건. 저장된 병합·주체 레코드는 바뀌지 않지만, 관리자가 개명 기업을 못 찾아 수동 병합·추적에서 누락할 수 있다. 같은 요청에서 `historyStockCodes`에는 포함되므로(후속 조회는됨) 화면 카드만 빠지는 **불일치**.
  - 업무 의미: **중간** — 세력지도 주체 추적의 발견 가능성(discoverability) 저하. 잘못된 관계를 만들지는 않는다.
- **수정 방향(미적용, 설계만)**: `:3060` 루프를 `[...oldNameRows, ...oldBackfillRows, ...oldHistoryRows]`로 확장(기존 카드 dedupe 로직이 중복을 합침).

### F4 — `ACODE` 정규식 닫는 따옴표 오류 (파서)

- **코드 근거 (R1D 트리)**
  - `dart-bot/capital-ledger-bond-table.ts:589` `const tableIsCoded = new RegExp(\`ACODE="${entry.kind}_"\`).test(tableHtml);` — `entry.kind`는 `"CB" | "BW" | "EB"`(`:36,108-110`). 닫는 `"` 때문에 `ACODE="CB_"`만 매칭.
  - 실제 DART 코드 표의 셀 속성은 `ACODE="CB_KND"`, `CB_SEQ`, `CB_AMN` 등(`:11` 주석, `rowFromCodedCells` `:256` `attribute(cell.attrs, "ACODE")`에서 `${kind}_${suffix}`로 조회). 따라서 `tableIsCoded`는 **항상 false**.
  - 결과: `:603` `header = buildPositionalHeader(expandedRows)`(코드 표인데도 위치 기반 헤더 필요), `:594` `isOutstandingBondTable(rows,false)`에서 코드 표 특례(즉시 true)를 못 받음 → 헤더 라벨이 없는 코드 표는 `continue`(누락) 가능, `coded` 플래그(`:587,590`)도 false로 남음.
  - 위치 기반 파싱(`rowFromPositionalCells`)이 헤더 라벨로 다수 표를 읽어내는 것은 P2-D 실측과 일치(테스트 오류는 `parsed.sections.CB.coded` 기대 true vs false).
- **영향 판정**
  - 금융정보 지속성: **중간(잠재, 조건부)** — 파싱 경로가 바뀐다. 헤더가 있는 코드 표는 위치 기반으로 같은 값을 읽을 가능성이 높지만, 헤더 라벨이 적은 코드 표는 표 자체를 건너뛰거나 열 의미를 오인해 **미상환 사채 잔액·권면금액**이 `null`/오값으로 저장될 수 있다(파싱 결과가 이후 `extracted`·원장에 저장됨). P2-D 보고에는 실제 코퍼스 값 오류는 확인되지 않았고 테스트 기대 불일치로 기록됨.
  - 신원: **없음**.
  - 업무 의미: **중간** — 미상환 사채 현황(잔액·전환가액) 해석이 달라질 수 있고 `coded` 진단 플래그가 항상 false.
- **수정 방향(미적용, 설계만)**: 닫는 `"` 제거 — ``new RegExp(`ACODE="${entry.kind}_`)`` 또는 ``ACODE="${kind}_[A-Z0-9]``.

### F5 — `memoizeGet` 캐시 히트 시 커스텀 헤더 소실 (계측)

- **코드 근거 (R1D 트리)**
  - `routes/admin/power-map.ts:2695` `router.get("/admin/power-map/entity-search", requireAdmin, memoizeGet(20_000), async …)` — 핸들러가 `res.setHeader("X-Power-Map-Entity-Search-Cache", cacheHit ? "HIT" : "MISS")` 설정(`:2705`).
  - `lib/response-cache.ts:73-95` 캐시 히트 분기(`cached && cached.expiresAt > now`)는 `res.setHeader("x-cache","hit"); res.status(cached.status).json(cached.body);` — 저장 시 본문·상태만 보관하고 **핸들러 커스텀 헤더는 보존하지 않는다**.
- **영향 판정**
  - 금융정보 지속성: **없음** — 응답 본문 동일(같은 cached body).
  - 신원: **없음** — 본문은 동일한 검색 결과.
  - 업무 의미: **낮음** — 진단·계측 헤더 1종이 2번째 요청부터 `null`(대신 `x-cache: hit`). 화면·판단에 영향 없음.
- **수정 방향(미적용, 설계만)**: `memoizeGet`가 저장 시 `X-Power-Map-*` 등 커스텀 헤더를 함께 보존하거나, 계측을 `x-cache` 기준으로 통일.

### F7 — 개요 그래프에 수동관계(entity↔entity) 미노출 (UX·표시)

- **코드 근거 (R1D 트리)**
  - `routes/admin/power-map.ts:1570-1572` `relationTypeCounts[edge.relationType] += 1` — 모든 엣지(수동관계 포함)가 집계에는 들어간다.
  - `:1778-1790` 개요 분기: `companyNodes`만 시드(`seedCompanies`), `visibleNodeIds = new Set(seedCompanies.map(({id}) => id))`.
  - `:1791-1805` 각 시드의 이웃 상위 4개(`overviewNeighborBudget=4`)와 ownership-chain 엣지 끝점만 추가.
  - `:1808-1810` `visibleEdgeAccumulators`는 양 끝점이 `visibleNodeIds`에 있는 엣지만 → 회사와 무관한 `entity↔entity` 수동관계는 `nodes`/`edges`에서 빠진다.
- **영향 판정**
  - 금융정보 지속성: **없음** — 응답 필터(가시성)만. 수동관계 테이블·감사 이력은 그대로 저장·유지된다.
  - 신원: **중간(표시)** — 저장된 관계(예: `beneficial_owner`)가 개요 지도에서 보이지 않아 주체 간 연결을 놓칠 수 있다. 다만 다른 화면(수동관계 목록·검색·초점 그래프)에서는 조회 가능하고 데이터·병합은 정상.
  - 업무 의미: **중간** — `relationTypeCounts`에는 1건이 있다고 나오는데 지도는 빈 화면 → "관계 없음"으로 오해할 소지(P2-D 테스트 line334와 동일).
- **수정 방향(미적용, 설계만)**: 개요에 수동관계 컴포넌트를 별도 시드로 포함하거나, 수동관계 전용 표시/필터로 노출(개요 예산 800노드 안에서 우선순위 정책 필요).

### F8 — 기업 프로필 라벨: `만기전사채취득` 특례 소실 (표시)

- **코드 근거 (R1D 트리)**
  - `routes/company-profile.ts:531-536` `resultLabel`은 청약결과·납입결과·발행실적만 구분하고 나머지는 `발행결과`.
  - `:538-565` `labelCompanyProfileReports`: `disclosureIsResult` → `resultLabel`, `disclosureIsCorrection` → `N차정정`, 그 외 원공시는 `최초`(최초 날짜 1건) 또는 `원공시`/`원공시 N` — 유형 라벨(예: `만기전사채취득`) 분기 없음.
- **영향 판정**
  - 금융정보 지속성: **없음** — 라벨 문자열만.
  - 신원: **없음**.
  - 업무 의미: **낮음** — 기업 프로필 공시 목록에서 만기전사채취득 공시가 `최초`로 표기돼 유형을 오해할 수 있다. 금액·기간 등 수치는 바뀌지 않는다.
- **수정 방향(미적용, 설계만)**: `resultLabel`처럼 `만기전사채취득`/취득 계열 제목 패턴 분기 추가.

## 3. 종합 판정·후속

| 구분 | 해당 | 판정 |
|---|---|---|
| 금융정보 지속성(저장 수치) 직접 영향 | 없음(F2·F3·F5·F7·F8), **조건부 잠재(F4)** | R1D 코드 수정 0 · F4는 파서 경로 교정 시 회귀 재검증 필요 |
| 신원(식별·검색·관계 표시) 영향 | **F3(검색 누락)·F7(표시 누락)** | 저장 데이터·병합 로직은 건전. 표시·검색 완전성 결함 |
| 업무 의미 영향 | F2(성능), F3·F7(누락 인지), F4(파서 경로)·F8(라벨) | 모두 별도 승인 후 일괄 수정 권고 |

- 이번 라운드는 **분류·판정만** 수행했고, 위 6개 항목 중 어느 것도 코드·테스트·골든을 수정하지 않았다.
- 권고: F2(성능·OOM 위험)·F4(파서 경로)·F3(검색 누락)을 우선순위로 별도 작업번호에서 최소 수정 + 회귀(F4는 파싱 골든 63건, F2는 entity-candidates 캐시 헤더 probe, F3는 company-name-history-display, F7은 admin-power-map-api:334, F8은 admin-company-profile-api:529)로 검증.
