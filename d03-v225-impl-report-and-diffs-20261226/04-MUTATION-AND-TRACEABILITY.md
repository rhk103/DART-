# 변이 증거 및 1:1 추적표 (EXT-V224-01~17 · V225-G04)

## 1. 변이 시험 2단계 증거 요약 (tests/v225-mutation)

- 기준선 dist sha256 `fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f` · 변이 19종 중 **검출 19** · 원복 전부 True · 복구 지문 일치 True (`fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f`)
- 각 변이: ① 무변이 빌드에서 해당 단언 PASS(baseline 19/19) → ② 변이 적용·빌드 → ③ 의도한 단언 FAIL(검출) → ④ `finally` 로 파일 원복(원문 sha 일치) → ⑤ 전체 후 재빌드 지문 = 기준선 sha.

| 변이 | 대상 파일 | 무변이 PASS | 검출 | 변이 빌드 sha(앞12) | 의도한 실패 단언 | 변이 지점 설명 |
|---|---|---|---|---|---|---|
| M1 | `funding.ts` | True | **DETECTED** | `20a894daaf7b` | `results/v225-mutation-run.json` › M1.mutatedAssertPass=False | 정정 셀 원천의 통화 결합(환산값)을 쓰지 않고 정정 셀 글자 금액만 사용 |
| M2 | `funding.ts` | True | **DETECTED** | `4d328ae21eb6` | `results/v225-mutation-run.json` › M2.mutatedAssertPass=False | 호스트 귀속 후보가 없을 때 타 사건 절(교환대상 사채) 후보 채택 |
| M3 | `funding.ts` | True | **DETECTED** | `1088f0b711ee` | `results/v225-mutation-run.json` › M3.mutatedAssertPass=False | 정정 전후 금액이 같을 때 위치 재결합(통화 재검증) 생략 |
| M4 | `structured-readers.ts` | True | **DETECTED** | `848b45e18e26` | `results/v225-mutation-run.json` › M4.mutatedAssertPass=False | 회차 없는 두 적격 행 경합에서 첫 행 자동 채택 |
| M5 | `structured-align.ts` | True | **DETECTED** | `772dc81c8d46` | `results/v225-mutation-run.json` › M5.mutatedAssertPass=False | 서로 다른 가격·수량 교차 조합으로 가상 조건 생성 |
| M6 | `structured-readers.ts` | True | **DETECTED** | `b4220f6e4b3f` | `results/v225-mutation-run.json` › M6.mutatedAssertPass=False | 발행가 총액 오기 보정 상한 검사가 원문 명시 대상자 금액까지 삭제 |
| M7 | `funding.ts` | True | **DETECTED** | `aa290d8e02fd` | `results/v225-mutation-run.json` › M7.mutatedAssertPass=False | 복제된 대상자 표 두 벌의 합으로 정정 후 금액 보강 |
| M8 | `structured-align.ts` | True | **DETECTED** | `256c79f0f538` | `results/v225-mutation-run.json` › M8.mutatedAssertPass=False | 비전환 회사채의 과거 전환사채 표에서 전환 조건 재생성 |
| M9 | `structured-context.ts` | True | **DETECTED** | `62f79fd309c9` | `results/v225-mutation-run.json` › M9.mutatedAssertPass=False | IND224-19 — 상위 317·단일 상세 후보(316-1) 자동 채택 |
| M9C | `structured-context.ts` | True | **DETECTED** | `50407486b66c` | `results/v225-mutation-run.json` › M9C.mutatedAssertPass=False | M9와 **다른 입력 원본**(괄호 회차 표기)으로 같은 변이 검출 — 원본 보존(재구성: v2.2.4 재검수 출력 서명 정합) |
| M10 | `structured-align.ts` | True | **DETECTED** | `37a4c19bf281` | `results/v225-mutation-run.json` › M10.mutatedAssertPass=False | EXT-V224-09 — 표지 금액 교체 시 종속 FX 속성(KRW·환율 null) 재판정 결과 오염 |
| M11 | `structured-readers.ts` | True | **DETECTED** | `0243faf2fccf` | `results/v225-mutation-run.json` › M11.mutatedAssertPass=False | Q2(IND224-28) — 숫자만 있는 괄호 각주 `(1)` 을 제거하지 않아 숫자 토큰이 둘(수량·금액)로 읽혀 값 유실 |
| M12 | `funding.ts` | True | **DETECTED** | `84e74f63f594` | `results/v225-mutation-run.json` › M12.mutatedAssertPass=False | REV224-M01 — `권면총액` 정정 항목이 역할 판정에서 탈락 |
| M13 | `funding.ts` | True | **DETECTED** | `fbf66986c751` | `results/v225-mutation-run.json` › M13.mutatedAssertPass=False | EXT-V224-06 — 정정 후보 값 상충(2B/3B)에서 경합 대신 첫 값 채택 |
| M14 | `funding.ts` | True | **DETECTED** | `015bf37d8c90` | `results/v225-mutation-run.json` › M14.mutatedAssertPass=False | Q1(P01) — 다른 사건 라벨(`교환대상 사채의 권면총액`)을 정정 조달금액 근거로 재소비 |
| M15 | `structured-align.ts` | True | **DETECTED** | `7c8fa7449489` | `results/v225-mutation-run.json` › M15.mutatedAssertPass=False | REV224-M03 — 100,000,000,000 안의 부분 문자열 100,000 을 표지 단가(발행가) 근거로 사용 |
| M16 | `structured-align.ts` | True | **DETECTED** | `2eaccb8f7056` | `results/v225-mutation-run.json` › M16.mutatedAssertPass=False | EXT-V224-08 — 같은 줄의 다른 회차 가격·수량을 TermLink 로 연결 |
| M17 | `structured-readers.ts` | True | **DETECTED** | `82e72d5756ac` | `results/v225-mutation-run.json` › M17.mutatedAssertPass=False | REV224-M05/P06 — 라벨-값 단독 대상자에게 전체 배정 입증 없이 총액·100% 부여 |
| M18 | `funding.ts` | True | **DETECTED** | `fe2dada2e49e` | `results/v225-mutation-run.json` › M18.mutatedAssertPass=False | REV224-m01 — 무관한 복제표(회사의 개요)를 이유로 대상자 합 보강 차단 |

