# 03 — EXT-V225-05A·06A·11A·11~15 상세 검증

- 기준: 동결 dist-v225 `fdcbc73c…` / 비교 dist-v224 `7469136d…` (읽기 전용 import). 합성 문서만 사용, 원본·소스 무수정.
- 원자료: `probe-results.json` › `probes.ext05a_70`, `ext06a_boundaries`, `ext11a`, `ext14_makedecision`, `ext15_rn`.

## 1. EXT-V225-05A — #70: K4 물리적 TABLE 경계 계약 vs 발행가·전환가 역할 분리

### 1.1 원래 시험과 실패 단언
- `d03-v222-structural-correction.test.ts` L283–L289. 시험 목적: **물리적 `</TABLE>` 경계** — 앞 표(`회차 | 전환가액(원) | 전환가능주식수(주)` / 제10회 5,000 / 2,000,000)의 역할 열 자격을 뒤 표(`평가항목 | 당기 | 전기` / 사채평가 10,000 / 1,000,000)가 상속하지 않는다.
- 배경 `cbBase`: `사채의 종류=제10회 무기명식 무보증 전환사채`, `사채의 권면총액 (원)=10,000,000,000`, `전환가액 (원)=10,000`(라벨-값 표) → 문서의 확정 전환가액은 **10,000**.
- 제품115 로그(L351–366): 실패 위치 L288 `assert.equal(obs.issue, 5_000)` — expected 5000, actual null. L287 `shares===2_000_000`은 PASS.

### 1.2 분리 프로브 (동일 입력, dist-v224 vs dist-v225)
| 입력(시험) | 단언 | v224 | v225 | 판정 |
|---|---|---|---|---|
| T269 | T269:conv==10000 | PASS (actual 10000) | PASS (actual 10000) | 양쪽 동일 |
| T269 | T269:shares==null | PASS (actual None) | PASS (actual None) | 양쪽 동일 |
| T276 | T276:shares!=999999 | PASS (actual None) | PASS (actual None) | 양쪽 동일 |
| T276 | T276:shares==null | PASS (actual None) | PASS (actual None) | 양쪽 동일 |
| #70(K4 TABLE 경계) | #70:K4-boundary:shares==2000000 | PASS (actual 2000000) | PASS (actual 2000000) | 양쪽 동일 |
| #70(K4 TABLE 경계) | #70:issue-role:issue==5000 | PASS (actual 5000) | FAIL (actual None) | v224→v225 변화 |
| T291 | T291:shares==1000000 | PASS (actual 1000000) | PASS (actual 1000000) | 양쪽 동일 |
| T291 | T291:conv==10000 | PASS (actual 10000) | PASS (actual 10000) | 양쪽 동일 |
| T298-fwd | T298f:shares==null | PASS (actual None) | PASS (actual None) | 양쪽 동일 |
| T298-rev | T298r:shares==null | PASS (actual None) | PASS (actual None) | 양쪽 동일 |

