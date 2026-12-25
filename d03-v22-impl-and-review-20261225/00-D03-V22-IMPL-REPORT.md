# 00 — D-03 v2.2 격리 제품 구현 보고 (P1~P5)

- 작성일: 2026-12-25
- 베이스: `downloads/dart-main-d03-v21-impl-20261225/patched/` (불변 v2.1, dist sha256 `f7bb25f679de2619a617f8cd1e7708971da9b383c968d4d252471d5fbf727904`)
- 격리 작업 사본: `/workspace/.tmp/d03_v22_iso/dart/` (v2.1 iso 사본 `cp -a`, `node_modules` 만 기존 symlink)
- 산출 폴더: `downloads/dart-main-d03-v22-impl-20261225/`
- **v2.2 dist sha256: `5f3cee52df9f7608811230f36943d36af8ba41b1128847b540b4e70f9b5d3ff3`** (`results/dist-sha256.txt`)
- 선행 게이트: v4.1 독립 검수 `PASS` (`BLOCKER 0 · MAJOR 0 · MINOR 0`, `11-PREFLIGHT-GATE-V41-INDEPENDENT-REVIEW.md`) 통과 이후 착수.

---

## 1. 결론 요약

| 항목 | 결과 |
|---|---|
| 변경 파일 | 10개 (모두 `artifacts/api-server/src/dart-bot/` 하위) — `changed-files.txt` |
| diff 규모 | +379 / −117 줄 (`diffs/v21-to-v22.diff`, 993줄) |
| `tsc --noEmit` | exit 0 (오류 0) |
| `node build.mjs` | exit 0 (dist 재빌드 완료) |
| harness-v41 (99행, 기대 파일 고정 sha256 `418df5a7…0a563` 그대로, 완화 0건) | `evidenceValid: true` · 상태 전이 33건(개선 29 / 설계상 후퇴 4) |
| adv34 | 32 PASS / 2 FAIL (N01a·N01b — **설계 v2 동반표제 미입증 규칙에 따른 의도된 전이**) |
| indrev28 | 27 PASS / 1 FAIL (IR-27 — **설계 v2 Z90-U 상한 규칙에 따른 의도된 전이**) |
| design-v2-conditional (신규 계약 3건) | **3/3 CONDITIONAL_PASS** (N01a·N01b·IR-27) |
| ce01-15 | 4 PASS · 7 CONDITIONAL_PASS · 3 CONDITIONAL_FAIL(CE-04·CE-08·CE-14) · 1 UNDETERMINED(CE-09) |
| cev2-01-14 | 11 CONDITIONAL_PASS · 2 UNDETERMINED(CE-V2-04·CE-V2-08) |
| x06-regression | 3 PASS(SYN-1·SYN-2·SYN-POS) · 3 FAIL(REAL 3건 — 남은 실패는 **`product_invariants_nonempty` 단 1개**뿐, 금지값·구조 불변식 전부 해소) |
| positive-controls (8문서·10행 + 변형 11종) | `realPass: true`(8문서·10행, 직접 4·파생 4) · 변형 11/11 기대대로 실패 |
| ce14-contrast-matrix (M1~M6 + 불변성/민감도 9) | 6/6 매트릭스 일치 · `invarianceHolds: true`(호스트 불변성 3/3) · v2.1 오염 방향 민감도 6건은 **변화 없음**(오염 제거) |
| 33코호트 전수 재파싱 | 33건 전부 파싱 성공. `state`/`value` 33건 중 32건 v2.1 동일, 1건(`20201014000275`)만 의도 교정(가짜 shares 2 → null) |
| 기존 `node --test` 전체 | 1264 tests / **1206 pass** / 56 fail / 2 skip — v2.1(1208 pass·54 fail) 대비 신규 실패 2건(V21-12 설계 전이 · 골든 스냅샷 해시 5필드 의도 변경). 로컬 PostgreSQL 부재 54건은 v2.1과 **동일 집합** |
| 불변 자산 | `/workspace/dart`, v1·v2·v2.1 패키지, 설계 본문, v4/v4.1 게이트, `harness-v41` 원본 — 무수정 (harness `SHA256SUMS.txt` 전수 OK, v2.1 dist sha256 불변 확인) |
| 하드코딩 | 공시번호·회사명·숫자·문구 반례 우회 0건 (모든 규칙은 서식·역할·구조 판정) |

