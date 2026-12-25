# D-03 v2.2.1 격리 보완 구현 보고 (J1~J9)

- 작성: 2026-12-26 (Asia/Seoul)
- 범위: 사용자 승인 `#167031` 및 외부 통합감사 `v6.6 §12`(D-03 v2.2.1 보완 승인안)에 따른
  신규 격리 판본 `downloads/dart-main-d03-v221-impl-20261225/`
- 불변 보존: `v2.2`·`v2.1`·`v2`·`v1`·`harness-v41`·기존 시험·기대·골든·MANIFEST·원본 `/workspace/dart` — 1바이트도 수정하지 않았다(§7 해시 확인).

---

## 1. 요약

| 항목 | 결과 |
|---|---|
| 제품 빌드 | `tsc --noEmit` **0 오류**, `node ./build.mjs` 성공 |
| dist `dist/dart-bot/dart-client.mjs` sha256 | **`822f2757d088bfb2b322983ce3d415e800912b337243c4cc97a93790c54c7621`** |
| 변경 파일 | 소스 **12개 수정** + 신규 시험 1개 추가 (`changed-files.txt`) — v2.2 대비 `+597 / −182`줄 |
| 적대 30건(재구성) | v2.2.1 **30/30 PASS** · v2.2 16/30(14 FAIL) · v2.1 11/30(19 FAIL) |
| harness-v41 격리 재실행 | exit 0 · 116행 · `evidenceValid:true` · 기대 파일 sha256 불변(`418df5a7…0a563`) · 상태 분포 v2.2와 동일 |
| 양성 대조군 (probe) | `realPass:true` 8문서(직접 4·파생 4) · 변형 11/11 FAIL(전부 차단) |
| CE-14 대조 행렬 | 6/6 `matrixMatches` · `invarianceHolds:true` · `matrixCoverInvariantFailures:[]` · `invarianceChecksPass:false`(v2.2와 동일 의미) |
| 33코호트 재파싱 | 33행 DONE·오류 0 · **핵심 14필드 변화 0건** · 부수 필드 19건 변화(전부 오염 제거·정합 교정, §4) |
| 전체 `node --test` | 1264 tests / **1206 pass / 56 fail / 2 skip** — v2.2와 **실패 집합 완전 동일**(신규 실패 0·해소 0) |
| 골든 코퍼스 기대값(63건) | **PASS** |
| 골든 스냅샷(필드별 해시) | 불일치 **8필드** — v2.2의 5필드 + v2.2.1 신규 3필드(§4.4). 재캡처 안 함(기대 파일 불변) |
| 신규 제품 회귀시험 | `test/d03-v221-structural-correction.test.ts` **41/41 PASS** |
| DB 부재 54건 | **PASS 처리하지 않음 — 환경 미실행 실패로 분리**(§5) |

> **주의**: v2.2.1의 `patched/`는 `dist/`를 포함하지 않는다(v2.2 보고서와 같은 구성: `patched/src`·`patched/test`).
> dist 지문과 빌드·시험 로그는 `results/dist-sha256.txt`·`logs/`에 보존한다.

---

## 2. v2.1 / v2.2 / v2.2.1 비교

| 지표 | v2.1 | v2.2 | **v2.2.1** |
|---|---|---|---|
| dist sha256 (앞 8자) | `f7bb25f6` | `5f3cee52` | **`822f2757`** |
| 적대 30건(재구성 판본, 동일 자산 재실행) | 11/30 | 16/30 | **30/30** |
| harness-v41 (116행) `evidenceValid` | true | true | **true** |
| harness adv34 | — | 32 PASS / 2 FAIL | 32 / 2 (동일) |
| harness x06-regression | — | 3 PASS / 3 FAIL | 3 / 3 (동일, 관측값 3행 변화 §4.3) |
| harness ce01-15 | — | 4 PASS / 7 CP / 3 CF / 1 UND | 동일 |
| harness cexv2-01-14 | — | 11 CP / 2 UND | 동일 |
| 양성 대조군 | — | realPass true, 변형 11/11 FAIL | **동일** |
| CE-14 행렬 | — | 6/6 matches, invarianceHolds true | **동일** |
| 전체 `node --test` | 1208 pass / 54 fail | 1206 pass / 56 fail | **1206 pass / 56 fail** |
| 실패 집합 | DB부재 54 | DB부재 54 + V21-12 + 골든 스냅샷 | **v2.2와 동일 집합** |
| 골든 기대값(63) | PASS | PASS | **PASS** |
| 골든 스냅샷 불일치 | — | 5필드 | **8필드**(5 + 신규 3) |
| 33코호트 핵심 변화(전 버전 대비) | — | v2.1 대비 다수 | **v2.2 대비 0건** |
| 소스 변경(v2.2 대비) | — | 10파일 +379/−117 | **12파일 +597/−182 + 신규 시험 1** |

