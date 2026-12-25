# 01. 계약별 구현 대응표 (v2.2.1)

상태 표시는 `검증 통과` / `부분 구현` / `미구현` / `반증(수정 불필요 확인)` 중 하나로 분리한다.
근거 파일 경로는 `patched/src/dart-bot/` 기준 상대 경로다. 시험 ID는 `tests/adv30-reconstructed/adv30-cases.mjs`
(재구성 적대 30건, V22-xx)와 `patched/test/d03-v221-structural-correction.test.ts`(신규 제품 회귀 41건)다.

| 계약 | 업무 계약 | 구조 원인 | 전체 소비 경로 | 실제 변경 | 변경하지 않은 경로·근거 | 정상 양성 | 부정 반례 | 검증 결과 |
|---|---|---|---|---|---|---|---|---|
| **J1 / REV22-M01** 통화·환율 귀속 | 통화·기준환율은 그 금액을 채택한 사건 절의 속성. `10억` 임계값 단독 외화 판정 금지. 결속 실패 시 금액만 원문 복구·FX 속성 해제 | `funding.ts:280-283` 임계값 환산, `recipients.ts:56-73` 문서 전체 통화 추출 | `funding.ts`(resolveFundingAmounts→parsedCurrency/parsedExchangeRate/foreignAmount), `recipients.ts`(parsedCurrency/parsedExchangeRate), `structured-assemble.ts`(currency·exchangeRate·foreignAmount·fundingAmount) | `funding.ts`: `CURRENCY_SECTION_BOUNDARY`·`sectionTextAt`·`fundingInSameSection`, 임계값 제거, 결속 실패 시 KRW/null/null 반환. `recipients.ts`: 통화·환율을 `currentDocumentText/currentMainDoc` 에서만 | 통화 선언 없는 문서의 `기준환율` 칸은 기존 필드 계약대로 유지(구 시험 `exchange-rate-cell-b` 보존) | V22-08 정상 USD 환산(7,549,500,000·USD·1509.9·외화원금 5,000,000), 정상 환율 단독 필드 | V22-05·06·07·29·30(인용 USD), 실문서 `20261207000311`·`20260922000501`·`20261201000380` | **검증 통과** |
| **J2 / REV22-M02·EXT-V22-03·18** 트랜치·조달금액 | 모집 사건 구성원과 개별 증권 구분. 상세 회차·트랜치 보존. 회차 미확인 합산 금지. null→0 불완전 합계 승격 금지. 직접 명시 총액을 2% 기준으로 계산합계 자동 대체 금지 | `funding.ts:246-270` 회차 숫자만 비교·필터 없음, `Math.max`·2% 대체, `scopedLastTextNumber` 마지막 매치 | `funding.ts`: prospectusTrancheTotal·resolvedProspectusFunding·bondFundingAmount·generalFundingAmount→rawFundingAmount→resolvedFundingAmount; `recipients.ts` 인자(대상자 금액 기준) | `funding.ts`: `roundIdentityOf`, sameEvent=요약 회차 일치, 미상환 issueRound 우선, 누락·중복 시 null, 명시 정본 우선(2% 대체 제거), 표지 개별증권 금액 필터(값 직후 `각 사채의 금액` 표지·트랜치 블록 이후 값·같은 사건 트랜치 권면총액과 같은 값), 다회차는 유일 값·단일은 마지막(정정 후); `bondFundingAmount` distinct 1; `generalFundingAmount` 목적 합계 라벨만 | `capital-actions.ts` `extractUseOfFundsTranches`(트랜치 파싱) 자체는 무수정 | V22-09(합산 260B), V22-12(명시 250B 유지), V22-13(명시 257B), 실문서 `20261207000311` 260B·`20251127001280` 390B·`20261019000362` 150B | V22-10(회차 미확인), V22-11(권면 누락), 목적 합계 상충(합계 500M/300M→목적 합 500M) | **검증 통과** |
| **J3 / REV22-M03·EXT-V22-05·15·20** 인용 종료·복귀 | 호스트 번호 절 복귀는 피인용 내부 동일 번호 절을 배제하고 현재 사건 독립 긍정 근거(표제만으로 확정 금지). 표제 인용과 `PAST_HEADING_RULES` 인용 동등, 동반 표제 연속·추이표 상한, 날짜 라벨 공백 변형 | `document-attribution.ts` R3 미구현, 경로 B 비동등, `날짜 라벨 정규식 이스케이프 결함(EXT-V22-20)` | `document-attribution.ts`(forbiddenSpans Z90-2/U/C)→`buildCurrentScopeText/Html`→모든 필드 리더, `pricing-discount.ts`·`conversion.ts`·`structured-context.ts` 가 사용 | `document-attribution.ts`: `numberedSectionLabel`·`hostSectionLabel`(표제 전체 일치)·`citedNumberedLabels`·`findZ90UReturnLine`·`findZ90CEnd`, 경로 B 동등 적용, 추이표 120줄 `atLimit`, 날짜 라벨 이스케이프, `findOwnTitle` 전 서식 적용 | 확정 판정 자체(값 적격성·부호·역할) 계약은 미변경 | V22-23(R3 복귀 confirmed −10), 정상 긴 인용 대조군, 날짜 라벨 6형(공시일/공시 일/공시일자/결의일/결의 일자/접수일자) | V22-24(복귀 근거 없음), 피인용 내부 같은 번호 절, Z90-C 연속 동반 2블록, 추이표 120줄 초과 | **검증 통과** |
| **J4 / REV22-M04·EXT-V22-16** 옵션 계약·파생 | 인수대가·주선수수료와 콜옵션 한도율 역할 분리(현재 사건 내부 부적격 비율도 금지). 최대금액·지정 당사자·미정·최대주주는 옵션 계약 단위 독립 근거 | `structured-assemble.ts:299-310` optionScopeText 문서 전체 폴백, `structured-readers.ts:2752-2778` 인수금액의 N% 패턴 | `structured-readers.ts::matchCallOptionLimitRate`, `structured-assemble.ts` callOption(limitRate·maxAmount·designatedParty·terms·issuerCallOption) | `structured-assemble.ts`: 속성 판정을 `classified.call.sectionText` 로 한정, 전체 폴백 제거, Call Option 명시 최대금액 우선. `structured-readers.ts`: `인수금액의`·`배정비율` 패턴 제거, `인수대가|인수수수료|주선수수료` 문맥 제외 | 인수대가 파싱 자체(underwriterFee)는 무수정 | 정상 콜옵션 30%(30,000,000,000) + 인수대가 0.30% 공존, 실문서 `20250714000377` 0.5%·최대 350,000,000 보존 | V22-01·02·04, 인수대가 단독(Call Option 무한도) → null, 인용 구역 콜옵션 누출 차단, 타 업무 최대금액·제3자 이름 삽입 불변 | **검증 통과** |
| **J5 / REV22-M05** 철회 상태·사유 | 현재 사건 실제 철회만·대상 원공시 귀속. 인용·과거 설명의 철회 문구 배제. `isWithdrawal`·`withdrawalReason` 동일 사건 | `structured-assemble.ts:414·422·447` documentText 전체 검사, `withdrawalText` 오참조 | `structured-assemble.ts` isWithdrawal·withdrawalReason·withdrawalTarget, `document-attribution.ts` ownTitle | `structured-assemble.ts`: 세 필드를 `currentDocumentText ?? documentText` 기준, 표제 검사 앞 300자 scoped, `withdrawalText` 변수 수정. `document-attribution.ts`: `withdrawal` 서식도 ownTitle | 철회 판정 어휘(`isWithdrawalTitle/Statement`) 계약 무수정 | 정상 철회(철회사유 보존), V22-27 | V22-26(과거 인용 철회 문구 → false/null), 기존 비철회 오염 제거 유지(코호트·골든) | **검증 통과** |
| **J6 / REV22-M06·EXT-V22-04·13** 전환가액·신주 수 | 전환·행사·교환가격 평문·표·셀·후처리 전 경로 현재 사건 구역. 전문 평문 폴백 차단, 복수 매치 변경 시 경합 확인. 부분 숫자 일치 방지. 미상환 표 행은 머리글 역할 열로만 판정 | `conversion.ts:142-147` documentText 평문 폴백, `scopeText.includes`, `lastConsistentBondRowTerms` 사채 단어 존재만으로 행 채택 | `conversion.ts`(adjusted·tableCells·numericTableValue·loose 평문·statedPrices·doubleLabel·lastConsistentBondRowTerms), `structured-readers.ts::lastConsistentBondRowTerms`, `structured-assemble.ts` newShares/issuePrice | `conversion.ts`: `scopeText/scopeMainDoc`, `hasNumberToken`, loose 복수 상충 시 null + `conversionUndeterminedConflict`. `structured-readers.ts`: 역할 머리글(가격 열·주식수 열) 있는 표 한정, 열 위치/산술 일치, 쉼표 제거 | 계산 계약(`가액×주식수=조달금액`, `0.5` 미만 보정 규칙)은 무수정 | 정상 평문 가격 5,000원, 정상 표, `repro-corpus` 한울반도체(1,957·5,108,000), `parser-root-cause` 애드바이오텍(1,000·2,000,000) | V22-04·13·28, 인용 평문 폴백 차단, 사채 단어 포함 무관 재무표 행(산술 일치 포함) → 미채택, 부분 숫자(`12,501,000` 안의 `2,501,000`) → 미채택 | **검증 통과** |
| **J7 / REV22-m01↑·EXT-V22-01·02·09~12·17** 상세 회차·합병보정 | `제317-1회`·`317-2회` 등 상세 회차 구조 보존(행 파서·guards·정합·후처리 동일 식별 계약). `Map` 중복 제거로 유일성 무력화 교정. 미확정 사후 승격 금지. 합병표 현재 사건 귀속. 자료형 가드 업무 근거. 정합 검사 근거 기반 | `capital-actions.ts:88` 상세 회차 미매치, `dart-client.ts:2989-2999` 요약 숫자만 비교, `guards.ts:151-161` 상세 회차 거부, `structured-align.ts` 이름 무조건 삭제, `structured-context.ts` 전문 재독 | `capital-actions.ts::parseMergerAdjustmentRows`, `dart-client.ts`(후처리 합병보정 적용·extractStructuredFields 반환), `structured-context.ts`(mergerAdjustment), `guards.ts::isCanonicalIssueRound`, `structured-align.ts::normalizeRoundConsistency` | `capital-actions.ts`: `roundKey`, 상세 정규식, 중복 제거 철회(후보 전부), 비율 `<1` 상한 제거, 절 경계. `dart-client.ts`: 현재 구역 파싱, `detailedRoundKey` 비교, 동일 중복만 허용, `conversionBasis{termsUndetermined,conflict}` 로 사후 승격 차단. `structured-context.ts`: 상세 회차 내부 식별자 보존, 공개 행 5필드 유지, `cleanTableRound`·`bondFullNameMatch` 상세 허용. `guards.ts`: 상세 회차 허용. `structured-align.ts`: 근거 기반 정합 | **공개 `issueRound` 문자열은 기존 계약(`317회`) 유지** — 원장 `parseBondRound`·골든 계약과 충돌하지 않기 위함(보고서 §8-1 판단 사항). `rows[0]` 폴백·`after` 덮어쓰기 제거는 v2.2 그대로 유지 | V22-01·02·14~22(정상 적용·상위↔상세 비혼용), 같은 회차 동일 중복 병합, 정상 소규모 주식수(200주), 정합 근거 회차·명칭 보존 | V22-09(같은 회차 상충·순서 반전 → 미적용), V22-10(상류 미확정 → 사후 승격 차단), V22-11(인용 합병표 → 미적용), V22-17·18(상세↔요약 비혼용), EXT-V22-17(오염 회차+정상 명칭 → 명칭 보존) | **검증 통과** (공개 `issueRound` 상세 표기 여부는 컨트롤러 확인 §8-1) |
| **J8 / EXT-V22-14·19** 할인율 후보 동등 | Z08 정정표·Z03 표·Z02 문장이 같은 부호·문맥 계약. 앞 절 제목·후속 각주가 타 구역·타 증권 문맥을 끌어오지 않음 | `pricing-discount.ts` Z08 `signExplicit:"none"`, `qualifierContextOf` 인용 구역 제목/각주 무구분 | `pricing-discount.ts` resolveDisclosedDiscountRate → `structured-assemble.ts` disclosedDiscountRate, `structured-align.ts` resolution | `pricing-discount.ts`: Z08 후보 `signExplicit: signOf(raw)`, qualifier 앞 제목이 Z90-2/U/C 면 배제, 각주는 같은 `(주N)` 줄·현재 구역만 | 확정 판정·state 계약 무변경 | 정상 0%·`IR-17`·`IR-26`·signed 계약(전체 시험·골든 PASS), 공통 라벨 −10% Z08 정정표 | 인용 구역 앞 절 제목 문맥 배제, 각주 번호 불일치 문맥 배제 | **검증 통과** |
| **J9 / REV22-m02~m06·EXT-V22-06~08·DOC-01~11** 시험·증거·보고 | 적대 30건 영구 보존, 신규 반례·실행 결과·명령·지문 보존, 기존 제품 시험 무수정, 계약별 대응표, 보고 정정 부록 | 적대 30건 원본 삭제(`/workspace/.tmp/d03_v22_indrev/` 부재), v2.2 보고 수치 오기 | 산출물 10종 | `tests/adv30-reconstructed/`(재구성 30건), `tests/cohort33/`, `patched/test/d03-v221-*.test.ts`(41건), `results/`, `logs/`, `00`~`04`, `MANIFEST.md` | 기존 `test/*.test.mjs` 204파일·기대·골든·MANIFEST·v2.2 보고서 무수정 | 골든 기대값 63건 PASS | — | **검증 통과** |

