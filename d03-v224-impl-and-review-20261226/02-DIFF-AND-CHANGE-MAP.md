# 02. v2.2.3 → v2.2.4 변경 지도 (참조 대비 가공·흡수 내역)

- 기준: `v2.2.3 patched/` (불변) → `v2.2.4 patched/` — 실제 unified diff: `diffs/v223-to-v224.diff` (833줄)
- 신규 시험 diff: `diffs/v223-to-v224-test.diff` (`patched/test` 변경 **0** — 신규 시험은 `tests/e224-integration/`, `tests/v224-mutation/` 에 둠)
- 변경 파일 목록: `changed-files.txt` — **소스 6파일**

## 1. 파일별 변경

### P01 · N1 — `src/dart-bot/parse/correction-table.ts`
- `topLevelTableRanges()` 신설(기존 `topLevelTableInnerHtmls` 대체) — 최상위 표의 inner 시작·끝 **문서 HTML 오프셋**.
- `rawRowsOfTable()` 신설 — 원본 HTML 에서 최상위 표의 행·셀 범위를 읽는다(중첩 `<TABLE>` 깊이 추적, 중첩 `<TR>/<TD>` 를 바깥 셀에 섞지 않음). 셀 텍스트는 `flattenNestedTables(셀 inner)` 로 기존과 동일하게 정규화.
- `LocatedCorrectionEntry` (export): `{ item, fieldLabel, fieldRange, beforeRange, afterRange, rowStart, expanded }` — **pre-sanitize** 항목과 1:1(무변경 정정도 포함; `sanitizeCorrectionItems` 가 버리는 항목도 위치를 남긴다). 각주 확장으로 만든 값은 `expanded: true`, 셀 범위 null.
- `extractCorrectionTable()` 반환에 `located` 추가(기존 `items`·`reason` 불변, `extractCorrectionTableItems` 불변).
- **하지 않은 것**: 중첩 표·각주 참조 대상 자체의 별도 보존은 부분(셀 텍스트 평탄화만), "정정 대상 사건은 정정표 대상 필드로 결정"은 P02에서 필드 라벨로만 판정(사건 ID 부여는 미구현).

### P02 · N1·N2·N3 — `src/dart-bot/parse/structured-fields/funding.ts`
- **정정 후 금액 후보 재작성** (`correctedIssue`):
  - 출처는 `state.correctionTableParsed.located` 뿐(없으면 기존 items를 위치 미입증으로만 읽음). `expanded` 항목 제외.
  - `parseCorrectionAmountText()`: 셀 전체가 `정수(+ 선택적 원)` 일 때만 금액 — `제12회 5,000,000,000`·`1,000원 20%` 같은 혼재 셀의 숫자 접합 차단(F06).
  - `currencyScopeText.indexOf(afterText)` · `numberTokenIndex(currencyScopeText, …)` **역검색 제거**. `scopeOffsetOfHtmlIndex()` 로 정정 후 셀의 실제 HTML 오프셋 → 현재 사건 텍스트 오프셋 변환(F01·F02·F05).
  - 후보가 서로 다른 값으로 둘 이상이면 conflict → 교체하지 않음(첫 항목 채택 금지).
  - `sameAsCurrent = (corrected === resolvedFundingAmount) || (corrected === rawFundingAmount)` — **동일 금액 정정도 근거가 바뀌면 재결합 재판정**(F04).
- `bindFundingCurrency()`: `originSection.foreignEvent`(타 사건 절)이면 그 절의 통화 선언을 결합하지 않음(F03).
- `isForeignEventSectionHeading()`: `증권예탁증권`·`DR 발행` 표제도 타 사건 절로 인정(IND223-05).
- `readFundingCandidates()`: 권면총액 후보가 전부 타 사건 절이면 **호스트 후보로 폴백하지 않고 후보 없음**(제외 후보 부활 차단, F07·P03).
- 표지 다중 금액 `corroborators`: `foreignEvent` 절의 권면총액 제외(IND223-08).
- 정정 보강에서 **동일 `<TABLE>` 블록이 복제**돼 있으면 `recipientSum` 보강 제외(복제 원문 합계를 독립 보강으로 오인 금지, R09).
- **하지 않은 것**: "대상자 합계 경합과 대상자 삭제 분리"(기존 P1 대상자 삭제 가드 유지), "타 역할 표지 보강 후보 제거" 미착수.

