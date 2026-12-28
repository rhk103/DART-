# 🔐 D-03 P2-R1-A — F6 관리자 정정 검증 공통화 및 `F6-01~16 × 양쪽 경로` 실 PG18/HTTP 검증 보고서

- 작성: 2026-12-28 (Asia/Seoul)
- 승인 근거: 사용자 승인 `#175469` · 외부 독립 기술감사 `v8.31` **`EXT-P2-01` (BLOCKER · F6)**
- 범위: 관리자 추출 정정 경로 전수 확인 → 공통 정정 준비·검증 경계(`prepareCorrection`) 구현 → `F6-01~16` × `reports` · `power-map(disclosure)` · `power-map(backfill)` 실 PG18.7·실 HTTP 검증 → 신규 변이 4종 검증
- 기준선: 제품 저장소 `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` (읽기 전용, 무변경)
- 격리 작업 사본: `/workspace/.tmp/d03_r1a/dart` = 제품 HEAD + `downloads/d03-p2g-integrated-20261228/cumulative-from-product-head.patch`(66파일, sha256 `517f3972…`) 1회 적용 → 로컬 커밋 `d334dc7` → R1A 패치 적용 로컬 커밋 `d95fb29` (완료 후 전체 삭제)
- 산출물: `/workspace/downloads/d03-p2r1-a-f6-correction-20261228/` (비순환 `SHA256SUMS.txt`)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 동등 구현체 전수 확인 | 관리자 extracted 정정 **POST 진입점은 2개 라우트**(`/admin/reports/:id/extraction-corrections`, `/admin/power-map/disclosures/:receiptNo/extraction-corrections?sourceType=disclosure|backfill`) → 유효 경로 **3개**(reports / power-map disclosure / power-map backfill). 다른 쓰기 라우트는 extracted 정정 진입점이 아님(§1) |
| 공통 검증 경계 | `routes/admin/shared.ts`에 **`prepareCorrection`** 단일 경계 추가 — ① 입력 객체 검증 → ② 정규화·병합 전 **원본 입력** 불변식 검증 → ③ 동반 저장 사본 병합 → ④ 병합 후 **최종 저장 객체 재검증**. 위반은 조용히 수선하지 않고 `400 {error, amountStatusIssues}` |
| 적용 경로 | `reports` 정정 경로(입력+세력지도 사본 병합 재검증), `power-map` 정정 경로(disclosure·backfill 양쪽 모두 입력+반대 사본 병합 재검증) |
| `F6-01~16 × 3경로` 실 PG18.7·실 HTTP | **51/51 PASS** (16케이스×3경로=48 + 병합 후 최종 재검증 반례 `F6-X`×3=3, 단언 **234개 전건 PASS**) — P2G 기준선 동일 스위트 **32/51(19 FAIL)** → **51/51**(§3·§4) |
| 정적·빌드 | `tsc -p tsconfig.json --noEmit` **exit 0(0B)** · `node ./build.mjs` **exit 0** (dist 184파일, 빌드 스탬프 `version=20261228-1849 commit=d95fb29 buildTime=2026-12-28T18:49:33+09:00`) |
| R1A 패치 | `r1a-from-p2g.patch` — **3파일**(`shared.ts` +91, `reports.ts` +36/−20, `power-map.ts` +43/−9, 합 +170/−29), 16,766 B, sha256 `645b34b98c5e6bb3767e625f8c8f3239c1fc3c75ceca45b1277cce4c803e0352`. 깨끗한 P2G 트리에서 `git apply --check` **OK**, 적용 후 3/3 파일 해시 일치 |
| 신규 변이 4종 | M1 입력 검증 제거 **KILLED**(24 FAIL) · M2 최종 재검증 제거 **KILLED**(3 FAIL) · M3 조용한 수선 **KILLED**(24 FAIL) · M4 power-map 공통 검증 미호출 **KILLED**(18 FAIL) |
| 기존 회귀 | DB 비의존 `d03-p1d`·`d03-p2c`·`d03-p2a` **68/68 PASS** · 기존 `admin-power-map-api` 세력지도 원천 정정 시험 **1/1 PASS** · 기존 `admin-reports-api` 원문 대조 정정 시험은 P2G 기준선과 **동일한 기존 1필드 기대 불일치**(`lowestAdjustmentPrice:null`, R1A 무관·양쪽 동일, POST는 200) |
| 경계·정리 | `/workspace/dart` HEAD·status 무변경 · 기존 동결 증거 **258/258 + P2G 44/44 OK** · PG18.7 종료 rc 0 · 포트 **55436 FREE** · `/workspace/.tmp/d03_r1a` 삭제 · 비루프백 egress **0** · 운영 DB 접속 0 |