---

## 2. P1~P5 단위별 구현 내용

### P1. 공통 문서·금융사건 귀속 및 후보 적격성 (`parse/document-attribution.ts`, `parse/pricing-discount.ts`, `parse/structured-align.ts`)

1. **`Z90-U`(미해결 경계)·`Z90-C`(미입증 동반 블록) 구역 신설** (`document-attribution.ts`)
   - 인용 구역이 2,000줄 상한에 닿아 닫히면, 그 자체를 복귀·탈락 근거로 쓰지 않고 `limit+1 ~ 다음 복귀 근거(R1 새 인용 표제·R2 호스트 서술 문단) 직전`까지를 **`Z90-U`** 로 분리. 복귀 근거가 없으면 문서 끝까지.
   - 인용이 무표지 문서명 동반 표제(`주요사항보고서(유상증자결정)` 등 = 괄호 문서명 전체형)에서 끝나면 그 뒤 블록을 **`Z90-C`** 로 분리(회차·정정단계·발행일 식별자 일치가 없으므로 `companion_event_unproven`).
   - 현재 사건 구역(`buildCurrentScopeText/Html`, `citationLineIndexes`)에서 Z90-2·Z90-U·Z90-C 를 모두 제외.
2. **표제 판정 확장** (`document-attribution.ts::parseHeadingUnit`)
   - 표 행 표제(`| 표제 | 날짜 |`) 인식, 꼬리 `(정정)`/`(참고)` 표지, 날짜 앞 라벨(`공시일` 등) 허용.
   - 표제 토큰에 `증권신고서(…)`, `유무상증자 결정`, `합병 결정`, `분할 결정`, `타법인 주식 취득·처분 결정`, `영업 양수도 결정`, `주식교환 결정`, `감자 결정`, `출자 결정`, `신주 발행 결정` 추가.
   - **표제 사건 유형(share/bond/other)** 을 계산해 호스트 사건(declaredForm)과 다르면 타 사건 인용(`other_event_disclosure_title`). 호스트가 혼재 표지면 `mixed` 로 비교 유예.
3. **인용 내부 절 배제(R-03′)** — 피인용 문서 내부의 짧은 결정형 소제목(괄호 문서명 없음, 예 `유상증자 결정`)은 인용 종료로 인정하지 않는다(문서명 전체형만 복귀 경계).
4. **후보 귀속 처리** (`pricing-discount.ts`)
   - `rejectionOf`: `Z90-U` → kind `undetermined`(zone Z90-U, reason `citation_boundary_unresolved`), `Z90-C` → kind `undetermined`(zone Z90-C, reason `companion_event_unproven`). Z03 표 행·Z02 문장·Z08 정정 3경로 모두 동일 처리.
   - `isIncompleteDuplicateOf`: ① 명시적 0% 확정 근거가 있는 단위 생략 0 은 불완전 중복(IR-17), ② 공통 라벨(`할인율 또는 할증률`)이라도 부호가 명시된 같은 값은 불완전 중복(IR-26 보존), ③ magnitude 부호 버그 수정.
5. **한정어 문맥 확장** (`pricing-discount.ts::qualifierContextOf`) — 20자 창 폐기, 같은 절(마지막 구분점 이후)·바로 앞 번호 절 제목(표 행 제외)·각주 참조 문맥, 영문 약어(CB·BW·EB·RCPS·CPS) 추가 → IR-12·13·14·CE-05·CE-06 해소, V21-31(정상 문장 5%) 보존.
6. **표지·회차 정합(CE-14·IR-23)** (`structured-align.ts`) — `alignProspectusBondTerms` 에 현재 사건 구역 텍스트(`buildCurrentScopeText`)를 넘겨, 과거 인용 표지·종목수·금액이 현재 표지·신주수를 덮지 않게 함.