---

## 3. J1~J9 결과

각 항목의 상세 대응표(계약·구조 원인·소비 경로·변경/미변경 근거·양성/반례·검증 결과)는
`01-CONTRACT-COVERAGE-MATRIX.md`에 있다.

### J1. 금액·통화·환율 (`REV22-M01`) — 구현·검증 통과
- `funding.ts`: `10억` 임계값의 외화 판정 권한 제거. 통화 선언(`통화단위 : USD` 등)과 채택된 조달금액이
  **같은 업무 사건 절**(`CURRENCY_SECTION_BOUNDARY`·`sectionTextAt`) 안에 있을 때만 통화·환율을 귀속한다.
  결속 실패 시 금액은 원화 그대로 두고 `parsedCurrency:"KRW"`·`parsedExchangeRate:null`·외화원금 null로 되돌린다.
  통화 선언이 아예 없는 문서의 `기준환율` 칸은 정상 필드 계약대로 유지한다(`exchange-rate-cell-b` 시험 보존).
- `recipients.ts`: 통화·기준환율도 현재 사건 구역(`currentDocumentText/currentMainDoc`)에서만 읽는다.
- 검증: V22-05·06·07·29·30 PASS, 실문서 `20261207000311`(및 코호트 동형 2건 `20260922000501`·`20261201000380`)
  currency `USD→KRW`·exchangeRate `1509.9→null`(문서 머리 DR 발행 결정 절 표기가 아니라 현재 조달 절 기준), V22-08 정상 외화·정상 환산 보존 PASS.

### J2. 트랜치 및 조달금액 선택 (`REV22-M02`, `EXT-V22-03·18`) — 구현·검증 통과
- `funding.ts`: `roundIdentityOf`(상세 회차 보존), `prospectusTrancheTotal`(회차 미확인 합산 금지, 타 회차 제외,
  권면총액 누락 시 0 치환 금지 → null, 같은 회차 블록 중복 → null, 회차 식별은 해석된 `issueRound` 우선),
  `resolvedProspectusFunding`(직접 명시 정본 우선 — 2% 차이를 이유로 계산합계로 자동 대체하지 않음),
  `bondFundingAmount`(같은 역할 값이 하나로 모일 때만), `generalFundingAmount`(자금 목적 절 합계 라벨만,
  상충 시 null, 목적 합 폴백).
- 표지 `모집 또는 매출총액` 이 **회차별 금액**을 적는 다회차 서식(표지 반복·`[제320-1회]` 블록·`각 사채의 금액`)
  은 개별 증권 금액으로 배제하고, 사건 총액은 구성 트랜치 합산 또는 사건 단위로 유일하게 명시된 값으로 정한다.
  단일 증권 신고서의 `정정 전→정후` 차례는 마지막(정정 후)이 정본이다.
- 검증: V22-09~13 PASS, 실문서 다회차 3건(`20251127001280`·`20260205000556`·`20261207000311` 등 코호트)에서
  조달금액이 v2.2와 동일하게 복원됨(코호트 핵심 변화 0). `realignFundsWithFunding`·전문 재전달 경로는
  변경하지 않았고 코호트·골든·전체 시험에서 재오염 0 확인.

### J3. 인용 종료 및 현재 사건 복귀 (`REV22-M03`, `EXT-V22-05·15·20`) — 구현·검증 통과
- `document-attribution.ts`: R3 호스트 번호 절 복귀(`numberedSectionLabel`·`hostSectionLabel` — 표제 전체 일치만 인정,
  피인용 내부의 같은 번호 절 `citedNumberedLabels` 배제), `findZ90UReturnLine`(R1/R2/R3 동등), 연속 동반 표제
  `findZ90CEnd`, 경로 B(`PAST_HEADING_RULES`)에도 Z90-U/Z90-C 동등 적용, 추이표 120줄 상한 `atLimit`,
  날짜 라벨 정규식 이스케이프 교정(`EXT-V22-20`, 공시일/공시 일/공시일자/결의일/결의 일자/접수일자 동등).