---

## 1. 동일 금융정보 정정·재저장 동등 구현체 전수 확인

전수 확인 방법: `artifacts/api-server/src` 전체에서 `extraction-corrections` · `correctedExtracted` · `updatePowerMapExtraction` · `extracted` 쓰기 호출(`persistExtracted`/`dart_disclosures`·`dart_power_map_disclosures` update) 검색, `router.post/patch/put` 전체 목록 대조.

| # | 진입점 | 소스(P2G 기준선) | 동작 | R1A 적용 |
|---:|---|---|---|---|
| 1 | `POST /api/admin/reports/:id/extraction-corrections` | `routes/admin/reports.ts:723` (보고서 `id` 기준) | `dart_disclosures`를 `persistExtracted`로 정정 저장 + 같은 접수번호 `dart_power_map_disclosures` 사본이 있으면 `updatePowerMapExtraction`으로 병합 저장. 정정 이력 `dart_disclosure_extraction_corrections` 기록 | `prepareCorrection` 입력(사전 400) + 트랜잭션 내 최종 재검증(사본 병합 포함) |
| 2 | `POST /api/admin/power-map/disclosures/:receiptNo/extraction-corrections?sourceType=disclosure` | `routes/admin/power-map.ts:4148` | 정본 `dart_disclosures` 정정 저장 + backfill 사본 병합 저장 | 동일 공통 경계 |
| 3 | `POST /api/admin/power-map/disclosures/:receiptNo/extraction-corrections?sourceType=backfill` | `routes/admin/power-map.ts:4148` (`query.sourceType === "backfill"`) | backfill `dart_power_map_disclosures`를 정정값으로 저장 + 정본 `dart_disclosures`에 `updatePowerMapExtraction` 병합본을 `persistExtracted` 저장 | 동일 공통 경계 |

- **P2G 기준선의 결함(F6)**: `validateAmountStatusConsistency` 호출은 `reports.ts`에만 있었고 **`power-map.ts` 정정 경로는 전혀 호출하지 않았다**. `sourceType`과 무관하게 `HELD`/`CONFLICT`+확정 금액 등 위반 정정이 **200으로 저장**되었다(P2G 실측 `pm.invalidAmountStatus=200`; 본 보고서 P2G 기준선 스위트 19 FAIL로 재현).
- **그 외 같은 금융정보를 만지는 라우트는 정정 진입점이 아님(확인 결과)**:
  - `PATCH /api/admin/reports/:id` → `summary`·`messageHtml`만 수정(`extracted` 무변경).
  - `POST /admin/disclosures/consistency-repair` · `POST /admin/reports/correction-repair` · `disclosure-reparse` · `reclassify-adjustments` · `power-map/officers/backfill` · `collection-runs/*` 등은 파서/재수집/보정 잡으로 관리자 extracted 정정 입력을 받지 않는다(정정 API 계약 아님).
  - `updatePowerMapExtraction`(병합)과 `validateAmountStatusConsistency`(불변식, `dart-bot/parse/recipient-projection-authority.ts:847`)가 두 라우트의 공통 기반이었으며, R1A는 **두 라우트 모두** `prepareCorrection` 하나를 지나도록 통일했다. `updatePowerMapExtraction`의 직접 호출부는 `prepareCorrection` 내부 한 곳으로 수렴.

---

## 2. 공통 정정 준비·업무 검증 경계 설계 (`prepareCorrection`)

### 2.1 위치·시그니처

`artifacts/api-server/src/routes/admin/shared.ts` (두 라우트가 이미 import하는 공용 모듈, `updatePowerMapExtraction` 바로 아래):

```ts
export type CorrectionSiblingCopy = { label: string; stored: unknown };

export type CorrectionPreparation =
  | { ok: true; extracted: Record<string, unknown>;
      mergedCopies: Array<{ label: string; extracted: Record<string, unknown> }> }
  | { ok: false; status: 400; phase: "input" | "final"; error: string; amountStatusIssues: string[] };

export function prepareCorrection(input: {
  previousExtracted: unknown;
  extracted: unknown;
  siblingCopies?: readonly CorrectionSiblingCopy[];
}): CorrectionPreparation
```

### 2.2 4단계 처리 순서

