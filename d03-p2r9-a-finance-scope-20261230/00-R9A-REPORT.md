# 🛡️ D-03 P2-R9-A — 신주 수 범위·복합 종류 겹침·단가 의미 교정 보고서

- 작성: 2026-12-30 (Asia/Seoul) · D-03 P2-R9-A
- 대상: 외부 독립 기술감사 의견서 **`v8.39`**(`downloads/d03-v839-audit-reply-20261230.txt`, sha256 `9950a5cce668308762d814d076ec378288c24d3a5821e51f19a4a0cb31e70c8a`) §7.2~7.6 · §8 · §8.1 · §23.1 중 **`parse/*` 영역 `EXT-R8-02`(BLOCKER) · `EXT-R8-03`(MAJOR) · `EXT-R8-03B`(MAJOR)**
- 기준선: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223`(tree `95eee996…`) + R8-G 통합 누적 패치 `cumulative-r8-from-head.patch`(sha256 `4d9373b8…`, 99파일) → 격리 트리 `/workspace/.tmp/d03_r9a/dart`에서만 작업(종료 후 삭제)
- 산출물: `/workspace/downloads/d03-p2r9-a-finance-scope-20261230/` — `00-R9A-REPORT.md` · `r9a-from-r8g.patch` · `results/` · `logs/` · `scripts/` · 자기 제외 비순환 `SHA256SUMS.txt`
- **지시 경계(1안 확정)**: R9-A는 `parse/*` 3건만 교정. `EXT-R8-04`·`EXT-R8-05`(둘 다 `routes/admin/shared.ts`에만 존재)는 `shared.ts` 단독 소유자 **R9-B로 이관** — 이관 사실과 반례 분석은 **부록 A**에만 기록. `routes/admin/*` · `lib/correction-history-snapshot.ts` · `scripts/rollback_guard.mjs` · `/workspace/dart` 무수정, DDL 0건.

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 산출 패치 | **`r9a-from-r8g.patch`** — 2파일(`parse/` 1파일 수정 + 신규 ZH 시험 1파일) · **51,364 B · 920줄** · sha256 **`2ce8385a04b2cda9595b79ff586a36d039fe3e4269b4fd8d364fd561cd0910d1`** · 깨끗한 R8-G archive에 `git apply --check` rc 0 → 적용 후 `diff -rq` **0줄** |
| 수정 파일 | `artifacts/api-server/src/dart-bot/parse/financial-fact-identity.ts`(+224/−30, sha256 `0edfab8d…`) + 신규 `artifacts/api-server/test/d03-r9a-finance-scope-zh.test.mjs`(ZH-01~18, 27,324 B, sha256 `f49c32e9…`) |
| 교정 전 반례 재현 | R8-G 소스 + ZH 시험: **ZH 18시험 중 14 FAIL / 4 PASS**(PASS 4건은 대조군 ZH-10·12·13·18) · ZG 15/15 · ZH-15 전체 판독기 종단에서 `newShares` 500,000(정상 600,000) 그대로 재현 |
| 교정 후 신규 시험 | **ZH-01~18 18/18 PASS · ZG-01~15 15/15 PASS** |
| 지정 회귀 20종 | ZH 18 · ZG 15 · **ZF 18 · ZE 18 · ZC 18 · R5-A 30** · ZB/FB 22 · ZA 10 · P2-A 18 · PX 4 · P2-C 36 · P1-D 14 · R1-B 6 · parser-root-cause 17 · dart-golden 14/14 diff 0 · parse-golden-corpus 3/4(기존 불일치 88 동일) · R5-C 11 · R6-C 14 · R7-C 8 · R8-C 11 — 전건 PASS(기존 불일치 제외) |
| 골든63 | **changedDocs 0 · changedFields 0** (R8-G `golden63-r8g.json` 대비, 63문서) |
| 전체 `node --test` | 219파일 4분할 · **1,569 tests · 1,499 PASS · 59 FAIL · 11 SKIP** (= R8-G 1,551/1,481/59/11 + ZH 18) · **신규 실패 0 · 해소 0 · 누락 0** · `--test-force-exit` 미사용 |
| 정적·빌드 | 루트 `tsc --build` rc 0(0B) · 루트 `tsc --noEmit` rc 0(0B) · api `tsc --noEmit` rc 0(0B) · api `node ./build.mjs` rc 0 → dist **194파일**(`version=20261230-1324 commit=27fe57a buildTime=2026-12-30T13:24:56+09:00`) |
| 신규 변이 시험 | **20 등록 · 20 KILLED · 0 SURVIVED · 0 ANCHOR_FAIL** · 기대 검출 케이스 전건 명중 · 원복 후 소스 sha256 동일(`0edfab8d…`)·작업 트리 clean |
| 경계·정리 | `/workspace/dart` HEAD·tree·status 무변경(작업 전후 `?? BLOCKED.md`, `?? reports/` 동일) · 허용 범위 외 수정 0 · GitHub/CI/운영 DB/IAAS 접촉 0 · 외부 네트워크 0 · `/workspace/.tmp/d03_r9a` 삭제 완료(잔여 0) |

---

## 1. 필수 교정 항목 — 교정 전 반례 → 교정 후

교정 전 재현은 수정 소스를 `r8g` 태그로 되돌린 뒤 dist를 재빌드해 실행했다(`logs/test-d03-r9a-zh-prefix.log`, `results/counterexamples-pre-fix.json`). 복원(`r9a` 태그) 후 재빌드·재실행(`logs/test-d03-r9a-zh-postfix.log`, `results/counterexamples-post-fix.json`), 소스 sha256 바이트 동일 확인.

| # | 결함 | 교정 전 (R8-G) | 교정 후 (R9-A) |
|---:|---|---|---|
| 1 | **EXT-R8-02 BLOCKER** — 보통주식 100,000 + 제1종우선주식 300,000 + 제2종우선주식 200,000 + 기타주식(상위 합계) 500,000 | `resolved` **500,000** — 첫 TOTAL 하나만 합산 입력 → 보통주식 100,000 소실 (ZH-01·ZH-15 종단 동일) | `resolved` **600,000** · `crossCheck` total 500,000 = componentSum 500,000 · matched true · `parentIdentity` "기타주식" |
| 2 | **EXT-R8-02** — 입력 순서 24순열 | 모든 순열 500,000(역할은 동일) | 모든 순열 **600,000** · 역할 `{보통주식: COMPONENT, 기타주식: TOTAL, 제1종우선주식: COMPONENT, 제2종우선주식: COMPONENT}` 동일 |
| 3 | **EXT-R8-02** — 복수 독립 상위 합계(보통주 계열 10만+10만=보통주식 20만, 우선주 계열 30만+20만=기타주식 50만) | `resolved` **500,000** (첫 TOTAL 하나만) · `crossCheck` 단일 객체가 마지막 결과로 덮임 | `resolved` **700,000** · `crossChecks` **2건**(보통주식 200,000/200,000 · 기타주식 500,000/500,000, 각 matched) · `crossCheck = crossChecks[0]` |
| 4 | **EXT-R8-02** — 전체 합계만 안전 정수 초과(보통주식 9,007,199,254,740,991 + 우선 계열 상위 500,000) | `resolved` **500,000** (초과가 보이지 않음 — 교정 전 모집단 축소로 검사 무력화) | **`held-unsafe-integer`** · `value: null` · `unsafe-integer-sum` · 권한 `newShares: HELD` |
| 5 | **EXT-R8-03** — 복합 라벨 `제1종·제2종 우선주식` 500,000 ↔ `제2종우선주식` 200,000 | 관계 **`DISTINCT`** → `resolved` **700,000** (독립 합산) | 관계 **`OVERLAP`** → **`held-conflict`** · `value: null` · `share-granularity-overlap-unproven` · 동값(200,000+200,000)이면 반복 1회 **200,000** |
| 6 | **EXT-R8-03** — `제1종·제2종 우선주식` 500,000 ↔ `제2종·제3종 우선주식` 300,000 | 관계 **`DISTINCT`** → `resolved` **800,000** | 관계 **`OVERLAP`** → **`held-conflict`** · `value: null` · `share-granularity-overlap-unproven` |
| 7 | **EXT-R8-03** — 번호 집합은 같고 나열 순서만 다름(제1종·제2종 ↔ 제2종·제1종) 및 부분 집합 입력 순서 반전 | 부분 집합 쌍이 순서와 무관하게 `resolved` **700,000** | 두 표기 모두 **`UNKNOWN`**(교환 대칭) · 동값 결합 `held-conflict / share-identity-unproven` · 부분 집합 쌍은 입력 순서 반전에도 같은 `held-conflict` |
| 8 | **EXT-R8-03** — 복합 라벨이 세부 합과 정확히 일치(제1종 300,000 + 제2종 200,000 + `제1종·제2종 우선주식` 500,000) | 관계 DISTINCT → `resolved` **1,000,000** (복합 라벨 + 세부 이중 합산) | `resolved` **500,000** · 상위 합계 교차검증(TOTAL) · 불일치(400,000)는 `held-conflict / share-granularity-overlap-unproven` |
| 9 | **EXT-R8-03B** — 단가 `제1종우선주식` 2,000 · `제2종우선주식` 3,000 · `우선주식` 5,000 | `우선주식` 에 **`aggregationRole: TOTAL`** (2,000+3,000=5,000 합산 상위로 오표시) | `우선주식` **`UNKNOWN`** · 세부 2건 `COMPONENT` · 단가 그룹에 **TOTAL 역할 0건** |
| 10 | **EXT-R8-03B** — 포괄 라벨 `기타주식` 5,000 ↔ 세부 2,000·3,000 | `기타주식` **`TOTAL`** 오표시 | `기타주식` **`UNKNOWN`** · 세부 2건 `COMPONENT` · TOTAL 0건 |

- 대조군(교정 전 PASS 4건): ZH-10(가격 충돌·수량 정상), ZH-12(HELD 권한 복사·재구성), ZH-13(증권별 단가·반복 1회·UNKNOWN 쌍), ZH-18(발행가·수량·조달금액 종단 회귀). 교정 후에도 전건 PASS — 양방향 보존 확인.
- ZH-04(상위·세부 불일치 보류)는 `crossChecks` 필드가 없던 교정 전 코드에서 `undefined !== []` 로 FAIL했고, 교정 후 통과한다.

---

## 2. 항목별 교정 설계와 코드 위치

모든 수정은 `artifacts/api-server/src/dart-bot/parse/financial-fact-identity.ts` 한 파일(공개 `structured` 계약·다른 파일 수정 0).

### 2.1 EXT-R8-02 (BLOCKER) — 상위 합계를 사건 전체 총액이 아니라 **연결 요소 기여액**으로

- `resolveShareComponents()` (L370~472)
  - 연결 요소(OVERLAP union-find)마다 **기여액** `contributions[]` 를 산출: 독립 세부 1개 요소 = 그 값, 범위 라벨 단독 요소 = 그 값, 입도 겹침 쌍(같은 값) = 그 값, 상위 합계 요소 = **상위 값 1회**(= 세부 합, 이중 합산 금지).
  - 기존 `const totalKey = ...find(TOTAL)` 후 **첫 TOTAL 하나만** 합산하던 분기 삭제 → `checkedSafeIntegerSum(contributions)` 로 **모든 독립 연결 요소 기여액의 안전 합계**(§7.6 권고 구조).
  - `parentCheck` 단일 객체 → **`parentChecks[]`** 전건 보존(`parentIdentity` · `memberIdentities` · `total` · `componentSum` · `matched`). `assignment.parentCheck` 는 첫 항목(호환).
  - 세부 증권끼리만 OVERLAP 으로 이어진 요소는 어느 쪽이 상위·동일인지 미입증이라 `held("share-granularity-overlap-unproven")` (방어 가드).
- `aggregateNewShares()` (L592~688)
  - `crossChecks: FinancialFactCrossCheck[]` 를 연결 요소별로 생성(각 `evidence` 는 해당 요소의 셀만 필터, `parentIdentity` 포함). `crossCheck = crossChecks[0] ?? null` 로 기존 ZG-02 호환.
  - 반환값의 `value` 는 `resolution.total`(전체 기여액 합).
- `FinancialFactCrossCheck.parentIdentity?` · `FinancialFactAggregation.crossChecks[]` 인터페이스 추가 및 모든 생성 지점(`emptyAggregation`·`held`·`aggregateFunding` 3곳)에 `crossChecks` 반영.

### 2.2 EXT-R8-03 — 종류 번호 집합의 **부분 겹침** 경계

- `shareClassNumbersOf()` (L246): 번호를 중복 제거·정렬한 집합으로.
- `isCompositeShareClassLabel()` (L257 신설): 번호가 2개 이상인 복합 라벨(`제1종·제2종 우선주식`)을 **범위 라벨**로 분류 — `resolveShareComponents()`·`resolvePriceComponents()` 의 `isGeneral` 에 포함(세부 증권과 같은 지위로 독립 합산하지 않는다).
- `shareSecurityRelationOf()` (L296~308): 번호 집합이 양쪽에 있을 때
  - 서로소 → `DISTINCT` (명시적 독립만)
  - 집합 동일·표기만 다름(나열 순서·조건 어휘) → `UNKNOWN` (동일/독립 미입증)
  - 부분 교집합(`제1·제2종 ↔ 제2종`, `제1·제2종 ↔ 제2·3종`) → **`OVERLAP`** (교정 전 `DISTINCT`)
- 복합 라벨은 `resolveShareComponents()` 에서 다른 범위 라벨과 같은 상위 후보 규칙을 탄다: 세부 합과 정확히 일치할 때만 `TOTAL`(1회 기여·교차검증), 부분 종류 1개와 값이 다르면 `held`, 세부 합과 불일치면 `held`.

### 2.3 EXT-R8-03B — 단가는 **비가산**: `resolvePriceComponents()` 분리

- `annotateAggregationRoles()` (L948~1109)에서 `ISSUE_PRICE` 를 신주 수 그룹(`shareGroups` → `resolveShareComponents`)에서 분리해 **`priceGroups` → `resolvePriceComponents()`** 로 라우팅.
- `resolvePriceComponents()` (L870~934 신설)
  - 같은 신원의 다른 값 충돌 → 전부 `UNKNOWN`(기존 검사 유지).
  - `UNKNOWN` 신원 쌍 → 전부 `UNKNOWN`(`price-identity-unproven`).
  - OVERLAP 연결 요소에서 **모든 값이 같으면** 입도만 다른 같은 단가 = 반복 1회(첫 셀 `COMPONENT`, 뒤 `REPEATED_EVIDENCE`) — 합산 아님, **TOTAL 없음**.
  - 값이 다르면 가산 상위 판정을 하지 않는다: 범위 라벨(일반·포괄·복합)은 `UNKNOWN`, 명시적으로 독립(`DISTINCT`)인 세부 증권 단가는 각각 `COMPONENT` 로 보존.
- 신주 수 집계기(`aggregateNewShares`)·최종 발행가 계약(`structured-assemble`·`financialFieldAuthorityOf`)은 종전 경로 그대로 — 단가를 합산해 최종 값으로 쓰는 경로가 없음을 확인(ZH-18 종단 회귀).

---

## 3. 검증 증거

### 3.1 신규 R9-A 시험 — `artifacts/api-server/test/d03-r9a-finance-scope-zh.test.mjs` (ZH-01~18)

| 시험 | 내용 | 교정 전 | 교정 후 |
|---|---|---:|---:|
| ZH-01 | 부분 상위 합계 밖 독립 증권 100,000 보존 → 600,000 · 교차검증 | FAIL (500,000) | PASS |
| ZH-02 | 24순열 결과·역할 동일 | FAIL (500,000) | PASS |
| ZH-03 | 복수 독립 상위 합계 → 700,000 · 교차검증 2건 | FAIL (500,000) | PASS |
| ZH-04 | 상위·세부 불일치 — 충돌 근거 보존·보류 | FAIL (`crossChecks` 미존재) | PASS |
| ZH-05 | 전체 합계만 안전 정수 초과 → held-unsafe-integer | FAIL (`resolved 500,000`) | PASS |
| ZH-06 | 복합↔부분 종류 OVERLAP — 독립 합산 금지·동값 반복 1회 | FAIL (`DISTINCT`) | PASS |
| ZH-07 | 제1·2종 ↔ 제2·3종 OVERLAP — 보류 | FAIL (`DISTINCT`) | PASS |
| ZH-08 | 같은 번호 집합 나열 순서 차이 — UNKNOWN·입력 순서 불변 | FAIL (700,000) | PASS |
| ZH-09 | 단가 2,000·3,000 + `우선주식` 5,000 — TOTAL 금지 | FAIL (`TOTAL`) | PASS |
| ZH-10 | 가격 충돌·수량 정상 — 수량 독립 보존 | PASS* | PASS |
| ZH-11 | 복수 상위 합계 교차검증 근거 각각 보존(`evidence` 요소별) | FAIL (`crossChecks` 미존재) | PASS |
| ZH-12 | HELD 권한 객체 복사·재구성 — 보류값 재생성 금지 | PASS* | PASS |
| ZH-13 | 단가 증권별 COMPONENT·동일 신원 반복·UNKNOWN 쌍 | PASS* | PASS |
| ZH-14 | 포괄 `기타주식` 5,000 ↔ 세부 2,000·3,000 — TOTAL 금지 | FAIL (`TOTAL`) | PASS |
| ZH-15 | 전체 판독기 종단 4행 표 → `structured.newShares` 600,000 | FAIL (500,000) | PASS |
| ZH-16 | 정상 데이터 보존 양방향 대조(단독·독립·상위 합계·일반 분류·3종) | FAIL (`crossChecks` 미존재) | PASS |
| ZH-17 | 복합 라벨 = 세부 합 상위 합계 교차검증(500,000) · 불일치 보류 | FAIL (1,000,000) | PASS |
| ZH-18 | 단가 교정 후 발행가·수량·조달금액 종단 계약 유지 | PASS* | PASS |

\* 교정 전 PASS 4건(ZH-10·12·13·18)은 교정 전 코드가 이미 보류/정상 처리하던 대조군. 교정 전 로그: `logs/test-d03-r9a-zh-prefix.log`(ZH 18: 4P/14F, ZG 15/15), 교정 후: `logs/test-d03-r9a-zh-postfix.log`(ZH 18/18, ZG 15/15).

### 3.2 지정 회귀 20종 (`results/designated-regressions.json`, `logs/test-*.log`)

| 시험 | 결과 |
|---|---:|
| `d03-r9a-finance-scope-zh` (ZH-01~18) | 18/18 PASS |
| `d03-r8a-finance-identity-zg` (ZG-01~15) | 15/15 PASS |
| `d03-r7a-finance-identity-zf` (ZF-01~18) | 18/18 PASS |
| `d03-r6a-finance-identity-ze` (ZE-01~18) | 18/18 PASS |
| `d03-r4a-attribution-zc` (ZC-01~18) | 18/18 PASS |
| `d03-r5a-financial-cell-authority` (R5-A) | 30/30 PASS |
| `d03-r3a-attribution-fallback` (ZB/FB) | 22/22 PASS |
| `d03-r2a-event-attribution` (ZA) | 10/10 PASS |
| `d03-p2a-price-regression` (P2-A) | 18/18 PASS |
| `d03-r1b-price-conflict` (PX) | 4/4 PASS |
| `d03-p2c-identity-evidence` (P2-C) | 36/36 PASS |
| `d03-p1d-structural-fixes` (P1-D) | 14/14 PASS |
| `d03-r1b-rc2-semantic` (R1-B) | 6/6 PASS |
| `dart-golden` | 1/1 · 골든 14/14 · diff 0 |
| `parser-root-cause` | 17/17 PASS |
| `parse-golden-corpus` | 3/4 (기존 스냅샷 불일치 88건 — R8-G 기준선과 동일) |
| `d03-r5c-history-restore` | 11/11 PASS |
| `d03-r6c-history-trust` | 14/14 PASS |
| `d03-r7c-history-attribution` | 8/8 PASS |
| `d03-r8c-restore-attribution` | 11/11 PASS |

### 3.3 골든63 (`results/golden63-r9a.json`, `results/golden63-compare.json`, `logs/golden63.log`)

- 63건 `parseDocumentZip`→`parseReportDocumentHtml` 필드별 해시: R8-G 기준선(`downloads/d03-p2r8-g-final-integrated-20261230/results/golden63-r8g.json`) 대비 **changedDocs 0 · changedFields 0**.

### 3.4 전체 `node --test` (`results/full-node-test-summary.json`, `results/full-node-test-compare-vs-r8g.json`, `logs/full-node-test-group_0*.log`)

- 정렬된 `test/*.test.mjs` **219파일**(R8-G 218 + 신규 ZH 1)을 연속 4분할, `DATABASE_URL` 미설정 + egress guard preload, **`--test-force-exit` 미사용**.
- 합계 **1,569 tests · 1,499 PASS · 59 FAIL · 11 SKIP** — 그룹별 303(283P/20F), 573(545P/18F/10S), 388(377P/10F/1S), 305(294P/11F).
- R8-G 기준선 1,551/1,481/59/11 대비: **추가 18 = ZH-01~18 · 누락 0 · `failNewNotOld` 0 · `failOldNotNew` 0**(실패 59건 이름 multiset 완전 동일).

### 3.5 신규 변이 시험 20건 (`results/mutations-r9a.json`, `results/mutations/MUT-R9A-*.log`, `logs/mut-r9a.log`)

| ID | 결함 | 변이(방어선 제거) | 검출 시험 |
|---|---|---|---|
| MUT-R9A-01 | EXT-R8-02 | 총액을 첫 TOTAL 하나로 축소(교정 전 동작 재도입) | ZH-01·02·03·05·11 |
| MUT-R9A-02 | EXT-R8-02 | 범위 라벨 단독 요소 기여액 누락 | ZH-01·02·05·16 |
| MUT-R9A-03 | EXT-R8-02 | 상위 합계와 세부 합계 이중 합산 | ZG-02·06 · ZH-01·02·03·11·16·17 |
| MUT-R9A-04 | EXT-R8-02 | 전체 기여액 합계 안전 정수 검사 제거 | ZG-08 · ZH-05 |
| MUT-R9A-05 | EXT-R8-02 | 복수 상위 합계 교차검증 마지막 하나만(덮어쓰기) | ZH-03·11 |
| MUT-R9A-06 | EXT-R8-02 | 교차검증 `matched` 근거 없이 false | ZG-02 · ZH-01·03·11·17 |
| MUT-R9A-07 | EXT-R8-03 | 부분 교집합을 DISTINCT 로 판정 | ZH-06·07·08·17 |
| MUT-R9A-08 | EXT-R8-03 | 같은 번호 집합·다른 순서를 DISTINCT 로 | ZH-08 |
| MUT-R9A-09 | EXT-R8-03 | 복합 라벨을 범위 라벨로 취급하지 않음 | ZH-06·17 |
| MUT-R9A-10 | EXT-R8-03 | UNKNOWN 신원 쌍 보류 제거 | ZG-04 · ZH-08 |
| MUT-R9A-11 | EXT-R8-03 | 범위 라벨끼리 값 불일치 보류 제거 | ZH-07 |
| MUT-R9A-12 | EXT-R8-03 | 입도 겹침 쌍 값 불일치 보류 제거 | ZF-11 · ZH-06·08 |
| MUT-R9A-13 | EXT-R8-03 | 상위 합계·세부 합 불일치 보류 제거 | ZG-01·03 · ZH-04·12·17 |
| MUT-R9A-14 | EXT-R8-03B | ISSUE_PRICE 를 가산 리졸버로 되돌림(TOTAL 오표시) | ZH-09·14 |
| MUT-R9A-15 | EXT-R8-03B | 가격 범위 라벨 불일치를 UNKNOWN 대신 COMPONENT | ZH-09·14 |
| MUT-R9A-16 | EXT-R8-03B | 가격 동값 겹침 반복을 1회로 묶지 않음 | ZH-13 |
| MUT-R9A-17 | EXT-R8-03B | 가격 같은 신원 상이 값 충돌 검사 제거 | ZH-10 |
| MUT-R9A-18 | EXT-R8-03B | 가격 신원 UNKNOWN 쌍 보류 제거 | ZH-13 |
| MUT-R9A-19 | EXT-R8-02 | 상위 합계 TOTAL 역할 표시 제거 | ZG-06 · ZH-02·03·17 |
| MUT-R9A-20 | EXT-R8-02 | 입도 겹침 쌍(details 1개) 기여액 누락 | ZF-11 · ZH-06 |

- **20/20 KILLED · SURVIVED 0 · ANCHOR_FAIL 0** · 기대 케이스 전건 명중.
- 변이 적용 전후 소스 sha256 동일(`0edfab8d…`) — 전건 원복 확인, 작업 트리 clean(`git status --porcelain` 0줄). 변이 러너는 ZH·ZG·ZF·ZE 시험을 mutating 소스에 직접(`--experimental-strip-types`) 실행한다.

---

## 4. 경계·정리·한계

- **경계**: `/workspace/dart` 수정 0(HEAD `2d06f523…`·tree `95eee996…`·`git status --porcelain` 작업 전후 동일 `?? BLOCKED.md`, `?? reports/`) · 변경 파일 R8-G 대비 2건뿐(`parse/financial-fact-identity.ts` 수정 + 신규 `test/d03-r9a-finance-scope-zh.test.mjs`) · `routes/admin/*` · `lib/correction-history-snapshot.ts` · `scripts/rollback_guard.mjs` 무수정 · DDL 0 · GitHub/CI/운영 DB/IAAS 접촉 0 · 외부 네트워크 0(모든 Node 시험 egress guard preload). `results/boundary-check.json` 참조.
- **격리 트리 계보**: `/workspace/.tmp/d03_r9a/dart` — `p0` `a183a21`(제품 HEAD `2d06f52` 깨끗한 `git archive`, 1,440파일) → `r8g` `70d6a2e`(tree `dba0010d…`, `cumulative-r8-from-head.patch`, 1,494파일) → `r9a` `27fe57a4b8ccc6d50b9496ae5c1550407a0b80c6`(tree `133c1f8b…`, `r9a-from-r8g.patch`). 종료 시 **삭제 완료**(삭제 전 675,850,893 B ≈ 645M, 44,342파일, `results/cleanup.json`).
- **한계·범위 외(투명 고지)**:
  1. 이 브리프(1안 확정)의 교정 대상은 `parse/*` 3건(`EXT-R8-02`·`EXT-R8-03`·`EXT-R8-03B`)뿐이다. `shared.ts`가 유일한 소재지인 `EXT-R8-04`·`EXT-R8-05`는 수정하지 않았고 **R9-B 이관**(부록 A). v8.39의 나머지(`EXT-R8-06`~`16`)도 범위 밖이다.
  2. 실 PostgreSQL·관리자 API·브라우저 종단 시험은 이번 게이트에 없고 `parse/*` 외 파일·DB를 건드리지 않으므로 실행하지 않았다. 검증은 ZH 18시험(전체 판독기 종단 포함)·지정 회귀 20종·골든63·전체 `node --test`·변이 20건·tsc/빌드까지다.
  3. `parse-golden-corpus` 3/4(불일치 88건)·전체 `node --test` 기존 실패 59건은 R8-G 기준선과 동일한 기존 상태이며 이번 패치로 변하지 않았다.
  4. `crossChecks`·`parentIdentity`·`price-identity-unproven` 은 `parse` 내부 집계 계약이며 공개 `structured` 계약 필드는 바꾸지 않았다. `resolveShareComponents()` 의 details-only 다중 요소 보류 가드는 현재 분류 규칙상 도달 불가한 방어선(복합 라벨이 범위 라벨로 분류되므로)이라 독립 변이로 검출하지 않았다.
  5. `resolvePriceComponents()` 는 가격 셀의 **역할 표시**(`aggregationRole`)만 분리한다. 최종 `issuePrice` 값·권한 계약(`structured-assemble`·`financialFieldAuthorityOf`)은 종전 경로이며 합산 경로가 없음을 ZH-18 로 확인했다.

---

## 부록 A. `EXT-R8-04`·`EXT-R8-05` — R9-B 이관 및 반례 분석 (수정 없음)

- **이관 사실**: 두 결함의 구현은 `artifacts/api-server/src/routes/admin/shared.ts` 의 `assessFinancialConsistency()` 안에만 존재한다(감사 v8.39 근거도 `r8b-from-r7g.patch` = 이 파일 1개). R9-A 파일 경계(`parse/*` 전용, `routes/admin/*` 절대 금지)와 충돌하여 1안 확정에 따라 **`shared.ts` 단독 소유자 R9-B로 이관**했다. R9-A 패치는 `shared.ts`를 건드리지 않으므로 R9-B 패치와 파일 겹침 0.
- **EXT-R8-04 (BLOCKER)** — `shared.ts` `countedJointKeys` 키가 `` `${row.ownershipClass}|${row.amount}` `` (R8-G L2345 부근)이라, 소유권 분류·금액이 같은 서로 다른 그룹 총액을 한 번만 합산한다. 반례 FD-R8-01: 투자그룹 A 60억(ROW A-001)·투자그룹 B 60억(ROW B-001)·전체 조달 100억 → 현재 비교 합계 60억(정상 기대: 독립 120억이거나, 독립성 미입증이면 최소 60억·최대 120억 → `UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP` 보류, 무경고 정상 확정 금지). 같은 그룹+같은 금액은 중복 제거(유지), 다른 그룹+같은 금액은 분리, 신원 미확인+같은 금액은 범위 보류(감사 §10.4). 대표 행이 입력 순서에 따라 바뀌어 경고 신원·`composition`·확인 표지 승계가 흔들리는 문제(§10.3)도 함께 다뤄야 한다.
- **EXT-R8-05 (MAJOR)** — `shared.ts` 공동 소유권 판정이 `groupRefs.has(key:allocationRowKey) || groupRefs.has(name:compactName)` OR 조건(R8-G L2188~2190 부근)이라, 물리 행 키가 있는 행에도 같은 이름의 다른 행(ROW-01 후보 근거 ↔ ROW-02 개인 금액)이 공동 소유로 전이될 수 있다. 반례 FD-R8-05: 물리 키가 있으면 키·강한 연결 증거로만 판정하고, 이름 일치 대체는 물리 키 없는 행에만 제한 적용해야 한다(감사 §11 권고). `name:` 대체 신원 자체를 줄이는 방향은 R9-B의 `EXT-R8-06` 항목과 함께 검토한다.

---

## 5. 산출물 목록

```
downloads/d03-p2r9-a-finance-scope-20261230/
  00-R9A-REPORT.md                        (본 보고서)
  r9a-from-r8g.patch                      (2파일, 51,364 B, 920줄, 2ce8385a…)
  results/
    counterexamples-pre-fix.json · counterexamples-post-fix.json
    designated-regressions.json           (지정 회귀 20종)
    golden63-r9a.json · golden63-compare.json (changedDocs 0 · changedFields 0)
    full-node-test-summary.json · full-node-test-compare-vs-r8g.json · full-node-test-fail-names.txt
    mutations-r9a.json · mutations/MUT-R9A-01..20.log
    boundary-check.json · cleanup.json
  logs/
    test-d03-r9a-zh-prefix.log (교정 전 14 FAIL) · test-d03-r9a-zh-postfix.log (교정 후 18/18+ZG 15/15)
    test-*.log (지정 회귀 20종) · designated-run.out
    full-node-test-group_00..03.log/.meta.txt
    golden63.log · mut-r9a.log · apply-diff.txt (0줄) · apply-check-r8g.log
    tsc-root-build.log · tsc-root.log · tsc-api.log (각 0B rc0)
    build-baseline.log · build-prefix.log · build-api-final.log
  scripts/
    run_r9a_mutations.py · boundary_check_r9a.py · cmp_full_tests_r9a.py
    make_full_summary_r9a.py · run_designated_r9a.py · run_full_tests.sh
  SHA256SUMS.txt                          (자기 제외 비순환, sha256sum -c 전원 OK)
```