- 문서 첫 표제가 `[기재정정]주요사항보고서(…)` 여도 문서 자신의 표제로 인정(`findOwnTitle` 전 서식 적용) —
  철회 서식·정정 표지가 통째로 인용(Z90-2)으로 덮이던 문제 해결.
- 검증: V22-23·24 PASS, 정상 긴 인용 대조군 보존, 날짜 라벨 6형 변형 시험 PASS.

### J4. 옵션 계약 및 파생 (`REV22-M04`, `EXT-V22-16`) — 구현·검증 통과
- `structured-assemble.ts` callOption: 한도율·최대금액·지정당사자·미정·최대주주를 옵션 계약 절
  (`classified.call.sectionText`) 안에서만 판정, 문서 전체 폴백 제거, `최대 … 원 (Call Option/콜옵션)` 우선.
- `structured-readers.ts`: `matchCallOptionLimitRate` 에서 인수대가·주선수수료 문맥 제외
  (`인수대가|인수수수료|주선수수료`), `인수금액의 N%`·`배정비율` 패턴 제거.
- 검증: V22-01~04 PASS, 실문서 3건(`20251124000234`·`20251127001280`·`20261207000311`) 및 코호트 callOption 12건에서
  인수대가·과거 인용에서 나온 한도율·최대금액(0.30%·0.15%·0.70%·50%·100%)이 제거됨, 정상 콜옵션(30%·0.5%·정상 최대금액) 보존.
  타 업무 최대금액·타 계약 제3자 이름 삽입 불변성 시험 PASS.

### J5. 철회 상태·사유 (`REV22-M05`) — 구현·검증 통과
- `structured-assemble.ts`: `isWithdrawal`·`withdrawalReason`·`withdrawalTarget` 을 현재 사건 구역
  (`currentDocumentText ?? documentText`)에서만 판정·추출, 표제 검사도 같은 구역 앞 300자.
- `document-attribution.ts`: 철회 서식(`declaredForm === "withdrawal"`)도 `findOwnTitle` 적용.
- 검증: V22-26·27 PASS, 과거 인용의 `철회 사유` 문구가 현재 사건을 철회로 뒤집지 않음, 실제 정상 철회 보존,
  기존 비철회 오염 제거 유지(코호트·골든 withdrawalReason 변화 없음).

### J6. 전환가격·신주 수 적격성 (`REV22-M06`, `EXT-V22-04·13`) — 구현·검증 통과
- `conversion.ts`: 전환·행사·교환가액 후보·평문 폴백·표 셀·미상환 표 경로를 모두 현재 사건 구역
  (`scopeText`/`scopeMainDoc`)으로 좁힘. 같은 구역 평문 가격이 둘 이상 상충하면 null(`conversionUndeterminedConflict`).
  `hasNumberToken` 숫자 토큰 경계로 부분 숫자 일치 차단.
- `structured-readers.ts` `lastConsistentBondRowTerms`: 표 **머리글**에 가격 역할 열·주식수 역할 열
  (`전환가액`·`전환(행사) 가액` 등 / `전환가능주식수`·`전환(행사) 가능주식수` 등)이 있는 표만 후보로 본다.
  역할 열이 없는 재무표·요약표(사채 단어 포함)는 차단. 역할 열 표 안에서는 행 병합으로 열이 밀린 행도
  산술 일치로 판정(한울반도체·애드바이오텍 정상 회귀 보존).
- 검증: V22-04·13·28 PASS, 정상 표·평문 가격 보존, 기존 시험 `repro-corpus`·`parser-root-cause` PASS.

### J7. 상세 회차·합병보정 (`REV22-m01 상향`, `EXT-V22-01·02·09~12·17`) — 구현·검증 통과 (공개 계약 유지 판단 포함)
- `capital-actions.ts`: 합병보정 행에 상세 회차 `roundKey` 보존, 상세 회차 정규식, `Map` 사전 중복 제거 철회
  (후보 전부 반환 — `EXT-V22-09`), 비율 상한 `<1` 제거(단위 확인 후 0~1 계약 유지하며 `1` 허용), 절 종료 경계.
- `dart-client.ts`: 합병보정은 현재 사건 구역(`buildCurrentScopeText` 결과)에서 파싱(`EXT-V22-11`),
  회차 동일성은 상세 회차 키(`detailedRoundKey`)로 비교(상위↔상세 비혼용), 동일 값 중복만 허용·상충 미적용,
  `conversionBasis{termsUndetermined, conflict}`로 미확정 상태 사후 승격 차단(`EXT-V22-10`).