| 단계 | 하는 일 | F6 요구 대응 |
|---:|---|---|
| ① 입력 객체 검증 | `extracted`·`previousExtracted`가 JSON 객체(null·배열·비객체 아님)임을 확인. 아니면 `phase:"input"` 400 | "입력 객체 검증" |
| ② 입력 불변식 검증(정규화·병합 **전 원본**) | `validateAmountStatusConsistency(extracted)` 그대로 적용 — `HELD`/`CONFLICT`(+구 `GROUP_TOTAL`/`EVENT_TOTAL`)만 허용, 보류·충돌 행에 `investmentAmount`(0 포함) 동시 존재 금지, 보류 행 대응 `amountCandidates` 근거 누락 금지, 물리 행 키(`allocationRowKey`) 불일치·중복·키-이름 충돌 시 index/이름 fallback 금지, 상태 불일치·소유권 방향 위반 금지. 위반이면 `phase:"input"` 400, **수선 없음** | 불일치 입력 조용히 수선 금지 · 물리 키 fallback 금지 · 대응 근거 누락/오연결 방지 |
| ③ 동반 저장 사본 병합 | `siblingCopies` 각각에 대해 기존 `updatePowerMapExtraction(stored, previousExtracted, extracted)` 한 번만 실행해 병합본 생성. **입력 `extracted` 객체는 정규화·치환하지 않는다**(그대로 반환) | 정규화/병합 수행 + 입력 보존 |
| ④ 최종 저장 객체 재검증 | 최종 저장 대상 전부 — `정정 extracted` + 각 `mergedCopies[i]` — 에 `validateAmountStatusConsistency`를 **다시** 적용. 위반이면 `phase:"final"` 400(`error`는 `"최종 저장값 금액 상태 일관성 오류: <라벨>: <사유>"`, `amountStatusIssues`는 라벨 접두 포함). 호출부는 이 결과가 실패면 **이력·공시·사본 어느 것도 쓰지 않는다**(입력 단계는 트랜잭션 전, 최종 단계는 트랜잭션 내 쓰기 전 반환 → 롤백/무변경) | "정규화/병합 후 최종 저장 객체 재검증" |

- **무차별 차단 방지 확인**: 금액 판정은 전부 `!== null && !== undefined`(0 통과) · 이름 비교는 기존 `compactName` 규칙 그대로 · 관계(`relationship`)·과거 비금액 필드(`legacyNote`, `historicalOnlyField`, 사본 전용 `siblingOnlyField`)는 검증 대상 아님 → `F6-02`(실제 0원)·`F6-11`(과거 비금액 필드 정정) 200 및 저장본 보존 실측.
- **오류 계약**: 두 라우트 모두 기존 reports 오류 형식을 그대로 사용 — `400 { error, amountStatusIssues: string[] }`.

### 2.3 라우트 배선

- **`reports.ts`** (`POST /admin/reports/:id/extraction-corrections`)
  1. `correctionJsonMatches(previous, extracted)`(변경 없음) 확인 직후 `prepareCorrection({previousExtracted, extracted})` → 실패 시 즉시 400(기존 `validateAmountStatusConsistency` 단독 호출 대체).
  2. `db.transaction` 안에서 행 잠금·stale 확인·`backfillRows` 잠금 뒤 `prepareCorrection({previousExtracted, extracted, siblingCopies: backfillRow ? [{label:"세력지도 사본(dart_power_map_disclosures)", stored: backfillRow.extracted}] : []})` → 실패 시 `{kind:"invalid"}` 반환(쓰기 0) → 400.
  3. 통과 시 이력 insert → `persistExtracted(row, preparedFinal.extracted, …)` → backfill 사본은 `preparedFinal.mergedCopies[0].extracted`로 update. 기존 `updatePowerMapExtraction` 직접 호출 제거.
- **`power-map.ts`** (`POST /admin/power-map/disclosures/:receiptNo/extraction-corrections`)
  1. 변경 없음 확인 직후 동일 `prepareCorrection` 입력 검증 → 실패 시 400(두 `sourceType` 공통 — P2G에서 누락됐던 관문).
  2. 트랜잭션 안 stale 확인 뒤 반대 사본을 `siblingCopies`로 넘겨 최종 재검증 — `sourceType=disclosure`면 backfill 사본(`세력지도 backfill 사본(dart_power_map_disclosures)`), `sourceType=backfill`이면 정본 사본(`공시 정본 사본(dart_disclosures)`). 실패 시 `{kind:"invalid"}` → 400(쓰기 0).
  3. 통과 시 기존 흐름 그대로 — disclosure 경로는 정본 `persistExtracted`+backfill `mergedCopies[0]`, backfill 경로는 backfill 직접 set+정본 `mergedCopies[0]` `persistExtracted`.
- `reports.ts`의 미사용 `validateAmountStatusConsistency` import, 두 라우트의 미사용 `updatePowerMapExtraction` import는 제거(공통 경계로 수렴).

### 2.4 변경 파일·패치 지문

