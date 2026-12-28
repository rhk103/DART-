# 🗄️ D-03 P2-D 실 PostgreSQL 18 · HTTP API 검증 보고서

- 작성: 2026-12-28 (Asia/Seoul)
- 승인 근거: 사용자 승인 `#175215` (2026-12-28 15:34:37 KST) · 외부 독립 기술감사 `v8.30`
- 범위: `EXT-P1-08`, `DB54` — 비게이트 실패 11파일 53 FAIL 전수 분류, `P1-D` `admin-correction`(`validateAmountStatusConsistency`) 및 `power-map` API 실 PG18 + HTTP 검증
- 기준선: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223` + `cumulative-diff-from-product-head.patch`(53파일) + `p1d-from-auths.patch`(11파일) = `candidate`
- 비교 기준선: `head`(제품 HEAD 단독), `auths`(53파일 패치까지만, P1-D 이전)

## 1. 결론 요약

1. **11파일 53 FAIL이 3개 기준선(candidate·head·auths)에서 정확히 동일하게 재현됐다.** 실패 테스트 53개의 파일·테스트명·오류 메시지가 세 트리에서 일치(유일한 차이는 성능 테스트의 경과 ms 수치)했고, **D-03 누적패치 또는 P1-D가 유발한 실패는 0건**이다.
2. 53건 분류: **기존 제품 HEAD 결함(확정) 6건**, **제품 의도된 동작 변경·테스트 기대 불일치 29건**, **테스트 격리·캐시 간섭(하네스) 10건**, **테스트 픽스처·환경 요인 8건**, **D-03 패치 유발 0건**.
3. 실 PG18에서만 드러나는 핵심 결함은 **관리자 추출값 정정 POST의 self-deadlock(HTTP 500 / PG 57014, 15초)** 이다. `routes/admin/reports.ts`와 `routes/admin/power-map.ts` 두 경로 모두에서 발생하며, 원인은 트랜잭션의 `dart_disclosures` FOR UPDATE 행 잠금과 `persistExtracted→ensureDisclosureDispatchSchema()`의 별도 pool 연결 `ALTER TABLE dart_disclosures`(AccessExclusiveLock) 대기다. 테스트들이 `dist/app.mjs`를 직접 import해 `src/index.ts` 기동 시 schema prewarm 경로를 우회해 노출됐다.
4. **P1-D `validateAmountStatusConsistency`는 실 PG18+HTTP에서 정상 동작한다.** 상태값 오류 `PENDING` → 400, `HELD`인데 숫자 금액 → 400, `amountStatus` 있는데 `amountCandidates` 근거 없음 → 400과 `amountStatusIssues` 배열 확인. 정상 정정은 self-deadlock 때문에 candidate에서 500이지만, 격리 최소 패치(트랜잭션 전 `ensureDisclosureDispatchSchema()`) 후 reports 경로 200/57ms, power-map 경로 200/9ms, 정합 HELD 정정 200/15ms로 정상 저장·backfill 반영을 실증했다.
5. 최소 패치는 P2-A·P2-C 변경 파일과 **겹치지 않는다**(P2-A: build/dart-client/parse 3종, P2-C: attachment-inheritance/recipient-projection-authority/structured-context/power-map-backfill/power-map-corporate-refresh/service/lib/power-map-edges/shared.ts). P2-D 패치는 `routes/admin/reports.ts`, `routes/admin/power-map.ts` 두 파일만 수정한다.
6. 부수적으로 P2-D가 확인한 **기존 제품 HEAD 결함 4건과 계약 공백/개선 권고**를 §6에 정리했다(후보 스냅샷 캐시 영구 미저장, `subject-search` 과거 사명 이력 누락, `ACODE="CB_"` 따옴표 포함 regex, `memoizeGet` 계측 헤더 유실, power-map 정정 경로의 P1-D 검증 미적용 등).
7. 자원·정리: PG18.7 클러스터 PGDATA 최대 128.5MiB + 무루트 바이너리 72.2MiB = **PG 런타임 200.7MiB**. 다만 4개 빌드 사본까지 포함한 `/workspace/.tmp` 순간 피크는 1.11GiB(1.0GiB 기준 대비 0.11GiB 초과)였고, 종료·삭제 후 포트 55434 FREE·임시 디렉터리 전부 삭제 확인. `/workspace/dart` HEAD·status 무변경 확인.

## 2. 격리 환경·실행 방법

- PostgreSQL **18.7** (PGDG deb 6종을 `/workspace/.tmp/d03_p2d/pg_setup`에 두고 `dpkg-deb -x`로 sysroot 전개; 루트/`apt install` 없음)
- 클러스터: `/workspace/.tmp/p2d-pgdata`, `127.0.0.1:55434`, role/db `p2d_test`, unix socket `/workspace/.tmp/p2d-run`
- 설정: `shared_buffers=64MB`, `max_wal_size=64MB`, `min_wal_size=32MB`, `temp_file_limit=64MB`, `fsync=off`, `full_page_writes=off`, `jit=off`, `timezone=Asia/Seoul`, `log_lock_waits=on`, `deadlock_timeout=1s`, `log_error_verbosity=verbose`
- 스키마: `tests/fixtures/local-db-schema.sql` 적용(45테이블), **파일별 스키마 리셋+시드**로 테스트 간 DB 오염 차단
- 외부 통신: `NODE_OPTIONS=--import p2d_egress_guard.mjs`로 비루프백 connect를 즉시 `ENETUNREACH` 차단(차단 로그 보존). `p2d_http_probe.mjs`로 모든 HTTP 호출 method/url/status/duration/headers/bodySnippet 기록.
- PG 활동 샘플러: 200ms 간격으로 `pg_stat_activity`에서 `wait_event_type IN ('Lock','LWLock')` 또는 `state='idle in transaction'`인 행과 `pg_locks`를 JSONL로 기록.
- 테스트 실행: `node --experimental-strip-types --test --test-force-exit --test-reporter=tap --import tests/test-db-shim.mjs --test-timeout=...`
- 각 트리(candidate/head/auths/fix)는 `tsc -p tsconfig.json --noEmit` exit 0, `node ./build.mjs` 성공.

## 3. 11파일 53 FAIL 재현 결과 (candidate / head / auths)

| 파일 | P/F (candidate) | head | auths | 비고 |
|---|---:|---:|---:|---|
| admin-company-profile-api | 1/5 | 1/5 | 1/5 | 동일 5 실패 |
| admin-dashboard-api | 2/2 | 2/2 | 2/2 | 동일 2 실패 |
| admin-disclosure-search-api | 0/1 | 0/1 | 0/1 | 동일 1 실패 |
| admin-events-api | 13/3 | 13/3 | 13/3 | 동일 3 실패 |
| admin-power-map-api | 7/29 | 7/29 | 7/29 | 동일 29 실패 |
| admin-reports-api | 2/3 | 2/3 | 2/3 | 동일 3 실패 |
| admin-sessions-api | 3/1 | 3/1 | 3/1 | 동일 1 실패 |
| capital-ledger-phase2 | 10/5 | 10/5 | 10/5 | 동일 5 실패 |
| collection-runs-api | 3/2 | 3/2 | 3/2 | 동일 2 실패 |
| company-name-history-display | 0/1 | 0/1 | 0/1 | 동일 1 실패 |
| power-map-backfill-isolation | 5/1 | 5/1 | 5/1 | 동일 1 실패 |
| **합계** | **53 FAIL** | **53 FAIL** | **53 FAIL** | 실패 테스트명·메시지 동일(성능 ms만 차이) |

- 비교 원문: `02-three-way-comparison.json`, 실행 결과: `10-head-auths-results/`, `07-candidate-11-final/`
- clean 재실행(`candidate-11-final`, 개선 샘플러·로그 초기화)에서도 53 FAIL 및 P1-C와 동일한 파일별 실패 수 재확인.

### 실 PG18 HTTP/PG 오류 증거 (53건 중 500/57014는 2건)

- `admin-power-map-api.test.mjs:396` POST `/api/admin/power-map/disclosures/20990415-power-map-correction/extraction-corrections?sourceType=disclosure` → **500, 15,017ms**
- `admin-reports-api.test.mjs:379` POST `/api/admin/reports/10/extraction-corrections` → **500, 15,049ms**
- PG 서버 로그(`07-candidate-11-final/postgres-server.log`):
  - `process 309 still waiting for AccessExclusiveLock on relation ... of database ... after 1000.068 ms` → `after 9949.557 ms` → `ERROR: 57014: canceling statement due to statement timeout`
  - STATEMENT: `ALTER TABLE public.dart_disclosures ADD COLUMN IF NOT EXISTS parser_version text; ...`
- 활동 샘플러(`04-admin-power-map-api.test.mjs.activity.jsonl`, `05-admin-reports-api.test.mjs.activity.jsonl`):
  - 연결 A(pid 308): `state=idle in transaction`, `wait_event_type=Client`, 마지막 쿼리 `insert into "dart_disclosure_extraction_corrections" ...` (트랜잭션이 dart_disclosures FOR UPDATE 행 잠금 보유)
  - 연결 B(pid 309): `state=active`, `wait_event_type=Lock`, `wait_event=relation`, 쿼리 `ALTER TABLE public.dart_disclosures ...`, pg_locks `locktype=relation mode=AccessExclusiveLock granted=false rel=dart_disclosures`
- 두 파일 외 다른 파일의 activity 샘플은 0건(잠금 대기·idle in transaction 없음).

## 4. `admin-correction` · P1-D · `power-map` 실 PG18/HTTP 검증

집중 검증 스크립트 `p2d_focus_verify.mjs`를 candidate(패치 전)와 fix(self-deadlock 최소 패치)에서 각각 실행. 결과 원문 `04a-focus-verification-candidate.json`, `04b-focus-verification-fix.json`, PG 로그 `12-focus/`.

### 4.1 `POST /api/admin/reports/:id/extraction-corrections` (P1-D `validateAmountStatusConsistency`)

| 시나리오 | candidate status/ms | fix status/ms | 응답·비고 |
|---|---|---|---|
| 비인증 | 401 / 8ms | 401 / 9ms | `로그인이 필요합니다. 다시 로그인해 주세요.` |
| CSRF 누락 | 403 / 4ms | 403 / 5ms | `요청 확인 값이 만료되었습니다...` |
| 없는 report id 999999 | 404 / 6ms | 404 / 7ms | `보고서를 찾을 수 없습니다.` |
| 변경 없음(previous=extracted) | 400 / 4ms | 400 / 3ms | `변경된 추출값이 없습니다.` |
| stale previousExtracted | 409 / 4ms | 409 / 4ms | `최신 추출값이 다른 변경으로 바뀌었습니다...` |
| `amountStatus:"PENDING"` | 400 / 3ms | 400 / 3ms | `amountStatusIssues: ["recipientDetails[0](포커스 인수인): amountStatus 값이 올바르지 않습니다(PENDING — HELD\|CONFLICT 만 허용)"]` |
| `HELD` + `investmentAmount:100` | 400 / 2ms | 400 / 3ms | `amountStatusIssues: ["... amountStatus=HELD 행의 investmentAmount는 null이어야 합니다(현재 100)"]` |
| `amountCandidates: []` 대응 근거 없음 | 400 / 3ms | 400 / 4ms | `amountStatusIssues: ["recipientDetails[0]: amountStatus가 있으나 대응하는 amountCandidates 근거가 없습니다"]` |
| 정상 정정(금액 1,000,000→2,000,000) | **500 / 15,016ms** (57014 self-deadlock) | **200 / 57ms** | fix: DB 정상 공시 2,000,000, backfill 2,000,000, `historicalBackfill:"keep-backfill"` 보존, correction 이력 200 |
| P1-D 정합 `HELD`(금액 null + 대응 amountCandidates) | **500 / 15,036ms** | **200 / 15ms** | fix: 저장 결과 `amountStatus:"HELD"`, `investmentAmount:null`, `amountCandidates` 1건 보존 |

- candidate에서 400 검증들은 트랜잭션 이전에 정상 차단되며 `amountStatusIssues` 배열을 반환했다. 검증 통과 후 저장 단계에서만 self-deadlock 500이 발생했다.
- fix에서 POST 후 `GET /api/admin/reports/:id/extraction-corrections` 200/4ms 확인.

### 4.2 `POST /api/admin/power-map/disclosures/:receiptNo/extraction-corrections?sourceType=disclosure`

| 시나리오 | candidate | fix | 비고 |
|---|---|---|---|
| 비인증 | 401 / 9ms | 401 / 3ms | 동일 |
| CSRF 누락 | 403 / 8ms | 403 / 3ms | 동일 |
| 없는 receipt | 404 / 8ms | 404 / 4ms | `원천 공시를 찾을 수 없습니다.` |
| 변경 없음 | 400 / 3ms | 400 / 2ms | 동일 |
| stale previousExtracted | 409 / 6ms | 409 / 5ms | 동일 |
| 정상 정정(1,000,000→3,000,000) | **500 / 15,024ms** (57014) | **200 / 9ms** | fix 후 정상 3,000,000·backfill 3,000,000·`historicalBackfill:"keep-backfill"` 보존 |
| 정합 위반 `HELD`+금액 100 (P1-D 검증 여부) | 500 / 15,007ms | **200 / 11ms** | **power-map 경로는 P1-D `validateAmountStatusConsistency` 미적용 → `amountStatusIssues` 없이 200 수용(계약 공백, F6)** |
| `GET /api/admin/power-map?dateFrom=2099-12-30&dateTo=2099-12-30` | 200 / 71ms | 200 / 28ms | totalConnections 3, edge 3, nodes 4(회사 1 + 투자자 3) |
| `GET /api/admin/power-map/subject-search?q=P2D 포커스` | 200 / 10ms | 200 / 10ms | 정상 응답 |

### 4.3 self-deadlock 최소 격리 패치

- 패치 파일: `06-power-map-self-deadlock-minimal-fix.patch` (P2-D 격리 사본 `dart-fix`에만 적용; 제품 저장소 무변경)
- 내용:
  - `routes/admin/reports.ts`: `ensureDisclosureDispatchSchema` import + `db.transaction` 직전 `await ensureDisclosureDispatchSchema();` 1줄
  - `routes/admin/power-map.ts`: 동일 import + power-map correction `db.transaction` 직전 `await ensureDisclosureDispatchSchema();` 1줄
- `git apply --check` (candidate 트리) OK, fix 트리 `tsc --noEmit`·`build.mjs` 성공.
- 효과(실 PG18+HTTP): candidate 500/15,016~15,036ms → fix 200/9~57ms. PG 로그에서 AccessExclusiveLock 대기·57014 소멸.
- 기존 테스트 격리 실행 결과(fix):
  - `admin-power-map-api.test.mjs` "세력지도 원천 정정은 정상·backfill 선택과 stale 충돌 및 보강 메타데이터를 보존한다" → **PASS** (`05-fix-power-map-correction-pass.log`)
  - `admin-reports-api.test.mjs` "원문 대조 추출값 정정은..." → HTTP 200/50ms 전환, 다만 `correctedReport.extracted`에 `enforceValueDomain`이 `lowestAdjustmentPrice: null`을 추가해 테스트의 deepEqual과는 1필드 차이로 남음(`05-fix-reports-correction-remaining.log`). self-deadlock과 별개의 테스트 기대 불일치.

## 5. 53건 전수 분류표

- 전체 기계 판독용: `01-classification-53.csv`, `01-classification-53.json`
- 격리 실행 residual 표시: `admin-power-map-api` 29건은 `11-patterns-isolated/pm-isolated/`에서 개별 프로세스·스키마 리셋으로 재실행한 결과. **격리 PASS 3건(pm04, pm10, pm13)** 은 전체 실행 실패가 교차 테스트 캐시 간섭임을 확정. 나머지는 격리에서도 다른 지점/동일 지점으로 실패하여 제품 동작·픽스처 원인을 분리했다.
- 분류 코드: `DEFECT`(기존 제품 HEAD 결함 확정), `BEHAVIOR_DRIFT`(제품 의도된 동작 변경·테스트 기대 불일치), `TEST_ISOLATION`(테스트 격리·캐시 간섭), `TEST_FIXTURE_ENV`(테스트 픽스처·환경 요인), `D03`(0건).

| No | 위치 | 실패 테스트 | HTTP/PG | 분류 / 귀속 | 원인 |
|---:|---|---|---|---|---|
| 1 | admin-company-profile-api:161 | 기업 프로필은 종목코드 우선·기업명 fallback과 타임라인 연결을 반환한다 | 200 | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | 정정 공시 항목 items[1].fundingAmount를 제품은 원문 가액 2,000,000으로 반환(합계 summary.totalFundingAmount=1,000,000에서만 정정 제외). 테스트는 null 기대. mapCompanyProfileReport→disclosureFundingAmount가 정정 여부와 무관하게 원문 가액 반환. |
| 2 | admin-company-profile-api:262 | 최신 시장 데이터 성공·실패에 따라 시가총액 출처와 값이 반환된다 | 200 | TEST_FIXTURE_ENV / 테스트 픽스처·환경 요인 | 시가총액 테스트 mock은 첫 Naver API 호출에 totalInfos를 주지만 제품 fetchMarketInfo는 Daum(차단 ENETUNREACH)→Naver /basic(1번째 mock 응답 소비, closePrice만 읽음)→/integration(2번째 503) 순서. mock 경로·응답 형태가 현재 호출 순서와 불일치해 공시값 80,000,000으로 fallback. |
| 3 | admin-company-profile-api:372 | 정정 보고서 상세 API는 잘못된 날짜와 여러 원본 후보의 비교 불가 사유를 반 | 200 | TEST_FIXTURE_ENV / 테스트 픽스처·환경 요인 | 제품 H1 후보 규칙은 접수번호가 현재 공시 이전(<=)인 행만 후보로 인정. 테스트 접수번호가 '…-original-a/b'(o) vs '…-correction'(c)로 역순이어서 원본 후보가 0건 → '찾지 못했습니다' 사유. '2099 07-01' 날짜 자체는 정규화되어 통과. |
| 4 | admin-company-profile-api:462 | 대량 기업 프로필은 요약을 DB에서 집계하고 페이지 데이터만 반환한다 | 200 | TEST_FIXTURE_ENV / 테스트 픽스처·환경 요인 | 샌드박스 CPU/IO 경합에서 3,000행 프로필 HTTP 응답 3,411ms > 테스트 임계 1,500ms(elapsedMs 3,446.7ms). 기능 오류·PG 오류 없음; HTTP 200·DB 집계값 일치. |
| 5 | admin-company-profile-api:529 | 만기전사채취득은 최초 라벨 대신 공시 유형으로 표시하고 정정 금액은 누계에서 제 | 200 | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | reportLabels가 비정정 원공시를 일반 '최초'로 라벨링(labelCompanyProfileReports). 만기전사채취득 유형 라벨 특례 없음 → 테스트 기대 ['만기전사채취득'] 대신 ['최초']. 제품 요구 미구현(gap) 가능성 있음. |
| 6 | admin-dashboard-api:377 | 인증된 관리자 대시보드는 KST 자정 경계의 이벤트·Gemini 사용량과 Ope | 200 | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | 제외 통계 라벨이 '시장 필터 · KOSPI/KOSDAQ 한정'(operations.ts)으로 변경됨. 테스트는 구 라벨 '시장 필터 제외: KOSPI/KOSDAQ만' 기대. |
| 7 | admin-dashboard-api:482 | 인증된 대시보드는 공휴일 휴무 사유와 평일 미실행 누락 판정을 날짜별로 반환한다 | 200 | TEST_ISOLATION / 테스트 격리·캐시 간섭(하네스) | GET /admin/dashboard에 memoizeGet(20_000) 캐시. 같은 테스트 파일에서 같은 쿠키·같은 URL을 먼저 호출한 테스트1 응답(date 2098-09-14)이 캐시되어, 고정 시계(2026-10-01)의 테스트2가 캐시 응답을 받아 2026-09-24 공휴일 누락. |
| 8 | admin-disclosure-search-api:238 | 공시탐색 검색·필터·페이지네이션은 격리 fixture의 items와 total을 | 200 | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | impactChanged=true 규칙이 wasSent && previousImpactLevel!==null && previousImpactLevel!==현재 등급. 픽스처 이전 impact_level이 NULL이라 제외(의도된 '이전 등급 없는 옛 기록 제외' 규칙, shared.ts:73). |
| 9 | admin-events-api:305 | 재처리 전용 이벤트 필터는 원래 실패·제외 이벤트를 제외하고 최신 실패 원인을  | 200 | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | adminEventGroupKeySql이 receipt+status 그룹 최신 1행만 반환(의도적 그룹화). 같은 접수번호 실패 2건 중 1건만 나와 reprocessOnly 기대 [132,131,130,129,128] 대신 [132,131,130,129]. |
| 10 | admin-events-api:517 | Gemini 사용량 기록 장애 전용 필터는 재처리 이력과 구분해 JSON·CSV | 200 | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | formatCsvEventReason이 'Gemini'→'인공지능' 치환(의도적 용어 정리). CSV 텍스트는 '인공지능 사용량 기록 저장 실패'인데 테스트 정규식은 'Gemini 사용량 기록 저장 실패'. |
| 11 | admin-events-api:999 | 재처리 이력 CSV는 현재 필터·집계와 접수번호 없는 원천 식별정보를 함께 내보 | 200 | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | Content-Disposition 파일명에 kstDate() 접미가 붙어 'admin-events-2026-12-28.csv'. 테스트는 구 고정명 'admin-events.csv' 기대. |
| 12 | admin-power-map-api:334 | 세력지도 관리자 입력 관계는 감사 이력·출처 표식과 필터를 유지한다 | 200 | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | 개요(overview) 그래프는 company 노드 시드와 상위 4 이웃만 표시(visibleNodeIds). 회사가 없는 entity↔entity 수동관계는 relationTypeCounts.beneficial_owner=1로 집계되지만 nodes/edges [] → manualEdge 없음. 격리 실행도 동일(수동 관계 개요 노출 공백, UX 결함 가능성). |
| 13 | admin-power-map-api:396 | 세력지도 원천 정정은 정상·backfill 선택과 stale 충돌 및 보강 메타 | 500/57014 | DEFECT / 기존 제품 HEAD 결함(확정) | POST /api/admin/power-map/disclosures/20990415-power-map-correction/extraction-corrections?sourceType=disclosure → 500/15,017ms. 트랜잭션이 dart_disclosures FOR UPDATE 행 잠금(연결 idle in transaction) 후 persistExtracted→ensureDisclosureDispatchSchema()가 별도 pool 연결로 ALTER TABLE dart_disclosures(AccessExclusiveLock) 실행 → self-deadlock, 앱 statement_timeout 15s로 57014. 테스트가 app.mjs 직접 import로 index.ts 기동 시 schema prewarm 경로를 우회. P1-D validateAmountStatusConsistency는 트랜잭션 전 정상 통과(입력은 일관). |
| 14 | admin-power-map-api:500 | 확정 원본의 명시 철회 공시와 정정 금액 0원은 철회 관계로 표시한다 | 200 | TEST_ISOLATION / 테스트 격리·캐시 간섭(하네스) | overview 그래프 캐시 키(dateFrom\|dateTo\|overview\|standard)가 테스트2(pm02)의 빈 개요 응답으로 채워졌고, 테스트가 DB 행을 직접 SQL로 바꿔 앱 캐시를 무효화하지 않아 후속 overview 호출이 낡은 빈 그래프 반환 → inferredEdge 없음. 격리 실행 PASS. |
| 15 | admin-power-map-api:548 | 세력지도 관계는 기본 3건만 보내고 검색어와 선택한 관계의 전체 근거를 보존한다 | 200 | TEST_FIXTURE_ENV / 테스트 픽스처·환경 요인 | 같은 날짜 fixture 접수번호 '…evidence-overflow-0..12'의 비고정폭 숫자 때문에 접수번호 문자열 내림차순 최신이 '…-9'(제목 '근거 10')로 뽑힘. 실제 DART 접수번호는 고정폭 일련번호라 문자열 정렬=시간순. evidencePreviewTitle 기대 '근거 13' 불일치. 격리 실행도 동일. |
| 16 | admin-power-map-api:595 | 세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다 | 200 | TEST_ISOLATION / 테스트 격리·캐시 간섭(하네스) | stockCode=654321 focused 그래프 캐시 키(dateFrom\|dateTo\|focused\|legacy\|654321)가 직전 테스트(pm05) 13행 그래프로 채워진 상태에서 501행을 직접 SQL 삽입(무효화 없음) → 낡은 그래프 반환으로 edge 없음. 격리 실행에서는 edge는 있으나 같은 fixture 접수번호 정렬 문제로 line598 제목 불일치. |
| 17 | admin-power-map-api:695 | 사업보고서 임원·대표자가 동일 주체 후보·검색·병합에 포함된다 | 200 | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | 2026-11-27 AN-02 powerMapEntityKind가 person 힌트를 이름 형태(한글 2~4자 등)일 때만 수용 → 긴 테스트 임원명 '세력지도임원자동병합회귀<pid>'는 organization으로 분류(테스트 기대 person). 격리 실행 동일. |
| 18 | admin-power-map-api:900 | 동일명 임원은 전체 생년월일이 같은 경우만 자동 병합한다 | 200 | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | AN-02 동일 원인: '생년월일검증회귀<pid>일치' 등 긴 이름이 organization으로 분류되어 entityKind person 기대 불일치. 격리 실행 동일. |
| 19 | admin-power-map-api:1276 | 임원 동일인 후보는 원문 겸직을 교차확인하고 생년월일 충돌을 우선 분리한다 | 200 | TEST_ISOLATION / 테스트 격리·캐시 간섭(하네스) | 전체 실행에서는 직전 테스트들이 남긴 후보 스냅샷(stale-while-revalidate, allCandidateCount 192)이 첫 요청에 반환되어 후보 [] → sourceCrosscheck 없음. 격리 실행에서는 후보는 있으나 AN-02로 긴 임원명이 organization 분류되어 matchReason이 normalized_exact_name(테스트 기대 source_concurrent_appointment). |
| 20 | admin-power-map-api:1563 | 세력지도는 원문 근거가 있는 주식 보유 수량·비율·변동을 별도 관계로 표시한다 | 200 | TEST_ISOLATION / 테스트 격리·캐시 간섭(하네스) | overview 그래프 캐시가 테스트2(pm02) 빈 그래프로 고정되어 shareholding edge 없음. 격리 실행 PASS. |
| 21 | admin-power-map-api:1682 | 집계 주주 라벨은 지도·검색·병합 후보에서 빠지지만 원문과 실제 주체명은 유지한 | 200 | TEST_ISOLATION / 테스트 격리·캐시 간섭(하네스) | 전체 실행: overview 그래프 캐시(빈 그래프) 때문에 fundingGraph에 legitimateSimilarName 없음. 격리 실행 residual: AN-01(조직 키에 발행사 문맥 미포함)로 같은 이름 3행이 1 occurrence로 합쳐져 entity-candidates 기본(includeSingle=false)에서 제외(테스트 기대 q 검색 후보 포함). |
| 22 | admin-power-map-api:1949 | 세력지도는 5% 이상만 표시하고 명시된 특수관계인 지분을 대표주주로 합산한다 | 200 | TEST_ISOLATION / 테스트 격리·캐시 간섭(하네스) | 전체 실행: overview 그래프 캐시(빈 그래프)로 groupEdge 없음. 격리 실행 residual: 2099-04-10 groupEdge와 2099-04-25 개별행이 같은 source-target relationType으로 합쳐져 ratio 7(최신)로 반환(테스트 기대 group edge 5.6 + 개별 edge 7 분리). |
| 23 | admin-power-map-api:2101 | 공식 상장사명과 일치하면 종목코드 누락 행도 동일 회사 노드로 연결한다 | 200 | TEST_ISOLATION / 테스트 격리·캐시 간섭(하네스) | overview 그래프 캐시(빈 그래프)로 company:654321/654400 노드 없음. 격리 실행 PASS. |
| 24 | admin-power-map-api:2189 | 유일한 영문 약자와 한글 음차 사명은 자동 병합한다 | 200 | TEST_ISOLATION / 테스트 격리·캐시 간섭(하네스) | 전체 실행: SWR 후보 스냅샷 stale로 candidates [] → transliteratedCandidate 없음. 격리 실행: 후보는 있으나 정확 일치 occurrence가 있어 matchReason이 normalized_exact_name(테스트 기대 transliterated_entity_name). |
| 25 | admin-power-map-api:2281 | 비상장 법인 음차 후보를 모든 이름 검색에 표시하고 기존 분리 병합을 검토 대상 | 200 | TEST_ISOLATION / 테스트 격리·캐시 간섭(하네스) | 전체 실행: SWR 후보 스냅샷 stale로 candidates [] → transliteratedCandidate 없음. 격리 실행: 후보 있으나 matchReason normalized_exact_name(테스트 기대 transliterated_entity_name). |
| 26 | admin-power-map-api:2442 | 시장 재분류 뒤에도 과거 회사 병합을 조직에 이어 붙이고 주요시장 병합은 유지한 | 200 | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | 비주요시장 종목코드(654399/654499)가 primaryMarketStockCodes 밖이라 organization으로 재분류·개요 그래프 시드(회사 노드)에서 제외되어 entity-merge:<id> 노드가 없음. 시장 분류·개요 필터 변경 대비 테스트 기대(조직 병합 노드 표시) 불일치. 격리 실행 동일. |
| 27 | admin-power-map-api:2833 | 세력지도는 명시된 투자 주체를 회사 간 1·2단계 관계와 근거 공시로 반환한다 | 200 | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | POWER_MAP_EXCLUDE_MAJOR_FINANCIALS=false(2026-11-19 사용자 지시 '증권사 제한 풀어봐')로 주요 금융사가 의도적으로 지도에 표시됨. 테스트는 숨김 기대. 격리 실행 동일. |
| 28 | admin-power-map-api:3542 | 동일명 자동 병합은 개인·메이저 금융사를 병합하고 금융사는 지도에서 숨긴다 | 201 | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | auto-exact createdCount 2(테스트 기대 3). AN-01(조직 동일명은 발행사 문맥 없는 단일 키)·AN-02(긴 개인명 person 힌트 거부→organization) 이후 동일명 조직/개인 병합 레코드가 더 이상 생성되지 않고 LS증권 등 법인표기 변형만 생성됨. 격리 실행 동일. |
| 29 | admin-power-map-api:3618 | 주체 검색은 같은 데이터 revision의 후보 스냅샷을 재사용한다 | 200 | DEFECT / 기존 제품 HEAD 결함(확정) | entity-search가 memoizeGet(20_000)으로 감싸져 2번째 요청은 x-cache: hit로 본문만 반환되고 핸들러가 설정한 X-Power-Map-Entity-Search-Cache 헤더가 소실 → null(테스트 기대 HIT). 헤더 probe로 1번째 MISS/헤더 존재, 2번째 x-cache hit/커스텀 헤더 없음 확인. 격리 실행 동일. |
| 30 | admin-power-map-api:3640 | 동일명 상장사는 회사 종류 안에서 자동 병합하고 지도에는 통합 노드로 표시한다 | 200 | DEFECT / 기존 제품 HEAD 결함(확정) | entity-candidates 2회 연속 모두 X-Power-Map-Entity-Candidates-Cache: MISS. powerMapEntityCandidateSnapshotForRevision()가 computePowerMapEntityCandidateSnapshot()의 반환 Promise와 powerMapEntityCandidateInFlight.promise를 === 비교하지만 compute가 async 함수라 바깥 Promise가 새로 감싸져 항상 불일치 → powerMapEntityCandidateCache가 영영 저장되지 않음(매 요청 재계산). 격리 실행·헤더 probe 동일. |
| 31 | admin-power-map-api:3872 | 법인 표기는 개인 힌트를 덮고 공식 상장사명과 같은 코드 누락 행은 자동 병합한 | 200 | TEST_FIXTURE_ENV / 테스트 픽스처·환경 요인 | 상장폐지 종목코드 033180/000800이 테스트의 KOSPI/KOSDAQ 목록 mock(가짜 6543xx 등)에 없어 primary market company로 분류되지 않고 organization으로 반환. 테스트는 company 기대. 격리 실행 동일. |
| 32 | admin-power-map-api:4014 | 법인 형태별 회사는 자동 병합하고 생년월일 없는 개인 중복은 검토 후보에 남긴다 | 200 | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | autoMergeEligibleCount 0(테스트 기대 >=1). 법인 형태 변형(기본/(주)접두/주식회사 접미/개인 힌트)이 AN-01·AN-02 후 그룹핑·종류 판정에서 자동병합 대상으로 집계되지 않음. 격리 실행 동일. |
| 33 | admin-power-map-api:4134 | 이미 나뉜 법인 형태별 병합도 동일명 후보로 보여주고 하나로 합친다 | 200 | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | 법인 표기 변형 후보 검색에서 base+prefix 그룹 1건(테스트 기대 2), suffix+suffixParen 그룹도 1건(기대 2). 법인 형태 정규화 그룹핑 변경과 테스트 기대 불일치. 격리 실행 동일. |
| 34 | admin-power-map-api:4250 | 사모투자 주체는 공백·호수 표기·법적 형태가 달라도 분리된 병합을 후보로 다시  | 200 | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | 사모투자 호수·공백·법적형태 변형 4건 중 3건만 한 후보 occurrence로 묶임(테스트 기대 4). 호수/법적형태 정규화 변형 1건 미결합. 격리 실행 동일. |
| 35 | admin-power-map-api:4401 | 동일명 자동 병합은 혼합 종류 그룹을 종류별로 집계하고 병합한다 | 200 | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | 혼합 종류(조직 2+개인 2) 주체 후보가 candidates [] allCandidateCount 0. AN-02로 긴 이름의 person 힌트가 거부되어 전부 organization, AN-01로 조직 키가 문맥을 무시해 1 occurrence가 되어 단일 항목은 후보에서 제외. 격리 실행 동일. |
| 36 | admin-power-map-api:4495 | 동일 이름이 회사와 조직으로 나뉘어도 자동 병합 후보로 묶는다 | 200 | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | 회사/조직 혼합 4 occurrence 중 2개만 후보에 묶임(테스트 기대 4: company 1 + organization 3). company/org 분리 처리와 테스트 기대 불일치. 격리 실행 동일. |
| 37 | admin-power-map-api:4597 | 여러 원문 배치의 전체 후보 수와 300건 초과 자동 병합 대상을 정확히 계산한 | 200 | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | 602개 정상공시+1개 보강공시의 '대량 자동병합 테스트 NNN'이 같은 이름 2개 발행사에 각각 있어도 AN-01(조직 키에 발행사 문맥 없음)로 이름당 1 occurrence로 합쳐져 후보 0건(테스트 기대 300건). 격리 실행 동일. |
| 38 | admin-power-map-api:4725 | 일반 공시와 최대주주 연쇄추적은 발행사 식별 문맥이 달라도 같은 노드를 사용한다 | 200 | TEST_FIXTURE_ENV / 테스트 픽스처·환경 요인 | 발행사 종목코드 777777이 테스트의 primary market 목록 mock(6543xx)에 없어 직접 공시와 최대주주 연쇄추적의 발행사 노드가 company/조직 2개로 분리(searchMatches 2, 테스트 기대 1). 격리 실행 동일. |
| 39 | admin-power-map-api:4776 | 혼합 종류 주체는 후보에 표시하고 종류 수정 후 검색·수동 병합할 수 있다 | 200 | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | '혼합분류주체'가 AN-02(한글 2~4자 사람 이름 형태 아님)로 person 힌트 거부되어 candidate.entityKind organization(테스트 기대 mixed). 격리 실행 동일. |
| 40 | admin-power-map-api:4888 | 검색 결과에서 주체의 병합 상태를 확인하고 서로 다른 이름·종류 병합을 취소할  | 200 | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | candidateB('검색선택주체B') occurrence entityKind가 organization(테스트 기대 person). AN-02의 사람 이름 형태 제한으로 person 힌트 거부. 격리 실행 동일. |
| 41 | admin-reports-api:236 | 영향도 정책 저장 후 목록 필터·정렬과 상세 등급이 현재 정책을 따른다 | 200 | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | 픽스처의 구 TEST_IMPACT_POLICY(1B/5B)를 normalizeImpactPolicy가 의도적으로 v2 기본값(20B/100B, version:2)으로 승계(LEGACY_DEFAULT_THRESHOLDS). PUT 잘못된 정책 2회는 정상 400. 테스트는 구 임계값 기대. |
| 42 | admin-reports-api:379 | 원문 대조 추출값 정정은 이전·수정값과 사유를 기록하고 세력지도 중복 자료에도  | 500/57014 | DEFECT / 기존 제품 HEAD 결함(확정) | POST /api/admin/reports/<id>/extraction-corrections → 500/15,049ms, PG 57014. 같은 self-deadlock(트랜잭션 FOR UPDATE 행 잠금 + persistExtracted→ensureDisclosureDispatchSchema의 별도 pool ALTER TABLE dart_disclosures AccessExclusiveLock 대기). P1-D validateAmountStatusConsistency 400 검증은 정상 통과. 격리 최소 패치(트랜잭션 전 ensureDisclosureDispatchSchema) 후 200/50ms로 전환, 잔여 실패는 enforceValueDomain이 correctedExtracted에 lowestAdjustmentPrice:null을 추가해 deepEqual 불일치. |
| 43 | admin-reports-api:455 | 공시탐색 필터 조합·영향도 정렬·페이지네이션 결과가 유지된다 | 200 | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | #41과 같은 v2 영향도 정책 승계(2B 픽스처가 20B 주의 임계 미만)로 impactLevel=caution 필터 결과 [] (테스트 기대 1건). |
| 44 | admin-sessions-api:296 | 로그인하면 접속 IP(x-forwarded-for 첫 값)와 접속 기기를 세션에 | 200 | TEST_FIXTURE_ENV / 테스트 픽스처·환경 요인 | DART_ADMIN_COOKIE_SECURE 미설정 시 세션 쿠키명이 __Host-dart_admin_session(admin-auth.ts). 테스트가 Set-Cookie에서 구 'dart_admin_session=' 접두로 토큰을 잘라 hash 불일치 → verify 200이나 세션 row 0. 401/200 인증 동작 자체는 정상. |
| 45 | capital-ledger-phase2:129 | 정기보고서 미상환 전환사채 표 — 코드 표에서 회차·잔액·전환가를 읽고 합계 행 | n/a(unit) | DEFECT / 기존 제품 HEAD 결함(확정) | capital-ledger-bond-table의 tableIsCoded가 new RegExp(`ACODE="${kind}_"`)로 닫는 따옴표까지 포함해 'ACODE="CB_"'만 매칭. 실제 DART ACODE는 CB_KND 등으로 끝나 항상 false → parsed.sections.CB.coded false(테스트 기대 true). 위치 기반 fallback으로 대부분 파싱은 됨. 최소 수정: 닫는 " 제거 또는 ACODE="<kind>_[A-Z]. |
| 46 | capital-ledger-phase2:298 | 잔액 재계산 멱등 — 같은 입력으로 두 번 계산해도 같은 값(음수는 0으로 만들 | n/a(unit) | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | reconcileTrancheFromEvents가 2026-11-27부터 음수 잔액에서 0으로 멈추고 outstandingNegativeBlocked/Excess 이벤트를 남김(의도). 테스트는 음수 잔액 -/1.5B 보존 기대. |
| 47 | capital-ledger-phase2:340 | 불일치 검증 — 정기보고서 잔액과 수시공시 누적이 어긋나면 접수번호·금액·차액을 | n/a(unit) | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | checkPeriodicVsDisclosure가 2026-11-27 의도적으로 severity info(양방향 정보)로 변경되어 status verified(테스트 기대 pending_review). |
| 48 | capital-ledger-phase2:406 | 불일치 검증 — 잔액보다 큰 차감, 발행총액 충돌, 전환가능주식수 산식 오차 | n/a(unit) | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | checkOutstandingNegative가 2026-11-27 의도적으로 severity info로 변경되어 verified(테스트 기대 pending_review). |
| 49 | capital-ledger-phase2:684 | 불일치 보류 — 원장 잔액보다 큰 차감이면 값을 덮지 않고 pending_rev | n/a(unit) | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | #47·#48의 2026-11-27 severity 정책 변경 결과 원장 검증이 partial(테스트 기대 pending_review). |
| 50 | collection-runs-api:200 | DART 빈 응답·API·인증·제한 오류는 분류된 실행 기록으로 저장된다 | n/a(unit) | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | runDartCycle 결과 객체에 새 필드 deferred:0이 추가되어 deepEqual 실패. 의도적 반환 계약 확장 vs 테스트 구 형태. |
| 51 | collection-runs-api:407 | 첫 페이지를 다시 읽는 관리자 재시도는 이미 발송된 접수번호를 건너뛰고 성공 결 | 200 | TEST_FIXTURE_ENV / 테스트 픽스처·환경 요인 | POST retry 200 정상. 재시도가 페이지1을 다시 읽고 listMatchingReports가 시장 스코프 corp_cls=Y·K를 각각 조회(2026-11-18 변경)하는데 mock이 두 스코프 모두 같은 100건 반환 → responseCount 100+100=200(테스트 기대 100). |
| 52 | company-name-history-display:112 | 과거 사명 이력: 인증 잠금·최신 1개 정렬·전체 이력 열람 | 200 | DEFECT / 기존 제품 HEAD 결함(확정) | GET /api/admin/power-map/subject-search?q=테스트지주 → 200 items []. 라우트가 dart_company_name_history의 oldHistoryRows를 historyStockCodes 계산에는 쓰지만 카드 추가 루프는 [...oldNameRows, ...oldBackfillRows]만 순회해 이름이력에만 있는 과거 사명 일치가 탈락. 최소 수정: 루프에 ...oldHistoryRows 추가. |
| 53 | power-map-backfill-isolation:186 | 세력지도 전용 공시는 지도에는 포함되고 일반 목록·대시보드·Telegram 모음 | 200 | BEHAVIOR_DRIFT / 제품 의도된 동작 변경·테스트 기대 불일치 | GET /api/admin/dashboard recentReports가 최근 30일 공시일(reportDate) 창으로 필터(2026-11-24 카드 문구-창 일치 수정). 픽스처 2998-04-15가 창 밖이라 recentReports [] → normalReceipt 없음. 테스트는 고정미래일 픽스처가 목록에 포함되기를 기대. |

## 6. P2-D가 발견한 새 제품 결함·계약 공백

> 모두 **기존 제품 HEAD(`2d06f523`)에서도 재현되는 것**으로, D-03 누적패치·P1-D 유발이 아니다. P2-A·P2-C 변경 파일과는 겹치지 않는다(단, F2·F3·F5·F6은 `routes/admin/power-map.ts`에 인접하므로 P2-G 통합 시 충돌 여부 확인 필요).

| ID | 심각도 | 위치 | 원인·재현 | 최소 수정안 | 상태 |
|---|---|---|---|---|---|
| F1 | 높음 | `routes/admin/reports.ts:746`, `routes/admin/power-map.ts:4147` | 정정 트랜잭션 내 FOR UPDATE 행 잠금 + `persistExtracted`→`ensureDisclosureDispatchSchema()`의 별도 pool `ALTER TABLE dart_disclosures` AccessExclusiveLock self-deadlock → HTTP 500/57014 15초. 실 PG에서만 발생(PGlite/직렬화에서는 안 보임). 테스트가 `app.mjs` 직접 import로 `index.ts` prewarm 우회 | 두 POST 라우트 `db.transaction` 전에 `await ensureDisclosureDispatchSchema();` (멱등 캐시) | **격리 패치·검증 완료**(`06-...patch`, POST 200/9~57ms) |
| F2 | 높음(성능) | `routes/admin/power-map.ts:2453,2563` | `powerMapEntityCandidateSnapshotForRevision`이 `powerMapEntityCandidateInFlight.promise === calculation`을 비교하지만 `computePowerMapEntityCandidateSnapshot`이 `async` 함수라 반환 Promise가 새로 래핑되어 항상 불일치 → `powerMapEntityCandidateCache` 영구 미저장. entity-candidates 매 요청 MISS(전체 스캔 재계산), warm-up 무효 | `computePowerMapEntityCandidateSnapshot`에서 `async` 제거(내부 `withPowerMapHeavyLock` Promise를 그대로 반환) 또는 저장 조건을 `await` 후 비교하도록 교정 | 보고·권고(테스트 `pm24`가 포착) |
| F3 | 중간 | `routes/admin/power-map.ts:3061` | `subject-search`가 `oldHistoryRows`(dart_company_name_history)를 `historyStockCodes`에는 쓰지만 카드 추가 루프는 `[...oldNameRows, ...oldBackfillRows]`만 순회 → 이름 이력에만 있는 과거 사명 검색 시 `items: []`(테스트 line112) | 루프를 `[...oldNameRows, ...oldBackfillRows, ...oldHistoryRows]`로 확장(현재 카드 dedupe 로직이 중복 합침) | 보고·권고 |
| F4 | 중간 | `dart-bot/parse/capital-ledger-bond-table.ts` (`tableIsCoded`) | ``new RegExp(`ACODE="${entry.kind}_"`)``에 닫는 따옴표가 포함되어 `ACODE="CB_"`만 매칭. 실제 DART ACODE는 `CB_KND` 등 → 항상 false(위치 기반 fallback으로 파싱은 대부분 성공). capital-ledger-phase2 line129 실패 | 닫는 `"` 제거: ``ACODE="${kind}_[A-Z0-9]`` 또는 ``ACODE="${kind}_`` | 보고·권고 |
| F5 | 낮음(계측) | `routes/admin/power-map.ts:2694` + `lib/response-cache.ts` | `entity-search`에 `memoizeGet(20_000)` 적용 후 2번째 요청은 `x-cache: hit` 응답 캐시 본문만 반환하고 핸들러가 설정한 `X-Power-Map-Entity-Search-Cache` 헤더가 소실(실측 1번째 MISS+헤더, 2번째 x-cache hit+헤더 없음 → 테스트 line3618 null) | `memoizeGet`가 저장 시 커스텀 헤더(예: X-Power-Map-*)도 함께 보존하거나, 계측 헤더를 `x-cache` 기준으로 통일 | 보고·권고 |
| F6 | 중간(계약) | `routes/admin/power-map.ts:4147` | `power-map` 정정 경로는 `validateAmountStatusConsistency`를 호출하지 않음. `HELD` + `investmentAmount:100` + 대응 `amountCandidates` 정합 위반 요청이 fix 트리에서 400 없이 200으로 저장됨(실측 `pm.invalidAmountStatus=200`) | reports 경로와 동일하게 본문 최소 검증 직후 `validateAmountStatusConsistency(body.data.extracted)` 400 차단 추가(또는 공용 validator로 통합) | 보고·권고(P1-D 적용 범위 확인 필요) |
| F7 | 중간(UX) | `routes/admin/power-map.ts:1756-1796` | 개요 그래프가 company 노드 시드 + 상위 4 이웃만 표시해, 회사와 무관한 entity↔entity 수동관계가 `relationTypeCounts.beneficial_owner=1`로 집계되지만 nodes/edges가 비어 보이지 않음(테스트 line334, 격리 동일) | 개요에 수동관계 컴포넌트를 별도 시드로 포함하거나, 수동관계는 별도 표시/필터로 노출 | 보고·권고 |
| F8 | 낮음 | `routes/company-profile.ts:538-564` | `labelCompanyProfileReports`가 비정정 원공시를 항상 '최초'로 라벨링해 만기전사채취득 등 유형 라벨 특례가 사라짐(테스트 line529 기대 ['만기전사채취득'] vs 실제 ['최초']) | resultLabel처럼 만기전사채취득/취득계열은 공시 유형 라벨 반환 분기 추가 | 보고·권고 |