- `structured-context.ts`: 합병보정 절을 현재 사건 구역에서 읽고, `roundKey` 는 내부 식별자로만 쓰고 공개 행
  객체에서는 제거(기존 5필드 공개 계약 유지). `cleanTableRound`·`bondFullNameMatch` 상세 회차 허용.
- `guards.ts`: `isCanonicalIssueRound` 상세 회차(`^\d{1,3}-\d{1,3}회$`) 허용.
- `structured-align.ts`: `normalizeRoundConsistency(structured, scopeText)` — 명칭만 근거면 회차 null,
  회차만 근거면 명칭 null, 둘 다 근거가 있어도 상충이면 둘 다 null(근거 기반, `EXT-V22-17`).
- **공개 `issueRound` 계약 유지 판단**: 승인안의 "상세 회차 구조 보존"은 **합병보정 행 매칭 동일 식별 계약**
  (행 파서·guards·정합·후처리)으로 구현했고, 공개 `structured.issueRound` 문자열은 기존 계약(회차 숫자, 예 `317회`)을
  유지했다. 근거: ① 기존 원장 하류 `parseBondRound("317-1회")` 가 뒤 숫자(`1`)를 회차로 읽어 원장 키가 깨진다,
  ② 기존 골든·`issueRoundLabel` 계약("126-1 = 제126회의 1차분 — 회차는 앞 숫자")이 불변 기대다.
  상세 회차 값은 내부 `detailedRoundKey` 로 끝까지 보존되어 V22-17(상세 317-2 문서→상세 317-2 행만 적용)·V22-18
  (상세 317-1 문서→요약 317 행 미적용)을 통과시킨다. **이 판단은 컨트롤러 확인 대상으로 §8에 분리 기록한다.**
- 검증: V22-01·02·09~12·14~22 PASS, 같은 회차 상충·순서 반전 시험 PASS, 타 사건 합병표 삽입 불변성 PASS, 정상 소규모 주식수 보존.

### J8. 할인율 후보 동등 처리 (`EXT-V22-14·19`) — 구현·검증 통과
- `pricing-discount.ts`: Z08 정정표 미확정 후보의 `signExplicit` 을 `signOf(raw)` 로 채워 Z03/Z02 경로와 부호 계약 동등화.
  `qualifierContextOf` 앞 제목 줄이 인용 구역(Z90-2/U/C)이면 문맥에서 배제, 각주는 같은 `(주N)` 마커 줄·현재 구역만.
- 검증: 정상 0%·`IR-17`·`IR-26`·signed 계약 보존(전체 시험·골든 PASS), 공통 라벨 `-10%` 정정표(Z08) 부호 보존 시험 PASS.

### J9. 시험·증거·보고 정합성 — 구현·검증 통과
- `04-ERRATA-V22-REPORTS.md`: `DOC-01~11` 정정 부록(원본 v2.2 보고서 무수정).
- `01-CONTRACT-COVERAGE-MATRIX.md`: 계약별 구현 대응표(미구현·부분 구현·반증·검증 통과 명시 분리).
- `02-SELF-REVIEW-SAFETY-CLASSIFICATION.md`, `03-TRANSITION-TABLE-v21-v22-v221.md`.
- 컨트롤러 판단 4건(`v6.6 §12 C`) 유지: `invariants` 무변경 / `N01a·N01b·IR-27·V21-12` 설계 전이 수용 /
  CE-14 기대 경로 별도 하네스 / 골든 5필드 미재캡처(신규 3필드도 미재캡처).

---

## 4. 관측 변화 분류 (오확정 / 정상 손실 / 형제 오염 / 미확정 전이 / 검증기·환경)

### 4.1 오확정 제거 (의도 교정)
- 33코호트 19필드: `callOption` 12건(과거 인용·인수대가에서 온 한도율·최대금액 제거, `hasCallOption` 유지),
  `currency`+`exchangeRate` 3문서×2(타 사건 절 USD·환율 제거).
- 33코호트 `issueRound` 1건: `20201014000275` `3회→null` — 같은 사건 구역에 `제1회`·`제3회` 명칭이 함께 있어
  증거 기반 상충 정합(`EXT-V22-17`)으로 둘 다 미확정. **형제 값(오염 교정의 부수 효과)**.
- harness 관측 3행(`X06-REAL`): 위와 같은 callOption·issueRound(및 형제 `treasuryBondAcquisition.issueRound`) 변화, 상태 불변.
- harness CE-V2-04: `observed.issue`·`observed.shares` 추가 관측(상세 회차 합병보정 매칭으로 채워짐), 상태 UNDETERMINED 불변.