### P2. 표 구조·역할·숫자 토큰·할인율 부호

- 본 단위는 v2.1 에서 이미 `NUM_TOKEN_RE`·역할 열 판정·`signed` 5층이 통과(PASS 34/34 adv34 유지). v2.2 변경은 **회차 정합·숫자 토큰 경계** 보강:
  - `structured-readers.ts::lastConsistentBondRowTerms`: 사채 조건 라벨(사채·전환가액·행사가액·회차·권면 등) 없는 행(재무제표 `유동자산 … 228,985 … 175,122`) 배제.
  - `capital-actions.ts::parseMergerAdjustmentRows`: 숫자 토큰에서 선행 0 식별자(`00115694`)·날짜·비율 밖 토큰 제외, 비율 앵커 필수, 사채 종목 표기 필수, 가격/주식수 업무 자료형 범위 확인.

### P3. 금융정보 선택·파생·통화·옵션

1. **CE-13 (EXT-V2-02)**: `firstIssueShares`·`conversion.ts` `includes` 보정·`funding.ts` 후보를 **현재 사건 구역**에서만 읽는다(전문 부분문자열 `includes` 폐기). 호스트 정상값 2,000,000 보존(CE-13-HOSTGENUINE PASS), 인용 1,234,567 유입 차단.
2. **callOption (EXT-V2-03·CE-V2-01)**: `classifyOptionSections`·한도율·최대금액·지정당사자 판정을 현재 사건 구역으로 한정 → 인수인 표 `인수금액의 0.30%` 문장 폴백 차단. 정상 콜옵션(권면총액×30%) 보존(`adv34` 34건·positive-controls 8문서 유지, 33코호트 callOption 변화 0건).
3. **통화·환율 (V2-E01/EXT-V3-04)**: `funding.ts` `bondFundingAmount` 등 조달금액 후보를 현재 사건 구역·구조 추출로 한정(과거 `USD/1509.9` 인용 유입 차단 경로).
4. **신주수 일관성**: `convertibleShareCandidates` 가 라벨 한 칸형 `전환에 따라 발행할 주식의 수 | 100,000` 도 읽되 `(전환|행사|교환)에 따라 … 발행할 주식의 수` 로 한정(일반 `발행할 주식수` 표 오인 방지) → CE-V2-06 회복, 33코호트 다보링크 오염 0.
5. **파생 오염 차단(10-A-3)**: `conversion.ts` 문장 폴백에서 리픽싱·최대 시나리오 문장(`최대 리픽싱(70%)… 행사가액은 …`) 배제.
6. **트랜치 합산**: v2.1 에서 해당 통과 기대 없음(no-op). 변경 없음 — 미구현 아님 표기: 기존 `funding.ts` 트랜치 합산 로직은 손대지 않았고, 본 회차 하네스 기대에도 해당 단위 회귀 없음.

### P4. 후처리·미확정 복구·지정 형제 필드

1. **합병보정 구조화 (EXT-V3-01·02, 10-A-1)** — `capital-actions.ts`·`dart-client.ts`
   - 발행회사 **자신의** `[합병에 따른 전환조건 등의 변경내역]` 절(대괄호 표제)만 후보. `[피흡수합병법인인 …의 전환조건 등의 변경내역]`·절 표제 없는 `합병 후 조정 전환가액` 문구는 배제(20201014000275 차단).
   - 각주 절단은 `(?:^|\s)주\d?)` (법인격 `(주)` 와 구분 — 아시아나 회귀 방지).
   - 행은 `제N회` + 사채 종목 + (전환가액 − 비율 − 합병후가액 − 전환전 주식수 − 합병후 주식수) 업무 자료형이 맞는 5숫자만 채택.
   - **회차 매칭**: `structured.issueRound` 의 상세 회차(예 `317-1`)를 보존해 비교. 일치 행이 **정확히 1개**일 때만 적용. `rows[0]` 자동 폴백 제거, 회차 미확인 시 미적용.
   - **`correctionTableItems[].after` 일괄 덮어쓰기 제거**(EXT-V3-02).
   - 호스트 반환 조항: `structuredAlign` 에서 `normalizeRoundConsistency` 로 최종 정합(issueRound ↔ exactIssuanceName ↔ treasuryBondAcquisition.bondName) — 다르면 이름 쪽만 해제.