### P03 · N4 — `src/dart-bot/parse/structured-readers.ts`
- `derivedAmountIndexes`: `배정주식수 × 발행가` 로 만든 파생 금액만 표시 → 발행가 칸 총액 오기 재계산은 **파생 금액에만** 적용(명시 금액 덮어쓰기 금지, R01·R02·R05).
- `allocationCoversFunding`: 배정표 합계 행이 조달금액과 맞거나, 배정표 금액 합이 조달금액과 맞을 때만 단독 대상자에게 총액 부여(R06·R07).
- `lastConsistentBondRowTerms()`: 적격 행이 둘 이상으로 갈리면 **같은 회차라도 경합(null)** — 마지막 행 자동 선택 제거(B04·B05).
- `numericCellValue()`: 대상자 금액·주식수 칸은 괄호 주석/비율/회차를 걷어낸 뒤 **단일 숫자 토큰**일 때만 값(R10).

### P04 · N2 — `src/dart-bot/parse/structured-context.ts`
- `detailedRoundKey`: 단일 상세 회차 후보도 상위 회차(`issueRound`) 대조를 통과해야 채택(B01).
- 가액조정 대표 행: 회차 일치 행이 없을 때 `adjustments[0]` 자동 선택 제거(회차 미표기 단일 행만 허용).

### P05 · N2·N3 — `src/dart-bot/parse/structured-fields/conversion.ts`
- 열형 전환가 후보에서 병합(칸 수 ≠ 머리글) 행 제외, 라벨-값 행은 열형 후보에서 제외. 같은 표에 라벨-값 행이 있으면 그 표의 열형 후보 미채택(IND222-30 보존).
- 문서 회차(`issueRound`)가 입증되지 않았는데 회차를 단 열형 행은 적격 배제(B03·IND223-18).
- 적격 열형 후보가 상충(둘 이상 값)이면 **conflict=null** — 일반 표·평문 폴백 차단(P01).
- **하지 않은 것**: ACODE 우회 차단(P02), 독립 가격/수량 판정 전면 분리, excluded 상태 유지 전면.

### P08 · N5 — `src/dart-bot/parse/structured-align.ts`
- `alignProspectusBondTerms(structured, documentText, { bondTermsApplicable })`:
  - `bondTermsApplicable = !plainStockProspectus && convertibleBondRights !== false` → 비전환·주식 신고서에서 전환 조건 재생성 금지(B11·P04·B12).
  - **가격×수량 전체 교차 조합 제거** → 같은 행(같은 줄) 또는 같은 절 안 유일 후보일 때만 TermLink 입증, 산술 일치(`가격×수량=조달금액`)는 연결된 쌍의 보조 확인으로만. 서로 다른 연결 쌍이 둘 이상이면 덮어쓰지 않음(B06).
  - 표지 금액 교체(`coverFunding` ≠ 기존 `fundingAmount`) 시 외화 속성(`currency`·`exchangeRate`·`foreignAmount`) 해제(F09 경로).
- `stripBondTermsOfStockProspectus()`: 주식 신고서의 사채 명칭·회차(`exactIssuanceName`·`issueRound`) 제거(B12).

### 변경 없음 (미구현)
- `structured-fields/recipients.ts` (P06 2단계 전면 분리), `structured-assemble.ts` (P07), `structured-state.ts`·`structured-form.ts`·`structured-fields/correction.ts`·`tables.ts`·`document-attribution.ts`·`dart-client.ts` (P09).

## 2. 작업 단위 ↔ 교정 추적표

| 단위 | 상태 | 관련 파일 | 검증 시험 |
|---|---|---|---|
| P01 | 부분(위치·계보 보존) | correction-table.ts | F01·F02·F03·F04·F05·F06 |
| P02 | 부분(최우선 핵심 경로 완료) | structured-fields/funding.ts | F01–F07·F09·P03·R09 |
| P03 | 부분 | structured-readers.ts | R01·R02·R05·R06·R07·R10·B04·B05 |
| P04 | 부분 | structured-context.ts | B01 (B02 양성 대조) |
| P05 | 부분 | structured-fields/conversion.ts | B03·P01 |
| P06 | 미구현(색인·완전배정 입증만) | — | R01·R06·R07 |
| P07 | 미구현 | — | P02·P06·P07 |
| P08 | 부분(교차조합·비적용·FX 교체) | structured-align.ts | B06·B11·B12·P04·P07·F09 경로 |
| P09 | 미구현 | — | — |

- **추적 ID(`REV223-M01~M03`, `m01~m06`, `EXT-V223-01~33`) 항목별 1:1 대조표는 본 회차에서 완성하지 못했다.** 참조 §06의 E224 반례와의 대응은 위 표까지이며, 원장 항목 대조는 독립 검수에서 보완이 필요하다(미완 항목으로 명시).
- 특정 회사·공시·접수번호·시험 ID·숫자 하드코딩: 신규 분기 **0건**(기존 주석·정규식의 서식 어휘는 유지).