### 4.2 정상정보 손실 — **0건**
- 33코호트 핵심 14필드(`state·value·app·B·C·form·issue·ref·ddr·shares·conv·fundingAmount·derivedState·derivedValue`) 변화 0.
- 골든 기대값 63건 PASS. 전체 시험 실패 집합 v2.2와 동일(신규 실패 0).
- (작업 중 발견·수정한 잠정 손실: 다회차 명시 정본·`generalFundingAmount`·`issueRoundLabel`·기준환율 KRW 문서·
  `[기재정정]` 표지·`lastConsistentBondRowTerms` 열 이름 — 모두 최종 판본에서 해소, §6에 경과 기록.)

### 4.3 형제 오염 — 변화 확인·정리
- `20201014000275` `treasuryBondAcquisition.issueRound` `3회→null`(아래 4.1과 동일 정합 규칙, 미확정 전이 방향).

### 4.4 미확정 전이 / 골든 스냅샷(기대 파일 불변)
- 골든 스냅샷 불일치 8필드(재캡처 안 함):
  - v2.2 기존 5필드: `withdrawalReason` 3(하이퍼코퍼레이션 `20260513000874`·다보링크 `20260323001726`·한국금융지주 `20261202000349`) +
    `correctionTableItems` 2(아시아나항공 `20261202000387`·`20261202000394`)
  - v2.2.1 신규 3필드: 하이퍼코퍼레이션 `20260513000874` `recipientDetails`·`recipientTableRejected`·`subscribers`
    — J2 `generalFundingAmount` 의 같은 역할 상충 → null 규칙으로 대상자 표 추출 입력이 바뀌어,
    이름이 `배정주식수 (주)` 인 **오염 대상자 행 1건이 제거**됨(v2.2의 오염 수준, 정상 대상자 아님 — 일반공모 문서).
- V21-12 시험: v2.2 설계 전이 기대(무수정 유지) 그대로 1건 실패(v2.2와 동일).

### 4.5 검증기 / 환경 미실행 — 분리 표기
- `DB 부재 54건`: 로컬 PostgreSQL 부재(`DATABASE_URL` 없음 / ECONNREFUSED)로 **실행되지 못한 실패**다.
  PASS로 처리하지 않으며 v2.2와 완전 동일 집합임을 이름 대조로 확인했다(`logs/full-node-test.log`).
- 하네스 기대 파일 sha256 `418df5a7…0a563` 불변(66/66 무수정), 하네스 도구·기대 무수정.

---

## 5. 전체 시험 실패 내역 (1264 / 1206 pass / 56 fail / 2 skip)

| 구분 | 건수 | 처리 |
|---|---|---|
| 로컬 PostgreSQL 부재(환경 미실행) | 54 | PASS 아님 — 환경 미실행 실패로 분리. v2.2 실패 목록과 차집합 0 |
| `D03 v2.1 구조 교정 [V21-12]` (설계 전이, 기대 무수정) | 1 | v2.2와 동일 |
| `실공시 63건 구조화 값 스냅샷(필드별 해시)` (8필드 의도 변경) | 1 | 재캡처 안 함(§4.4) |
| **합계** | **56** | v2.2와 실패 집합 완전 동일(신규 0·해소 0) |

- 골든 기대값 시험은 PASS(`ok 2`), `dart-golden.test.mjs` PASS.
- 신규 제품 회귀시험 41/41 PASS(별도 실행·기록).

---

## 6. 작업 중 발견·교정 경과(자기 기록)

1. 트랜치 합산 회차 필터를 상세→요약 동일로 재조정, `issueRound` 우선 식별로 ACODE `SEQ_NO` 없는 신고서 대응.
2. 다회차 표지 `모집 또는 매출총액` 이 회차별 금액인 서식(`[제320-1회]`·`각 사채의 금액`)에서, 명시 정본 후보를
   개별 증권 금액까지 잡던 문제 → 개별 증권/트랜치 블록 필터, 다회차는 유일 값만, 단일 증권은 마지막(정정 후).
3. 공개 `issueRound` 상세 표기 변경이 원장 `parseBondRound`·기존 골든 계약과 충돌 → 공개 계약 유지, 내부
   `detailedRoundKey` 로 상세 보존(§8 결정 사항).