## EXT-V22-01~20 처리 요약

| ID | 지적 | 처리 | 입증/반증 | 결과 |
|---|---|---|---|---|
| EXT-V22-01 | 상세 회차(`제317-1회`) 행 파서·guards·정합 보존 | `roundKey`·`isCanonicalIssueRound`·`detailedRoundKey` | V22-17·18, `[J7]` 시험 | 검증 통과(공개 `issueRound` 계약 유지 판단 §8-1) |
| EXT-V22-02 | 합병기일·조정 전 값 현재 사건 귀속 | 합병보정 절을 `currentDocumentText` 로 한정, 합병기일도 현재 구역 | V22-11, `[J7/EXT-V22-11]` | 검증 통과 |
| EXT-V22-03 | 트랜치 합산 미구현(모집 사건 구성원 구분) | `prospectusTrancheTotal` 회차 동일성·중복·누락 규칙 | V22-09~11 | 검증 통과 |
| EXT-V22-04 | 부분 숫자 일치(`scopeText.includes`) | `hasNumberToken` 토큰 경계 | `[J6] 부분 숫자 일치 방지` | 검증 통과 |
| EXT-V22-05 | 인용 경계 R3·Z90-U/C 경로 동등 | `findZ90UReturnLine`·`findZ90CEnd`·경로 B 동등 | V22-23~25 | 검증 통과 |
| EXT-V22-06 | 적대 30건 영구 보존 | 원본 부재 확인 → **재구성** 판본 영구 보존(복구 아님) | `tests/README.md`, `04-ERRATA` DOC-12 | 검증 통과 |
| EXT-V22-07 | 신규 반례·실패 자산 분리 보존 | `tests/`·`results/`·`logs/` 영구 보존 | 본 폴더 | 검증 통과 |
| EXT-V22-08 | 신규 제품 회귀시험 파일 별도 추가 | `test/d03-v221-structural-correction.test.ts` 41건 | 41/41 PASS | 검증 통과 |
| EXT-V22-09 | `Map` 중복 제거로 `matched.length===1` 무력화 | 사전 중복 제거 철회·후보 전부 반환, 동일 중복만 허용 | V22-09, 상충·순서 반전·동일 중복 시험 | 검증 통과 |
| EXT-V22-10 | 미확정 사후 승격 금지 주석과 구현 불일치 | `conversionBasis{termsUndetermined, conflict}` 전달, 조건 충족 시만 복구 | `[J7/EXT-V22-10]` | 검증 통과 |
| EXT-V22-11 | 합병보정 전문 재독 | 현재 금융사건 구역에서 파싱 | V22-11, 인용 합병표 주입 시험 | 검증 통과 |
| EXT-V22-12 | 자료형 가드(가격 100~500만·주식수 1,000~100억·비율 0~1·400자)를 업무 적격성으로 오용 | 주식수 하한 1·비율 1 허용·`roundKey` 정규식은 표기 허용, 나머지는 표기·자료형 가드로만 유지(업무 확정 근거로 미사용), 정상 소규모 주식수 시험 | `[J7/EXT-V22-12]` 200주 PASS | 검증 통과(임계값의 업무 근거 미확인 항목은 문서화) |
| EXT-V22-13 | 사채 단어 존재 ≠ 가격·주식수 열 입증 | `lastConsistentBondRowTerms` 역할 머리글 표 한정 | V22-13, 무관 재무표 행 반례 | 검증 통과 |
| EXT-V22-14 | Z08 정정표 부호 처리 계약 차이 | `signExplicit: signOf(raw)` | 공통 라벨 −10% Z08 시험 | 검증 통과 |
| EXT-V22-15 | 표제 유형별 인용 종료 동등성 | 경로 A/B·동반 표제·추이표 상한 동등 | V22-23~25, 120줄·연속 동반 시험 | 검증 통과 |
| EXT-V22-16 | 콜옵션 최대금액·지정 당사자 독립 오염 | 옵션 절 한정·전체 폴백 제거 | 타 업무 최대금액·제3자 이름 삽입 불변 시험 | 검증 통과 |
| EXT-V22-17 | 회차 불일치 시 이름 무조건 삭제 | 근거 기반 정합(명칭만/회차만/둘 다) | V22-17·18, 오염 회차+정상 명칭 시험 | 검증 통과 |
| EXT-V22-18 | 자금 목적·조달금액 마지막 숫자 선택 | `generalFundingAmount` 합계 라벨·상충 null·목적 합 폴백 | 목적 합계 상충 시험, V22-12·13 | 검증 통과 |
| EXT-V22-19 | 할인율 문맥 확장 타 구역 재유입 | 앞 절 제목 인용 구역 배제, 각주 번호 일치 | 문맥 배제 2시험 | 검증 통과 |
| EXT-V22-20 | 날짜 라벨 정규식 이스케이프 | 이스케이프 교정 | 날짜 라벨 6형 시험 | 검증 통과 |