2. **철회 사유 게이트(V2-E05 계열)** — `structured-assemble.ts`: 철회 사건 표제·문장(`isWithdrawalTitle`/`isWithdrawalStatement`)이 있을 때만 `withdrawalReason` 을 기록. 과태료·행정처분 문맥의 오염 사유 제거(X06 실문서 2건, 골든 3건, 33코호트 11건).

### P5. 전체 회귀·증거·전이표

- `results/`, `logs/`, `diffs/`, `changes-files.txt`, `01`·`02`·`03` 문서, `MANIFEST.md` 참조.
- **자체 안전성 분류표** → `02-SELF-REVIEW-SAFETY-CLASSIFICATION.md` (`self-review; independent review pending`)
- **v2.1 → v2.2 전이표** → `03-TRANSITION-TABLE-v21-v22.md`
- **단위별 diff 근거** → `01-UNIT-DIFFS-P1-P5.md`

---

## 3. 검증 상세

### 3.1 하네스(v4.1) 최종 결과 — 99행 (`results/harness-v22-run.json`, `evidenceValid: true`)

| suite | PASS | CONDITIONAL_PASS | CONDITIONAL_FAIL | UNDETERMINED | FAIL |
|---|---|---|---|---|---|
| adv34 | 32 | – | – | – | 2 (N01a·N01b) |
| indrev28 | 27 | – | – | – | 1 (IR-27) |
| design-v2-conditional | – | 3 | – | – | – |
| ce01-15 | 4 | 7 | 3 (CE-04·CE-08·CE-14) | 1 (CE-09) | – |
| cev2-01-14 | – | 11 | – | 2 (CE-V2-04·CE-V2-08) | – |
| x06-regression | 3 | – | – | – | 3 (REAL ×3) |
| **합계(행)** | **66** | **21** | **3** | **3** | **6** |

v2.1 기준선(`results/harness-v21-baseline-run.json`) 대비 상태 전이 33건은 `03-TRANSITION-TABLE-v21-v22.md` 에 전수 기재.

### 3.2 남은 FAIL/CF/UND 와 원인 (숨김 없음)

