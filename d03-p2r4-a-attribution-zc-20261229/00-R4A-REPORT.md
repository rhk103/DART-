# 🛡️ D-03 P2-R4-A — 사건 귀속(EventRelation) · 절 경계 · 정정 후 물리 열 · 가격 scope 교정 보고서 (`ZC-01~18`)

- 작성: 2026-12-29 (Asia/Seoul)
- 근거: 외부 독립 기술감사 **v8.34** `D03-P2R3-FINAL-AUDIT-001` — **`EXT-R3-02` (BLOCKER)**, **`EXT-R3-03` (BLOCKER)**, **`EXT-R3-04` (MAJOR)**, **`EXT-R3-05` (MAJOR)** 및 §26.1 권고 반례 **`ZC-01~18`**
- 출발점: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223`(tree `95eee996…`) + R3-G 누적패치 `cumulative-r3-from-head.patch`(87파일, sha256 `44122405…` 일치) → 격리 워크트리 `/workspace/.tmp/d03_r4a/dart`(작업 후 삭제)
- 산출물: `/workspace/downloads/d03-p2r4-a-attribution-zc-20261229/` (자기 제외 비순환 `SHA256SUMS.txt`)
- 수정 허용 영역: `artifacts/api-server/src/dart-bot/parse/*` + 신규 시험 `test/d03-r4a-attribution-zc.test.mjs` + 시험 직접 호출용 `build.mjs` 엔트리 1항목(주석 포함 2줄, 로직 변경 0). 관리자(`routes/admin/*`, `admin/*`) 무수정. 운영 DB/외부 수집/발송/GitHub 쓰기 0건.

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 사전 재현 (R3-G 기준선, ZC-01~18) | **2 PASS / 16 FAIL** — 양성 대조군 ZC-10(정상 보완 표)·ZC-18(정상 저장·재수집·정정)만 PASS, 나머지 16건 전부 실패 (`results/pre-fix-repro.json`, `logs/zc-prefix.log`) |
| 교정 패치 | **`r4a-from-r3g.patch`** — **7파일**(소스 5 + `build.mjs` 2줄 + 신규 시험 1), 94,545 B, sha256 **`5ccbda7470f39d37afba2d25de4f7d144c7bc8cc8ae6882d403dffe7d2c39e90`**. 깨끗한 R3-G 아카이브에 `git apply --check` rc 0 → 적용 후 추적 **1,483파일 내용 diff 0** (`results/patch-verification.json`) |
| 사후 ZC-01~18 | **18/18 PASS** (`results/post-fix-zc.json`, `logs/zc-post.log`) |
| 정적·빌드 | 루트 `tsc --build` rc 0 · 루트/api/admin `tsc … --noEmit` **전부 rc 0(0B)** · api `node ./build.mjs` rc 0 (`results/static-build.json`) |
| 기존 회귀 | `ZB·FB 22/22` · `ZA 10/10` · `P2-A 18/18` · `PX 4/4` · `P2-C 36/36` · `P1-D 14/14` · `R1-B 6/6` · 렌더 골든 **14/14 diff 0** · `parser-root-cause 17/17` (`results/designated-regressions.json`) |
| 실공시 골든 63 | R3-G 기준선 대비 **changedDocs 0 · changedFields 0** (`results/golden63-compare.json`) |
| 전체 `node --test` | **1,417 tests · 1,356 PASS · 59 FAIL · 2 SKIP** — 실패 59건의 **이름 집합이 R3-G 기준선(59)과 완전 동일(신규 실패 0 · 해소 0)**. 증가분 18건 = 신규 ZC 시험 (`results/full-node-test-summary.json`) |
| 신규 변이 | **15건 전부 KILLED**, 원복 후 소스 sha256·dist 정규화 지문 완전 일치 (`results/mutations-r4a.json`) |
| 경계·정리 | `/workspace/dart` HEAD `2d06f523…`·tree `95eee996…`·status 무변경(기존 미추적 `BLOCKED.md`·`reports/`만) · `/workspace/.tmp/d03_r4a` 삭제 완료 · 외부 DB/네트워크/발송/GitHub 0 (`results/boundary-check.json`) |

---

## 1. 사전 재현 — R3-G 기준선 실측 (`results/pre-fix-repro.json`)

R3-G 기준 트리(`d1b97fc`, 제품 HEAD archive + `cumulative-r3-from-head.patch`)의 dist 로 신규 시험을 먼저 실행했다. 기준선 빌드를 위해 `build.mjs` 에 `structured-align.ts` 엔트리 1줄만 노출했다(로직 변경 0 — R3-A 선례와 동일, 최종 패치에도 포함).

| ID | 사전(R3-G) | 실측 관찰 |
|---|---|---|
| ZC-01 | **FAIL** | 세 표 모두 `CURRENT_EVENT`(`sole-current-event-correction-table`) → `issuePrice 2,000 · newShares 1,000,000 · fundingAmount 3,000,000,000` 이 서로 다른 세 표에서 혼합 결합 |
| ZC-02 | **FAIL** | 6순열 모두 같은 `CURRENT_EVENT`(세 표 결합) — 순서 독립이지만 잘못된 결론 |
| ZC-03 | **FAIL** | 양끝 회차 충돌(1 vs 2)이 있어도 연쇄 결합으로 4표 모두 `CURRENT_EVENT` |
| ZC-04 | **FAIL** | 정체성 근거 없는 가격 전용 두 표가 가격 충돌 1건만으로 같은 사건 그룹(`CURRENT_EVENT`)으로 확정 |
| ZC-05 | **FAIL** | 숫자만 같은 두 표(보통주식(주) 1,000,000 vs 운영자금(원) 1,000,000)가 숫자 집합 일치로 결합 |
| ZC-06 | **FAIL** | `운영자금(원)` vs `운영자금(천원)` 같은 수치가 단위 무시로 결합 |
| ZC-07 | **FAIL** | `eventFacts` 부재 + 사건 정체성 대표값을 마지막 숫자(정정 전 열)로 읽음 |
| ZC-08 | **FAIL** | 비고 열 마지막 숫자(10·20·30)를 정정 후 대표값으로 읽음 |
| ZC-09 | **FAIL** | 같은 라벨 다중 값의 일부 겹침(1,000,000,000)만으로 결합하고 잔여 충돌(2,000,000,000 vs 3,000,000,000) 미확인 |
| ZC-10 | PASS | 양성 대조군(같은 사건 보완 표) — 기준선에서도 정상 결합 |
| ZC-11 | **FAIL** | 정정사항 절 종료(`3. 기타 투자판단에 참고할 사항`) 뒤 40줄 이내 과거 표가 `CURRENT_EVENT`(`correction-report-own-correction-table`) |
| ZC-12 | **FAIL** | 절 안 표가 절 제목에서 40줄은 `CURRENT_EVENT`, 41줄은 `UNATTRIBUTED` — 거리로 의미가 갈림 |
| ZC-13 | **FAIL** | 정정사항 절 안 `unknown` 역할 표가 C1로 `CURRENT_EVENT` + `maySupplyFinancialFields true` → `issuePrice 1,000` 공급 |
| ZC-14 | **FAIL** | `[기재정정]` 정정사항 절 안 두 사건 표(납입일·주식수·가격 충돌)가 C1로 모두 `CURRENT_EVENT` → `newShares 2,000,000` 혼입 |
| ZC-15 | **FAIL** | 정정대상 공시서류와 제목이 같은 과거 `[기재정정]` 연혁 행이 인용 구역을 해제 → 과거 표가 `CURRENT_EVENT`(누출) |
| ZC-16 | **FAIL** | `buildCurrentScopeHtml` 이 제외 표와 행 문자열이 같은 현재 표의 행을 0회 보존(현재 표 행 삭제) |
| ZC-17 | **FAIL** | 현재 구역 인자 없이 `alignIssuePriceWithFunding` 호출 시 전체 문서 폴백으로 제외 표 가격 **1,000 재유입**(throw 없음) |
| ZC-18 | PASS | 양성 대조군(최초 저장 → 재수집 → 정정 저장 일관성) — 기준선에서도 정상 |

EXT 별 사전 관찰값은 `results/pre-fix-repro.json:extObservations` 에 JSON 으로 보존했다(예: ZC-16 `currentRowOccurrences: 0`, ZC-17 `scopeMissingCall: {threw:false, issuePrice:1000}`).

---

## 2. 최소 충분 교정 상세 (`r4a-from-r3g.patch`)

### 2.1 `parse/table-event-attribution.ts` — EXT-R3-02 · EXT-R3-03 · EXT-R3-04

#### (1) `EventRelation` 도입과 그룹 단위 검증 (EXT-R3-02)

- `export type EventRelation = "SAME_EVENT_PROVEN" | "DIFFERENT_EVENT_PROVEN" | "COMPATIBLE_BUT_UNPROVEN" | "INSUFFICIENT_EVIDENCE"` + `compareEventIdentity(a, b)` (대칭).
  - 같은 typed 정체성 속성(날짜·회차·주식수·조달금액) 중 **값이 다르거나 일부만 겹치면(잔여 충돌) → `DIFFERENT_EVENT_PROVEN` (충돌 우선)**.
  - 값까지 모두 같으면 → `SAME_EVENT_PROVEN`.
  - 정체성 일치는 없고 **가격류 키만 겹치면 → `COMPATIBLE_BUT_UNPROVEN`** (동일 사건 입증 아님).
  - 겹치는 typed 속성이 없으면 → `INSUFFICIENT_EVIDENCE`.
  - 기존 `facts` 숫자 집합(라벨·단위 제거) 일치 비교는 **삭제**(ZC-05).
- `countEventGroups()`/`sameCorrectionEventGroup()`(부분 호환 union-find) 삭제 → `analyzeEventGroups()`:
  1. **`SAME_EVENT_PROVEN` 쌍으로만** 클러스터를 만든다(부분 호환을 추이적으로 합치지 않는다).
  2. 클러스터 내부에 `DIFFERENT_EVENT_PROVEN` 쌍이 하나라도 있으면 클러스터 전체 무효 —
     `contradiction-inside-event-group` (ZC-01·02·03·14).
  3. 쌍마다 `SAME_EVENT_PROVEN` 인 완전 연결이 아니면(직접 근거 없는 중간 교량 표) 무효 —
     `unproven-bridge-member` (ZC-01 교량).
  4. **가격 전용 표(정체성 사실 0 + 가격 사실 ≥1)의 단독 클러스터**는, 정체성 사실을 가진 유효 클러스터와 가격 키가 겹치고 그 클러스터 어느 표와도 충돌하지 않을 때 **딱 하나의 클러스터에만** 가격 후보로 붙는다(`price-candidate-of-anchored-event`, ZC-04 아님 / PR-Conflict 유지). 붙일 곳이 0 또는 2개 이상이면 붙이지 않는다.
     - 근거: R3-G `PR-Conflict`(같은 사건 정정 후 발행가 후보 1,387·1,500 경합 보류)는 정체성 있는 표 + 가격만 적은 표의 경합이다. 가격 충돌만으로 사건 동일성을 입증하지 않는다는 원칙을 지키기 위해, **정체성 입증은 앵커 클러스터가 담당하고 가격 전용 표는 가격 경합 후보로만 결합**한다. 앵커(정체성) 자체가 없는 가격 전용 두 표는 결합하지 않는다(ZC-04 → 두 클러스터 → `ambiguous-multiple-correction-event-groups`).
  5. 클러스터가 2개 이상이면 어느 표도 현재 사건으로 확정하지 않는다(`ambiguous-multiple-correction-event-groups`).

#### (2) 실제 절 제목 경계 · C1 분리 (EXT-R3-03)

- `sectionHeadingOf(text)`: `3. 정정사항`(상위 절, 번호 보존), `3-1.`·`1)`·`가.`(하위 절), `Ⅰ.`, `【…】`, 맨몸 `정정사항` 을 절 제목으로 읽는다. 표 행(`| a | b |`)은 제목이 아니다 — 앞머리 한 칸 `| 3. 정정사항`(정정신고(보고) 서식의 표 행)은 제목으로 읽는다.
- `inCorrectionSectionByHeading()`: 표 앞에서 가장 가까운 정정사항 절 제목까지 올라가되, 그 사이에 **절을 닫는 동등·상위 절 제목**(더 상위 단계, 또는 같은 단계에서 번호가 같거나 큼 — `3. 기타 투자판단에 참고할 사항` vs `2. 정정 사항`)이 있으면 종료된 절로 본다. 인용 구역(과거 문서) 안의 절 제목은 이 문서의 절 구조가 아니다. 거리 40줄은 판정 근거에서 제거(40·41줄 동일). 표 자신의 줄 안 `정정사항` 절 표제(정정신고(보고) 서식)는 종전대로 직접 연결로 본다.
- **unknown 증권 역할**: C1 직접 연결(`correctionReport && inCorrectionSection`)이어도 `decision = CURRENT_EVENT`(현재 문서의 정정표임은 인정)로 두되 **`maySupplyFinancialFields = false`** + 사유 `financial-field-authority-unproven-security-role` 으로 **금융 필드 공급 권한을 분리**한다(현재 문서의 정정표임 ≠ 현재 사건의 정정표임 ≠ 금융 필드를 공급할 권한). C1 이 아닌 unknown 표는 종전대로 `UNATTRIBUTED`(`insufficient-event-identity-evidence`).
- **C1 도 사건 충돌 검사를 우회하지 않는다**: 같은 정정사항 절 안의 식별 가능한 표(`share|bond`)끼리 `DIFFERENT_EVENT_PROVEN` 쌍이 있으면 양쪽 모두 `UNATTRIBUTED`(`contradiction-inside-event-group`).
- `isOwnCorrectedTitleSpan()` 보강(ZC-15): 표제 문자열이 `정정대상 공시서류` 값과 같다는 사실만으로 인용 구역을 해제하지 않는다 — 표제 바로 뒤 8줄 안에 **정정사항 절 제목**이 이어질 때만 이 문서 자신의 정정 표지로 인정한다(제주은행 20260916000291 유지, 연혁 표의 과거 `[기재정정]` 행은 인용 유지).

#### (3) typed 사건 사실 (EXT-R3-04)

- `TypedEventFact { fieldRole, unit, currency, revisionSide, kind, value, cellRef }` — 라벨의 업무 역할과 단위/통화(`(원)`/`(천원)`/`(주)`/`(USD)` …)를 분리 보존하고, **머리글의 `정정 전`/`정정 후` 물리 열 위치**로 값의 정정 전후를 정한다.
  - 머리글과 같은 폭의 행: `정정 후` 열 인덱스의 셀을 사용(좌우 반전 허용 — ZC-07), `비고`/`참고`/`주석`/`사유` 열은 값 후보에서 제외(ZC-08).
  - 폭이 다른 행(라벨 반복형 4칸 등): 꼬리 비고 열을 먼저 떼고, 값 셀을 머리글의 `정정 후`/`정정 전` 좌우 순서로 고른다.
  - 비교에는 정정 후(또는 열 구분 없는 단일값)만 사용하고 정정 전 값은 기록만 한다.
- `kind`: 날짜(`date`) · `회차`(`round`) · 주식수(`shares`, 단위 주/주식수 라벨) · 조달·권면 금액(`funding`) 은 **정체성**, `발행가|모집가|공모가|가액|가격|단가|주가`·주식종류 `(원)` 은 **가격류**(동일 사건 입증 근거로 쓰지 않음), 그 외는 비교 제외(`other`).
- typed key = `fieldRole|unit|currency` — 같은 수치라도 라벨/단위/통화가 다르면 비교하지 않는다(ZC-05·06). 같은 라벨의 다중 값은 집합 비교로 **잔여 충돌**까지 확인한다(ZC-09).
- 각 귀속 기록에 내부 추적용 `eventFacts`(현재값만, 예: `shares:보통주식|주=1441961`)를 보존한다(공개 structured 계약 아님).

### 2.2 `parse/document-attribution.ts` — EXT-R3-05 · 금융 필드 scope 분리

- `buildScopedHtml()` 로 `buildCurrentScopeHtml`/`buildFinancialScopeHtml` 를 통합:
  - **`buildCurrentScopeHtml`**: `excluded === true` 표만 물리 제거(현재 사건 구역). `maySupplyFinancialFields === false` 이지만 귀속된 표(unknown C1)는 남긴다(정정항목·정정사유 등은 유지 — 골든63 변경 0).
  - **줄 재매핑 안전화(ZC-16)**: 물리 제거한 표의 줄 범위(`lineRangeKnown`)를 줄→행 매칭 대상에서도 뺀다 — 제외 표와 현재 표의 행 문자열이 완전히 같아도 현재 표 행이 제거 표의 줄에 재연결되어 함께 지워지지 않는다.
  - **`buildFinancialScopeHtml` / `buildFinancialScopeText`** 신설: `excluded === true` 또는 `maySupplyFinancialFields === false` 표를 뺀 **금융 필드(가격·주식수·금액) 전용 현재 구역**. 일반 현재 구역과 호출 계약을 분리한다.

### 2.3 `parse/structured-align.ts` · `structured-context.ts` · `structured-assemble.ts` — EXT-R3-05

- `alignIssuePriceWithFunding(structured, scope, decisions, issuePriceScope)` — **현재 구역 입력(`scopeHtml·scopeText·scopeFullText`) 필수**. 하나라도 빠지면 전체 문서 폴백 대신 명시적 오류로 멈춘다(`alignIssuePriceWithFunding: current-scope inputs … are required — full-document fallback is forbidden (EXT-R3-05)`). 기존 `options.scopeText ?? documentText`, `scopeFullText` 폴백 분기 삭제.
- `alignStructuredFields` 는 `attribution.forbiddenSpans` 가 없으면 폴백 대신 오류로 멈춘다. 금융 필드(가격) 근거 수집은 `buildFinancialScopeHtml/Text` 로만 한다(가격 전용 구역).
- `structured-context.ts` 가 `currentFinancialScopeHtml`·`currentFinancialScopeText` 를 만들고, `structured-assemble.ts` 의 표 가격 근거(`issuePriceScopeHtml`)는 이 금융 필드 전용 구역을 소비한다.
- `build.mjs` 에 `parse/structured-align.ts` 엔트리 1항목(주석 포함 2줄) 추가(신규 시험이 ZC-17 계약을 직접 호출 — 로직 변경 0).

---

## 3. 사후 검증

### 3.1 ZC-01~18 — **18/18 PASS** (`results/post-fix-zc.json`)

| ID | 사후 | 핵심 단언 |
|---|---|---|
| ZC-01 | PASS | 세 표 모두 `UNATTRIBUTED`×`contradiction-inside-event-group`, 3필드 null. **교량 대조군**(충돌 없는 A-B-C) 은 `unproven-bridge-member` |
| ZC-02 | PASS | 6순열 판정·값 완전 동일, 모두 `UNATTRIBUTED` |
| ZC-03 | PASS | 4표 모두 `UNATTRIBUTED`×`contradiction-inside-event-group`(강한 신원 충돌 우선) |
| ZC-04 | PASS | 가격 전용 두 표 → `UNATTRIBUTED`×`ambiguous-multiple-correction-event-groups`, `eventFacts` 는 가격류뿐, `issuePrice null` |
| ZC-05 | PASS | 숫자 같아도 라벨 다르면 결합 금지 → `UNATTRIBUTED`, 3필드 null |
| ZC-06 | PASS | `운영자금|원|KRW` vs `운영자금|천원|KRW` 분리 → `UNATTRIBUTED`, 3필드 null |
| ZC-07 | PASS | 정정 후 열 왼쪽 표: `eventFacts` 정정 후 값(1,441,961 등)·정정 전 값 미채택, 같은 값 표와 `CURRENT_EVENT` 결합 |
| ZC-08 | PASS | 비고 열(10·20·30) 미채택, 정정 후 물리 열 값만, `issuePrice 1,387` |
| ZC-09 | PASS | 부분 겹침 잔여 충돌 → `UNATTRIBUTED`, 두 값 모두 `eventFacts` 보존 |
| ZC-10 | PASS | (긍정) 보완 표 2건 `CURRENT_EVENT`, `1,387·1,441,961·1,999,999,907` |
| ZC-11 | PASS | 절 안 표 `CURRENT_EVENT` / 종료 후 40줄 이내 과거 표 `UNATTRIBUTED`×`correction-table-outside-current-correction-section`, 과가격 1,387 미혼입(2,000 유지) |
| ZC-12 | PASS | 40줄·41줄 모두 `CURRENT_EVENT`, 사유·값 동일 |
| ZC-13 | PASS | unknown 표: `CURRENT_EVENT`·`currentEventProven true`·`maySupplyFinancialFields false`·사유 `financial-field-authority-unproven-security-role`, `issuePrice null`(1,000 미공급) |
| ZC-14 | PASS | C1 정정사항 절 내 두 사건 표 모두 `UNATTRIBUTED`×`contradiction-inside-event-group`, 3필드 null |
| ZC-15 | PASS | 과거 `[기재정정]` 행 인용 유지 → 과거 표 `EXISTING_CITATION`·3필드 null / 대조군(자신의 정정 표지 + `3. 정정사항`) `CURRENT_EVENT` |
| ZC-16 | PASS | 제외 표 제거 후 현재 표 동일 행 문자열 **1회 보존** |
| ZC-17 | PASS | 현재 구역 인자 누락 호출(구·신 호출 모양 모두) 명시적 거부 — 제외 표 가격 1,000 미재유입 |
| ZC-18 | PASS | 최초 저장(1,527·1,000,000·1,527,000,000) → 재수집 유지 → 정정 공시 `CURRENT_EVENT`(C1) 저장 후 1,387·1,441,961·1,999,999,907 |

### 3.2 신규 변이 15건 — **15/15 KILLED** (`results/mutations-r4a.json`)

| 변이 | 방어선 | KILLED 검출 시험 |
|---|---|---|
| MUT-R4A-01 | 그룹 내부 명시적 충돌(A⊥C) 차단 | ZC-01·ZC-02·ZC-03·ZC-14 |
| MUT-R4A-02 | 교량 표(clique 위반) 차단 | ZC-01 교량 |
| MUT-R4A-03 | 가격 충돌만으로 동일성 확정 금지 | ZC-04 |
| MUT-R4A-04 | 부분 겹침 잔여 충돌 확인 | ZC-09 |
| MUT-R4A-05 | 단위·통화 신원 분리 | ZC-06 |
| MUT-R4A-06 | 정정 후 열이 왼쪽일 때 물리 열 사용 | ZC-07 |
| MUT-R4A-07 | 비고 열(마지막 숫자) 미채택 | ZC-08 |
| MUT-R4A-08 | 절 제목 경계로 정정사항 절 종료 판정 | ZC-11 |
| MUT-R4A-09 | 40줄 거리 휴리스틱 제거 | ZC-12 |
| MUT-R4A-10 | unknown 역할 C1 금융 필드 권한 차단 | ZC-13 |
| MUT-R4A-11 | C1 사건 충돌 검사 우회 금지 | ZC-14 |
| MUT-R4A-12 | 문서 제목 일치만으로 인용 해제 금지 | ZC-15 |
| MUT-R4A-13 | 물리 제거 표 줄 재매핑 제외 | ZC-16 |
| MUT-R4A-14 | 가격 정렬 현재 구역 인자 필수 | ZC-17 |
| MUT-R4A-15 | 가격 전용 표 가격 후보 결합(PR-Conflict 유지) | PR-Conflict (P2-A) |

원복: 변이 전후 소스 sha256 3파일 일치 · dist 정규화(빌드 스탬프 2토큰) 파일 목록 지문 일치 — `restore.sourceRestored=true · restore.distRestored=true`.

### 3.3 기존 회귀·골든·전체 시험

- 지정 회귀: 위 0절 표(전부 PASS, `logs/post-*.log`).
- 실공시 골든 63: `parseDocumentZip → parseReportDocumentHtml` 필드별 해시 R3-G 기준선 대비 **changedDocs 0 · changedFields 0**.
- 전체 `node --test`(DATABASE_URL 미설정): 4개 파일군으로 나눠 실행(단일 실행이 300초 샌드박스 상한을 넘어 분할 — 합계 1,417 = 1,399 + 신규 18). 실패 59건 이름 집합이 R3-G 기준선과 완전 동일(신규 실패 0).

---

## 4. 관찰·한계·미검증

- **범위 밖 기존 동작(관찰만)**: `structured.newShares`/`fundingAmount` 리더는 정정 열 반전(ZC-07 표)이나 비고 열이 있는 표(ZC-08 표)에서 각각 정정 전 값(1,309,757)·비고 값(20)을 구조화 값으로 쓰는 기존 동작이 남아 있다(P2-A `PR-12` 도 `issuePrice` 만 보장). 이번 과제는 **사건 귀속 계층의 사건 동일성 근거**(EXT-R3-04) 교정이므로 ZC-07·08 은 귀속 `eventFacts` 와 `issuePrice` 기준으로 단언했고, 공개 structured 값 리더 교정은 하지 않았다(별도 과제 후보).
- **정정 후 열 규칙의 이중 구현**: 가격 근거 계층(`price-evidence.ts`)의 물리 머리글 해석을 import 재사용하지 않고, 같은 의미(머리글 `정정 후/전` 문구 기반, 좌우 반전 허용, 비고 열 제외)를 `table-event-attribution.ts` 안에 typed 사실 추출로 구현했다(순환 import 방지·최소 변경). 두 곳의 규칙이 같은지는 ZC-07·08·PR-12 로 교차 확인했다.
- **PR-Conflict 보존 규칙**: 정체성 있는 클러스터 + 가격 전용(정체성 사실 0) 표의 가격 경합은 "가격 충돌만으로 사건 동일성 확정"이 아니라 **가격 후보 경합 보류**로 유지했다. 앵커 없는 가격 전용 표끼리는 결합하지 않는다(ZC-04). 감사 v8.35 에서 이 경계의 타당성을 재검토할 수 있도록 사유 코드(`price-candidate-of-anchored-event`)와 `eventFacts` 를 기록에 남겼다.
- **실 PG18.7·HTTP·Chromium 미실행**: 본 단계는 파서 계층 변경만이라 해당 게이트는 R4-B(관리자)·R4-C(증거 부록) 및 후속 통합 검증으로 넘긴다. 실패 시그니처 3기준선 비교·DB54 51파일은 수행하지 않았다.
- **`build.mjs` 엔트리 1항목(주석 포함 2줄) 추가**: 시험(ZC-17)이 `alignIssuePriceWithFunding` 을 직접 호출하기 위해 내부 모듈 엔트리를 노출했다(로직 변경 0, R3-A 선례 동일).
- **전체 `node --test` 분할 실행**: 단일 명령이 300초 상한을 넘어 파일 목록 4분할로 실행했고, 합계·실패 이름 집합을 R3-G 기준선과 대조했다(분할 자체가 결과를 바꾸지 않음 — 각 파일은 독립 프로세스).

---

## 5. 변경 파일 (7)

1. `artifacts/api-server/src/dart-bot/parse/table-event-attribution.ts` — EventRelation·그룹 검증·typed 사실·절 제목 경계·unknown 권한 분리·C1 충돌·`isOwnCorrectedTitleSpan` 보강
2. `artifacts/api-server/src/dart-bot/parse/document-attribution.ts` — `buildScopedHtml`(줄 재매핑 안전화)·`buildFinancialScopeHtml/Text`
3. `artifacts/api-server/src/dart-bot/parse/structured-align.ts` — 금융 필드 전용 scope 사용·현재 구역 인자 필수화(fail-closed)
4. `artifacts/api-server/src/dart-bot/parse/structured-context.ts` — `currentFinancialScopeHtml/Text`
5. `artifacts/api-server/src/dart-bot/parse/structured-assemble.ts` — 표 가격 근거를 금융 필드 전용 scope 로
6. `artifacts/api-server/build.mjs` — `structured-align.ts` 엔트리 1항목(주석 포함 2줄)
7. `artifacts/api-server/test/d03-r4a-attribution-zc.test.mjs` — 신규 ZC-01~18 (552줄)

패치: `r4a-from-r3g.patch` sha256 `5ccbda7470f39d37afba2d25de4f7d144c7bc8cc8ae6882d403dffe7d2c39e90` (94,545 B), 깨끗한 R3-G 아카이브 `git apply --check` rc 0 → 적용 후 추적 1,483파일 내용 diff 0.
