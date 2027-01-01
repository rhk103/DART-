# D-03 EXT-FC-02 최소교정 — 시험·빌드 결과

- 후보: commit **`f19c3d804e9ef54a599fe161543f423109d30f55`** · tree **`dd7bbeec24dd8422c2d22c425a6af4334c8cdbfe`**
- 부모: `d82c7b64a320a0b51e5944ffef82486a5d1aaca6` · **부모 tree `f1c8c5c1596b2bb69f206cdb880cf3e992f2a50a`** (v8.64 감사 기준 후보 `d31d46f`의 tree를 로컬 패치에서 바이트 동일 재현)
- base: `2d06f5234018261301610ca72474a69fda299223` (tree `95eee996…`)
- 변경: 후보 대비 **6파일** (`A1 / M5 / D0`, +433/−43) — `capital-ledger-store.ts`, `disclosure-eligibility.ts`, `service.ts`, 신규 `d03-fc02-economic-identity-rule.test.mjs`, `disclosure-eligibility.test.mjs`, `track-a-eligibility-api.test.mjs`
- base 대비 누적: **143파일 (`A 76 / M 67 / D 0`)**
- 원본 증분 패치: 43,611 B · sha256 `d828b2a59871ee951e56cec003fa5fe1ddddf025f84a6fab67c4fa9dd50affe0` (실 식별자 0회 — 마스킹 불필요, 게시본과 바이트 동일)
- 원본 누적 패치(로컬 전용): 2,985,693 B · sha256 `9f7c3ce466f70c9057dd4760bf09f04d8ba5dd58ecc6d23ee4eee10ecf1dbeb1`
- 공개 마스킹 누적 패치 `02b-FULL-BASE-TO-CANDIDATE-PATCH.diff`: 2,985,762 B · sha256 `b6a786a06b8f53c3355ac004928947265de7106bb2cf6e8c6450ad14b0787a32` (실 접수번호 118 · corp_code 2 · 회사명 94회, 34파일 마스킹 → 재스캔 0)

## 1. 타입검사·빌드

| 항목 | 결과 |
|---|---|
| `tsc --build` (libs) | rc 0 |
| api `tsc -p tsconfig.json --noEmit` | rc 0 |
| admin `tsc --noEmit` | rc 0 |
| api `node ./build.mjs` | rc 0 · dist **198파일** · manifest sha256 `347591281de36f2358bd341af5de3252d52d6f350989837df85477fadd7d8f43` |
| `app.mjs` | 6,439,349 B · sha256 `8bf41738a90cea2b03ed57490e060a4b354e405c4a0f93a9154008ee2714e5f8` |
| `dart-bot/service.mjs` | 3,234,086 B · sha256 `f5d5a66417c8da9af7ef348d2bafc55c98e9cb7adcb786b3a296e57106488add` |
| `dart-bot/disclosure-eligibility.mjs` | 30,165 B · sha256 `ff25c662ecaf053d8d34097c180c7f60091adbd3895f7b19b9dd3f15527fef41` |
| `dart-bot/capital-ledger-store.mjs` | 95,141 B · sha256 `266b68058d43646c12b7266b51cf9f5c1299c071ac8770e80f6f6541fabfc542` |
| `index.mjs` | 6,741,114 B · sha256 `8206c1ac576ff1f23e35ea870a29f04fc7bee4b561950f5aa245a22c9c9e5eae` · **stamp `version=20270101-2246 commit=f19c3d8 buildTime=2027-01-01T22:46:10+09:00`** |
| admin dist | UI 무변경 — 재빌드 안 함(관리자 dist는 소스 시험으로만 검증, 기존 빌드 계약 유지) |

## 2. 영향 회귀 (격리 폐기 PG 18.7 · 클린 스키마 46테이블 + Track C 마이그레이션, 실행별 클러스터 폐기 확인)