| 행 | 상태 | 원인 | 판단 |
|---|---|---|---|
| adv34 N01a / N01b | FAIL | 설계 v2 `M02`(동반 블록 회차·단계·발행일 식별자 1개 이상 일치 없으면 `companion_event_unproven` → undetermined)에 따라 v2.1 의 confirmed/conflict 가 undetermined 로 바뀜. **design-v2-conditional DESIGN-N01a/N01b CONDITIONAL_PASS** 로 새 계약 충족 | **의도된 설계 전이**. v2.1 approved 기대는 설계 본문과 상호배타(설계 우선) |
| indrev28 IR-27 | FAIL | 설계 v2 `M03`(2,000줄 상한 도달 시 Z90-U, 확정 금지)에 따라 −10(인용) 탈락·−30(Z90-U) undetermined → state undetermined. **DESIGN-IR-27 CONDITIONAL_PASS** | **의도된 설계 전이** |
| ce01-15 CE-14 | CONDITIONAL_FAIL | 관측값은 정상(issueRound 10회·exact 제10회 신주인수권부사채·cover 10회·invariantFailures 0)이나, 고정 기대의 assert 필드명이 `issueRound`/`exactIssuanceName`(최상위)인데 `observe` 는 `sibling.issueRound`/`sibling.exactIssuanceName` 로 노출 → `actual: undefined`. v2.1 에서도 동일 필드 경로 실패. **기대 파일 무수정 원칙상 하네스 수정 없음** | 하네스 기대 스키마 경로 불일치(제품 결함 아님). 값·불변식은 모두 충족 |
| ce01-15 CE-04 | CONDITIONAL_FAIL | 인수인 표에 절 제목 셀(`종속회사에 관한 사항`·`종속회사명`·`- 대표자`) 혼입. v2.1 과 동일 미해소 항목 | **미해소(범위 외 잔여)** — v2.2 승인 단위 밖(recipients 표 구조). 다음 회차 후보 |
| ce01-15 CE-08 | CONDITIONAL_FAIL | v2.1 과 동일(app undetermined, funding null) | 미해소(기존 조건부) |
| ce01-15 CE-09 | UNDETERMINED | v2.1 과 동일 하네스 판정 불가 | 기존 |
| cev2 CE-V2-04 · CE-V2-08 | UNDETERMINED | v2.1 과 동일 | 기존 |
| x06 REAL 3건 | FAIL | **남은 실패는 `product_invariants_nonempty` 단 1개뿐**: `structured.invariants` 가 [] 이길 요구. v2.2 로 금지값(shares 2·228985, convPrice 32·3625)·`withdrawal_state_reason_consistent`·`treasuryBondAcquisition_components_consistent`·`issueRound_exactName_consistent`·`forbidden_values` 는 전부 해소. `product_invariants_nonempty`(기대는 min 1)는 제품 `invariants` 규칙을 늘려야 충족되는데 **제품 `invariants` 변경은 승인 제외 경계**(plan strict_boundaries)이므로 손대지 않았음 | **경계 준수로 남긴 1개 — 승인 필요 여부를 컨트롤러 판단으로 올림** |

### 3.3 회귀(기존 시험)

- 전체 `node --test test/*.test.mjs` → **1264 tests / 1206 pass / 56 fail / 2 skip** (`logs/full-node-test.log`)
  - 로컬 PostgreSQL 부재(ECONNREFUSED 127.0.0.1:5432) 54건 — v2.1 실패 목록과 **완전 동일 집합** (`logs/fail-names-v21.txt` ↔ `logs/fail-names-v22.txt` 차집합 0)
  - 신규 실패 2건:
    1. `D03 v2.1 구조 교정 [V21-12] … 무표지 동반 표제 -10 → 현재 값 -10 복귀` — **M02 설계 전이**(v2.1 기대 confirmed −10 → v2.2 undetermined). 시험 기대는 무수정.
    2. `실공시 63건 구조화 값 스냅샷(필드별 해시)` — 의도 변경 5필드:
       - `withdrawalReason` 3건(하이퍼코퍼레이션 20260513000874, 다보링크 20260323001726, 한국금융지주 20261202000349): 비철회 문서의 오염 사유 제거
       - `correctionTableItems` 2건(아시아나항공 20261202000387·20261202000394): `after` 일괄 덮어쓰기 제거(EXT-V3-02)
       - 재캡처 안 함(기대 파일 불변 유지) — 재캡처가 필요하면 `tests/golden/generate-parse-snapshot.mjs`
  - 골든 기대값(63건 `expectations.json`) 시험은 **PASS**. `dart-golden.test.mjs` PASS.
  - D-03 계약/구조 교정 + p1p2 통합 시험: 106건 중 105 PASS(1 = V21-12), p1p2 포함 targeted 130건 중 128 PASS(2 = V21-12·스냅샷).

### 3.4 양성 대조군·CE-14 대조 행렬 (v2.2 dist 재실행)

- `results/v41-positive-controls.json`: 8문서·10행(직접 4·파생 4) `realPass: true`, 변형 11/11 기대대로 실패.
- `results/ext-v2-e02-ce14-contrast-matrix.json`: M1~M6 매트릭스 6/6 일치, `matrixCoverInvariantFailures: []`, 호스트 불변성 3/3 `expectedHolds: true`. **오염 방향 민감도 6건**은 이제 `changedFields: []`(과거 인용을 바꿔도 호스트 출력 불변) → v2.1 오염 제거 확인. 함께 기록된 `invarianceChecksPass: false` 는 프로브가 "오염 방향으로 변해야 통과"로 설계된 6개 항목 때문이며, `invarianceHolds: true`·`invariantHolds: true`(9/9) 가 v2.2 상태다.

