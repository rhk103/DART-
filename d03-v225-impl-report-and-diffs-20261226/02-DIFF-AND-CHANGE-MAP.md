# v2.2.4 → v2.2.5 소스 변경 맵 (Q1~Q4 · EXT-V224)

- diff: `diffs/v224-to-v225.diff` (소스), `diffs/v225-new-tests.diff` (신규 시험)
- 변경 11파일: `parse/guards.ts` · `parse/correction-table.ts` · `parse/structured-fields/funding.ts` → 정확 경로 `parse/structured-fields/funding.ts` · `parse/structured-fields/conversion.ts` · `parse/structured-readers.ts` · `parse/structured-context.ts` · `parse/structured-assemble.ts` · `parse/structured-align.ts` · **신규** `parse/structured-decisions.ts`, `parse/price-evidence.ts` · `dart-bot/dart-client.ts`
- 공개 계약: `dist` 공개 export 목록·필드 이름·기본 계약 **변경 없음** (`issuanceResult.status`·m-8/9 정책 변경 없음).

## Q1 — 금액·통화·정정 귀속 (funding.ts · correction-table.ts · guards.ts)
| 항목 | 변경 |
|---|---|
| EXT-V224-02 | 파생 금액 상한: 발행가 칸 총액 오기 시 `주식수×발행가`가 확정 총액을 1.01배 초과하면 파생 금액 삭제; `rightsIssueFunding` 에서 파생 곱셈 **앞에** 명시 총액 문장(`모집 총액 : N원`)을 읽되 **파생이 명시 총액의 1.5배를 초과할 때만** 채택; 퇴화 주식수 되돌리기(observed의 1% 미만) 차단 |
| EXT-V224-03 | (v2.2.4 R02 계약 유지) 명시 99,000,000,000 원문 보존 — 확정 총액 파생 덮어쓰기 없음(강화 시험으로 고정) |
| EXT-V224-06 | 같은 금액 정정 원천이 여러 개일 때 **원천별 통화 결합 서명이 수렴**해야 채택; 갈리면 `conflict`; 대표 원천 = 최소 originIndex 후 evidenceId(입력 순서 무관) |
| EXT-V224-07 | 정제 제외(`eligibility === "excluded"`)·footnote 확장 항목은 조달금액 근거로 재소비 금지 — excluded 목록·사유 기록; 정정 항목에 불변 `evidenceId(corr:rowStart:anchor:ordinal)` |
| EXT-V224-09 | 표지 금액 교체(`alignProspectusBondTerms`) 시 종속 FX 재판정 — `foreignAmount×exchangeRate === coverFunding` 이고 통화≠KRW 일 때만 외화 보존, 아니면 KRW·환율 null·외화원금 null |
| Q1 보존 | 정정 셀 라벨 판독(`parseLabeledMoney` ②-a 단일 `라벨:금액`, ②-b 문단 내 `라벨:금액`), `모집 또는 매출총액` 문단형(예: KB금융지주 20261106000434) 정상 해석 |
| EXT-V224-08 | `TermLink`: 같은 줄은 회차·종류·정정단계 토큰 호환일 때만 연결; 다른 줄은 같은 절에서 가격·수량 값이 각각 유일할 때만 |

## Q2 — 대상자·Converting (structured-readers.ts · conversion.ts · structured-decisions.ts · price-evidence.ts)
| 항목 | 변경 |
|---|---|
| EXT-V224-01 (AC01~08) | 수량 결정 트리: ACODE `STK_CNT` 를 역할 후보로만 취하고 **표 조건 경합 + ACODE 불일치 → conflict(미확정)**, 상류 미확정(확정 예정) → 우회 차단; 타 사건(DR) 절 ACODE 제외 |
| EXT-V224-04 | 라벨-값 단독 대상자: 이름 보존, 금액·비율은 전체 배정 입증(`allocationCoversFunding`) 때만 부여 |
| EXT-V224-05 | R08 정확 단언·P05 부분 문자열 음성 대조(숫자 토큰 경계)·P06 다른 회차 자금표 비재사용·P08 정렬 2회 멱등성 |
| EXT-V224-13 | 대상자 행은 표 경계를 넘지 않되 **같은 구조의 연속 표**만 이어 받고, 다른 역할 표(정정표 등 `정정 사유/정 전/정 후`·역할 머리글)에서 구획 종료 — 정정표 `항 목` 유입 차단 |
| EXT-V224-14 | 발행가(`issuePrice`) 재생성은 **발행가 역할 근거** 또는 확정 전환가액과 같은 값일 때만; 컬럼형 표의 다른 열 값이 발행가로 새는 경로 차단(전환가액 5,000≠8,000 → issue null) |
| Q2(ind224-28) | `numericCellValue`: 숫자 괄호 각주 `(1)`·`(2)` 제거 후 단일 토큰만 값 |
| Q2/EXT-V224-16 (IND224-31) | (과거 회차) 표시 후보만 있는 문서에서 기존 null 기대 유지 |
| 신규 | `price-evidence.ts`: 가격 근거 역할(`issue-price`/`conversion-price`/`reference`) 판독 및 `supportsIssuePrice`/`supportsCoverUnitPrice`; `structured-decisions.ts`: 결정 상태 6값(resolved/absent/not-applicable/excluded/undetermined/conflict)+trace |
| Q3 | `conversionPriceDecision`·`conversionSharesDecision`·`fundingDecision` → `structured-assemble.ts`·`structured-align.ts` 소비(블록된 상태를 하류 정렬이 부활시키지 않음) |
| EXT-V224-12 | `structured-context.ts`: 강한 회차 근거(코드·제목·표 `제N회`·역순 칸)일 때 본문 사채 명칭의 회차가 상위 회차와 다르면 명칭 배제; 현재 회차 일반명(`제N회 사채`) 폴백 유지(발행명칭 임의 생성 금지 — 과거 회차 명칭·권리발행명 잔류 방지) |

## Q4 — 참조 패키지
`01-REF-VERIFY.md` 참조 (REF-V225-01~03).