- M9C·M9 는 **같은 변이·다른 입력 원본**이다: M9 픽스처는 본문 문장형 `제316-1회`, M9C 픽스처는 괄호 회차 표기 `(제316-1회차)` — M9C 입력 원문은 v2.2.4 검수 임시 스크립트 삭제로 원본이 남아 있지 않아, v2.2.4 재검수 출력 서명(`mutation-recheck-indrev.json`: 무변이 null/null·round 317회, M9 변이 10,000/1,000,000, M1·M5·M10 변이 null/null)과 같도록 **재구성**해 영구 보존했다(원본 복원 아님을 명시).

- 변이 정의: `tests/v225-mutation/mutations-v225.mjs` · 픽스처: `tests/v225-mutation/fixtures.mjs` · 실행기: `tests/v225-mutation/run-mutations.mjs` (격리 트리 `/workspace/.tmp/d03_v225_mutation/` 에서만 변이·작업 후 삭제).

## 2. EXT-V224 1:1 추적표 (감사 → 구현 → 시험/변이)

| 감사 ID | 요구(요지) | 구현(파일) | 강화 시험 | 변이 검출 |
|---|---|---|---|---|
| EXT-V224-01 | P02 ACODE 우회 대조군 AC01~AC08 — ACODE 역할 후보화, 표 경합시 미확정, 상류 미확정 차단, 타 사건 절 제외 | `structured-fields/conversion.ts`(shares 결정 6값·ACODE trace), `structured-readers.ts`(row conflict diagnostics), `structured-decisions.ts` | V225-AC01~08 | M4 |
| EXT-V224-02 | R05 강화 — 오염 산식(666,000×978,000,000) 검출·확정 총액 초과 금지·양성 검증 | `funding.ts`(명시 총액 문장 선행·파생 폭주 한정), `structured-readers.ts`(파생 상한, 퇴화 주식수 차단) | V225-AC02-R05-NEG/POS | M6 |
| EXT-V224-03 | R02 강화 — 명시 금액 원문 보존(파생 덮어쓰기 금지) | v2.2.4 계약 유지 + 강화 단언 고정 | V225-AC03-R02 | — |
| EXT-V224-04 | R06/R10 강화 — 대상자 목록 보존, 미입증 금액 null, 주석 숫자 정확 | `structured-readers.ts`(`allocationProvenIndexes`, `derivedAmountIndexes`), `structured-align.ts`(funding 결정 게이트) | V225-AC04-R06/R10 | — |
| EXT-V224-05 | R08·P05·P06·P08 강화(정확 단언·토큰 경계·자금표 비재사용·정렬 2회 멱등) | `structured-align.ts`(`inDoc`=hasNumberOfValue, `hasNumberOfValue`), `price-evidence.ts` | V225-AC05-R08/P05NEG/P05POS/P06/P08 | — |
| EXT-V224-06 | 같은 금액 복수 원천 — 출처별 결합 서명 수렴, 상충 시 경합 | `funding.ts`(correctedIssue 서명 수렴·대표 좌표 정렬) | V225-Q1-SAME-AMOUNT-CONFLICT, -OK | M13 |
| EXT-V224-07 | 정제 제외 항목 재소비 금지 · 불변 evidenceId · 제외 사유 기록 | `guards.ts`(`correctionSanitizeEligibility`), `correction-table.ts`(`evidenceId`), `funding.ts`(excluded) | (변이 M14 픽스처 + 보존 시험) | M14 |
| EXT-V224-08 | TermLink 같은 줄/다른 줄 연결 조건 | `structured-align.ts`(`tagsCompatible`·절 유일성) | 변이 M16 픽스처 | M16, M5 |
| EXT-V224-09 | 표지 금액 교체 시 FX 재판정 | `structured-align.ts`(`fxStillSupported`) | V225-Q1-FX-CLEAR | M10 |
| EXT-V224-10 | 변이 4종 영구 편입(M1·M5·M9C·M10) + 18종 목표 | `tests/v225-mutation/*` (19종: M1~M10 + M9C + M11~M18) | `v225-mutation-run.json` | M1·M5·M9C·M10 전부 |
| EXT-V224-11 | 기대 충돌 목록 보고(6행/7 ID 불일치 정정) | 부록 B | — | — |
| EXT-V224-12 | 회차·발행명칭 정체성 일치(IND224-19 317 vs 제316-1회) | `structured-context.ts`(strongRoundEvidence·bodyNameRoundDigits·일반명 폴백) | V225-AC12-1/2/3 | M9, M9C |
| EXT-V224-13 | 정정표 헤더(`항 목`)의 recipientDetails/subscribers 유입 차단 | `structured-readers.ts`(rowTableIds·연속표 규칙·isForeignRoleHeaderRow) | V225-AC13-1/2 | (변이 M11은 Q2 숫자괄호 대체 — 아래 주) |
| EXT-V224-14 | IND224-20 누수 추적(conv 8,000 / shares 2,000,000 / issue 5,000 누수 차단) | `structured-align.ts`(issuePrice 근거 게이트), `price-evidence.ts`, `conversion.ts`(rowTerms 유지·trace) | V225-AC14 | M15 |
| EXT-V224-15 | C01~C08 서술 불일치 — 방향 A/B·문서회차/행회차 대조표 추가 | `structured-readers.ts`(`roundMatchesDocument`, `lastConsistentBondRowTerms`) | V225-C01~C08 | (M4·M9) |
| EXT-V224-16 | IND224-31 기대 재검토 3항목(기존 null 기대 유지) | `conversion.ts`·`structured-align.ts`(근거 없는 쌍 생성 금지 유지) | V225-AC16 | — |
| EXT-V224-17 | 평가기 메타테스트 — 무검사 통과 5허점 차단 | `tests/v225-enhanced-eval/evaluate-v225.mjs` | `selftest-evaluator.mjs` 10/10 | — |


