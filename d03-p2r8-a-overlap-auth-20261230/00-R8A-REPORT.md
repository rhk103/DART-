# 🛡️ D-03 P2-R8-A — OVERLAP·라벨·정수·권한 교정 보고서

- 작성: 2026-12-30 (Asia/Seoul) · D-03 P2-R8-A
- 대상: 외부 독립 기술감사 의견서 **`v8.38`**(`downloads/d03-v838-audit-reply-20261230.txt`, sha256 `4ebaec14133962b85adf3e98b5ac3eab94a12bc825f31d4a3db1909259e66877`) §7.2~7.5·§7.8·§8 중 **`parse/*` 영역 핵심 결함 `EXT-R7-02`(BLOCKER)·`EXT-R7-03`·`EXT-R7-04`·`EXT-R7-05`**
- 기준선: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223`(tree `95eee996…`) + R7-G 통합 누적 패치 `cumulative-r7-from-head.patch`(sha256 `3a77e8438eedd8e4c218134445d018cc44dab6d5e5b15189338a3cfef8993681`, 96파일) → 격리 트리 `/workspace/.tmp/d03_r8a/dart`에서만 작업(종료 후 삭제)
- 산출물: `/workspace/downloads/d03-p2r8-a-overlap-auth-20261230/` — `00-R8A-REPORT.md` · `r8a-from-r7g.patch` · `results/` · `logs/` · 자기 제외 비순환 `SHA256SUMS.txt`

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 산출 패치 | **`r8a-from-r7g.patch`** — 4파일(R7-G 대비 parse/ 3파일 수정 + 신규 ZG 시험 1파일) · 82,613 B · 1,322줄 · sha256 **`4d447eda913c3707939a2b2970c7be6719545245b38e5698f5533fbbc4bb356d`** · 깨끗한 r7g archive에 `git apply` → `diff -rq` **0줄** |
| 수정 파일 | `artifacts/api-server/src/dart-bot/parse/financial-fact-identity.ts` · `structured-align.ts` · `structured-assemble.ts` + 신규 `artifacts/api-server/test/d03-r8a-finance-identity-zg.test.mjs`(456줄, sha256 `c26dad3e…`, ZG-01~15 15시험) |
| 교정 전 반례 재현 | 프로브 12항목 전부 v8.38 반례 그대로 재현(아래 §1) · 신규 ZG 시험 교정 전 **15시험 중 11 FAIL / 4 PASS**(PASS 4건은 ZG-03·05·10·11 대조군) |
| 교정 후 신규 시험 | **ZG-01~15 15/15 PASS** |
| 기존 회귀 | **ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30** · 지정 17종 전건 R7-G 동일(ZB/FB 22 · ZA 10 · P2-A 18 · PX 4 · P2-C 36 · P1-D 14 · R1-B 6 · parser-root-cause 17 · dart-golden 14/14 diff 0 · parse-golden-corpus 3/4(기존 불일치 88 동일) · R5-C 11 · R6-C 14 · R7-C 8) |
| 골든63 | **changedDocs 0 · changedFields 0** (R7-G `golden63-r7g.json` 대비, 63문서) |
| 전체 `node --test` | 216파일 4분할 · **1,531 tests · 1,470 PASS · 59 FAIL · 2 SKIP** (= R7-G 1,516/1,455/59/2 + ZG 15) · **신규 실패 0 · 해소 0** · 추가 시험 15(ZG-01~15) · 누락 0 · `--test-force-exit` 미사용 |
| 정적·빌드 | 루트 `tsc --build` rc 0 · 루트 `tsc --noEmit` rc 0(0B) · api `tsc --noEmit` rc 0(0B) · api `node ./build.mjs` rc 0 → dist **194파일**(`version=20261230-0851 commit=0b10fa7 buildTime=2026-12-30T08:51:49+09:00`) |
| 신규 변이 시험 | **17 등록 · 17 KILLED · 0 SURVIVED · 0 ANCHOR_FAIL** · 기대 검출 케이스 전건 명중 · 원복 후 패치 sha256 동일(`4d447eda…`)·`diff -rq` 0 |
| 경계·정리 | `/workspace/dart` HEAD·tree·status 무변경(작업 전후 `?? BLOCKED.md`, `?? reports/` 동일) · 허용 범위 외 수정 0 · GitHub/CI/운영 DB/IAAS 접촉 0 · 외부 네트워크 0 · `/workspace/.tmp/d03_r8a` 삭제 완료(잔여 0) |

---

## 1. 필수 교정 항목 — 교정 전 반례 → 교정 후

교정 전 반례 재현은 `logs/pre-fix-probe.out` / `results/counterexamples-pre-fix.json`, 교정 후는 `logs/post-fix-probe.out` / `results/counterexamples-post-fix.json`에 원문 보존되어 있다. (교정 전 재현은 수정 소스를 `git stash`한 r7g 빌드에서 실행했고, 복원 후 패치 sha256이 바이트 단위로 같음을 확인했다.)

| # | 결함 | 교정 전 (r7g) | 교정 후 (r8a) |
|---:|---|---|---|
| 1 | **EXT-R7-02 BLOCKER** — 반례 A: 제1종우선주식 300,000 · 기타주식 300,000 · 제2종우선주식 300,000 | `resolved` **300,000** (전이 병합으로 독립 세부 증권 600,000이 300,000으로 축소) | `held-conflict` · `value: null` · `share-granularity-overlap-unproven` (귀속 모호성 보존, 근거 3건 보존) |
| 2 | **EXT-R7-02** — 반례 B: 제1종 300,000 · 제2종 200,000 · 기타주식(상위 합계) 500,000 | `held-conflict` (값 집합 {300,000, 200,000, 500,000} 크기>1로 불필요한 보류) | `resolved` **500,000** · `crossCheck.kind=security-parent-vs-components` · total 500,000 = componentSum 500,000 · matched true |
| 3 | **EXT-R7-03** — `제1종우선주` 300,000 + `제1종우선주식` 300,000 (명칭 변형) | `resolved` **600,000** (이중 합산) · relation `DISTINCT` | `resolved` **300,000** · 반복 근거 1셀 · relation `SAME` |
| 4 | **EXT-R7-03** — `제1종 전환우선주` + `제1종전환우선주식` / `전환우선주` vs `전환상환우선주` | 600,000 / relation `DISTINCT` | 300,000 / relation **`UNKNOWN`**(근거 부족 보류 `share-identity-unproven`) |
| 5 | **EXT-R7-04** — 용도 구성요소 9,007,199,254,740,991원 + 2원 | `resolved` **9,007,199,254,740,992** (정밀도 손실 값 확정) | `held-unsafe-integer` · `value: null` · `unsafe-integer-sum` · conflicts 보존 · 권한 `HELD` |
| 6 | **EXT-R7-04** — 신주 수 제1종 9,007,199,254,740,991주 + 제2종 2주 | `resolved` **9,007,199,254,740,992** | `held-unsafe-integer` · `unsafe-integer-sum` |
| 7 | **EXT-R7-05** — 조달금액 의사결정 `conflict` + 신주 수 독립 텍스트 근거(ABSENT) | 함수 전체 조기 반환 → newShares 1,300,000 그대로 (보정 차단) | newShares **1,000,000** 정상 보정 · 조달금액은 보류 유지 |
| 8 | **EXT-R7-05** — 신주 수 권한 `HELD`, 텍스트 대체 후보 1,000,000 | **1,000,000** 으로 덮어씀(보류 해제) | **1,300,000** 유지(HELD 보존) |
| 9 | **EXT-R7-05** — 조달금액 권한 `HELD`, 텍스트 항목 합 1,500,000,000 | **1,500,000,000** 으로 덮어씀 | **3,000,000,000** 유지(HELD 보존) |
| 10 | **EXT-R7-05** — 같은 사건·같은 증권 정정 후 발행가 2,000 · 3,000 | 권한 `issuePrice: CONFIRMED` (최종 필드 null과 불일치) | 권한 **`HELD`** ↔ 최종 `issuePrice: null` 일치 (ZG-12) |

---

## 2. 항목별 교정 설계와 코드 위치

### 2.1 EXT-R7-02 (BLOCKER) — OVERLAP 전이적 병합 제거

- `parse/financial-fact-identity.ts`
  - `canonicalShareLabelMap()`(OVERLAP 연결 요소 전체를 union-find로 하나의 대표 라벨로 합치던 함수) **삭제**.
  - 신규 `resolveShareComponents(nodes)`(L311): 신원 노드(정규화 신원별 단일 값)를 받아
    1. 명칭이 다르지만 동일/독립 어느 쪽도 입증되지 않은 쌍(`UNKNOWN`)이 하나라도 있으면 `held-conflict / share-identity-unproven`.
    2. OVERLAP 연결 요소 안에서 **일반·포괄 라벨(general: `보통주식·우선주식·기타주식·종류주식`)** 과 **세부 증권(detailed)** 을 분리해 요소 안에서만 판정한다(요소 간 전이 병합 없음).
       - general 0 · detailed 1 → 그 세부 증권이 독립 구성요소.
       - general n · detailed 0 → 일반/포괄 라벨 간 겹침 — 값이 모두 같으면 1회, 다르면 보류.
       - general n · detailed 1 → 입도 겹침 쌍(기타주식 ↔ 전환우선주 등, ZF-11) — 같은 값이면 같은 증권 반복 1회, 다르면 `share-granularity-overlap-unproven` 보류.
       - general n · detailed ≥2 → **상위 합계 후보**: 세부끼리는 모두 `DISTINCT`임이 확인된 상태에서, 일반 라벨 값이 모두 같고 **세부 합과 정확히 일치할 때만** 상위 합계로 인정(세부 각각 `COMPONENT`, 첫 상위 라벨 `TOTAL`, `crossCheck: security-parent-vs-components`). 불일치·모호성은 `share-granularity-overlap-unproven` 보류.
    3. 합계는 `checkedSafeIntegerSum`으로 안전 정수 검사.
  - `aggregateNewShares()`(L529)가 이 리졸버를 쓰도록 교체 — 세부 증권은 독립 보존, 상위 합계는 교차검증, 불일치·모호성은 보류. `FinancialFactCrossCheck.kind`에 `"security-parent-vs-components"` 추가.
  - `annotateAggregationRoles()`(L790): 주식(NEW_SHARES·ISSUE_PRICE) 역할도 같은 리졸버로 계산 — 상위 합계 셀 `TOTAL`, 세부 증권 `COMPONENT`, 같은 구성요소 반복은 `REPEATED_EVIDENCE`, 보류·모호성은 `UNKNOWN`. 비주식(조달금액·용도) 역할 로직은 종전 그대로.
  - **AFTER_MISSING 보완 판정(ZG-07)**: 종전 `relation !== DISTINCT || 같은 shareClass`에서 `shareClass` 동일 조건을 제거해, 같은 일반 분류라도 명시적 다른 세부 종류(`제1종우선주식` 공란 + `제2종우선주식` 300,000)의 유효값을 보완으로 오인한 보류를 없앴다. 같은 증권(ZE-16)의 공란 보완 보류는 유지.
  - 정렬 대표 키는 신원 사전순 최솟값으로 고정 → 라벨 입력 순서 교환에도 결과·역할이 동일(ZG-06).

### 2.2 EXT-R7-03 — 라벨 문자열 차이 ≠ 독립 증권 증거

- `shareSecurityIdentityOf()`(L210): 공백 제거 후 **관용적 끝말 변형(`…주` ↔ `…주식`)** 과 종류 번호 선행 0(`제01종`→`제1종`)만 통일한다. 회차·종류 번호·전환/상환 조건을 바꾸는 축약(예: `전환우선주` ↔ `전환상환우선주`)은 하지 않는다.
- `shareSecurityRelationOf()`(L260)를 4분류로 확장: `SAME | OVERLAP | DISTINCT | UNKNOWN`.
  - `SAME`: 정규화 신원 동일 (`제1종우선주`=`제1종우선주식`, `보통주`=`보통주식`, `제1종 전환우선주`=`제1종전환우선주식`).
  - `OVERLAP`: 일반·포괄 라벨과 세부 증권(입도 겹침) — 동등 관계 아님.
  - `DISTINCT`: 명시적 구분 근거가 있을 때만 — 둘 다 세부이고 주식 종류가 다름(`보통주식` vs `우선주식`), 또는 양쪽 종류 번호가 있고 다름(`제1종` vs `제2종`, `제3종`). 일반 분류가 서로 다른 종류(`보통주식` vs `기타주식`)도 `DISTINCT`.
  - `UNKNOWN`: 그 밖의 명칭 차이(`전환우선주` vs `전환상환우선주`, 한쪽 라벨 없음 등) — "동일 증거 부족 ≠ 독립 증거 있음".
- `issuePriceSecurityKeyOf()`(L153): 발행가 셀의 증권 신원 키도 같은 신원 정규화를 쓴다 — 같은 사건·같은 증권의 공란 보완·값 충돌 판정 경계를 일치시켰다.

### 2.3 EXT-R7-04 — 개별 셀 안전 정수와 집계 결과 안전 정수 구분

- `checkedSafeIntegerSum()`(L82) 신설: 각 값이 안전 정수인지 + 매 단계 합이 `Number.isSafeInteger`인지 검사.
- `aggregateFundingComponents()`(L636): 개별 셀 환산값(`resolveFundingAmountValue`, 셀 단위 안전 정수 검사)에 더해 **구성요소 합계**를 `checkedSafeIntegerSum`으로 검사 → 초과 시 `held-unsafe-integer / unsafe-integer-sum`.
- `aggregateNewShares()`: ① 개별 셀 `Number.isSafeInteger` 검사(실패 `held-unsafe-integer / unsafe-integer`) ② 세부 합·상위 합·최종 구성요소 합을 `checkedSafeIntegerSum` 검사(실패 `held-unsafe-integer / unsafe-integer-sum`). `resolveShareComponents`의 상위 합계 교차검증 합도 같은 검사를 거친다.
- `statusOfFundingFailure()`: `unsafe-integer` → `held-unsafe-integer`로 상태 구분(기존 `held-conflict` 뭉뚱그림 제거). `FinancialFactAggregationStatus`에 `"held-unsafe-integer"` 추가.
- `structured-align.ts`: `realignFundsWithFunding` 항목 합·재추출 합, `alignFundingWithFundsItems` 항목 합·`보통주식+기타주식` 합에도 같은 안전 합계 검사 적용 — 넘치면 그 합을 보정 근거로 쓰지 않는다.

### 2.4 EXT-R7-05 — 금융 필드별 독립 권한 · HELD 의미

- `structured-align.ts` `alignFundingWithFundsItems()`(L405~):
  - 함수 첫 줄의 `if (blocksRefinement(decisions?.funding)) return structured;` **전체 조기 반환 제거** → `fundingRefinable`(조달금액 보정 전용)과 `sharesRefinable`(신주 수 보정 전용)로 분리. 조달금액 의사결정 보류는 조달금액 보정만 막는다(ZG-13).
  - `fundingConfirmed/sharesConfirmed`(CONFIRMED만 독립 검사) → **`ABSENT`일 때만 텍스트 보정 허용**으로 변경. `CONFIRMED`는 덮지 않고, **`HELD`는 독립 텍스트 대체 후보로 보류를 해제하지 않는다**(ZG-14).
  - 권한 표식이 없는 레거시 호출(간선 인자·Symbol 모두 없음)만 종전 계약 유지.
- `alignStructuredFields()`가 발행가 정렬 `alignIssuePriceWithFunding()`에도 `financialFieldAuthority` 간선 인자를 넘기도록 확장(5번째 인자). 발행가 권한이 `HELD`/`CONFIRMED`면 조달금액÷신주수 산술 재생성 차단, `ABSENT`만 허용(ZG-14).
- `financialFieldAuthorityOf()`(L158): `issuePrice` 판정에 **같은 사건·같은 증권 신원의 정정 후 가격 값 충돌 검사** 추가 — 서로 다른 두 값이면 `HELD`. `structured-assemble.ts`의 최종 `issuePrice` 산출부(L119~150)도 같은 `issuePriceSecurityKeyOf` 기준으로 공란 보완·값 충돌을 검사해 `issuePriceConflictHold` → `null`로 보류 — 내부 권한 `HELD`와 최종 필드 `null`이 일치한다(ZG-12).
- 객체 복사 경로: `markFinancialFieldAuthority` Symbol은 전개 복사에서 유실되므로(ZF-18 전제 유지), 호출부가 같은 근거에서 계산한 권한을 `fieldAuthority`/`financialFieldAuthority` 간선 인자로 넘기면 조달금액·신주 수·발행가 정렬 모두에서 유지된다(ZG-15).

---

## 3. 검증 증거

### 3.1 신규 R8-A 시험 — `artifacts/api-server/test/d03-r8a-finance-identity-zg.test.mjs` (ZG-01~15)

| 시험 | 내용 | 교정 전 | 교정 후 |
|---|---|---:|---:|
| ZG-01 | 제1종·기타주식·제2종 동일 수량(300,000) — 하나로 축소 금지(전체 판독기 종단 포함) | FAIL | PASS |
| ZG-02 | 세부 30만·20만 + 상위 합계 50만 — 교차검증 인정·역할 TOTAL/COMPONENT | FAIL | PASS |
| ZG-03 | 상위 30만·서로 다른 세부(10만·15만) — 귀속 모호성 보존 | PASS* | PASS |
| ZG-04 | 정식·약식 명칭(`주`↔`주식`) SAME·명시적 구분 DISTINCT·조건 구분 UNKNOWN·이중 합산 금지 | FAIL | PASS |
| ZG-05 | 동일 수량 독립 3종(제1·2·3종) → 900,000 | PASS* | PASS |
| ZG-06 | 3개 이상 라벨 순서 교환 6순열 — 결과·역할 순서 독립 | FAIL | PASS |
| ZG-07 | 한 세부 공란·다른 세부 정상 — 부당 보류 방지(ZE-16 대조군 유지) | FAIL | PASS |
| ZG-08 | 개별 안전 정수·합계 초과(9,007,199,254,740,991+2) — 보류·오류 근거 보존 | FAIL | PASS |
| ZG-09 | 지원 단위(천원·억원) 환산 후 합계 초과 — 잘못된 정밀도 확정 금지 | FAIL | PASS |
| ZG-10 | 외화+원화 혼재 — 통화 혼합 금지 | PASS* | PASS |
| ZG-11 | 미지원 단위 vs 미기재(통화·단위 누락) vs absent 구분 | PASS* | PASS |
| ZG-12 | 같은 사건·같은 증권 상이 발행가(2,000·3,000) — 권한 HELD ↔ 최종 null 일치 | FAIL | PASS |
| ZG-13 | 조달액 refinement 차단 + 신주 수 독립 근거 — 신주 수 정상 보정 | FAIL | PASS |
| ZG-14 | 명시 HELD(신주 수·조달금액·발행가) 이후 텍스트 대체 후보 — 보류 해제 금지 | FAIL | PASS |
| ZG-15 | 객체 복사 후 정렬 — 간선 권한으로 복사본에서도 권한 유지 | FAIL | PASS |

\* 교정 전 PASS 4건은 기존 코드가 이미 보류/정상 처리하던 대조군(ZG-03·05·10·11)이다. 교정 전 로그: `logs/test-d03-r8a-zg-prefix.log`(15 tests·4 pass·11 fail), 교정 후: `logs/test-d03-r8a-finance-identity-zg.log`(15/15 PASS).

### 3.2 지정 회귀 17종 (`results/designated-regressions.json`, `logs/test-*.log`)

| 시험 | 결과 |
|---|---:|
| `d03-r7a-finance-identity-zf` (ZF-01~18) | 18/18 PASS |
| `d03-r6a-finance-identity-ze` (ZE-01~18) | 18/18 PASS |
| `d03-r4a-attribution-zc` (ZC-01~18) | 18/18 PASS |
| `d03-r5a-financial-cell-authority` (ZD/PA/R4-04/C1C2) | 30/30 PASS |
| `d03-r3a-attribution-fallback` (ZB/FB) | 22/22 PASS |
| `d03-r2a-event-attribution` (ZA) | 10/10 PASS |
| `d03-p2a-price-regression` (P2-A) | 18/18 PASS |
| `d03-r1b-price-conflict` (PX) | 4/4 PASS |
| `d03-p2c-identity-evidence` (P2-C) | 36/36 PASS |
| `d03-p1d-structural-fixes` (P1-D) | 14/14 PASS |
| `d03-r1b-rc2-semantic` (R1-B) | 6/6 PASS |
| `dart-golden` | 1/1 · 골든 14/14 · diff 0 |
| `parser-root-cause` | 17/17 PASS |
| `parse-golden-corpus` | 3/4 (기존 스냅샷 불일치 88건 동일 — R7-G 기준선과 동일) |
| `d03-r5c-history-restore` | 11/11 PASS |
| `d03-r6c-history-trust` | 14/14 PASS |
| `d03-r7c-history-attribution` | 8/8 PASS |

### 3.3 골든63 (`results/golden63-r8a.json`, `results/golden63-compare.json`)

- 63건 `parseDocumentZip`→`parseReportDocumentHtml` 필드별 해시: R7-G 기준선(`downloads/d03-p2r7-g-final-integrated-20261230/results/golden63-r7g.json`) 대비 **changedDocs 0 · changedFields 0**.

### 3.4 전체 `node --test` (`results/full-node-test-summary.json`, `results/full-node-test-compare-vs-r7g.json`, `logs/full-node-test-group_0*.log`)

- 정렬된 `test/*.test.mjs` **216파일**(R7-G 215 + 신규 ZG 1)을 연속 4분할, `DATABASE_URL` 미설정 + egress guard preload, **`--test-force-exit` 미사용**.
- 합계 **1,531 tests · 1,470 PASS · 59 FAIL · 2 SKIP** — 그룹별 302(283P/19F), 560(539P/19F/2S), 364(354P/10F), 305(294P/11F).
- R7-G 기준선 1,516/1,455/59/2 대비: **추가 시험 15 = ZG-01~15 · 누락 0 · `failNewNotOld` 0 · `failOldNotNew` 0**(실패 59건 이름 multiset 완전 동일).

### 3.5 신규 변이 시험 17건 (`results/mutations-r8a-0-16.json`, `results/mutations/MUT-R8A-*.log`, `logs/mut-r8a.log`)

| ID | 변이(방어선 제거) | 검출 시험 |
|---|---|---|
| MUT-R8A-01 | EXT-R7-02 상위/세부 OVERLAP 전이 병합 재도입 | ZG-01·02·03·06 |
| MUT-R8A-02 | EXT-R7-02 상위 합계·세부 합 불일치 보류 제거 | ZG-01·03 |
| MUT-R8A-03 | EXT-R7-02 입도 겹침 쌍 수량 불일치 보류 제거 | ZF-11 |
| MUT-R8A-04 | EXT-R7-03 명칭 변형(`주`↔`주식`) 정규화 제거 | ZG-04 |
| MUT-R8A-05 | EXT-R7-03 UNKNOWN 쌍 독립 합산 허용 | ZG-04 |
| MUT-R8A-06 | EXT-R7-03 명시적 종류 번호 차이 DISTINCT 판정 제거 | ZG-02·05 (외 ZF-09·10 등) |
| MUT-R8A-07 | EXT-R7-03 AFTER_MISSING 보완에 같은 shareClass 확대 | ZG-07 |
| MUT-R8A-08 | EXT-R7-04 용도 구성요소 합계 안전 정수 검사 제거 | ZG-08·09 |
| MUT-R8A-09 | EXT-R7-04 신주 수 집계 결과 안전 정수 검사 제거 | ZG-08 |
| MUT-R8A-10 | EXT-R7-04 신주 수 개별 셀 안전 정수 검사 제거 | ZG-08 |
| MUT-R8A-11 | EXT-R7-05 조달금액 의사결정 보류가 신주 수 보정까지 조기 반환 | ZG-13 |
| MUT-R8A-12 | EXT-R7-05 HELD 신주 수를 ABSENT 와 같은 보정 범주로 | ZG-14·15 |
| MUT-R8A-13 | EXT-R7-05 HELD 조달금액 텍스트 항목 합 보정 허용 | ZG-14 |
| MUT-R8A-14 | EXT-R7-05 HELD 발행가 산술 재생성 차단 제거 | ZG-14 |
| MUT-R8A-15 | EXT-R7-05 발행가 권한 같은 증권 값 충돌 검사 제거 | ZG-12 |
| MUT-R8A-16 | EXT-R7-05 간선 권한(fieldAuthority) 무시 — 복사본 권한 소실 | ZG-15 (외 ZF-18) |
| MUT-R8A-17 | EXT-R7-02 상위 합계 TOTAL 역할 표시 제거 | ZG-02·06 |

- **17/17 KILLED · SURVIVED 0 · ANCHOR_FAIL 0** · 기대 케이스 전건 명중.
- 변이 적용 전후 패치 sha256 동일(`4d447eda…`) — 전건 원복 확인. 원복 뒤 클린 재빌드(194파일, `20261230-0851`), tsc 3종 rc 0, ZG 15/15, 지정 17종 전건 R7-G 동일, 골든63 0/0 재확인.

---

## 4. 경계·정리·한계

- **경계**: `/workspace/dart` 수정 0(HEAD `2d06f523…`·tree `95eee996…`·`git status --porcelain` 작업 전후 동일 `?? BLOCKED.md`, `?? reports/`) · 수정 허용 범위(`parse/*` + 신규 R8-A 시험) 외 파일 0(`routes/admin/*`·`lib/correction-history-snapshot.ts`·`scripts/rollback_guard.mjs` 무수정) · GitHub/CI/운영 DB/IAAS 접촉 0 · 외부 네트워크 0(모든 Node 시험 egress guard preload, 차단 기록 외 연결 0) · 실 DB 불필요(DB 미사용, 더미 `DATABASE_URL`만 설정). `results/boundary-check.json` 참조.
- **격리 트리 계보**: `/workspace/.tmp/d03_r8a/dart` — `p0` `3473364`(HEAD `2d06f52` 깨끗한 `git archive`) → `r7g` `0b10fa7`(`cumulative-r7-from-head.patch`) → `r8a` `92f0f1ba37d988f100ab5fad6d08ee031632c558`(tree `9c2ecf2d…`, `r8a-from-r7g.patch`). 종료 시 **삭제 완료**(삭제 전 618,149,861 B ≈ 713M, `results/cleanup.json`).
- **한계·범위 외(투명 고지)**:
  1. 이 브리프의 필수 교정 항목은 `parse/*` 영역 `EXT-R7-02~05`뿐이다. v8.38의 `EXT-R7-06~08`(관리자 정합성 `routes/admin/*`), `EXT-R7-09~17`(이력·롤백)은 수정 허용 범위 밖이라 손대지 않았다.
  2. 실 PostgreSQL DB54·관리자 API·브라우저 종단 시험은 이번 브리프 검증 게이트에 없고 `parse/*` 외 파일·DB를 건드리지 않으므로 실행하지 않았다. 검증은 ZG 15시험(전체 판독기 종단 포함)·지정 회귀 17종·골든63·전체 `node --test`·변이 17건·tsc/빌드까지다.
  3. `parse-golden-corpus` 3/4(불일치 88건)·전체 `node --test` 기존 실패 59건은 R7-G 기준선과 동일한 기존 상태이며 이번 패치로 변하지 않았다.
  4. 신규 `held-unsafe-integer` 상태와 `security-parent-vs-components` 교차검증 종류는 내부 집계 계약(`parse` 내부)이며 공개 `structured` 계약 필드는 바꾸지 않았다. 권한 `HELD`는 기존 상태(`authorityStateOf`: resolved→CONFIRMED, absent→ABSENT, 그 외→HELD)로 그대로 매핑된다.

---

## 5. 산출물 목록

```
downloads/d03-p2r8-a-overlap-auth-20261230/
  00-R8A-REPORT.md                        (본 보고서)
  r8a-from-r7g.patch                      (4파일, 82,613 B, 1,322줄, 4d447eda…)
  results/
    counterexamples-pre-fix.json · counterexamples-post-fix.json
    designated-regressions.json           (지정 회귀 17종)
    golden63-r8a.json · golden63-compare.json (changedDocs 0 · changedFields 0)
    full-node-test-summary.json · full-node-test-compare-vs-r7g.json · full-node-test-fail-names.txt
    mutations-r8a-0-16.json · mutations/MUT-R8A-01..17.log
    R8A-GATE-MATRIX.json                  (R8A-G01~G10 allPass true)
    boundary-check.json · cleanup.json
  logs/
    pre-fix-probe.out · post-fix-probe.out · pre-fix-counterexamples.json · post-fix-counterexamples.json
    test-d03-r8a-zg-prefix.log (교정 전 11 FAIL) · test-d03-r8a-finance-identity-zg.log (교정 후 15/15)
    test-*.log (지정 회귀 17종) · designated-run.out
    full-node-test-group_00..03.log/.meta.txt
    golden63.log · mut-r8a.log · apply-diff.txt (0줄)
    tsc-root-build.log · tsc-root.log · tsc-api.log (각 0B rc0)
    build-baseline.log · build-prefix-repro.log · build-postfix.log · build-api-final.log
  SHA256SUMS.txt                          (자기 제외 비순환, sha256sum -c 전원 OK)
```