| 묶음 | 결과 | 비고 |
|---|---|---|
| **API 표적 29파일** | **245 / 245 PASS** (rc 0) | 기존 28파일 233 + 신규 규칙 회귀 11 + `disclosure-eligibility` 양성 대조 1 = +12 |
| **Admin 전체 63파일** | **378 / 378 PASS** (rc 0) | 계약 변경 영향 확인 |
| **R17-G 지정 27파일** | **417 / 417 PASS** (rc 0) | 공통 금융 경로 회귀 |
| **golden63** | **63/63 문서 · changedDocs 0 · changedFields 0** | R17-G 기준선 sha256 `02534ba7…` 대비 |
| 규칙 단독(비DB) | 2파일 **33 / 33 PASS** | `04b-FC02-A-RULE-UNIT-TESTS.json` |

상세: `08-REGRESSION-RESULTS.json`

### EXT-FC-02-A 규칙 회귀 (신규 `d03-fc02-economic-identity-rule.test.mjs`, FC-A01~A11)
- FC-A01 **양성 대조**: 발행결정 공시 2건이 서로 다른 정정 계열에서 현재 유효(정정 없음) → `DISTINCT_OBLIGATION`, 두 행 모두 소비.
- FC-A02~A04 **부정 대조**: 접수번호만 상이 / 발행일만 상이 / 둘 다 상이해도 검증 근거 없음 → `UNRESOLVED`·`HOLD_ECONOMIC_IDENTITY`, 확정 소비 0.
- FC-A05 발행결정이 아닌 문서(전환가액조정·발행결과·증권신고서·행사/소각·기타·정정만·문서없음) → 미확정.
- FC-A06 정정 표기·다른 문서의 정정·비최신 문서 → 미확정 / 같은 정정 계열·상호 정정 연결 → `SAME_OBLIGATION`(확정 합산 금지).
- FC-A07 한 구성원 쌍이라도 미확정이면 같은 회차의 다른 인스턴스 전원 보류(부분 소비 금지).
- FC-A08 같은 인스턴스 중복 접기(대표 1건) 기존 계약 유지 + 별개 인스턴스는 근거 있을 때 각각 소비.
- FC-A09 문서 역할 분류 / FC-A10 공시 메타 → 근거 변환 / **FC-A11 판정 모듈에 그룹 번호(`G05` 등) 하드코딩 없음**.

### 기존 시험 갱신 2건 (근거 보강에 따른 계약 변경)
- `disclosure-eligibility.test.mjs`: 종전 "다른 인스턴스 = 별개 의무" 시험을 **근거 없으면 보류**로 바꾸고, 검증 근거 양성 시험을 추가(+1).
- `track-a-eligibility-api.test.mjs`: 종전 픽스처 회차 4(접수·발행일만 다름, 공시 레코드 없음)는 이제 보류 → `ledgerBondsHeldCount` 5, 적격 회차 `[1]` + **양성 대조 회차 6**(발행결정 공시 2건) 두 인스턴스 모두 소비 `[1,6,6]` 검증.

## 3. EXT-FC-02-C 실제 소비 경로 재측정 (`05-FC02-C-ACTUAL-CONSUMPTION-VERIFY.json`)

후보 자신의 dist 모듈·SQL 로더·API 서버를, 로컬 보존 운영 덤프 사본을 복원한 폐기 PG 18.7에서 실행해 측정(외부 수집 0, 실발송 0, egress 차단 시도 0, 클러스터 폐기 확인). 출력은 지문만.

