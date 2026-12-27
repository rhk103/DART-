# 골든 변경 76항목 업무 의미 분류 초안 — 하이퍼코퍼레이션 `20260513000874` (v227 → v228)

- 작성: 2026-12-27 KST · `D-03 v2.2.8-RC1` 검수기·스펙·집계 트랙 · 근거: 외부 기술감사 v8.23 §13 · §20 [8] (`EXT-V228-09`)
- 성격: **관측 결과(76경로 변경)에 대한 경로별 업무 의미 판정 초안** — 원본 관측 결과·v228 결과·골든 스냅샷은 무수정.
- 재관측 근거: `evidence/golden-diff-v227-v228-rc1.json` (RC1 결속 비교기로 v227→v228 전 63문서 재관측, **원본 `golden63-diff-v227-v228.json` 과 항목 단위 완전 동일** · sha256 `13e8c67e9df7948af9785e4401c1720ba00c0cfa762a1656f18310ca08550f8c`)
- 대조 원본: `/workspace/downloads/d03-v228-impl-20261227/results/golden63-diff-v227-v228.json` sha256 `1f8f386b007abda914ead92e610dbcf3fd7014b385c9ba702455781aa9ac2954`

## 1. 요약

| 구분 | 값 |
|---|---:|
| 변경 문서 | 1건 (`20260513000874` 하이퍼코퍼레이션) / 관측 63건 |
| 전체 변경 경로 | **76** |
| 변경 종류 | removed **74** · modified **2** · added **0** |
| 최상위 컨테이너([recipientDetails]·[subscribers]) | **2** (modified 7→0 / 3→0) |
| 행 컨테이너([recipientDetails, i]) | **7** (removed) |
| 리프(필드값) | **67** = recipientDetails 필드 64 + subscribers 이름 3 |
| 업무 분류 | **76/76 = PRF-05B 의도된 변경**, 예상 밖 변경 **0** |

**해석**: v227 이 과거 표222(제3자배정 유상증자 신주배정 대상자 변동내역, 2025-06-27 결정)에서 현재 대상자로 잘못 승격한 7행·3명이 공개 structured 의 `recipientDetails`·`subscribers` 에서 제거되고 배열이 빈 값이 됐다. 현재 공모 값(조달금액 20,443,500,000 · 발행가 2,655원 · 신주 7,700,000주 · 회차 null · 전환가 null)은 76변경에 없다(불변). 과거 이력은 공개 structured 가 아니라 내부 근거 `recipientEvidence.historicalEvidence`(18행·고유 7명·물리 금액 셀 7 = GROUP_TOTAL 3 / INDIVIDUAL 4)에 별도 보존된다.

## 2. 분류 정의(경로 계층 · 업무 의미)

| 분류 코드 | 계층 | 경로 수 | 의미 |
|---|---|---:|---|
| `CURRENT_RECIPIENT_ARRAY_EMPTIED` | 최상위 컨테이너 | 1 | `["recipientDetails"]` 배열 7→0 — 현재 사건 대상자 0 (과거 표222 이력 분리) |
| `HISTORICAL_ROW_CONTAINER_REMOVED` | 행 컨테이너 | 7 | `["recipientDetails", i]` 과거 이력 행 객체 제거 (이 행 내부 리프 제거의 상위 경로) |
| `HISTORICAL_ROW_FIELD_REMOVED` | 리프 | 64 | 제거된 과거 행의 필드값(이름·금액·주식수·비율·최대주주·대표자·관계·financials 하위값) |
| `CURRENT_SUBSCRIBERS_ARRAY_EMPTIED` | 최상위 컨테이너 | 1 | `["subscribers"]` 배열 3→0 — 과거 이력 대상자명이 현재 청약자 목록에 남지 않음 |
| `HISTORICAL_SUBSCRIBER_NAME_REMOVED` | 리프 | 3 | `["subscribers", i]` 과거 이력 대상자명 제거 |

### 2.1 v227 이 잘못 승격한 7행(제거 대상) 요약