## 7. 샌드박스 자원 피크·종료·정리 확인

- PG18.7: `postmaster` 종료 rc=0, 종료 후 `postmaster.pid` 없음, 포트 **55434 FREE** 확인.
- 정리: `/workspace/.tmp/p2d-pgdata`·`/workspace/.tmp/p2d-run`·`/workspace/.tmp/d03_p2d` 모두 삭제 확인.
- 자원 피크(`13-resource-logs/resource-samples.jsonl`, 84 샘플):
  - PGDATA 최대 **134,760,073 bytes = 128.5MiB** (최소 48.7MiB)
  - 무루트 바이너리 sysroot 75,711,674 bytes = 72.2MiB → **PG18 런타임 합계 200.7MiB** (1.0GiB 상한 이내)
  - 호스트 MemAvailable 최저 0.73GiB(다른 P2 병렬 작업과 동시 실행 시점; 실행 전 1.5GiB 게이트 대기 후 실행). 본 작업 실행 중 피크 시점에도 메모리 부족으로 인한 실패는 없었고, 병렬 작업 해제 후 정상.
  - 빌드 사본 4개(candidate/head/auths/fix)까지 포함한 `/workspace/.tmp` 순간 합계 피크 1.11GiB — **PG 런타임 외 작업 사본을 포함하면 1.0GiB 기준을 0.11GiB 초과**했음(정리로 전부 회수). 이 사실을 숨기지 않고 기록한다.
  - 디스크 여유 최저 217.7GiB.