### 1.3 05A 판정 (v8.13 6.2의 5칸 판정표 기준)
| 검증 축 | 결과 | 근거 |
|---|---|---|
| K4 표 경계 계약 (앞 표 역할 열 자격을 뒤 표가 상속하지 않는다) | **정상** | `shares=2,000,000`(앞 표 5,000×2,000,000=10B), 뒤 표 10,000×1,000,000 미채택. v224·v225 동일. 인접 K4 4시험(T269·T276·T291·T298 정/역)도 양쪽 PASS |
| 발행가 역할 분리 (전환가액 5,000을 발행가로 재사용 금지) | **정상(기존 기대 `issue 5,000`이 계약 위반)** | 5,000은 첫 표의 `전환가액(원)` 열 값. 문서 확정 전환가액은 cbBase의 10,000이므로 EXT-V224-14의 “확정 전환가와 같은 값” 예외에도 해당하지 않는다 → issue null이 계약대로 |
| 최종 판단 | **시험 기대값 결함(기대 충돌 9의 #70)** | K4 정상 + 발행가 역할 정상 → v8.13 표의 “정상/정상 → 시험 기대값 결함 가능성”. 기대 5000→null 갱신은 업무 승인 보류, 원본 시험 불변 |

## 2. EXT-V225-06A — 1.01배·1.5배·다의 0.01(1%) 코드별 표

### 2.1 임계값 사이트 표 (v2.2.5 patched 소스 기준, 줄 번호는 patched/src/dart-bot/parse 기준)
| ID | 파일:줄 | 상수·비교식 | 업무 의미 | 최초 도입(트리 대조) | 경계 포함 조건 | 업무 근거(코드 주석·요구) |
|---|---|---|---|---|---|---|
| T-NEW-1 | `structured-fields/conversion.ts:550` | `implied >= shares * 0.01` | 0.01 (1%) — 재계산 주식수 하한(관측 주식수의 1% 이상일 때만 되돌림) | v2.2.5 | implied >= shares * 0.01 → 포함(경계 1% 채택); 미만 제외 | v2.2.5(EXT-V224-02) 댓글: 되돌린 주식수가 관측 주식수의 1% 미만이면 발행가 칸 오기(총액)로 만든 퇴화 값 |
| T-NEW-2 | `structured-fields/funding.ts:322` | `derived <= hit.value * 1.5` | 1.5배 — 명시 총액 문장 채택 게이트(파생 주식수×발행가 > 명시총액×1.5 일 때만 명시 총액 사용) | v2.2.5 | derived <= hit.value*1.5 → 미채택(경계 정확히 1.5배는 미채택); > 1.5배 채택 | v2.2.5(EXT-V224-02) 댓글: 발행가 칸에 총액이 잘못 들어온 서식에서만 명시 총액 사용 — 정상 유상증자 계약(발행가×주식수)은 그대로 |
| T-NEW-3 | `structured-readers.ts:1360` | `amount > defaultAmount * 1.01` | 1.01배 — 대상자 파생 금액 상한(초과 시 investmentAmount=null, derivedAmountIndexes 행만) | v2.2.5 | amount > defaultAmount*1.01 → null(경계 정확히 1.01배는 보존); 1원 초과 시 null | v2.2.5(EXT-V224-02) 댓글: 단가 보정 뒤에도 파생 금액이 확정 총액을 넘으면 그 금액은 금액이 아니다 — 오염 산식 제거 |
| T-OLD-1 | `structured-readers.ts:1200` | `sum < defaultAmount * 0.01 \|\| sum > defaultAmount * 3` | 1% / 3배 — 대상자 표 합계 검증(금액 있는 행 ≥3일 때 합계가 총액의 1% 미만 또는 3배 초과 → 표 거부·목록 비움) | D-03 기준선(d03_iso, 12-24 이전 코드) | sum < 1% 또는 sum > 3배 → 거부(경계 정확히 1%·정확히 3배는 통과) | P1(2026-12-04) 댓글: 합계가 조달금액의 1% 미만이거나 3배를 넘으면 그 표는 이 공시의 배정 표가 아니다(Zero-Fallback) |
| T-OLD-2 | `structured-readers.ts:1335` | `issuePrice * totalRecipientShares > defaultAmount * 1.5` | 1.5배 — 발행가 칸 총액 오기 보정 진입 조건(발행가×전체배정주식수 > 총액×1.5 → 단가 되돌림) | D-03 기준선(d03_iso) | 발행가×주식수 > 총액×1.5 → 보정; 경계 정확히 1.5배는 미진입 | 댓글: 발행가 칸에 주당 가액이 아니라 총액을 적은 서식(한주에이알티)에서 666,000주×978,000,000=651조 오염 산식 |
| T-OLD-3 | `structured-readers.ts:1346` | `Math.max(1, derived * 0.01)` | 0.01 (1%) — 단가 보정 시 명시 금액과 파생 금액 허용 오차(초과 시 덮어쓰지 않음) | D-03 기준선(d03_iso) | \|명시−파생\| > max(1, 파생×0.01) → 재계산 생략(경계 ≤는 덮어씀) | v2.2.4(P03/N4·P06) 댓글: 원문에 명시된 금액은 파생 재계산으로 덮어쓰지 않는다 |
| T-OLD-4 | `structured-readers.ts:1368` | `Math.abs(value - defaultAmount) / defaultAmount <= 0.01` | 0.01 (1%) — 전체 배정 입증(allocationCoversFunding): 합계/단독 대상자 금액이 조달금액의 1% 이내 | v2.2.4 | <= 0.01 포함(경계 1% 통과) | v2.2.4(P03/P06) 댓글: 전체 배정이 입증돼야 단독 대상자에게 총액 부여 |
| T-OLD-5 | `structured-align.ts:267` | `Math.abs(price * shares - funding) / funding <= 0.01` | 0.01 (1%) — 가격×수량=조달금액 산술 일치(정렬 시 재확인) | D-03 기준선(d03_iso) | <= 0.01 포함 | 정렬 단계 가격×수량 일치 판정 |
| T-OLD-6 | `structured-align.ts:563` | `Math.abs(price.value * sharesEntry.value - funding) / funding > 0.01` | 0.01 (1%) — TermLink 쌍의 산술 일치 보조 확인(>1%면 쌍 배제) | v2.2.4 | <= 0.01 포함 통과, > 0.01 배제 | v2.2.4 P08 B06: 같은 행·같은 절 유일 후보만 TermLink, 산술 일치는 보조 확인 |
| T-OLD-7 | `structured-assemble.ts:119` | `Math.abs(raw * shares - funding) / funding <= 0.01` | 0.01 (1%) — 발행가×주식수 일치 후보 선택 | D-03 기준선(d03_iso) | <= 0.01 포함 | 발행가 후보 정합 |
| T-OLD-8 | `structured-assemble.ts:126` | `stated.find((value) => Math.abs(value * shares - funding) / funding <= 0.01` | 0.01 (1%) — 원문 명시 발행가 후보 정합 | D-03 기준선(d03_iso) | <= 0.01 포함 | 발행가 후보 정합 |
| T-OLD-9 | `structured-assemble.ts:191` | `exchangeSharesFromDoc - resolvedFundingAmount) / resolvedFundingAmount <= 0.01` | 0.01 (1%) — 교환주식수 일치 판정 | D-03 기준선(d03_iso) | <= 0.01 포함 | 교환주식수 정합 |
| T-OLD-10 | `structured-fields/conversion.ts:200` | `Math.abs(candidate * sharesForCheck - resolvedFundingAmount) / resolvedFundingAmount <= 0.01` | 0.01 (1%) — 같은 표 복수 전환가 후보 중 산술 일치 선택 | D-03 기준선(d03_iso) | <= 0.01 포함 | 전환가 후보 정합 |
| T-OLD-11 | `structured-fields/conversion.ts:308` | `looseValues.filter((candidate) => Math.abs(candidate * sharesCheck - resolvedFundingAmount) / resolvedFundingAmount <= 0.01)` | 0.01 (1%) — 평문 복수 전환가 후보 중 산술 일치 선택 | v2.2.1 | <= 0.01 포함 | 평문 전환가 경합 해소 |
| T-OLD-12 | `structured-fields/conversion.ts:363` | `Math.abs(resolvedConversionPrice * primaryConvertibleShares - resolvedFundingAmount) / resolvedFundingAmount <= 0.01` | 0.01 (1%) — 전환가×전환주식수=조달금액 일치(primarySharesConsistent) | D-03 기준선(d03_iso) | <= 0.01 포함 | 전환주식수 일치 판정 |
| T-OLD-13 | `structured-fields/conversion.ts:475` | `Math.abs(afterShares * afterPrice - amount) / amount <= 0.01` | 0.01 (1%) — 정정 후 주식수×발행가=조달금액 일치 | D-03 기준선(d03_iso) | <= 0.01 포함 | 유상증자 정정 쌍 판정 |
| T-OLD-14 | `structured-fields/conversion.ts:493` | `statedPrices.some((value) => Math.abs(value * shares - amount) / amount <= 0.01)` | 0.01 (1%) — 명시 발행가×주식수=조달금액 일치 | D-03 기준선(d03_iso) | <= 0.01 포함 | 유상증자 발행가 정합 |
| T-OLD-15 | `structured-fields/conversion.ts:544` | `Math.abs(value * shares - amount) / amount <= 0.01` | 0.01 (1%) — 전환·행사가 후보×주식수=조달금액 일치 | D-03 기준선(d03_iso) | <= 0.01 포함 | 전환가 정합 |
| T-OLD-16 | `structured-fields/funding.ts:867` | `Math.max(1, amount * 0.01)` | 0.01 (1%) — 외화 환산 \|round(외화×환율)−금액\| 허용 오차 | v2.2.3 | <= max(1, amount×0.01) 포함 | 외화 환산 정합 |
| T-OLD-17 | `structured-fields/funding.ts:1119` | `Math.abs(correctedIssueAmount - value) / correctedIssueAmount <= 0.01` | 0.01 (1%) — 정정 후 금액 보강(corroborated) 일치 | D-03 기준선(d03_iso) | <= 0.01 포함 | 정정 금액 보강 판정 |
| T-OLD-18 | `structured-fields/funding.ts:1152` | `sum < resolvedFundingAmount * 0.01 \|\| sum > resolvedFundingAmount * 3` | 1% / 3배 — 대상자 합계 vs 조달금액 불일치 시 배열 전체 삭제(recipientAllocationConflict, v2.2.5에 변수명만 추가) | D-03 기준선(d03_iso) | sum < 1% 또는 > 3배 → 삭제(경계 1%·3배 통과) | P1(2026-12-04) 댓글; v2.2.5는 상태 변수 recipientAllocationConflict 추가했으나 소비처 0(관측 불가) |
| T-OLD-19 | `structured-readers.ts:2032` | `Math.abs(price * shares - fundingAmount) / fundingAmount <= 0.01` | 0.01 (1%) — 전환가×주식수=조달금액 후보 일치 | D-03 기준선(d03_iso) | <= 0.01 포함 | 전환가/주식수 후보 정합 |
| T-OLD-20 | `funds.ts:502` | `bestDiff / funding > 0.01` | 0.01 (1%) — 자금사용 합계 후보 적합 컷 | D-03 기준선(d03_iso) | <= 0.01 통과, > 배제 | 자금사용 용도 표 합계 판정(레거시) |
| T-OLD-21 | `funds.ts:530` | `Math.abs(current - funding) / funding <= 0.01` | 0.01 (1%) — 자금사용 합계 일치 | D-03 기준선(d03_iso) | <= 0.01 포함 | 레거시 |
| T-OLD-22 | `funds.ts:539` | `candidateTotal > 0 && Math.abs(candidateTotal - funding) / funding <= 0.01` | 0.01 (1%) — 자금사용 합계 후보 일치 | D-03 기준선(d03_iso) | <= 0.01 포함 | 레거시 |
| T-OLD-23 | `funds.ts:648` | `closestDiff / funding <= 0.01` | 0.01 (1%) — 가장 가까운 합계 후보 허용 | D-03 기준선(d03_iso) | <= 0.01 포함 | 레거시 |
| T-OLD-24 | `funds.ts:656` | `Math.abs(totalOf(merged.items) - funding) / funding > 0.01` | 0.01 (1%) — 병합 후 합계 불일치 | D-03 기준선(d03_iso) | <= 0.01 통과 | 레거시 |
| T-OLD-25 | `funds.ts:971` | `item.amount >= funding * 0.01` | 0.01 (1%) — 항목 금액 하한(총액의 1% 이상만 유효) | D-03 기준선(d03_iso) | >= 포함 | 레거시 |

- 최초 도입 판정은 `.tmp/`의 D-03 스냅샷 트리(`d03_iso`=12-24 이전 기준선 → `d03_v2_iso`→`d03_v21_iso`→`d03_v22_iso`→`d03_v221_iso`→`v222`→`v223`→`v224`→`v225`)에서 해당 문자열의 최초 등장을 확인한 것이다.
- **v2.2.5 신규 3건**은 `v224-to-v225.diff`의 추가 줄과 일치: `conversion.ts:550`(implied ≥ shares×0.01), `funding.ts:322`(derived ≤ 명시총액×1.5), `structured-readers.ts:1360`(파생금액 > 총액×1.01 → null).
- 관련 인접 상수(질문 범위 밖, 참고): `conversion.ts` implied 주식수 로직의 `0.5`(shares < implied×0.5 → implied)과 `0.02`(상대오차 2% 초과 시 재검토), 단가 반올림 `0.5`.

### 2.2 경계값 실행 프로브 (합성 문서, v225 · v224 대조)
| 케이스 | 설명 | v224 관측 | v225 관측 | 경계 확인 |
|---|---|---|---|---|
| B15-1.4999x | shares 1,499,900 — 미채택 기대(1.4999B) | funding 1499900000 · recipients [] · rejected False | funding 1499900000 · recipients [] · rejected False | 1.4999배 → 미채택 |
| B15-1.5000x | shares 1,500,000 × 1,000 = 1.5×명시총액(1B) 정확 경계 — 명시 미채택 기대(1.5B 유지) | funding 1500000000 · recipients [] · rejected False | funding 1500000000 · recipients [] · rejected False | 정확히 1.5배 → 명시 총액 미채택(≤) |
| B15-1.5001x | shares 1,500,001 × 1,000 = 1.500001× — 명시 총액 채택 기대(1B) | funding 1500001000 · recipients [] · rejected False | funding 1000000000 · recipients [] · rejected False | 1.500001배 → 명시 총액 채택(>) — v224는 1,500,001,000 유지 |
| B101-below | 파생 1,009,999×1,000 < 1.01×총액 — 보존 기대 | funding 1000000000 · recipients [1009999000] · rejected False | funding 1000000000 · recipients [1009999000] · rejected False | 1.01배 미만 → 보존 |
| B101-exact | 파생 1,010,000×1,000 = 1.01×총액(1B) 정확 경계 — 삭제 아님 기대 | funding 1000000000 · recipients [1010000000] · rejected False | funding 1000000000 · recipients [1010000000] · rejected False | 정확히 1.01배 → 보존(>) |
| B101-over1 | 파생 1,010,001×1,000 > 1.01×총액 — null 기대 | funding 1000000000 · recipients [1010001000] · rejected False | funding 1000000000 · recipients [null] · rejected False | 1.01배 초과 1원 → null — v224는 1,010,001,000 보존 |
| B1pct-exact | 합계 20,000,000 = 정확히 1% — 거부 아님 기대(rejected false) | funding 2000000000 · recipients [10000000, 9000000, 1000000] · rejected False | funding 2000000000 · recipients [10000000, 9000000, 1000000] · rejected False | 합계 정확히 1% → 거부 아님 |
| B1pct-under | 합계 19,999,999 < 1% — 거부 기대 | funding 2000000000 · recipients [] · rejected True | funding 2000000000 · recipients [] · rejected True | 합계 1% 미만 → 거부(전체 비움) |
| B3x-exact | 합계 6,000,000,000 = 정확히 3배 — 거부 아님 기대 | funding 2000000000 · recipients [2000000000, 2000000000, 2000000000] · rejected False | funding 2000000000 · recipients [2000000000, 2000000000, 2000000000] · rejected False | 합계 정확히 3배 → 거부 아님 |
| B3x-over | 합계 6,000,000,001 > 3배 — 거부 기대 | funding 2000000000 · recipients [] · rejected True | funding 2000000000 · recipients [] · rejected True | 합계 3배 초과 → 거부 |

### 2.3 06A 판정
- 세 상수는 **업무 의미가 서로 다르다**: (a) 1.01배=파생 대상자 금액 상한(초과분은 금액이 아니다), (b) 1.5배=명시 총액 문장 채택 게이트(발행가 칸 총액 오기 방지), (c) 여러 0.01=가격×수량·조달금액 상대오차 1%, 대상자 합계 거부 1%/3배, 재계산 주식수 관측 대비 1% 하한, 정정금액 보강 1%, 환산 허용오차 1% 등.
- **Codex ADV-07(금액 0.99%·1.01% 경계)만으로 신규 주식수 보호 로직을 검증했다고 볼 수 없다** — 신규 주식수 보호는 상대오차가 아니라 `재계산 주식수 ≥ 관측 주식수 × 0.01`(경계 포함)이다(v8.13 §8.3).
- **업무 근거**: 1.01·1.5 신규 임계의 코드 주석은 “오염 산식 차단 / 발행가 칸 총액 오기 한정”이라는 **기술적 목적**만 밝히고, 왜 1%·1.5배인지에 대한 승인된 업무 계약 수치는 로컬 자료에서 확인되지 않는다(정책 확인 필요 — 임계값 자체의 근거 부족). 이 작업은 코드·경계·도입 버전만 확정했다.

## 3. EXT-V225-11A + EXT-V11 — 대상자 복제·오염·동일 투자자 별도 배정

### 3.1 M7 기준선 중복 관측 (v225-mutation-run.json baseline M7 + 재관측)
| 항목 | 값 |
|---|---|
| fundingAmount | 4000000000 |
| recipientDetails | [{"name": "가상투자조합", "shares": 2000000, "investmentAmount": 4000000000, "investmentRatio": null}, {"name": "가상투자조합", "shares": 2000000, "investmentAmount": 4000000000, "investmentRatio": null}] |
| subscribers | ["가상투자조합"] |
| recipientTableRejected | False |
| 대상자 금액 합 | 8,000,000,000 (= 총액 4,000,000,000의 2배) |

→ **총액 계산 경로는 복제 합(8B)을 보강 근거로 쓰지 않아 4B를 유지**하지만, **recipientDetails 배열은 복제 행 2개를 그대로 유지**한다. subscribers는 이름 기준 1개(`가상투자조합`)만 남는다(배열 간 불일치).

### 3.2 격리 프로브 — 동일 배정표 1~4회 복제 · 정상2+오염1 · 동일 투자자 별도 배정
| 시나리오 | 설명 | v225 funding | v225 recipientDetails | subscribers | recipientTableRejected |
|---|---|---:|---|---|---|
| A1-dup1 | 동일 배정표 1회 | 4000000000 | 가상투자조합 2000000/4000000000 (n=1, 합 4000000000) | ['가상투자조합'] | False |
| A2-dup2 | 동일 배정표 2회 복제 | 4000000000 | 가상투자조합 2000000/4000000000; 가상투자조합 2000000/4000000000 (n=2, 합 8000000000) | ['가상투자조합'] | False |
| A3-dup3 | 동일 배정표 3회 복제 | 4000000000 | 가상투자조합 2000000/4000000000; 가상투자조합 2000000/4000000000; 가상투자조합 2000000/4000000000 (n=3, 합 12000000000) | ['가상투자조합'] | False |
| A4-dup4 | 동일 배정표 4회 복제 | 4000000000 | [] (비움) (n=0, 합 0) | [] | True |
| A5-M7 | M7 원본 픽스처(복제 2회 + 정정총액 8B) | 4000000000 | 가상투자조합 2000000/4000000000; 가상투자조합 2000000/4000000000 (n=2, 합 8000000000) | ['가상투자조합'] | False |
| B1-normal2+contam-high | 정상 2 + 오염 1 (합계 11B > 3×총액 6B) | 2000000000 | [] (비움) (n=0, 합 0) | [] | True |
| B2-normal2+contam-low | 정상 2 + 오염 1 (합계 21M < 1%×총액 20M 아님→ 21M은 1% 20M 초과) | 2000000000 | 정상투자A 10000/10000000; 정상투자B 10000/10000000; 오염투자C 1000/1000000 (n=3, 합 21000000) | ['정상투자A', '정상투자B', '오염투자C'] | False |
| B5-normal2+contam-tiny | 정상 2 + 오염 1 (합계 15M < 1%×총액 20M) | 2000000000 | [] (비움) (n=0, 합 0) | [] | True |
| B3-normal2-only | 정상 2 대조군(합계=총액) | 2000000000 | 정상투자A 1000000/1000000000; 정상투자B 1000000/1000000000 (n=2, 합 2000000000) | ['정상투자A', '정상투자B'] | False |
| B4-normal2+label-contam | 정상 2 + 머리글名 오염 1 (합계 2.001B) | 2000000000 | 정상투자A 1000000/1000000000; 정상투자B 1000000/1000000000 (n=2, 합 2000000000) | ['정상투자A', '정상투자B'] | False |
| C1-same-investor-same-amount | 동일 투자자·동일 금액 2행(별도 배정 후보) | 1000000000 | 동일투자조합 500000/500000000; 동일투자조합 500000/500000000 (n=2, 합 1000000000) | ['동일투자조합'] | False |
| C2-same-investor-diff-amount | 동일 투자자·다른 금액 2행(별도 배정 후보) | 1000000000 | 동일투자조합 300000/300000000; 동일투자조합 700000/700000000 (n=2, 합 1000000000) | ['동일투자조합'] | False |

핵심 관측:
- **복제 1·2·3회**: funding은 4B 유지(중복 합산 차단) — 그러나 recipientDetails는 1·2·3행으로 늘고 합계는 4·8·12B. **복제 3회는 합계 12B = 총액 4B×3 정확히 3배 경계라 거부되지 않는다**(경계 포함 규칙).
- **복제 4회**: 합계 16B > 3×4B → `recipientTableRejected=true`, recipientDetails·subscribers **배열 전체 삭제**(0행).
- **정상 2 + 오염 1 (합계 >3배)**: 정상 A·B까지 **전부 삭제**(recipients 0, subscribers [], rejected true).
- **정상 2 + 오염 1 (합계 <1%)**: 마찬가지로 전부 삭제(15M < 1%×2B=20M).
- **정상 2 대조군 / 머리글名 오염 행**: 정상 2명 보존(머리글 라벨 행은 애초에 대상자로 채택되지 않음).
- **동일 투자자 별도 배정**(같은 이름·같은 금액 2행 / 같은 이름·다른 금액 2행): 2행 모두 보존, subscribers만 1개로 합침 → 이름·금액 중복 제거는 하지 않음(정상 별도 배정 보존).
- v224 vs v225: 위 11개 시나리오에서 수치가 동일(v224도 같은 규칙). 단 C1/C2(명시 총액 1B vs 주식수×발행가 2B)에서 v224 funding 2B → v225 1B(명시 총액 우선, EXT-V224-02 1.5배 게이트) 차이.

### 3.3 코드 경로 (11A)
- `structured-readers.ts:1187–1206` `recipientTableMismatch`: 금액 있는 행 ≥3이고 `sum < defaultAmount*0.01 || sum > defaultAmount*3`이면 `recipients.length=0; subscribers.length=0` → **표 단위 거부(정상 행도 함께 소실)**. `recipientTableRejected`는 `recipients.some(isRecipientHeaderLabel)` 또는 이 거부 시 true.
- `structured-fields/funding.ts:1145–1156`: 같은 규칙을 한 번 더 적용(`amounts.length>=3`, `sum < funding*0.01 || sum > funding*3` → `recipientAllocationConflict=true`; `recipientDetails.length=0; subscribers.length=0`).
- **중요**: v2.2.5가 추가한 `recipientAllocationConflict`는 `resolveFundingAmounts` 반환 객체에만 있고 **소비처가 0건**(`grep recipientAllocationConflict` → funding.ts L1145·L1153·L1206뿐). 최종 공개 `structured`에는 이 경합 상태가 노출되지 않는다 → v8.13 §8.4의 “경합 관련 상태를 추가 기록”은 **관측 불가능한 내부 변수**다.
- 중복 행 보존의 구조: 누적 루프는 표마다 행을 push하며(표 블록 단위 중복 제거 없음), `subscribers`만 `!subscribers.includes(finalName)`로 이름 중복을 막는다.

## 4. EXT-V225-12·13 — 자기 사채 취득·매도 하위 객체 회차·명칭 전파 빈도와 코드 경로

### 4.1 코호트 33문서 전파 빈도 (v225 jsonl 기준)
| 지표 | 전체 33 | 변경 11 | 미변경 대조군 22 |
|---|---:|---:|---:|
| treasuryBondAcquisition.issueRound/bondName == 상위 issueRound/exactIssuanceName | 33/33 | 11/11 | 22/22 |
| treasuryBondAcquisition 이 신원(issueRound·bondName) 외 필드를 가진 문서(취득 사건 신호) | 4 | 2 (`20250908000204`, `20260916000455`) | 2 (`20261102000322`, `20261106000275`) |
| treasuryBondAcquisition 이 신원 2필드만 가진 문서(사건 필드 전부 null) | 29 | 9 | 20 |
| treasuryBondSale == 상위 신원 | 26 | 7 | 19 |
| treasuryBondSale 이 상위 신원과 다름(bondResaleTerms 재판매 개입) | 7 | 4 (`20251124000234`…·`20261207000311`) | 3 (`20260922000501`, `20261102000262`, `20261106000434`) |
| treasuryBondSale 이 신원 외 필드를 가진 문서 | 11 | 8 | 3 |
| treasuryBondSale 이 신원 2필드만 가진 문서 | 22 | 3 | 19 |

- **33/33 문서**가 취득 객체에 상위 발행 회차·명칭을 그대로 전파한다(미변경 22문서 포함, 20200924000435 대조군 포함). → EXT-V225-13의 “발행 공시인데 취득·매도 객체에 상위 회차·명칭이 있다”는 구조가 11문서가 아니라 **코호트 33문서 전부의 공통 구조**다.
- 대조군 `20200924000435`(이원다이애그노믹스, 증권신고서(채무증권)): v225 `issueRound=3회`, `exactIssuanceName=제3회 …전환사채`, 취득·매도 모두 `issueRound=3회`·`bondName=상위 명칭` 외 전부 null. 원문 키워드 「자기사채」「만기전 취득」 0건 → 사건 없는 하위 객체.
- 사례 3건: `20251124000234`(취득: v224 `제1회 무기명식 무보증 교환사채`←SK에코플랜트 계열 / v225 `제317회 사채`; 매도: issueRound 11회·bondName null 유지), `20201014000275`(상위·취득·매도 전부 `3회/제3회 사채`로 통일), `20200924000435`(미변경 대조군).

### 4.2 코드 경로
- `structured-fields/treasury-bond.ts:90–111` `readTreasuryBonds`: `const treasuryBondAcquisition = { issueRound, bondName: exactIssuanceName, … }` — 게이트와 무관하게 상위 값을 초기화.
- 같은 파일 L374–376 `treasuryBondSale = { issueRound, bondName: exactIssuanceName, … }`.
- 같은 파일 L786–800 `gatedAcquisition`/`gatedSale`: 게이트 닫힘(신호 없음)일 때 다른 필드만 null로 지우고 **issueRound·bondName은 남긴다**.
- `structured-assemble.ts:282–290`: `bondResaleTerms`가 있으면 `treasuryBondSale`에 덮어쓰기(4문서 sale issueRound 11회의 출처) — 이때 bondName은 null이 될 수 있음.
- `structured-align.ts:68–75` `normalizeRoundConsistency`: treasuryBondAcquisition의 round/bondName 불일치만 reconcile — 부모 issueRound가 null인 v224 20201014000275에서 sale은 `3회`+`제1회…`로 남았음.
- **업무 적용성 게이트 없음**: `treasuryBondDealDocumentKind(documentText)`(sale/acquisition)는 funding 쪽(자기사채 거래 문서 판별)에만 쓰이고, 발행 공시(`bond_prospectus`/`debt_issuance`, applicability not_applicable)에서 하위 객체의 신원 필드를 비우는 경로가 없다.

## 5. EXT-V225-14 — structured-decisions.ts · makeDecision 호출자 · 격리 프로브

### 5.1 모듈 요약 (`patched/src/dart-bot/parse/structured-decisions.ts`, 131줄)
- 6상태: `resolved`/`absent`/`not-applicable`/`excluded`/`undetermined`/`conflict`.
- `decisionContext(eventId, securityId)`: 빈 값이면 **`"current-event"`/`"current-security"` 고정 기본값**.
- `makeDecision(status, value, reason, source, ctx, traces=[])`:
  - `status==="resolved" && value===null` → `undetermined`(`resolved-without-value`)로 강등.
  - 그 외: `eligible = traces.filter(t => t.eligibility==="eligible" && t.value===value)`; `evidenceIds = eligible.length>0 ? eligible : 전체 traces의 evidenceId`(정렬·중복 제거). **상태는 그대로 반환** — 적격 근거 0개여도 resolved 유지.
  - `eventId`/`securityId`는 ctx 값만 사용 — traces의 eventId/securityId·eligibility와의 교차 검증 없음.
- `decisionTrace(...)`: eligibility 기본 "eligible". `resolvedValue`/`mayRefineDecision`: 정의만 있고 소비처 없음(트리셰이킹).

### 5.2 makeDecision 호출자 전수 (patched/src grep)
| 위치 | 필드 | 상태·값 | traces | 비고 |
|---|---|---|---|---|
| `structured-fields/conversion.ts:323` | `conversionPriceDecision` | `priceStatus === "absent" && resolvedConversionPrice!==null ? "resolved" : priceStatus`, 값 resolvedConversionPrice | priceTraces(ACODE·정정·조정가·열형·표·평문) | resolved는 resolvedConversionPrice!==null일 때만 |
| `structured-fields/conversion.ts:435` | `conversionSharesDecision` | `makeDecision("resolved", resolvedConvertibleShares, …)` | shareTraces(ACODE STK_CNT·table-row·convertible-shares) | resolvedConvertibleShares!==null 분기. **distinct.length===1이면 반드시 그 값과 같은 eligibility trace가 존재**(acodeShares/rowShares/primaryShares 각각 trace push) — 단 `distinct`에 들어간 값이 trace value와 같은지: primaryShares trace는 primaryShares!==null일 때만 push됨. 따라서 이 호출의 resolved는 적격 trace 1+ 동반. 예외: `distinct.length===1` 값이 trace에 없을 수 있는 경로? (resolvedConvertibleShares가 primaryConvertibleShares 폴백으로 나온 경우 `distinct.length===0` → return primaryConvertibleShares → trace 없음!) → **5.4 P2 케이스와 같은 '근거 없는 resolved' 가능** |
| `structured-fields/conversion.ts:422,425,428,440,443,445` | 같은 필드의 비-resolved 상태 | not-applicable / undetermined / conflict / excluded / absent | shareTraces | — |
| (별도) `structured-fields/funding.ts:1203` | `fundingDecision` | makeDecision 미사용 — {status, reason} 평문 객체 | 없음 | 하류 `structured-align.ts`·`assemble.ts`가 `status==="resolved"`일 때만 소비 |
- makeDecision 총 호출 8개 전부 `conversion.ts`(1 + 7). 다른 파일 호출 0.

### 5.3 격리 프로브 (동결 dist 텍스트에서 decisionContext/makeDecision/decisionTrace 함수 본문 추출·실행 — `probe_ext14_makedecision.mjs`)
| 케이스 | 입력 | 출력 status·value | evidenceIds | 판정 |
|---|---|---|---|---|
| P1-resolved+eligible-same | resolved 5,000 · 적격 5,000 | resolved · 5000 | ['t:5000:eligible:317'] | 정상 |
| P2-resolved+no-traces | resolved 5,000 · 근거 없음(빈 traces) | resolved · 5000 | [] | resolved 유지(근거/값 불일치) |
| P3-resolved+excluded-only | resolved 5,000 · 제외된 5,000만 존재 | resolved · 5000 | ['t:5000:excluded:317'] | resolved 유지(근거/값 불일치) |
| P4-resolved+eligible-other-value | resolved 5,000 · 적격 8,000만 존재(값 불일치) | resolved · 5000 | ['t:8000:eligible:317'] | resolved 유지(근거/값 불일치) |
| P5-resolved+other-event | resolved 5,000 · 타 사건의 적격 5,000 | resolved · 5000 | ['t:5000:eligible:other-event'] | resolved 유지(근거/값 불일치) |
| P6-resolved+conflict-traces | resolved 5,000 · 적격 5,000·8,000 경합 | resolved · 5000 | ['t:5000:eligible:317'] | 정상 |
| P7-resolved-null | resolved null · 무관 | undetermined · None | [] | 강등 |
| P8-undetermined-trace | resolved 5,000 · 적격 5,000 + 미확정(undetermined) 5,000 | resolved · 5000 | ['t:5000:eligible:317'] | 정상 |
| P9-empty-ctx | resolved 5,000 · ctx(eventId=null, securityId=null) 기본 고정 ID | resolved · 5000 | ['t:5000:eligible:current-event'] | resolved 유지(근거/값 불일치) |
| P10-non-resolved-with-value | conflict 5,000(값 무시 확인) | conflict · None | ['t:5000:eligible:317'] | 정상 |

- **P2(빈 traces)·P3(제외만)·P4(값 불일치: 적격 8,000만 존재)·P5(타 사건 적격)·P6(경합 5,000·8,000)·P8(적격+미확정) 모두 resolved가 유지**된다. 유일하게 강등되는 것은 P7(`resolved`+null → undetermined).
- P5: trace의 eventId/securityId가 타 사건이어도 makeDecision은 컨텍스트 일치를 검사하지 않아 evidenceIds에 그대로 채택.
- P9: ctx가 비면 `current-event`/`current-security` 고정값(EXT-V225-02 고정 ID).
→ **설계 A(호출자 판정 포장)로서의 정당성은 호출자 2곳의 계약 충족 여부에 달려 있다.** conversionSharesDecision의 resolved 호출(435)은 `distinct.length===1`일 때 동반 trace가 있으나, `distinct.length===0`(후보 trace 전무)인데 `primaryConvertibleShares` 폴백으로 값이 나오면 trace 없는 resolved가 가능하다. `conversionPriceDecision`은 resolved 상태에서 resolvedConversionPrice!==null이고 295–311에서 trace를 push하므로 trace 1+ 동반(단, 267/295 등 일부 분기에서 push 누락 여부는 분기별 확인 필요 — 270·295·301·308 모두 push). **공통 함수 수준 강제는 없다.**

## 6. EXT-V225-15 — structured-context.ts 자기입증 분기 + RN01~RN08 격리 프로브

### 6.1 분기 (patched `structured-context.ts` L158–L190, diff L810–L850)
```ts
const bodyNameRoundDigits = bondFullNameMatch?.[1] ?? null;
const strongRoundEvidence = cleanRoundNumber !== null   // ACODE SEQ_NO
  || Boolean(headerTitleText && headerTitleText.length <= 60 && /제\s*\d+\s*회/.test(headerTitleText))
  || (cleanTableRound !== null && rawTableRound !== null && /제\s*\d/.test(rawTableRound))
  || reversedRoundCell !== null;
const bodyNameMatchesCurrentRound = (() => {
  if (bodyNameRoundDigits === null) return true;
  if (!resolvedRoundDigits) return true;
  if (!strongRoundEvidence) return true;
  const nameParts = bodyNameRoundDigits.split("-");
  const currentParts = resolvedRoundDigits.split("-");
  if (nameParts[0] !== currentParts[0]) return false;
  // 상세 회차 명칭은 상위 회차가 같으면 그 상세를 스스로 입증한다(문서 회차가 상위 표기뿐인 경우).
  if (nameParts.length > 1 && currentParts.length > 1 && nameParts[1] !== currentParts[1]) return false;
  return true;
})();
```
### 6.2 격리 프로브 RN01~RN08 (+순서 반전·제목 변형)
| ID | 설명 | v225 issueRound / exactIssuanceName | v224 exactIssuanceName | 판정 |
|---|---|---|---|---|
| RN01 | 상위 317 · 현재 317-1 — 정상 상세 보존 | 317회 / 제317-1회 무기명식 무보증 전환사채 | 제317-1회 무기명식 무보증 전환사채 | 상위 317 동일 상세 — 정상 보존(기대 충족) |
| RN02 | 상위 317 · 과거 317-1만 — 과거 후보 자동 승격 방지(기대) | 317회 / 제317-1회 무기명식 무보증 전환사채 | 제317-1회 무기명식 무보증 전환사채 | ⚠ 과거 317-1도 그대로 채택(self-attestation) — “과거 후보 자동 승격 방지” 기대 미충족(v224 동일) |
| RN03 | 상위 317 · 과거 317-1·현재 317-2(과거 먼저) — 현재 귀속(기대) | 317회 / 제317-1회 무기명식 무보증 전환사채 | 제317-1회 무기명식 무보증 전환사채 | ⚠ 과거 317-1·현재 317-2 중 **첫 매치(과거)** 채택 — 현재 귀속 기대 미충족 |
| RN03R | 상위 317 · 현재 317-2 먼저·과거 317-1 나중 — 순서 반전 대조 | 317회 / 제317-2회 무기명식 무보증 전환사채 | 제317-2회 무기명식 무보증 전환사채 | 순서 반전 시 317-2 채택 — **입력 순서 의존**(문맥 “과거/이번” 무시) |
| RN04 | 상위 317 · 317-1·317-2 동등 후보 — 미확정·경합(기대) | 317회 / 제317-1회 무기명식 무보증 전환사채 | 제317-1회 무기명식 무보증 전환사채 | ⚠ 동등 후보 317-1·317-2에서 경합(nil) 아닌 첫 후보 317-1 채택 — 미확정·경합 기대 미충족 |
| RN05 | 상위 317 · 316-1 — 기존 교정 유지 | 317회 / 제317회 사채 | 제316-1회 무기명식 무보증 전환사채 | 기존 교정 유지: 316-1 배제 → 제317회 사채 (v224는 316-1 누출) |
| RN06 | 회차 미확정 · 상세 명칭만 존재(317-1) | 317회 / 제317-1회 무기명식 무보증 전환사채 | 제317-1회 무기명식 무보증 전환사채 | 회차 미확정·상세 명칭만 → issueRound 317회(상세 317-1이 상위로 접힘), exact 317-1 명칭 보존 |
| RN07 | 상위 317-2 · 317-1 — 상세 회차 충돌 차단 | 317회 / 제317-1회 무기명식 무보증 전환사채 | 제317-1회 무기명식 무보증 전환사채 | ⚠ 상위 SEQ_NO 317-2·본문 317-1 → 상세 충돌 차단 **미발동**: issueRound가 317회로 접혀 currentParts 길이 1 → 317-1 채택 |
| RN08 | 상위 317 · 같은 상위 다른 증권 종류(전환사채+신주인수권부사채) | 317회 / 제317-1회 무기명식 무보증 전환사채 | 제317-1회 무기명식 무보증 전환사채 | ⚠ 같은 상위·다른 증권 종류: 첫 매치(전환사채) 채택 — 증권 역할 구분 없음 |
| RN08R | 상위 317 · 다른 증권 종류 순서 반전(신주인수권부사채 먼저) | 317회 / 제317-1회 무기명식 무보증 신주인수권부사채 | 제317-1회 무기명식 무보증 신주인수권부사채 | 순서 반전 시 신주인수권부사채 채택 — 입력 순서 의존 |
| RN01_title | 제목 제317회 · 317-1(제목 강한 근거) | 317회 / 제317-1회 무기명식 무보증 전환사채 | 제317-1회 무기명식 무보증 전환사채 | 제목 제317회·SEQ_NO 317·본문 317-1 → 317-1 보존(funding null: 표지 구조 아님) |

### 6.3 구조 원인 (중요)
- `issueRoundLabel`(guards.ts L195–L219)은 상세 회차 토큰 `317-2`를 **상위 `317회`로 접는다**(`raw.includes("-")` → head 반환; 연도형 `2026-1-1`만 상세 유지). 그래서 `resolvedRoundDigits`는 ACODE `SEQ_NO`가 `317-1`/`317-2`여도 `"317"`(currentParts 길이 1)이다.
- 따라서 `bodyNameMatchesCurrentRound`의 **상세-상세 불일치 차단 분기(`nameParts.length>1 && currentParts.length>1 && …`)는 ACODE 상세 회차 형식에서 사실상 도달 불가**하고(연도형 계열만 도달), 상위만 맞으면 상세 번호가 무엇이든 채택된다 → RN02·RN03·RN04·RN07·RN08 전부 “첫 매치 채택”.
- `detailedRoundKey`(structured-context L141–L155)는 317-2를 보존하지만 이 분기는 `issueRound` 기반 `resolvedRoundDigits`를 쓴다(내부 상세키와 불일치).
- 결과: EXT-V225-15의 “상위 회차 일치만으로 과거 상세 명칭이 현재 정확 발행명칭으로 승격” 우려는 **RN02·RN04·RN07에서 재현**됐고, RN03(현재 317-2 귀속)은 순서 의존으로 실패했다. 제품 결함 여부의 최종 판정(업무 계약: 상세 회차 입증 요건)은 별도 업무 판단 대상(이 작업은 관측·구조 원인 확정까지).