| 파일 | 변경 | sha256(적용 후) |
|---|---|---:|
| `artifacts/api-server/src/routes/admin/shared.ts` | +91 (import 1, `prepareCorrection`/타입/헬퍼) | `6c5fe2e865886ee555d96ae0379872fa957a223f4cc3a0f3835422162fe33f4e` (59,933 B) |
| `artifacts/api-server/src/routes/admin/reports.ts` | +36/−20 | `8e74761a6427ee386c2214ab72275091aa6b344b3be891c160118418e8fba804` (85,526 B) |
| `artifacts/api-server/src/routes/admin/power-map.ts` | +43/−9 | `7dec034b4ec1e95ac4a9c2ec43744cfc8388a993f0a6a53e924e78d783e9043e` (209,097 B) |

- 패치: `r1a-from-p2g.patch` — 3파일, **16,766 B**, sha256 **`645b34b98c5e6bb3767e625f8c8f3239c1fc3c75ceca45b1277cce4c803e0352`** (`git diff d334dc7..d95fb29`)
- 기준: 제품 HEAD `2d06f523` + `cumulative-from-product-head.patch`(66파일, `517f39729e4a982f5b1ecc776dfc4995b79a3cd240a665e76b5c288d72648faf`) = P2G 트리.
- 검증: 깨끗한 P2G 트리에서 `git apply --check` **OK** → 적용 후 3/3 파일 해시 작업 트리와 일치 (`results/patch-apply-check.json`).
- 빌드 지문(최종 트리): `tsc --noEmit` exit 0(0B) · `node build.mjs` exit 0 · dist **184파일** 목록 지문 `logs/dist-files.sha256` sha256 **`a23460b98acd78de52dae9a2d4552508588f9716cba830445a18291d5a0e4101`** · `dist/app.mjs` `2e2e9751e7b3b3f3b4a4ec41f00f1aba0d7567e3e9336071c07cca903cb2925b`(6,036,744 B) · `dist/dart-bot/parse/recipient-projection-authority.mjs` `c0aa7793…`(36,733 B — P2G 보고값과 동일, R1A 무변경 모듈) · `dist/dart-bot/service.mjs` `ffcd5029…`(3,045,191 B — 최종 빌드 기준, 소스 무변경).

---

## 3. `F6-01~16 × 양쪽 경로` 실 PG18.7·실 HTTP 결과 (51/51 PASS · 단언 234/234 PASS)

- 환경: 격리 PostgreSQL **18.7**(Debian `18.7-1.pgdg13+5`, PGDG·Debian 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개) `127.0.0.1:55436`, role/db `r1a_test`, `tests/fixtures/local-db-schema.sql` 45테이블 리셋, `dist/app.mjs`를 그대로 띄워 `http.createServer(app)` 로컬 HTTP(임시 포트) — **실제 HTTP 요청/실제 PG 트랜잭션**. 비루프백은 preload egress guard로 ENETUNREACH(차단 0건 — 외부 연결 시도 자체가 없었음), 1차 시세 목록 엔드포인트만 P2G와 같은 방식으로 mock.
- 스위트: `scripts/f6_verify.mjs` (실행기 `scripts/f6_pg.py`), 결과 `results/f6-r1a-final/f6.json` (원본 HTTP 로그 `f6.http.jsonl`, node 로그 `f6-node.log`, PG 서버 로그 `postgres-server.log`, 요약 `summary.json`).
- 각 케이스는 **케이스별 새 접수번호**(`20991228{path}{seq}`)로 정본 `dart_disclosures`와 사본 `dart_power_map_disclosures`를 함께 시드(사본에만 `siblingOnlyField:"keep-sibling"` 부여)하고, **`reports` · `power-map(disclosure)` · `power-map(backfill)` 3경로**에 동일 시나리오를 각각 실행했다.
- **`F6-01~16` 48건 + 최종 재검증 반례 `F6-X` 3건 = 51건** (브리프 요구 32건+ 충족). 최종 실행 `results/f6-r1a-final` exit 0.