- 외부 통신 차단: `finance.daum.net:443`, `navercomp.wisereport.co.kr:443` 등 ENETUNREACH 차단 로그 확인(운영 DB/외부 통신 없음).

## 8. 기준선·동결 증거 무변경 및 산출물 무결성

- `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 유지, `git status --porcelain` = `?? BLOCKED.md`, `?? reports/` (시작 시점과 동일).
- 기존 `downloads/d03-p1*` 동결 증거: 2026-12-28 16:00 이후 수정 파일 0건.
- 산출물 디렉터리: `/workspace/downloads/d03-p2d-pg-http-20261228/`
  - `00-P2D-REAL-PG18-HTTP-VERIFICATION-REPORT.md` (본 보고서)
  - `01-classification-53.csv` / `01-classification-53.json` (53행 전수 분류)
  - `02-three-way-comparison.json` (candidate/head/auths 실패 집합·메시지 비교)
  - `03-isolated-power-map-results.json`, `03b-cache-header-results.json`
  - `04a-focus-verification-candidate.json`, `04b-focus-verification-fix.json`
  - `05-fix-correction-test-results.json` + fix 패턴 로그 2건
  - `06-power-map-self-deadlock-minimal-fix.patch`
  - `07-candidate-11-final/` (clean 11파일 결과·TAP·HTTP·activity·PG 로그)
  - `08-resource-and-cleanup.json`
  - `09-scripts/` (실행 스크립트·패턴 정의)
  - `10-head-auths-results/`, `11-patterns-isolated/`, `12-focus/`, `13-resource-logs/`
  - `SHA256SUMS.txt` (자기 제외 비순환; `sha256sum -c SHA256SUMS.txt` 전건 OK 별도 확인)

## 9. 미확인·한계

- 53 FAIL 전체를 게이트로 편입하거나 제품 테스트를 수정하지 않았다(브리프 제약). 분류는 실 PG18 실행 결과 + 코드·주석 대조 + 29개 power-map 실패의 개별 격리 재실행으로 근거를 확보했으나, 테스트 기대 불일치 29건 각각에 대해 제품 변경 의도가 사용자 승인 사항인지 별도 이력 감사는 하지 않았다.
- 회귀 게이트 스위트 전체 재실행은 본 브리프 범위 밖(11파일 비게이트 FAIL 분류·실PG HTTP 검증에 집중).
- 샌드박스 egress 차단으로 외부 시세 API 실호출은 불가하며, 해당 테스트 실패는 mock/차단 환경 요인으로 분류했다.
- F2~F8은 최소 수정안을 코드 수준으로 제시했으나 P2-D에서는 F1만 격리 패치·실증했다(P2-G 통합 시 적용 권고).