| 행 index | 이름 | investmentAmount | shares | 금액 소유(현재 계약) | v227 결함 |
|---:|---|---:|---:|---|---|
| 0 | FANATIC STRATEGIC HOLDINGS PTE. LTD. | 37,000,000,000원 (370억) | 5,786,582 | GROUP_TOTAL(370억 그룹 총액 5명 공유) | 과거 표222 이력을 현재 대상자로 승격 + 그룹 총액을 개인 금액으로 복제/부분 추출 |
| 1 | FANATIC STRATEGIC HOLDINGS PTE. LTD. | 37,000,000,000원 (370억) | 5,786,582 | GROUP_TOTAL(370억 그룹 총액 5명 공유) | 과거 표222 이력을 현재 대상자로 승격 + 그룹 총액을 개인 금액으로 복제/부분 추출 |
| 2 | FANATIC STRATEGIC HOLDINGS PTE. LTD. | 35,000,000,000원 (350억) | 5,786,582 | GROUP_TOTAL(350억 그룹 총액 5명 공유) | 과거 표222 이력을 현재 대상자로 승격 + 그룹 총액을 개인 금액으로 복제/부분 추출 |
| 3 | 씨사이드투자조합 | 29,600,000,000원 (296억) | 14,162,676 | INDIVIDUAL(296억 개별) | 과거 표222 이력을 현재 대상자로 승격 + 그룹 총액을 개인 금액으로 복제/부분 추출 |
| 4 | 씨사이드투자조합 | 29,600,000,000원 (296억) | 14,162,676 | INDIVIDUAL(296억 개별) | 과거 표222 이력을 현재 대상자로 승격 + 그룹 총액을 개인 금액으로 복제/부분 추출 |
| 5 | 제이케이(JK)신기술투자조합제12호 | 15,000,000,000원 (150억) | 8,556,759 | INDIVIDUAL(150억 개별) | 과거 표222 이력을 현재 대상자로 승격 + 그룹 총액을 개인 금액으로 복제/부분 추출 |
| 6 | 제이케이(JK)신기술투자조합제12호 | 15,000,000,000원 (150억) | 8,556,759 | INDIVIDUAL(150억 개별) | 과거 표222 이력을 현재 대상자로 승격 + 그룹 총액을 개인 금액으로 복제/부분 추출 |

- 7행 금액 합 = **198,200,000,000원 (1,982억원)** — 이는 과거 변동이력 표222 의 물리 셀 산술합(그룹 3셀 370/370/350억 + 개별 4셀 296/296/150/150억)이지 현재 공모 조달금액(20,443,500,000원)이 아니다. `PRF-10` 의 산술·표시 시험(1,982억·969.5%)은 그대로 유지되며 업무 대사(NOT_COMPARABLE)로 반환하지 않는다.
- 고유 대상자 3명: FANATIC STRATEGIC HOLDINGS PTE. LTD. / 씨사이드투자조합 / 제이케이(JK)신기술투자조합제12호 — `subscribers[0..2]` 제거 리프와 정확히 일치.

## 3. 경로별 분류 — 전체 76항목