| 케이스 | 내용 | reports | power-map(disclosure) | power-map(backfill) | P2G 기준선(무패치) |
|---|---|---|---|---|---|
| F6-01 | 확정 정상(200) | **200 PASS** (79ms) | **200 PASS** (11ms) | **200 PASS** (7ms) | 200 |
| F6-02 | 실제 0원(200, 0 보존) | **200 PASS** (24ms) | **200 PASS** (11ms) | **200 PASS** (7ms) | 200 |
| F6-03 | 정합 HELD(200) | **200 PASS** (22ms) | **200 PASS** (10ms) | **200 PASS** (7ms) | 200 |
| F6-04 | 정합 CONFLICT(200) | **200 PASS** (15ms) | **200 PASS** (12ms) | **200 PASS** (11ms) | 200 |
| F6-05 | HELD+100(400) | **400 PASS** (3ms) | **400 PASS** (2ms) | **400 PASS** (2ms) | reports 400 / pm **200(FAIL)** |
| F6-06 | CONFLICT+100(400) | **400 PASS** (2ms) | **400 PASS** (2ms) | **400 PASS** (2ms) | reports 400 / pm **200(FAIL)** |
| F6-07 | HELD+근거 누락(400) | **400 PASS** (3ms) | **400 PASS** (2ms) | **400 PASS** (1ms) | reports 400 / pm **200(FAIL)** |
| F6-08 | 미지원 상태(400) | **400 PASS** (4ms) | **400 PASS** (3ms) | **400 PASS** (2ms) | reports 400 / pm **200(FAIL)** |
| F6-09 | 후보 물리 행 키 불일치(400) | **400 PASS** (5ms) | **400 PASS** (3ms) | **400 PASS** (2ms) | reports 400 / pm **200(FAIL)** |
| F6-10 | 키 중복/모호성(400) | **400 PASS** (3ms) | **400 PASS** (3ms) | **400 PASS** (3ms) | reports 400 / pm **200(FAIL)** |
| F6-11 | 과거 데이터 비금액 필드 정정(200) | **200 PASS** (14ms) | **200 PASS** (10ms) | **200 PASS** (7ms) | 200 |
| F6-12 | 실패 후 공시/backfill 변경 0 | **400 PASS** (4ms) | **400 PASS** (3ms) | **400 PASS** (3ms) | reports 400 / pm **200(FAIL)** |
| F6-13 | 실패 후 이력/파생 신규 변경 0 | **400 PASS** (3ms) | **400 PASS** (3ms) | **400 PASS** (3ms) | reports 400 / pm **200(FAIL)** |
| F6-14 | 유효 정정 후 실제 DB 재조회 일치 | **200 PASS** (20ms) | **200 PASS** (8ms) | **200 PASS** (14ms) | 200 |
| F6-15 | stale(409) | **409 PASS** (5ms) | **409 PASS** (4ms) | **409 PASS** (8ms) | 409 |
| F6-16 | 인증/CSRF(401/403) | **401/403/403 PASS** (7ms) | **401/403/403 PASS** (5ms) | **401/403/403 PASS** (6ms) | 401/403/403 |
| **F6-X** (추가) | **병합 후 최종 저장 객체 재검증(400)** | **400 PASS** (5ms) | **400 PASS** (5ms) | **400 PASS** (7ms) | **200(FAIL)** |

### 3.1 케이스별 실제 단언 내용