| 경로(실제 후보) | 측정 |
|---|---|
| JS 게이트 `applyTrancheEligibility` (2,003행) | 적격 1,755 · 보류 248 · **확정 44,315,070,069,675원** |
| 메인 로더 `loadLedgerBondTranchesWithState` (842사) | 적격 1,755 · 보류 248 · 확정 44,315,070,069,675원 · 불일치 **0** |
| 원장 요약 `readLedgerOutstandingForCorp` (842사) | 적격 1,755 · 보류 248 · 확정 동일 · 상태·건수 불일치 **0** |
| 오버행 요약 `readVerifiedOverhangByCorp` (842사) | 적격 1,755 · 보류 248 · 확정 동일 · 불일치 **0** |
| 공개 API `/api/public/disclosures/:id` (8그룹 6사) | 8그룹 구성원 중 확정 노출 **0** · 관리자와 건수·상태·`ledgerBondsHeldCount`·`ledgerBalanceStatus`·`ledgerBalanceConfirmed` 패리티 100% · 게이트와 일치 |
| 관리자 API `/api/admin/reports/:id` (동일) | 동일 결과 |
| Telegram 첨부 `attachLedgerBondTranches` (6사) | 로더와 일치 · 8그룹 구성원 소비 **0** |
| SQL↔JS 판정 동치 (2,003행, 독립 SQL 분류식 대조) | 불일치 **0** |

### 8 우선 그룹 (G05/06/08/09/13/14/15/21) — 확정 0 · 보류 1,661.64억

| 그룹 | 기존 제외액 | 양수 잔액 합 | 후보 판정 | 확정 소비 | 보류 |
|---|---:|---:|---|---:|---:|
| G05 | 150.10억 | 250.10억 | UNRESOLVED | 0 | 250.10억 |
| G06 | 110.00억 | 220.00억 | UNRESOLVED | 0 | 220.00억 |
| G08 | 100.00억 | 150.01억 | SAME_OBLIGATION | 0 | 150.01억 |
| G09 | 100.00억 | 150.01억 | SAME_OBLIGATION | 0 | 150.01억 |
| G13 | 90.00억 | 180.00억 | UNRESOLVED | 0 | 180.00억 |
| G14 | 110.00억 | 220.00억 | SAME_OBLIGATION | 0 | 220.00억 |
| G15 | 90.00억 | 131.52억 | UNRESOLVED | 0 | 131.52억 |
| G21 | 180.00억 | 360.00억 | UNRESOLVED | 0 | 360.00억 |
| **합계** | **930.10억** | **1,661.64억** | — | **0** | **1,661.64억** |

16행 전부 `HOLD_ECONOMIC_IDENTITY`. 기존 제외액 930.1억·양수 합 1,661.64억은 감사 수치와 정확 일치(대상 지문 16/16 사전 A01과 일치).

### 전체 데이터셋 영향
- 중복 21그룹 42행: 전부 미확정/동일로 보류 → **`unresolved_confirmed_consumption_krw = 0`** (허용 false).
- 교정 전(제거된 OR 규칙)에는 이 중 26행(합 1조 1,752.55억)이 확정 소비됐다 → **그 26행이 전부 보류로 이동**했고, 교정으로 새로 확정 소비된 행은 **0**(신규 적격 ⊆ 기존 적격).
- 초과 보류 없음: 단독 인스턴스 정상 행 등 나머지 1,755행은 그대로 소비(임의 삭제 0). 미확정 보류 총합 4조 1,227.34억(다른 기존 보류 사유 포함 248행).

## 4. EXT-FC-02-B 분석 스크립트 적층 분리 (`04-FC02-BC-ECONOMIC-IDENTITY-PRIORITY8.json`)

- (a) 원문 존재/완전성: 그룹별 `none 6 / partial 2 / both 0` — **존재만으로 확정 금지**.
- (b) 계약 대조: `performed false` / `NOT_PERFORMED_NO_CONTRACT_TEXT_EXTRACTION` — 이 스크립트는 원문 본문을 읽지 않음.
- (c) 독립 채무 판정: **8/8 `NOT_CONFIRMED_CONTRACT_COMPARISON_NOT_PERFORMED`** — 확정은 (b) 수행·`DISTINCT_OBLIGATION`과 (c) 후보 판정 `DISTINCT_OBLIGATION`이 모두 참일 때만 가능.
- `newRuleEligibleCount`는 구성원 수 프록시가 아니라 **후보 `applyTrancheEligibility` 실제 출력**(8그룹 합 0)으로 산출.