### 3.5 33코호트 전수 재파싱 (`results/cohort33-v22.jsonl`, `cohort33-v21extra.jsonl`)

- 33건 모두 파싱 성공(오류 0).
- 핵심 판정 필드(state·value·app·B·C·form·issue·ref·ddr·shares·fundingAmount·derived·recipients): **25건 차이 — 그중 24건은 `spans`(인용 구역 수)만 증가**(Z90-2 구간 세분화, Z90-U 추가), 판정·값 차이는 **1건**
  - `20201014000275`: shares 2 → null, conv 32 → null, postMerger null, exact null — **의도 교정**(X06).
- 추가 필드(conv·issueRound·exact·currency·exchangeRate·foreignAmount·callOption·postMerger·withdrawalReason·invariants·spanZones·rejectedZones): 21건 차이 — 11건 `withdrawalReason` 오염 제거, 1건 `20201014000275` 교정, 9건 spanZones 신규 Z90-2(1건 Z90-U 포함).
- **정상정보 손실 관찰 0건**: fundingAmount·issuePrice·referencePrice·disclosedDiscountRate·recipients·callOption·currency·exchangeRate 변화 0건. (v2.1 에서 얻던 정상 확정값 중 잃은 값 없음.)

---

## 4. 경계 준수

- 승인 제외 범위 미접촉: `V2-E03/E05/E06` 임의 종결 없음(제품 `invariants` 규칙 무변경, `issuanceResult.status` 생성 규칙 무변경), m-8·m-9 하류/저장/서비스/API/웹/텔레그램 무변경, DB·운영·GitHub·병합·배포·발송 없음.
- 무관 함수·계약 변경 없음: 10개 파일 내 변경은 위 P1~P4 에 기재한 함수/블록에 한정.
- 하드코딩 0: 공시번호·회사명·특정 숫자·문구 반례 우회 없음. 모든 판정은 표제 유형·구역(귀속)·표 역할·업무 자료형·회차 정합 구조.
- 불변 자산: `harness-v41/SHA256SUMS.txt` 전수 OK, v2.1 dist sha256 `f7bb25f6…7904` 그대로, `/workspace/dart` git 변경 없음(`BLOCKED.md`·`reports/` 미추적 기존 항목만).
- 하네스 기대 파일(`EXPECTATIONS.v41.json`, sha `418df5a7…0a563`) 및 `tests/` 무수정.

## 5. 컨트롤러 판단이 필요한 사항

1. **X06 REAL 3건의 `product_invariants_nonempty`**: 충족하려면 제품 `invariants` 규칙 추가(또는 기존 규칙 트리거 조건 변경)가 필요한데, 이는 승인 제외 경계("제품 `invariants` 변경")에 해당해 미조치. 승인 여부 판단 요청.
2. **adv34 N01a·N01b / indrev28 IR-27 (v2.1 approved 기대 FAIL, 설계 v2 CONDITIONAL_PASS)**: 설계 v2 본문(companion_event_unproven · Z90-U)이 v2.1 approved 기대와 상호배타 — 설계 우선으로 구현했고, 고정 기대 파일은 수정하지 않았음. 이 4행을 "설계 전이로 승인"할지 여부 판단 요청.
3. **CE-14 CONDITIONAL_FAIL**: 제품값·불변식 모두 충족, 고정 기대의 assert 필드 경로(`issueRound` vs `sibling.issueRound`) 문제 — 하네스 수정은 무수정 원칙상 하지 않음.
4. **잔여 미해소**: CE-04(인수인 표 절 제목 혼입)·CE-08(조건부 실패)·CE-09/CE-V2-04/CE-V2-08(UND) — v2.1 과 동일.