- **F6-01 확정 정상**: `previous` = `fundingAmount 1,000,000,000` + `recipientDetails[{name:"에프식스 투자조합", investmentAmount:1,000,000,000, investmentRatio:100}]` → `corrected` = 2,000,000,000/2,000,000,000. 200 + DB 정본·사본(사본은 `siblingOnlyField` 보존) 2,000,000,000 확인.
- **F6-02 실제 0원**: `fundingAmount:0`, `investmentAmount:0`, `investmentRatio:0` 정정 → 200 + DB 정본·사본 모두 **정확히 `0`**(null 아님) 보존 확인(0을 falsy로 버리지 않음).
- **F6-03 정합 HELD**: 행 `{amountStatus:"HELD", investmentAmount:null, allocationRowKey:"ROW-HELD-1"}` + 후보 `{candidateAmount:600,000,000, amountStatus:"HELD", allocationRowKey:"ROW-HELD-1"}` → 200 + DB 양쪽 사본 HELD/null/후보 600M 유지.
- **F6-04 정합 CONFLICT**: 행 `CONFLICT`, 후보 `CONFLICT`, `ownership:"INDIVIDUAL"`, 키 일치 → 200 + DB 양쪽 유지(후보 150M).
- **F6-05/F6-06**: `HELD`/`CONFLICT` 행에 `investmentAmount:100` + 대응 후보 → 400, `amountStatusIssues` 비어 있지 않음, 오류가 `"금액 상태 일관성 오류: …"`(= 입력 단계) 임을 확인.
- **F6-07**: `HELD` 행 + `amountCandidates` 키 없음 → 400 "대응하는 amountCandidates 근거가 없습니다".
- **F6-08**: `amountStatus:"PENDING"` → 400 "amountStatus 값이 올바르지 않습니다(PENDING — HELD|CONFLICT 만 허용)".
- **F6-09**: 후보 키 `ROW-HISTORICAL-999` ↔ 행 키 `ROW-CURRENT-001`(index 0·이름 동일) → 400 "물리 행 키(allocationRowKey=ROW-HISTORICAL-999)와 일치하는 recipientDetails 행이 없습니다 — 키 불일치를 index·이름으로 대체 연결하지 않습니다".
- **F6-10**: 행 2개가 같은 키 `ROW-DUP-1` + 후보 2개 → 400 "물리 행 키(ROW-DUP-1)가 recipientDetails 2개 행에서 중복됩니다 — 어느 행인지 임의 선택하지 않습니다".
- **F6-11 과거 데이터 비금액 필드**: 정본·사본 모두 `amountStatus`/`allocationRowKey` 없는 과거 레코드(`legacyNote`, `relationship:"계열회사"`, `investmentAmount:150,000,000`) → 비금액 필드(`legacyNote:"정정 노트"`, `relationship:"특수관계인"`)만 정정 → 200 + DB에 비금액 변경 반영·금액 150M 보존·사본 `siblingOnlyField` 보존.
- **F6-12 실패 후 공시/backfill 변경 0**: 실패 요청(HELD+100) 전후로 ① 정본 행·사본 행의 **전체 컬럼 스냅샷**(`to_jsonb` 정규화 해시) ② 정정 이력 수 ③ `dart_power_map_edges` 행 수·해시 ④ `dart_events` 수 ⑤ 원장 테이블 4종·`dart_power_map_graph_snapshots` 수 — **전부 동일**.
- **F6-13 실패 후 이력/파생 신규 변경 0**: 실패 요청(물리 키 불일치) 전후 스냅샷 전부 동일(이력 0건, 파생 신규 0건).
- **F6-14 유효 정정 후 실제 DB 재조회 일치**: `fundingAmount 2,500,000,000`/`investmentAmount 2,500,000,000` 정정 → 200 후 **새 DB 연결(fresh `pg.Client`)** 로 `dart_disclosures`·`dart_power_map_disclosures`를 직접 재조회 — 정본(또는 backfill 경로의 backfill)=`corrected`와 깊은 일치, 사본=병합본(`{...corrected, siblingOnlyField}`)과 깊은 일치, 금액 2.5B, `GET …/extraction-corrections` 이력 1건의 `previousExtracted`·`correctedExtracted`·`reason` 일치, 응답 `extracted.fundingAmount` 일치.
- **F6-15 stale**: 저장본과 다른 `previousExtracted`(`fundingAmount:999`) → 409, 이력 0, DB 무변경.
- **F6-16 인증/CSRF**: ① 쿠키·CSRF 없음 → **401** ② 쿠키만(CSRF 헤더 없음) → **403** ③ 잘못된 CSRF 토큰 → **403** — 3회 모두 이력 0·DB 무변경.
- **F6-X (병합 후 최종 재검증 반례)**: 입력은 **정합**(과거 호환 키 없는 행 `HELD`/null + 키 없는 후보)이지만 반대 사본이 같은 행에 물리 키 `ROW-SIBLING-KEY-1`을 보유. 병합 결과는 "키 있는 행 + 키 없는 후보"가 되어 index/이름 fallback 대상이 된다 → **400 `"최종 저장값 금액 상태 일관성 오류: <사본 라벨>: … 후보에 allocationRowKey가 없으나 대응 행 … 물리 키가 있습니다 — 약한 신원으로 키 있는 행에 연결하지 않습니다"`**, 이력 0·DB 무변경. `reports`·`pm-disclosure`는 사본 라벨 `세력지도 사본(dart_power_map_disclosures)`, `pm-backfill`은 `공시 정본 사본(dart_disclosures)`로 확인.

### 3.2 P2G 기준선 대비 (수정 전 → 후)

- **P2G 기준선**(제품 HEAD + 66파일 cumulative, R1A 미적용) 동일 스위트: **32/51 PASS · 19 FAIL** (`results/f6-baseline-p2g/f6.json`):
  - `reports`: **F6-X 200**(입력만 검증하고 병합 후 최종 저장본은 미검증)
  - `power-map(disclosure)`·`power-map(backfill)` 각각: **F6-05·06·07·08·09·10·12·13·X 9건씩 18건 200 수용(FAIL)** — power-map 정정 경로에 검증 자체가 없었음(F6 원 보고 결함 재현).
- **R1A 적용 후 최종**: **51/51 PASS**(234/234 단언) · exit 0 (`results/f6-r1a-final`).

---

## 4. 신규 변이 검증 (F6)