## 반증(수정 불필요 확인) 경로

| 지적·우려 | 반증 근거 |
|---|---|
| `realignFundsWithFunding`·전문 재전달 경로의 재오염 | 33코호트 핵심 필드 변화 0·골든 기대값 63건 PASS·전체 시험 신규 실패 0 — 재오염 없음 |
| v2.2가 이미 맞춘 `rows[0]` 폴백 제거·정정 `after` 덮어쓰기 제거 | 변경 없이 유지, V22-14~16·아시아나 `correctionTableItems` 스냅샷(기존 v2.2 변경) 확인 |
| 정상 FX(`V22-08`)·정상 표·정상 평문 가격·정상 콜옵션·정상 철회·정상 긴 인용 | 양성 대조 시험 전부 PASS(위 표 "정상 양성") |
| CE-14 `invarianceChecksPass:false` | v2.2와 동일 의미(기대 파일·하네스 불변), `invarianceHolds:true`·`matrixCoverInvariantFailures:[]` |

## 컨트롤러 판단 4건 유지 (v6.6 §12 C)

1. 제품 `invariants` 의미·코드 무변경.
2. `N01a·N01b·IR-27·V21-12` 설계 전이 수용(기대 무수정, V21-12 실패 1건 유지).
3. CE-14 기대 경로는 별도 하네스 판본 기준.
4. 골든 5필드(및 신규 3필드) 미재캡처 — 기대·스냅샷 파일 무수정.