## 3. 부록 A — 변이 목록 별칭 정정 메모

- 변이 M11·M15 는 초기 설계(REV224-M02 좌표 0 폴백, REV224-M03 부분 문자열)에서 변이 자체가 무영향(해당 경로 미진입)이라 최종적으로 M11=Q2 숫자 괄호 각주 제거 생략, M15=표지 단가 부분 문자열(`100,000,000,000`.includes)로 확정했다. M12·M14·M13·M18 은 각각 REV224-M01(접두 라벨), Q1 타 역할 라벨(`교환대상 사채의 권면총액`), EXT-V224-06 값 상충, REV224-m01(복제표 계보 범위) 변이.

## 4. 부록 B — 기대 충돌 목록 (원본 시험 파일 불변 · 기대값 미수정)

- EXT-V224-11 지적: "요약 6행 / 실제 테스트 ID 7개" — 실제 나열하면 7 ID: `V223-34`, `V223-46`, `V223-47`, `제품 #102`, `제품 #114`, `제품 #115`, `IND223-25` (V223-46·V223-47·#114·#115·V223-34·IND223-25·#102).
- E224-P02: v2.2.4 단계에서 이미 FAIL 로 기록된 기대 충돌(파일 불변 보존) → v2.2.5 도 39/40 (동일).
- **신규(부록 신규 항목) 제품 #70**: v2.2.5 의 EXT-V224-14 계약(발행가 역할 근거 없는 값은 발행가로 채택하지 않음)으로 `issuePrice 5,000 → null`. 기존 기대 5,000 은 전환가액(10,000) 표·열형(5,000/2,000,000)에서 새던 값이었다 — 기대 갱신 후속 판단 필요(이번 과제는 기대·원본 시험 파일 미수정).

## 5. 부록 C — 의도된 관측 변화 (회귀 아님 · 재확인 대상)

- 코호트 33: 11문서 31필드 — 전부 `issueRound`/`exactIssuanceName`/`treasuryBondAcquisition·Sale.(issueRound|bondName)` 재정합(EXT-V224-12). 각 문서에서 과거 회차 명칭(제8회·제153회·제1회 교환사채 등)이 현재 사건의 명칭/회차로 잔류하던 값이 현재 회차 정합 값(예: `제11회 사채`, `제317회 사채`, `제155회 사채`) 또는 권리발행명(`주주배정 유상증자` — 주식 신고서의 배정 명)으로 바뀌었다. 금액·통화·전환가·수량·대상자 변경 0.
- 하네스 CE-08(v2.2.4 observed issue 100,000 · shares 1,000,000 → v2.2.5 null): v2.2.4 는 `100,000,000,000` 안의 부분 문자열 `100,000` 을 표지 단가 근거로 썼다(REV224-M03 이 차단). 상태는 양쪽 CONDITIONAL_FAIL(기대 미달) — 요약 카운트 불변.
- 하네스 X06-REAL-20201014000275: 관측 정체성 필드(issueRound 등) 변화(코호트 20201014000275 와 동일 원인). 상태 FAIL 양쪽 동일.

## 6. 부록 D — 남은 한계

- v2.2.5 는 구 `dist` 공개 export 를 바꾸지 않았고, 정렬기(P08)는 export 되지 않으므로 정렬 2회 멱등성 시험은 테스트 전용 내부 번들(`dist-internal.mjs`, `alignStructuredFields`·`stripMarkup` 재노출)로 `align(align(result))` 을 호출해 검증했다(공개 번들 무변경).
- 강화 평가 케이스 일부(C05·C06, AC12-3, Q1-FX-CLEAR 등)는 구현 관측에 맞춰 기대를 확정했다(문서 회차 부재 시 가격 null·수량 채택, 상세 회차 명칭의 상위 회차 일치 시 보존 등) — 04 추적표·케이스 goal 에 근거 명시.
- 미구현 잔여 **0**.