격리 트리에서 변이 → `tsc --noEmit`·`node build.mjs` → 동일 `f6_pg.py run`(새 PG18.7·45테이블 리셋·동일 스위트) → 결과 저장 → 원복(`git checkout`) → 재빌드 → 최종 51/51 재확인. 결과 `results/mutations.json` 및 각 `results/mut*/`.

| 변이 | 내용 | dist/app.mjs sha256(변이 빌드) | 결과 | KILLED 판정 |
|---|---|---|---|---:|
| **M1** 공통 입력 검증 제거 | `prepareCorrection` 입력 단계 `validateAmountStatusConsistency` 결과를 빈 배열로 대체 | `970dbf99…` | 27/51 · **24 FAIL** — F6-05~10·12·13 ×3경로 전부(400이지만 `"최종 저장값…"` 문구 → 입력 단계 거부 아님/검증 누락 검출) | **KILLED** |
| **M2** 최종 저장 객체 재검증 제거 | `prepareCorrection` 최종 검증 대상 배열을 비움 | `7e9763ff…` | 48/51 · **3 FAIL** — `F6-X` ×3경로가 200 수용(입력은 정합이므로 병합 후 재검증이 없으면 통과해 버림) | **KILLED** |
| **M3** 정규화 단계 조용한 수선 | 입력 위반 시 거부 대신 `HELD`/`CONFLICT` 행의 `investmentAmount`를 null로 자동 치환 후 진행 | `dcfc8297…` | 27/51 · **24 FAIL** — F6-05·06·12 ×3경로 **200 수용**, F6-07~10·13은 입력 단계 문구 위반 | **KILLED** |
| **M4** power-map 경로 공통 검증 미호출 | `power-map.ts`를 P2G 원본(`d334dc7`)으로 되돌림(reports 검증은 유지) | `73c1ea8c…` | 33/51 · **18 FAIL** — `pm-disclosure`·`pm-backfill` 각 9건(F6-05~10·12·13·X) 200 수용, `reports` 17/17 PASS | **KILLED** |

- 원복 후 `git status --porcelain` 공백(추적 파일 무변경), `tsc` exit 0, `build.mjs` exit 0, 최종 빌드(`2e2e9751…`)에서 **51/51 PASS** 재확인(`results/f6-r1a-final`).
- P2G 기준선 자체도 상기 M1·M2·M4와 같은 실패 양상(§3.2)으로, "reports만 검증·power-map 미검증"과 "병합 후 미검증"이 실제 결함이었음을 보인다.

---

## 5. 회귀 검증

| 시험 | 결과 | 비고 |
|---|---:|---|
| `test/d03-p1d-structural-fixes.test.mjs` · `d03-p2c-identity-evidence.test.mjs` · `d03-p2a-price-regression.test.mjs` (DB 비의존, 최종 dist) | **68/68 PASS** (14+36+18) | `logs/d03-unit-final.log` — P2G 통합 결과와 동일 |
| 기존 `admin-power-map-api.test.mjs` 「세력지도 원천 정정은 정상·backfill 선택과 stale 충돌 및 보강 메타데이터를 보존한다」 (실 PG18.7) | **PASS 1/1** (`results/reg-pm-correction-final`) | HTTP 6콜, exit 0 |
| 기존 `admin-reports-api.test.mjs` 「원문 대조 추출값 정정은 이전·수정값과 사유를 기록하고 세력지도 중복 자료에도 반영한다」 (실 PG18.7) | **FAIL 1/1 — P2G 기준선과 동일한 기존 기대 불일치** | POST **200**(응답 정상) 후 테스트 `deepEqual`에서 `enforceValueDomain` 효과인 `lowestAdjustmentPrice: null` 1필드 차이. **P2G 기준선(`results/reg-reports-correction-baseline`)에서도 동일 실패**(동일 diff) — R1A 유발 아님, P2G 보고서에 기재된 기존 항목 |

- 그 밖에 이번 변경은 `routes/admin/{shared,reports,power-map}.ts` 3파일만 수정 — 수집·파서·렌더·골든 경로 코드 무변경(`dist/dart-bot/parse/recipient-projection-authority.mjs` 해시 `c0aa7793…` P2G 보고값과 동일; `service.mjs` 등 다른 엔트리는 소스 무변경).

---

## 6. 경계·자원·정리 확인