4. 통화 선언 없는 문서의 `기준환율` 필드를 결속 실패로 지우던 문제 → 통화 선언이 있을 때만 해제.
5. `[기재정정]` 첫 표제가 인용으로 덮여 철회 서식이 비던 문제 → `findOwnTitle` 전 서식 적용.
6. `lastConsistentBondRowTerms` 역할 열 표에서 쉼표·행 병합(`전환(행사) 가액`, `전환(행사) 가능주식수`, 행 1칸 밀림)
   정상 행이 빠지던 문제 → 역할 머리글 표 한정 + 열 위치/산술 일치 판정.
7. `generalFundingAmount` 상충 규칙으로 하이퍼코퍼레이션 오염 대상자 행 1건 제거(§4.4).
8. 공개 `mergerAdjustment.rows` 에 내부 `roundKey` 가 노출돼 스냅샷이 흔들리던 것 → 공개 행에서 제거.

---

## 7. 불변 확인 (최종 해시)

| 원본 | 확인값 |
|---|---|
| v2.2 dist (기준 판본) | `5f3cee52df9f7608811230f36943d36af8ba41b1128847b540b4e70f9b5d3ff3` |
| v2.1 dist | `f7bb25f679de2619a617f8cd1e7708971da9b383c968d4d252471d5fbf727904` |
| harness-v41 기대 파일 `EXPECTATIONS.v41.json` | `418df5a7cc46641cb1fe9159739d33aae308080d822cf0806554ae2f6cf0a563` |
| 원본 저장소 `/workspace/dart` | HEAD `2d06f5234018261301610ca72474a69fda299223` (추적 파일 변경 0; 미추적 `BLOCKED.md`·`reports/` 는 작업 전부터 존재) |
| 본 산출물 dist | `822f2757d088bfb2b322983ce3d415e800912b337243c4cc97a93790c54c7621` |

---

## 8. 남은 확인·판단 사항 (컨트롤러/독립 재검수 대상)

1. **공개 `issueRound` 계약 유지**(§J7): 상세 회차는 `detailedRoundKey` 내부 식별로 보존했고 공개
   `issueRound` 는 `317회` 형식을 유지했다. 독립 재검수가 "공개 필드까지 상세 표기"를 기대한다면 별도 승인 후 조정이 필요하다
   (원장 `parseBondRound`·골든 계약과 동시 변경이 필요).
2. **V22-17·18 재구성 기대의 `issueRound`**: 위 판단에 맞춰 `317회`(기존 계약값)로 적었다. 독립 검수 원문 보고는
   v2.2 결과를 `issueRound 317회 축약`(V22-18)으로 적었고 v2.2.1 기대 서술은 따로 없었다.
3. **한국금융지주·아시아나 문서의 스냅샷**: v2.2부터의 기존 5필드 변경(재캡처 금지) 그대로다.
4. **하네스 x06-regression 3 FAIL·adv34 2 FAIL·indrev28 1 FAIL·ce01-15 3 CF·1 UND**: v2.2와 동일 상태(기대 파일 불변, 상태 전이 0).
5. **DB 부재 54건**: 환경 미실행 실패 — 별도 DB 환경에서 재실행해야 검증된다.

---

## 9. 산출물 목록

| 파일 | 내용 |
|---|---|
| `00-D03-V221-IMPL-REPORT.md` | 본 보고서 |
| `01-CONTRACT-COVERAGE-MATRIX.md` | 승인 계약(J1~J9·EXT-V22-01~20·REV22)별 구현 대응표 |
| `02-SELF-REVIEW-SAFETY-CLASSIFICATION.md` | 자체 검수·안전 분류 |
| `03-TRANSITION-TABLE-v21-v22-v221.md` | v2.1/v2.2/v2.2.1 전이표 |
| `04-ERRATA-V22-REPORTS.md` | DOC-01~12 정정 부록(v2.2 보고서 무수정) |
| `changed-files.txt` | 변경 12파일 + 신규 시험 1 |
| `diffs/v22-to-v221.diff`, `diffs/v21-to-v221.diff`, `diffs/v22-to-v221-test.diff` | 소스·시험 diff |
| `patched/src`, `patched/test` | v2.2.1 소스·시험(빌드 산출물 제외) |
| `tests/adv30-reconstructed/`, `tests/cohort33/`, `tests/README.md` | 재구성 적대 30건·33코호트·실행 안내 |
| `results/` | dist sha, 적대 30건 결과 3판본, harness 116행, 양성 대조군, CE-14 행렬, 33코호트 |
| `logs/` | tsc·build·전체 node --test·골든 코퍼스·신규 제품 시험·harness·probe·코호트 |
| `MANIFEST.md` | 산출물 전체 SHA256 |