| # | 경로(path) | 종류 | 계층 | before → after | 분류 | 업무 의미 |
|---:|---|---|---|---|---|---|
| 0 | `["recipientDetails", 0, "financials"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 0 재무정보 컨테이너/리프 제거(과거 이력 행 부속 필드). 행 제거에 종속된 변경. |
| 1 | `["recipientDetails", 0, "investmentAmount"]` | removed | leaf | number:37000000000 → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 0 투자금액 리프 제거(과거 표222 금액 37,000,000,000원 = 370억원, GROUP_TOTAL(그룹 총액 — 개인 귀속 금지 대상이 v227 에서 개인 금액으로 복제됨)). 현재 공모 조달금액 20,443,500,000원과 무관. |
| 2 | `["recipientDetails", 0, "investmentRatio"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 0 investmentRatio 리프 제거(과거 이력 행 부속 필드, 값 null). 행 제거에 종속된 변경. |
| 3 | `["recipientDetails", 0, "largestShareholder"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 0 largestShareholder 리프 제거(과거 이력 행 부속 텍스트/널). 행 제거에 종속된 변경. |
| 4 | `["recipientDetails", 0, "name"]` | removed | leaf | string:FANATIC STRATEGIC HOLDINGS PTE. LTD. → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 0 대상자 이름 리프 제거(과거 표222 이력 대상자명 'FANATIC STRATEGIC HOLDINGS PTE. LTD.'). 현재 사건 대상자 아님. |
| 5 | `["recipientDetails", 0, "relationship"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 0 relationship 리프 제거(과거 이력 행 부속 필드, 값 null). 행 제거에 종속된 변경. |
| 6 | `["recipientDetails", 0, "representative"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 0 representative 리프 제거(과거 이력 행 부속 텍스트/널). 행 제거에 종속된 변경. |
| 7 | `["recipientDetails", 0, "shares"]` | removed | leaf | number:5786582 → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 0 배정주식수 리프 제거(과거 표222 주식수 5786582주). 현재 공모 신주 7,700,000주와 무관. |
| 8 | `["recipientDetails", 0]` | removed | row-container | object(keys=8) → missing | `HISTORICAL_ROW_CONTAINER_REMOVED` | recipientDetails[0] 행 객체 컨테이너 제거. v227 이 과거 표222 이력에서 현재 대상자로 잘못 승격한 7행 중 1번째 행. 이 행의 필드 리프 제거는 모두 이 행 제거의 하위 경로다. |
| 9 | `["recipientDetails", 1, "financials"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 1 재무정보 컨테이너/리프 제거(과거 이력 행 부속 필드). 행 제거에 종속된 변경. |
| 10 | `["recipientDetails", 1, "investmentAmount"]` | removed | leaf | number:37000000000 → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 1 투자금액 리프 제거(과거 표222 금액 37,000,000,000원 = 370억원, GROUP_TOTAL(그룹 총액 — 개인 귀속 금지 대상이 v227 에서 개인 금액으로 복제됨)). 현재 공모 조달금액 20,443,500,000원과 무관. |
| 11 | `["recipientDetails", 1, "investmentRatio"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 1 investmentRatio 리프 제거(과거 이력 행 부속 필드, 값 null). 행 제거에 종속된 변경. |
| 12 | `["recipientDetails", 1, "largestShareholder"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 1 largestShareholder 리프 제거(과거 이력 행 부속 텍스트/널). 행 제거에 종속된 변경. |
| 13 | `["recipientDetails", 1, "name"]` | removed | leaf | string:FANATIC STRATEGIC HOLDINGS PTE. LTD. → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 1 대상자 이름 리프 제거(과거 표222 이력 대상자명 'FANATIC STRATEGIC HOLDINGS PTE. LTD.'). 현재 사건 대상자 아님. |
| 14 | `["recipientDetails", 1, "relationship"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 1 relationship 리프 제거(과거 이력 행 부속 필드, 값 null). 행 제거에 종속된 변경. |
| 15 | `["recipientDetails", 1, "representative"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 1 representative 리프 제거(과거 이력 행 부속 텍스트/널). 행 제거에 종속된 변경. |
| 16 | `["recipientDetails", 1, "shares"]` | removed | leaf | number:5786582 → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 1 배정주식수 리프 제거(과거 표222 주식수 5786582주). 현재 공모 신주 7,700,000주와 무관. |
| 17 | `["recipientDetails", 1]` | removed | row-container | object(keys=8) → missing | `HISTORICAL_ROW_CONTAINER_REMOVED` | recipientDetails[1] 행 객체 컨테이너 제거. v227 이 과거 표222 이력에서 현재 대상자로 잘못 승격한 7행 중 2번째 행. 이 행의 필드 리프 제거는 모두 이 행 제거의 하위 경로다. |
| 18 | `["recipientDetails", 2, "financials"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 2 재무정보 컨테이너/리프 제거(과거 이력 행 부속 필드). 행 제거에 종속된 변경. |
| 19 | `["recipientDetails", 2, "investmentAmount"]` | removed | leaf | number:35000000000 → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 2 투자금액 리프 제거(과거 표222 금액 35,000,000,000원 = 350억원, GROUP_TOTAL(그룹 총액 — 개인 귀속 금지 대상이 v227 에서 개인 금액으로 복제됨)). 현재 공모 조달금액 20,443,500,000원과 무관. |
| 20 | `["recipientDetails", 2, "investmentRatio"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 2 investmentRatio 리프 제거(과거 이력 행 부속 필드, 값 null). 행 제거에 종속된 변경. |
| 21 | `["recipientDetails", 2, "largestShareholder"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 2 largestShareholder 리프 제거(과거 이력 행 부속 텍스트/널). 행 제거에 종속된 변경. |
| 22 | `["recipientDetails", 2, "name"]` | removed | leaf | string:FANATIC STRATEGIC HOLDINGS PTE. LTD. → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 2 대상자 이름 리프 제거(과거 표222 이력 대상자명 'FANATIC STRATEGIC HOLDINGS PTE. LTD.'). 현재 사건 대상자 아님. |
| 23 | `["recipientDetails", 2, "relationship"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 2 relationship 리프 제거(과거 이력 행 부속 필드, 값 null). 행 제거에 종속된 변경. |
| 24 | `["recipientDetails", 2, "representative"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 2 representative 리프 제거(과거 이력 행 부속 텍스트/널). 행 제거에 종속된 변경. |
| 25 | `["recipientDetails", 2, "shares"]` | removed | leaf | number:5786582 → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 2 배정주식수 리프 제거(과거 표222 주식수 5786582주). 현재 공모 신주 7,700,000주와 무관. |
| 26 | `["recipientDetails", 2]` | removed | row-container | object(keys=8) → missing | `HISTORICAL_ROW_CONTAINER_REMOVED` | recipientDetails[2] 행 객체 컨테이너 제거. v227 이 과거 표222 이력에서 현재 대상자로 잘못 승격한 7행 중 3번째 행. 이 행의 필드 리프 제거는 모두 이 행 제거의 하위 경로다. |
| 27 | `["recipientDetails", 3, "financials"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 3 재무정보 컨테이너/리프 제거(과거 이력 행 부속 필드). 행 제거에 종속된 변경. |
| 28 | `["recipientDetails", 3, "investmentAmount"]` | removed | leaf | number:29600000000 → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 3 투자금액 리프 제거(과거 표222 금액 29,600,000,000원 = 296억원, INDIVIDUAL(개별 물리 금액 셀)). 현재 공모 조달금액 20,443,500,000원과 무관. |
| 29 | `["recipientDetails", 3, "investmentRatio"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 3 investmentRatio 리프 제거(과거 이력 행 부속 필드, 값 null). 행 제거에 종속된 변경. |
| 30 | `["recipientDetails", 3, "largestShareholder"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 3 largestShareholder 리프 제거(과거 이력 행 부속 텍스트/널). 행 제거에 종속된 변경. |
| 31 | `["recipientDetails", 3, "name"]` | removed | leaf | string:씨사이드투자조합 → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 3 대상자 이름 리프 제거(과거 표222 이력 대상자명 '씨사이드투자조합'). 현재 사건 대상자 아님. |
| 32 | `["recipientDetails", 3, "relationship"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 3 relationship 리프 제거(과거 이력 행 부속 필드, 값 null). 행 제거에 종속된 변경. |
| 33 | `["recipientDetails", 3, "representative"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 3 representative 리프 제거(과거 이력 행 부속 텍스트/널). 행 제거에 종속된 변경. |
| 34 | `["recipientDetails", 3, "shares"]` | removed | leaf | number:14162676 → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 3 배정주식수 리프 제거(과거 표222 주식수 14162676주). 현재 공모 신주 7,700,000주와 무관. |
| 35 | `["recipientDetails", 3]` | removed | row-container | object(keys=8) → missing | `HISTORICAL_ROW_CONTAINER_REMOVED` | recipientDetails[3] 행 객체 컨테이너 제거. v227 이 과거 표222 이력에서 현재 대상자로 잘못 승격한 7행 중 4번째 행. 이 행의 필드 리프 제거는 모두 이 행 제거의 하위 경로다. |
| 36 | `["recipientDetails", 4, "financials"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 4 재무정보 컨테이너/리프 제거(과거 이력 행 부속 필드). 행 제거에 종속된 변경. |
| 37 | `["recipientDetails", 4, "investmentAmount"]` | removed | leaf | number:29600000000 → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 4 투자금액 리프 제거(과거 표222 금액 29,600,000,000원 = 296억원, INDIVIDUAL(개별 물리 금액 셀)). 현재 공모 조달금액 20,443,500,000원과 무관. |
| 38 | `["recipientDetails", 4, "investmentRatio"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 4 investmentRatio 리프 제거(과거 이력 행 부속 필드, 값 null). 행 제거에 종속된 변경. |
| 39 | `["recipientDetails", 4, "largestShareholder"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 4 largestShareholder 리프 제거(과거 이력 행 부속 텍스트/널). 행 제거에 종속된 변경. |
| 40 | `["recipientDetails", 4, "name"]` | removed | leaf | string:씨사이드투자조합 → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 4 대상자 이름 리프 제거(과거 표222 이력 대상자명 '씨사이드투자조합'). 현재 사건 대상자 아님. |
| 41 | `["recipientDetails", 4, "relationship"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 4 relationship 리프 제거(과거 이력 행 부속 필드, 값 null). 행 제거에 종속된 변경. |
| 42 | `["recipientDetails", 4, "representative"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 4 representative 리프 제거(과거 이력 행 부속 텍스트/널). 행 제거에 종속된 변경. |
| 43 | `["recipientDetails", 4, "shares"]` | removed | leaf | number:14162676 → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 4 배정주식수 리프 제거(과거 표222 주식수 14162676주). 현재 공모 신주 7,700,000주와 무관. |
| 44 | `["recipientDetails", 4]` | removed | row-container | object(keys=8) → missing | `HISTORICAL_ROW_CONTAINER_REMOVED` | recipientDetails[4] 행 객체 컨테이너 제거. v227 이 과거 표222 이력에서 현재 대상자로 잘못 승격한 7행 중 5번째 행. 이 행의 필드 리프 제거는 모두 이 행 제거의 하위 경로다. |
| 45 | `["recipientDetails", 5, "financials", "debt"]` | removed | leaf | number:11 → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 5 재무정보 컨테이너/리프 제거(과거 이력 행 부속 필드). 행 제거에 종속된 변경. |
| 46 | `["recipientDetails", 5, "financials", "equity"]` | removed | leaf | number:15034 → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 5 재무정보 컨테이너/리프 제거(과거 이력 행 부속 필드). 행 제거에 종속된 변경. |
| 47 | `["recipientDetails", 5, "financials", "netIncome"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 5 재무정보 컨테이너/리프 제거(과거 이력 행 부속 필드). 행 제거에 종속된 변경. |
| 48 | `["recipientDetails", 5, "financials", "revenue"]` | removed | leaf | number:0 → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 5 재무정보 컨테이너/리프 제거(과거 이력 행 부속 필드). 행 제거에 종속된 변경. |
| 49 | `["recipientDetails", 5, "financials"]` | removed | leaf | object(keys=4) → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 5 재무정보 컨테이너/리프 제거(과거 이력 행 부속 필드). 행 제거에 종속된 변경. |
| 50 | `["recipientDetails", 5, "investmentAmount"]` | removed | leaf | number:15000000000 → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 5 투자금액 리프 제거(과거 표222 금액 15,000,000,000원 = 150억원, INDIVIDUAL(개별 물리 금액 셀)). 현재 공모 조달금액 20,443,500,000원과 무관. |
| 51 | `["recipientDetails", 5, "investmentRatio"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 5 investmentRatio 리프 제거(과거 이력 행 부속 필드, 값 null). 행 제거에 종속된 변경. |
| 52 | `["recipientDetails", 5, "largestShareholder"]` | removed | leaf | string:(주)엑스큐어 (46.67%) → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 5 largestShareholder 리프 제거(과거 이력 행 부속 텍스트/널). 행 제거에 종속된 변경. |
| 53 | `["recipientDetails", 5, "name"]` | removed | leaf | string:제이케이(JK)신기술투자조합제12호 → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 5 대상자 이름 리프 제거(과거 표222 이력 대상자명 '제이케이(JK)신기술투자조합제12호'). 현재 사건 대상자 아님. |
| 54 | `["recipientDetails", 5, "relationship"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 5 relationship 리프 제거(과거 이력 행 부속 필드, 값 null). 행 제거에 종속된 변경. |
| 55 | `["recipientDetails", 5, "representative"]` | removed | leaf | string:(주)제이케이벤처스 · 지분율 0.0% → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 5 representative 리프 제거(과거 이력 행 부속 텍스트/널). 행 제거에 종속된 변경. |
| 56 | `["recipientDetails", 5, "shares"]` | removed | leaf | number:8556759 → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 5 배정주식수 리프 제거(과거 표222 주식수 8556759주). 현재 공모 신주 7,700,000주와 무관. |
| 57 | `["recipientDetails", 5]` | removed | row-container | object(keys=8) → missing | `HISTORICAL_ROW_CONTAINER_REMOVED` | recipientDetails[5] 행 객체 컨테이너 제거. v227 이 과거 표222 이력에서 현재 대상자로 잘못 승격한 7행 중 6번째 행. 이 행의 필드 리프 제거는 모두 이 행 제거의 하위 경로다. |
| 58 | `["recipientDetails", 6, "financials", "debt"]` | removed | leaf | number:11 → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 6 재무정보 컨테이너/리프 제거(과거 이력 행 부속 필드). 행 제거에 종속된 변경. |
| 59 | `["recipientDetails", 6, "financials", "equity"]` | removed | leaf | number:15034 → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 6 재무정보 컨테이너/리프 제거(과거 이력 행 부속 필드). 행 제거에 종속된 변경. |
| 60 | `["recipientDetails", 6, "financials", "netIncome"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 6 재무정보 컨테이너/리프 제거(과거 이력 행 부속 필드). 행 제거에 종속된 변경. |
| 61 | `["recipientDetails", 6, "financials", "revenue"]` | removed | leaf | number:0 → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 6 재무정보 컨테이너/리프 제거(과거 이력 행 부속 필드). 행 제거에 종속된 변경. |
| 62 | `["recipientDetails", 6, "financials"]` | removed | leaf | object(keys=4) → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 6 재무정보 컨테이너/리프 제거(과거 이력 행 부속 필드). 행 제거에 종속된 변경. |
| 63 | `["recipientDetails", 6, "investmentAmount"]` | removed | leaf | number:15000000000 → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 6 투자금액 리프 제거(과거 표222 금액 15,000,000,000원 = 150억원, INDIVIDUAL(개별 물리 금액 셀)). 현재 공모 조달금액 20,443,500,000원과 무관. |
| 64 | `["recipientDetails", 6, "investmentRatio"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 6 investmentRatio 리프 제거(과거 이력 행 부속 필드, 값 null). 행 제거에 종속된 변경. |
| 65 | `["recipientDetails", 6, "largestShareholder"]` | removed | leaf | string:(주)엑스큐어 · 지분율 46.7% → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 6 largestShareholder 리프 제거(과거 이력 행 부속 텍스트/널). 행 제거에 종속된 변경. |
| 66 | `["recipientDetails", 6, "name"]` | removed | leaf | string:제이케이(JK)신기술투자조합제12호 → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 6 대상자 이름 리프 제거(과거 표222 이력 대상자명 '제이케이(JK)신기술투자조합제12호'). 현재 사건 대상자 아님. |
| 67 | `["recipientDetails", 6, "relationship"]` | removed | leaf | null → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 6 relationship 리프 제거(과거 이력 행 부속 필드, 값 null). 행 제거에 종속된 변경. |
| 68 | `["recipientDetails", 6, "representative"]` | removed | leaf | string:(주)제이케이벤처스 · 지분율 0.0% → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 6 representative 리프 제거(과거 이력 행 부속 텍스트/널). 행 제거에 종속된 변경. |
| 69 | `["recipientDetails", 6, "shares"]` | removed | leaf | number:8556759 → missing | `HISTORICAL_ROW_FIELD_REMOVED` | 행 6 배정주식수 리프 제거(과거 표222 주식수 8556759주). 현재 공모 신주 7,700,000주와 무관. |
| 70 | `["recipientDetails", 6]` | removed | row-container | object(keys=8) → missing | `HISTORICAL_ROW_CONTAINER_REMOVED` | recipientDetails[6] 행 객체 컨테이너 제거. v227 이 과거 표222 이력에서 현재 대상자로 잘못 승격한 7행 중 7번째 행. 이 행의 필드 리프 제거는 모두 이 행 제거의 하위 경로다. |
| 71 | `["recipientDetails"]` | modified | top-container | array(len=7) → array(len=0) | `CURRENT_RECIPIENT_ARRAY_EMPTIED` | 최상위 recipientDetails 배열(컨테이너) 7행 → 0행. v227 이 추출한 7행이 전부 과거 표222(제3자배정 유상증자 신주배정 대상자 변동내역, 2025-06-27 결정) 이력이었고 현재 공모(보통주 7,700,000주×2,655원=20,443,500,000원) 대상자 기여는 0이다(PRF-05B). 현재 사건 대상자 배열을 비운 의도된 변경. |
| 72 | `["subscribers", 0]` | removed | leaf | string:FANATIC STRATEGIC HOLDINGS PTE. LTD. → missing | `HISTORICAL_SUBSCRIBER_NAME_REMOVED` | subscribers[0] 이름 리프 제거('FANATIC STRATEGIC HOLDINGS PTE. LTD.' — 과거 표222 이력 대상자명, 현재 공모 청약자 아님). |
| 73 | `["subscribers", 1]` | removed | leaf | string:씨사이드투자조합 → missing | `HISTORICAL_SUBSCRIBER_NAME_REMOVED` | subscribers[1] 이름 리프 제거('씨사이드투자조합' — 과거 표222 이력 대상자명, 현재 공모 청약자 아님). |
| 74 | `["subscribers", 2]` | removed | leaf | string:제이케이(JK)신기술투자조합제12호 → missing | `HISTORICAL_SUBSCRIBER_NAME_REMOVED` | subscribers[2] 이름 리프 제거('제이케이(JK)신기술투자조합제12호' — 과거 표222 이력 대상자명, 현재 공모 청약자 아님). |
| 75 | `["subscribers"]` | modified | top-container | array(len=3) → array(len=0) | `CURRENT_SUBSCRIBERS_ARRAY_EMPTIED` | 최상위 subscribers 배열(컨테이너) 3항목 → 0항목. 과거 표222 이력 대상자명이 현재 청약자 목록으로 남아 있던 것을 비운 의도된 변경(PRF-05B). |

## 4. `recipientTableRejected` 의미 — 76변경 **밖**, 기존 스냅샷 드리프트

| 항목 | 값 |
|---|---|
| 76변경 포함 여부 | **아니오** (v227=false → v228=false, 값 동일) |
| 골든 스냅샷 기대값 해시 | `b5bea41b6c623f7c` = `true` |
| v227/v228 실제값 해시 | `fcbcf165908dd18a` = `false` |
| 기존 88건 스냅샷 불일치 목록 포함 | **예** (`20260513000874 하이퍼코퍼레이션 recipientTableRejected`) |

**업무 의미**: `recipientTableRejected` 는 '대상자 표가 현재 사건의 대상자 표가 아니라고 거부됨'을 표시하는 가드 플래그다(`extracted-store-guards.ts`: 대상자 합이 조달금액의 1%~300% 밖이면 표를 비우고 true, 라벨만 지워 0행이 되어도 true).

- 과거 스냅샷 캡처 시점: 가드가 표222 7행 합 **1,982억원** vs 조달금액 **204.435억원** (비율 **9.7배 > 3배**)을 이유로 표를 거부해 `true` 기록.
- v227: 그 가드를 피해 과거 7행을 현재 대상자로 노출 → `recipientTableRejected=false` (잘못된 승격).
- v228: 표222 를 **과거 이력(HISTORICAL)** 으로 분리해 현재 `recipientDetails=[]` 로 비우되, 표 자체를 '거부'로 표시하지 않아 `false` 유지(현재 행 0 + 내부 `historicalEvidence` 18행).
- 즉 같은 `false` 라도 v227(오승격 존재)과 v228(현재 0·이력 분리)은 의미가 다르다. **v228 변경이 아니며**, 스냅샷 불일치는 v227 부터 있던 88건의 일부다.
- **계약 결정 필요(별도)**: `false`(현재 0 + 과거 이력 분리)를 정본으로 보고 골든 스냅샷을 별도 승인으로 갱신할지, 또는 '현재 사건 대상자 표 없음'을 `true` 로 표현할지. 어느 쪽이든 76변경 분류 범위 밖이다.

## 5. v228 회귀 요약 기재 정정

- v228 기재: `과거 표222 행 7개 제거(74 경로) + subscribers/recipientTableRejected 수정(2) — 76`
- 실제: **recipientDetails 72경로**(배열 컨테이너 1 + 행 컨테이너 7 + 필드 리프 64) + **subscribers 4경로**(배열 컨테이너 1 + 이름 리프 3) = **76**. `recipientTableRejected` 는 76변경에 없다(값 불변).
- 정정 문구: 정정: 76 = recipientDetails 72경로(배열 컨테이너 1 + 행 컨테이너 7 + 필드 리프 64) + subscribers 4경로(배열 컨테이너 1 + 이름 리프 3). 'subscribers/recipientTableRejected 수정(2)'은 오기 — 두 번째 수정 컨테이너는 recipientDetails 배열이며 recipientTableRejected 는 76변경에 없다.

## 6. 검증 체크

| ID | 내용 | 결과 |
|---|---|---|
| `G76-01` | 76항목 = v228 원본 골든 diff 와 항목 단위 완전 동일(경로 순서·before/after) | PASS |
| `G76-02` | 변경 최상위 경로는 recipientDetails·subscribers 2개뿐 (그 외 0) | PASS |
| `G76-03` | added 0 · removed 74 · modified 2 | PASS |
| `G76-04` | 컨테이너 9(최상위 배열 2 + 행 컨테이너 7) · 리프 67(recipientDetails 필드 64 + subscribers 이름 3) | PASS |
| `G76-05` | 모든 항목 예상 의도 변경(PRF-05B), 예상 밖 변경 0 | PASS |
| `G76-06` | 제거된 행 7개 = 과거 표222 이력 추출분(행 이름 7개, 고유 이름 3개) | PASS |
| `G76-07` | 제거된 금액 리프 7개 합 = 198,200,000,000원(370/370/350/296/296/150/150억) — 현재 조달금액 20,443,500,000원과 별개 | PASS |
| `G76-08` | 제거된 subscribers 이름 3개 = 행 이름 고유 집합과 일치 | PASS |
| `G76-09` | 제거된 주식수 리프 7개 존재(과거 이력 배정주식수) | PASS |
| `G76-10` | recipientTableRejected 는 76변경에 없음(v227=false·v228=false 동일), 스냅샷 기대 true 와의 불일치는 기존 88건 목록의 일부 | PASS |

체크 합계: **10/10 PASS**

## 7. 판정 한계(명시)

- 이 문서는 **관측된 경로 변경에 대한 업무 의미 판정 초안**이다. 관측 자체(76경로 수·before/after)는 RC1 비교기로 독립 재관측해 v228 원본과 항목 단위 일치를 확인했다.
- 경로별 '의도된 변경' 판정은 선동결 `PRF-05B`(표222 과거 이력의 현재 대상자 기여 0)와 v8.23 §4.1·§13 의 계약에 근거한다. `recipientTableRejected` 의 계약 방향은 위 §4 의 미결 결정 사항으로 남긴다.
- 골든 스냅샷 재캡처·기대 수정은 하지 않았다(원본 무수정 원칙).