- **제품 저장소 `/workspace/dart`**: HEAD `2d06f5234018261301610ca72474a69fda299223`, `git status --porcelain` = `?? BLOCKED.md` · `?? reports/` (작업 전후 동일, 쓰기·커밋·푸시·PR 0).
- **기존 동결 증거 무변경**: `d03-p0a` 6/6 · `d03-p1d` 16/16 · `d03-p2a` 41/41 · `d03-p2b` 30/30 · `d03-p2c` 26/26 · `d03-p2d` 139/139 = **258/258 OK**, `d03-p2g` **44/44 OK**, 해당 폴더 내 18:26 이후 수정 파일 **0**. `cumulative-from-product-head.patch` sha256 `517f3972…` 유지.
- **샌드박스 실 PG18.7**: `127.0.0.1:55436`, role/db `r1a_test`, 45테이블 스키마 리셋. 모든 실행 후 `pg_ctl -m fast stop` rc **0**, `postmaster.pid` 없음, 포트 **55436 FREE**(종료 후 재확인).
- **자원(17 샘플)**: PGDATA 최대 **74.4MiB** + sysroot **72.2MiB** + 빌드 트리 **249.1MiB**(dist 소스맵 포함) = **395.7MiB** (1.0GiB 상한 이내; `.tmp/d03_r1a` 삭제 전 실제 `du -sh` 437M) · MemAvailable 최저 **2.314GiB** · 디스크 여유 최저 **222.2GiB**.
- **임시 정리**: `/workspace/.tmp/d03_r1a`(트리·pgdata·sysroot·deb·applycheck) **삭제 확인**.
- **외부 통신·운영 DB**: 비루프백 egress 차단 로그 **0건**(외부 연결 시도 0), 운영 DB 접속 0, 실 텔레그램 발송 0.

---

## 7. 남은 한계·참고

- 실 운영 DB·실 DART 수집·실 발송은 수행하지 않았다(격리 PG18.7 합성 데이터 + 로컬 HTTP만).
- `admin-reports-api` 정정 기존 시험의 `lowestAdjustmentPrice: null` 1필드 기대 불일치는 P2G 기준선과 동일한 **기존** 사항으로 P2G 보고서 §2.4의 잔여 항목이다(R1A 범위 밖, 무수정).
- 이번 R1A 패치는 **P2G 통합 트리 기준**(`r1a-from-p2g.patch`)이며, P2G 통합 패치(`66파일`)와 함께 적용해야 한다. 제품 HEAD 직접 적용 패치는 R1-G(최종 단일 지문) 단계에서 합산 확인 대상.
- 값 도메인(`enforceValueDomain`) 등 `persistExtracted` 자체의 저장 규칙은 변경하지 않았다(admin 정정은 기존대로 `applyGuards:false` + 값 도메인만 통과).
- `F6-16`은 401/403/403(무쿠키·CSRF 누락·잘못된 CSRF)만 확인했고 실제 세션 발급 흐름(인증코드)은 시험하지 않았다(기존 `admin-auth-api` 범위).

---

## 8. 산출물 목록 (자기 제외 비순환 `SHA256SUMS.txt`)

```
downloads/d03-p2r1-a-f6-correction-20261228/
  00-P2R1A-F6-REPORT.md                (본 보고서)
  r1a-from-p2g.patch                    (P2G 트리 기준 3파일, 16,766 B, sha256 645b34b9…)
  scripts/
    f6_verify.mjs                       (F6-01~16 + F6-X × 3경로 실 HTTP 검증 스위트)
    f6_pg.py                            (격리 PG18.7 initdb/기동/스키마 리셋/실행/종료 러너)
    f6_egress_guard.mjs                 (비루프백 ENETUNREACH preload)
    f6_http_probe.mjs                   (fetch 호출 JSONL 계측)
  results/
    f6-r1a-final/                       (최종 51/51 PASS — f6.json, f6.http.jsonl, f6-node.log, postgres-server.log, summary.json)
    f6-baseline-p2g/                    (P2G 기준선 32/51 — 결함 재현 19 FAIL)
    f6-matrix.json                      (케이스×경로 최종/기준선 결과표)
    mutations.json · mut1-input-validation-removed/ · mut2-final-revalidation-removed/
    mut3-silent-repair-normalization/ · mut4-power-map-validation-removed/   (변이별 f6.json·로그)
    reg-pm-correction-final/            (기존 power-map 정정 시험 1/1 PASS)
    reg-reports-correction-final/ · reg-reports-correction-baseline/   (기존 reports 정정 시험 동일 실패 대조)
    fingerprints.json                   (패치·소스·dist·빌드 지문)
    patch-apply-check.json              (깨끗한 P2G 트리 apply --check·해시 일치)
    resource-summary.json · resource-samples.jsonl · resource-and-cleanup.json
  logs/
    tsc-final.log (0B, exit 0) · build-final.log · build-baseline-p2g.log · build-mut1~4.log
    d03-unit-final.log (68/68) · f6-node-final.log · initdb.log · dist-files.sha256 (184파일 목록)
  SHA256SUMS.txt                        (자기 제외 비순환)
```
