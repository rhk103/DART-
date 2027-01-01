# 01. K1~K5 수용 기준 전건 커버리지·입증 결과

- 작성: 2026-12-26 · D-03 v2.2.2 격리 보완 구현
- 기준: 외부 독립 기술감사 `v7.0` §16 **K1~K5** 승인안 + `v7.1` §15 **EXT-V221-07~16** 통합 기준
- 판본: v2.2.1 `dist` sha256 `822f2757…c7621` → **v2.2.2 `dist` sha256 `c9a3fc818f4e6b43385a239fa4831b810a7faba8412c4cecf91ad83ec0bd27c5`**
- 상태 범례: **입증**(결함·근거를 코드·실측으로 확인) · **반증**(주장과 달리 결함 없음/이미 해소) · **수정**(제품 코드 변경) ·
  **검증**(신규 시험·대조군으로 확인) · **기록**(제품 변경 없이 계약·관찰 기록)

## 0. 한눈에 — 항목별 상태

| 항목 | 요지 | 판정 | 수정 파일 | 검증 케이스 |
|---|---|---|---|---|
| REV221-M01 | K1 통화·환율·금액 귀속 | 입증·수정·검증 | `funding.ts`, `structured-align.ts` | V222-01~18 · 제품시험 K1 14건 · IND-01~04 · IND-09 |
| REV221-M02 | K2 철회 서식 정상 사유 보존 | 입증·수정·검증 | `document-attribution.ts` | V222-19~24 · 제품시험 K2 4건 · IND-20~22 |
| REV221-m01 | K3 대상자 역할 적격성 | 입증·수정·검증 | `structured-readers.ts` | V222-25~28 · 제품시험 K3 4건 · IND-36·37 |
| REV221-m02 | K4 기존 구조 교정 추가 입증·반증 | 항목별 혼재(아래 §4) | `structured-readers.ts`·`structured-context.ts`·`capital-actions.ts`·`dart-client.ts`·`conversion.ts` | V222-29~42 · 제품시험 K4 13건 · IND-24·27~33·38 |
| EXT-V221-01 | `section.includes(formatted)` 부분 숫자 일치 | 입증·수정·검증 | `funding.ts` | V222-09 · 제품시험 |
| EXT-V221-02 | 선언·환율·금액 결합 적격성(절·역할·앵커) | 입증·수정·검증 | `funding.ts` | V222-04·08·10~12·14~15·17~18 · 제품시험 |
| EXT-V221-03 | `lastConsistentBondRowTerms` 표 경계·누락·병합·다수 쌍 | 입증·수정·검증 | `structured-readers.ts` | V222-29~33 · 제품시험 |
| EXT-V221-04 | `detailedRoundKey` 연도형·상세 후보 상충 | 입증·수정·검증 | `structured-context.ts` | V222-34~36 · 제품시험 |
| EXT-V221-05 | 합병보정 경험 임계값 경합 우회 | 입증·수정·검증 | `capital-actions.ts`·`structured-context.ts`·`dart-client.ts` | V222-37~39 · 제품시험 |
| EXT-V221-06 | 33코호트 `structured` 전체 비교·지문·계수 정정 | 수행 | — (검증 자산) | `results/cohort33-*.jsonl`·`02` 보고서 |
| EXT-V221-07 | IND-20 부분문자열 PASS 결함 | 입증·수정·검증(강화 평가기) | `document-attribution.ts` + 강화 평가기 | IND-20 강화 exactReason/forbid · V222-19 |
| EXT-V221-08 | IND-01 `(원)`+USD 단위 충돌 | 입증(기대 보존) + 신규 대조군 | `funding.ts` | V222-01~03·16 · IND-01 유지 |
| EXT-V221-09 | IND-02/03 다중 변수 → 단일 변수 순서 반전 | 입증·수정·검증 | `funding.ts` | V222-05~07 · IND-02·03 해소 |
| EXT-V221-10 | IND-19 명시 50B vs 한도율 파생 30B | **기록**(계약 확인 필요) | 없음 | V222-R01 관측 |
| EXT-V221-11 | IND-24 전환가 10,000 vs conv=null·issue=10,000 | 입증·수정·검증 | `conversion.ts` | V222-40~42 · IND-24 강화 |
| EXT-V221-12 | IND-21 declaredForm vs isWithdrawal | 입증·기록(별도 호출 분리) | `document-attribution.ts` (K2 계열) | V222-23 · IND-21 강화 |
| EXT-V221-13 | 기존 평가기 구조적 한계 → 강화 평가기 | 수행 | `tests/v222-enhanced-eval/` | v222 exit 0 / v221 exit 1 |
| EXT-V221-14 | IND-34 +10% vs -10%, IND-09 순서 의존 | **기록**(계약 확인 필요) | 없음 | V222-R02·R03 관측 |
| EXT-V221-15 | 51필드 원문 의미 분류 | 수행 | — (`02` 보고서) | 51필드 전건 분류(오염 제거 41·정상 복원 7·미확정 3) |
| EXT-V221-16 | 적대 자산 건수·경로 표기 불일치 | 수행 | `04-ERRATA` | 원본 무수정 확인 495/495·53/53 |

---

## 1. K1 — 통화·환율·금액 귀속 (`REV221-M01` + EXT-V221-01·02·08·09)

### 1.1 무엇이 결함이었나 (입증)
- `CURRENCY_SECTION_BOUNDARY` 는 전체 `$` 앵커에 지배되어 번호 절 대안 `\d+(?:-\d+)?\.\s*[가-힣A-Za-z]` 가 **한 글자 표제**만 매치했고,
  로마 숫자(`Ⅰ. `)·`제N부·장·절` 대안도 한 글자 뒤 공백에서만 성립했다(앵커 교정 대상).
- `fundingInSameSection` 이 `section.includes(formatted)` 로 금액의 존재만 봤다 — `1,260,000,000,000` 안에 `260,000,000,000` 이
  부분 문자열로 포함돼 타 사건 절 USD 와 결합할 수 있었다.
- `currencyDeclaration` 은 구역 **첫 선언 하나**만 보고, `parsedCurrency`·`parsedExchangeRate` 는 선언 절과 다른 절(과거 인용·미상환 표·
  타 사건 절)의 환율에서도 선택될 수 있었다.
- IND-02 실패 재현(v2.2.1): `funding 260B → 392,574,000,000,000 USD/1509.9/foreignAmount 260B`.

### 1.2 수정 (제품 코드)
- `patched/src/dart-bot/parse/structured-fields/funding.ts`
  - `CURRENCY_SECTION_BOUNDARY`: 각 대안이 스스로 줄 끝을 책임지도록 재작성(번호 절 · 로마 숫자 `Ⅰ~Ⅹ.` · `제N부·편·장·절` · `[ ]`/`【 】` · 사건 표제).
  - 문서 머리(preamble) 구간 = 첫 경계 앞까지. 단, 첫 줄이 **문서 표제**(`주요사항보고서(`·`증권신고서(`)라 경계로 잡히면 그 표지 절(첫 번호 절 위)까지를 머리로 본다.
    첫 줄이 타 사건 절 표제(예: `2. 증권예탁증권(DR) 발행 결정`)면 머리는 빈 구간이다.
  - **금액 후보의 실제 원문 위치(origin index)** 보존: `bondFundingOriginIndex`·`prospectusFundingOriginIndex`·`generalFundingOriginIndex`·
    `rightsIssueFundingOriginIndex` / ACODE `DNM_SUM` 은 완전 숫자 토큰 위치(`numberTokenIndex`, 전후 `[\d,]` 금지) 탐색 / 파생값
    (주식수×발행가·차입·정정표 교체)은 위치 없음(−1). `resolveFundingAmounts` 의 후보 우선순위 체인을 그대로 미러해 origin 을 계산한다.
  - 결합 규칙: 현재 사건 구역의 **모든** 명시 통화 선언(`통화단위|통화 : XXX`, `XXX : ...Won|Dollar|Yen|Euro`)을 모아,
    **origin 이 속한 절 ∪ 문서 머리** 선언만 적격. 적격 선언이 1종·비KRW 만 외화 귀속, KRW 면 KRW/null, ≥2종이면 경합→KRW/null,
    적격 선언 0이면 KRW/null(선언이 다른 절에만 있음), 명시 선언 자체가 없는 문서는 기존 계약(통화 KRW·환율 필드 유지).
  - 환율은 선언과 같은 결합 절(선언이 문서 머리면 문서 머리 + origin 절)의 표에서 `기준환율(등)` 라벨 칸 바로 다음 칸의 **완전 숫자**만 읽는다
    (`exchangeRatesInText` — `|` 구분 칸과 `<TE>/<TU>` 비표준 셀 라벨-값 인라인 모두; 문장 속 `…기준환율은…` 언급 제외). 후보 1개만 채택, 여럿이면 환산 금지.
  - 이미 원화 환산된 금액 역할(`원화 환산`·`환산금액` 줄)은 재환산하지 않고, 결합 절의 명시 외화 원금 칸(`외화금액` 등) 중 `원금×환율=환산액` 이 맞는 하나를 `foreignAmount` 로 보존.
  - `section.includes(formatted)` 완전 삭제.
- `patched/src/dart-bot/parse/structured-align.ts` — `alignFundingWithFundsItems` 의 원문 검증(`inDoc`)에
  `외화 원금 × 환율 = 환산 조달금액` 을 근거로 인정(정상 외화 환산을 자금사용 합으로 되돌리지 않음).

### 1.3 검증 (직접 실측)
| 대조 | 결과 |
|---|---|
| IND-02·IND-03 (기존 반례) | v2.2.1 FAIL → **v2.2.2 PASS** (KRW/null/null/260B, span Z90-2) |
| IND-01 (기존 양성 · 기대 무수정) | PASS 유지 — USD/1509.9/foreign 1.5B/funding 2,264,850,000,000 |
| V222-05·06·07 (**단일 변수 순서 반전** A / A→B / B→A) | 세 경우 모두 KRW/null/null/260B (EXT-V221-09) |
| V222-01 명확 USD 양성 · V222-02 명시 KRW · V222-03 (원)+USD+KRW 상충 · V222-04 USD+JPY | 기대대로 (EXT-V221-08·02) |
| V222-08 타 사건 동일 금액 · V222-09 부분 숫자 `1,260,000,000,000` | KRW 유지 (EXT-V221-01) |
| V222-10 타 절 JPY 환율 · V222-11 타 절 USD 다른 환율 · V222-12 같은 절 두 환율 · V222-13 통화만 · V222-14 환율만 · V222-15 선언·환율 순서 반전 · V222-16 원금+환산액 동시 · V222-17 DR 첫 줄 · V222-18 복수 외화 | 전건 PASS |
| 기존 제품 시험 `exchange-rate-cell-b`(7)·`d03-v221-structural-correction`(41) | 48/48 PASS |
| 33코호트 | `structured` 0필드 변화 (v2.2.1 결론 유지) |

---

## 2. K2 — 철회 서식 정상 사유 보존 (`REV221-M02` + EXT-V221-07·12)

### 2.1 무엇이 결함이었나 (입증)
- `declaredForm="withdrawal"` → `shareForm=false`·`debtFormDeclared=false` → `hostEventType="unknown"`, `hostSectionLabel` 이 항상 null.
- `hostShareCurrent=true`(ownTitle 의 `유상증자 결정` 매치)라 공유 관련 표제만 종료 근거였다.
- 피인용 과거 공시(`'주요사항보고서(전환사채 발행 결정)' (2023.05.08)`)가 철회 사유 절보다 앞서면 인용 스팬(Z90-2)이
  `3. 철회 사유` 까지 덮어 현재 사유가 소실됐다(v2.2.1 IND-20 `withdrawalReason=null`).

### 2.2 수정 (제품 코드) — `patched/src/dart-bot/parse/document-attribution.ts`
- **철회 서식 vs 철회 대상 사건 구분**: `withdrawalForm = declaredForm === "withdrawal"`.
  철회 대상 금융사건 유형은 문서 표제/머리 표제에서 파생(유상증자·무상·유무상·신주발행·지분증권 → `share`; 전환사채·신주인수권부·교환·채무증권·사채 → `bond`) → `hostEventType`.
  사건 유형 파생 실패 시에만 `unknown`(그 상태에서는 번호 절만으로 인용을 종료하지 않는다).
- `WITHDRAWAL_SECTION_RE`(`철회|취소` + `사유·내용·일자·대상·목적·방법·절차·사항·에 관한 사항`)를 철회 서식의 호스트 정형 절로 인정.
- `findCitationSpanEnd`: 철회 서식(대상 사건 유형 확인)에서 피인용 표제가 **철회 문서가 아닐 때**, 호스트 정형 번호 절 표제(특히 `3. 철회 사유`)를 만나면
  인용을 그 앞에서 종료(R3 직접 경계). 같은 표제가 이미 인용 내부에 나왔으면(`seenNumberedLabels`) 피인용 내부 절로 보고 복귀 근거에서 제외.
- 피인용 표제 자체가 **철회 문서**이면(`citedIsWithdrawal`) 그 안의 `3. 철회 사유`·번호 절은 피인용 문서의 내부 절 — 복귀 근거로 쓰지 않는다
  (현재 사건 복귀는 서술 문단·새 표제·경계에서만).
- `findZ90UReturnLine`·`hostSectionLabel` 에 `withdrawalForm` 전달 — Z90-U 복귀 판정에서도 `citedNumberedLabels` 로 피인용 내부 동일 표제를 제외한다.
- `isWithdrawal`·`withdrawalReason`·`withdrawalTarget` 은 모두 같은 `currentDocumentText ?? documentText` 에서만 만든다(전문 폴백 없음 — v2.2.1 유지, 변경 없음).
- `withdrawalReason` 선두 구두점(`": "`) 정리는 하지 않았다 — 골든 스냅샷 해시(현재 동일 필드)를 흔들지 않기 위해 강화 평가기가 정규화해 전체 비교한다(§EXT-07).

### 2.3 검증
| 대조 | 결과 |
|---|---|
| IND-20 (강화: exactReason 전체 문자열 + 금지 6문자열) | PASS — 정규화 사유 `시장 상황 악화로 인한 발행 취소`, 금지(과거 사유·1,000,000·900·신주의 종류와 수·발행가액·주식수) 0건 |
| IND-21 (EXT-V221-12) | PASS 유지 — `isWithdrawal=false`·`withdrawalReason=null`·`spanZones=["Z90-2"]`·`state="undetermined"` |
| IND-22 | PASS 유지 — 과거 인용뿐인 문서는 사유 null |
| V222-19·20·21·22 (현재만·피인용 철회 내부 동일 표제·현재+과거 공존·현재 없음) | 전건 PASS |
| V222-23 (EXT-V221-12: 선언 서식 withdrawal vs 최종 false) | PASS — `semForm="withdrawal"`, `isWithdrawal=false`, `singleParseAttributionExposed=false` |
| V222-24 (비철회 문서가 과거 철회 인용) | PASS — isWithdrawal false |
| 기존 철회 시험(`withdrawal-boilerplate-and-balance-regression` 등) | PASS (전체 시험 실패 집합 변화 0) |

**EXT-V221-12 기록**: `declaredForm="withdrawal"` 은 `analyzeDocumentSemantics(text)` 의 **별도 호출** 결과이고,
`parseReportDocumentHtml(text).structured` 에는 attribution 이 노출되지 않는다(`singleParseAttributionExposed=false` 실측 — V222-23·IND-21 `record`).
따라서 "동일 단일 파싱 내부의 `form=withdrawal` vs `isWithdrawal=false` 충돌"은 이 공개 API 경계에서 **확정할 수 없다** — 별도 호출 두 결과의 의미 차이로 기록한다.

---

## 3. K3 — 일반공모·배정 대상자 역할 적격성 (`REV221-m01`)

### 3.1 무엇이 결함이었나 (입증)
- `extractTargetRecipients` 의 이름 칸에 들어온 `배정주식수 (주)`(정정표·반복 머리글 라벨)가 `isRecipientHeaderLabel` 에 걸리지 않아 recipients 이름으로 남았다(IND-36 FAIL, v2.2·v2.2.1 공통).
- 단일 대상자 폴백·`subscribers` 폴백에도 적격성 검사가 없었다.

### 3.2 수정 — `patched/src/dart-bot/parse/structured-readers.ts`
- **특정 문구 블랙리스트 금지**: 일반 역할 라벨 판정 `isRecipientRoleLabel(value, headerCells)` 신설 —
  ① 같은 표 머리글 행의 칸(반복 머리글 포함), ② 역할 어휘(수량·주식수·금액·납입(예정)금액·발행가액·사유·일자·예정일·납입일·청약일·대상자·관계·선정경위·비고·구분·합계 등 + 선택적 괄호 단위) 로 끝나는 칸.
  법인·자연인 이름(`㈜…`, `…(주)`, `가상투자조합`)은 이 어휘로 끝나지 않는다.
- 데이터 행 처리: 머리글 칸·역할 라벨이면 **그 행만** 건너뛴다(표 전체 거부 아님 — 혼합 표의 정상 행 보존). 자격 괄호 제거 뒤 이름도 재검사.
- 단일 대상자 폴백(`tableValueAfterLabel`)과 `subscribers` 폴백에도 `isRecipientRoleLabel` 적용.
- `isRecipientHeaderLabel` 이 역할 라벨을 포함하게 되어 `recipientTableMismatch` 의 최종 방어도 강화.
- `defaultAmount` 유무와 무관하게 머리글 라벨은 이름으로 승격되지 않는다(V222-28).

### 3.3 검증
| 대조 | 결과 |
|---|---|
| IND-36 (합성 일반공모 정정표) | v2.2.1 FAIL → **v2.2.2 PASS** — recipients `[]`, `recipientTableRejected=false`, funding 50B·shares 10,000,000·issue 5,000 유지 |
| IND-37 (실문서 골든 픽스처 20260513000874) | PASS 유지 — `recipientsExact=[]`, `recipientTableRejected=false`, funding 20,443,500,000·shares 7,700,000·issue 2,655 보존 |
| V222-25 혼합 표(정상 `가상투자조합` + 오염 `배정주식수 (주)`) | PASS — 정확히 `["가상투자조합"]` (전체 삭제 아님) |
| V222-26 반복 머리글·역할 라벨 행 | PASS — `["가상투자조합","나상투자조합"]` |
| V222-27 단일 대상자 폴백 · V222-28 defaultAmount 없음 | PASS — 이름 승격 0 |
| 양성 8문서 10행 (v41 양성 대조군) | `realPass: true`, 변형 11/11 FAIL (`results/v41-positive-controls.json`) — 정상 대상자 손실 0(법인형·자연인형·조합형) |
| 33코호트 | 0필드 변화 |

---

## 4. K4 — 기존 구조 교정의 추가 표적 입증·반증 (EXT-V221-03~05·11)

원칙: **입증되지 않은 사항은 변경하지 않았다.** 아래 4개 항목은 모두 합성 반례로 실제 오염·손실을 먼저 입증한 뒤 최소 충분 변경했다.

### 4.1 `lastConsistentBondRowTerms` (EXT-V221-03) — **입증·수정**
| 가설 | v2.2.1 실측(입증) | v2.2.2 |
|---|---|---|
| 역할 머리글 + 가격/주식수 셀 `-` + 기타 열 `10,000 × 1,000,000` | `shares=1,000,000` 자동 확정(오염) | `shares=null` (V222-29) |
| 가격 셀 숫자·주식수 셀 `-` + 다른 열 `999,999` | `shares=999,999` (근사 산술 일치) | `null` (V222-30) |
| 물리적 `</TABLE>` 넘어 자격 상속(뒤 표에 역할 머리글 없음) | 뒤 표의 숫자 쌍을 채택 | 표마다 상태 초기화 — 앞 표 정상값만 (V222-31) |
| 실제 `rowspan` 병합으로 밀린 행(칸 수 < 머리글) | 정상값 보존 | **정상값 보존 유지** (V222-32) |
| 병합/밀린 행에 산술 일치 쌍 2개 이상(순서 반전) | 마지막 쌍 임의 채택(`5,000,000`/`1,000,000` 순서 의존) | 경합 → 채택 안 함, 순서 무관 (V222-33) |
- 수정: `xml.split(/<\/TABLE>/i)` 로 물리 표별 처리(상태 초기화), 역할 열 칸이 비거나 비숫자인 행은 **단순 누락**으로 보고 산술 폴백 금지,
  폴백은 실제 병합으로 밀린 행(`compact.length < headerLen` 또는 행에 `rowspan/colspan` 속성)만, 그 행에서 일치 쌍이 **유일**할 때만 채택.
- 정상 표(애드바이오텍·한울반도체 등 v2.2.1 정상 보존 사례)는 전체 시험·repro-corpus PASS 유지(실패 집합 변화 0).

### 4.2 `detailedRoundKey` (EXT-V221-04) — **입증·수정**
| 가설 | v2.2.1 실측 | v2.2.2 |
|---|---|---|
| 연도형 `2026-1-1` → `1-1` 부분 매칭 → 별도 `제1-1회` 합병 행 오적용 | `postMerger.priceAfter=20,001`, `conv=20,001` (오염) | 적용 없음, `conv=10,000` (V222-34) |
| 요약 회차 같은 상세 후보 상충(317-1 vs 317-2) | 최초 후보 `317-1` 자동 확정 → `conv=20,001` | `null` — 적용 없음 (V222-35) |
| 상세 후보 상충(317-1 vs 318-1)·공개 요약 317 | 최초 후보 채택 | 요약 회차(317)와 상위 관계가 맞는 후보 1개만 채택 → `conv=20,001` (V222-36) |
| 기존 IND-27~33·38 | PASS 유지 | PASS 유지 |
- 수정: 회차 토큰을 **한 단위**로 판독(`(?<![0-9-])(\d{1,3})\s*-\s*(\d{1,3})(?![0-9-])`), 후보들의 서로 다른 상세 키를 모아 1개면 채택,
  ≥2개면 해석된 공개 요약 회차와 상위 관계가 맞는 후보가 **정확히 1개**일 때만 채택, 그 밖은 null.
- 공개 `issueRound` 요약 계약(`317회`)은 변경하지 않았다.

### 4.3 합병보정 경험 임계값 (EXT-V221-05) — **입증·수정**
| 가설 | v2.2.1 실측 | v2.2.2 |
|---|---|---|
| 같은 회차 가격 `90원`(범위 밖) vs `200원`(범위 내) — 순서 양방향 | 90원 후보를 `continue` 로 버려 200원 단독 확정 → `conv=200`, `postMerger.priceAfter=200` | 경합 2 후보 → 적용 없음, `conv=10,000` (V222-37·38) |
| 90원 단독 | 적용 안 함 | 적용 안 함 — 유지 (V222-39) |
| 주식수 0 vs 정상 2,000,000 | 정상만 남아 적용 | 경합 → 적용 없음 |
- 수정: `parseMergerAdjustmentRows` 는 형태만 보고 **후보를 버리지 않고** 모두 수집, 범위 가드는 `isPlausibleMergerRow` 로 분리해
  충돌 판정(distinctRows) 이후 **채택 단일 후보**에만 적용. 공개 `mergerAdjustment.rows`(structured-context)와 원장 리플레이(capital-actions)는 기존처럼 가드를 통과한 행만 노출.

### 4.4 IND-24 (`EXT-V221-11`) — **입증·수정(전환가) · issuePrice 파생은 계약 유지(기록)**
- 관측(v2.2.1): `conv=null, issue=10,000, shares=1,000,000, funding=10,000,000,000`, 원문 `전환가액(원)=10,000`.
- **최초 선택 경로 판정**:
  1. `conversionPrice=null` — 표가 `회차 | 전환가액(원) | 전환가능주식수(주)` 헤더 + 데이터 행의 **열형 표**인데,
     `readConversionTerms` 는 라벨-값이 같은 행에 있는 표(`tableCells`)·`numericTableValue`·평문만 읽어 열형 표를 읽지 못했다 → **정상정보 손실**.
  2. `newShares=1,000,000` — `lastConsistentBondRowTerms` 가 역할 헤더 표에서 `10,000 × 1,000,000 = 10B` 산술 일치로 채움(정상 경로).
  3. `issuePrice=10,000` — `structured-align.ts` `alignIssuePriceWithFunding` 이 `funding ÷ shares = 10,000`(정수·범위내)을 파생하고 원문에 `10,000` 토큰이 있어 설정.
     이 파생 계약은 골든 코퍼스 CB 문서에서도 동일하게 관측된다(예: `20260102000071` conv 10,000 / issue 10,000, `20260108000626` conv 12,180 / issue 12,180; 나머지 다수는 issue null).
     **의미 변경 금지** 원칙에 따라 발행가 파생 계약은 그대로 둔다 — 전환가격 역할이 발행가격으로 "이동"한 것이 아니라 **독립 파생 경로**다.
- 수정(`conversion.ts`): `scopeMainDoc` 표를 표 단위로 읽어 머리글 행에 `전환가액(원)` 역할 칸이 있고 바로 다음 칸이 숫자(라벨-값 행)가 아닌 **열형 표**의 가격 열 값을 후보로 추가.
  합병보정 표(`합병비율`·`조정후 전환가액` 머리글)는 제외(J7/EXT-V22-10 회귀 방지 — v2.2.1 제품 시험 36번 통과 확인).
  주식수 열이 없어도 가격 열은 읽는다(V222-42 — 주식 수 제거 시 가격 불변).
- 검증: V222-40 (`conv=10,000, shares=1,000,000, issue=10,000, funding=10B`) · V222-41(역할 불일치 `평가가액` → conv null) ·
  V222-42(주식수 열 제거 → conv 10,000 유지) · IND-24 강화(conv/shares/issue/funding 필수값) PASS · v2.2.1 제품 시험 J7/EXT-V22-10 PASS.

### 4.5 반증(변경하지 않은 것)
- K4 항목 중 v2.2.1 정상 보존 사례(한울반도체 열 이름 읽기·애드바이오텍 정정 전후 행 선택·J7 정합 41건)는 **반증 없음** — 변경하지 않았다.
- IND-24 의 `issuePrice` 파생 경로는 결함이 아니라 계약(§4.4-3) — 변경하지 않았다.
- IND-09·IND-19·IND-34(§5)는 결함이 아니라 업무 계약 확인 항목 — 변경하지 않았다.

---

## 5. K5 — 관측·정정 부록·강화 평가기·회귀·증거 보존 (EXT-V221-06·10·13·14·15·16)

### 5.1 33코호트 전체 `structured` 경로별 비교·지문 (EXT-V221-06)
- v2.2.1 대조(재실행): `results/cohort33-v221-full.jsonl` — `structured` 전체 + `attribution`(spans·form·B·C) + `resolution`.
- v2.2.2: `results/cohort33-v222-full.jsonl` — **0필드 변화**, 두 파일 SHA256 동일(`408fd34a…`). 지문 보존.
- 계수 정정: 19건(문서·항목) = 개별 31필드, 누락 형제 20필드, 표현 차 12 → 최종 **51필드**(`02` §1).
- `20201014000275` 최상위 `issueRound` `3회→null` — 전이표 "변화 0" 문구 충돌 정정(`04` E-02).
- 51필드 원문 분류(EXT-V221-15) → `02-COHORT-51FIELD-GROUND-TRUTH.md`:
  입증된 오염 제거 41 · 입증된 정상 복원 7 · 의미 미확정 3 · 정상 손실 0.
  우선 3문서: `20261102000262` 100.0%·2,700억 ← 표지 `사채 전자등록총액의 100.0%`·`모집총액 270,000,000,000`;
  `20261105000517` 50%·3,900억 ← 재무약정 `자기자본의 50% 이내 유지`; `20261106000434` 100.0%·3,000억 ← 표지 `사채 전자등록총액의 100.0%` — **전부 입증된 오염 제거**.
  `treasuryBondAcquisition.bondName` 복원 7건 — **전부 입증된 정상 복원**(현재 구역 원문에 사채 명칭 실재).

### 5.2 업무 계약 확인 기록 (EXT-V221-10·14) — 제품 변경 없음
| 항목 | 실측(v2.2.2) | 기록 |
|---|---|---|
| IND-19 (EXT-V221-10) | `callOption = {hasCallOption:true, limitRate:"30%", maxAmount:50000000000, designatedParty:null}`, funding 100,000,000,000 | 공개 `maxAmount` 는 원문 **명시 최대금액 500억**을 채택하고, 30%×100B=300억 파생은 명시가 없을 때만 쓰는 기존 계약. 업무상 어느 의미가 "정본"인지(명시 상한 vs 실질 행사 상한)는 계약 확인이 필요 — 의미 변경 금지로 기존 기대 유지(V222-R01 관측: 명시 500억와 한도율 30% 공존). |
| IND-34 (EXT-V221-14) | `state="confirmed", value=10` (정정표 명시 `+10%` 채택), 기준가 1,000·발행가 900(−10% 계산) | 정정사항 표의 **명시 +10%** 가 정본이다(정정 표식 존재). 계산치 −10% 와 부호·값이 상충하지만 원문 명시가 우선 — 기존 기대(10) 유지. V222-R02 관측으로 기록. |
| IND-09 (EXT-V221-14) | 정상 순서(250B→260B): funding 260B / 순서 반전(260B→250B, 권면총액 260B): funding **250B** | 정정 표식 없는 표지 `모집 또는 매출총액` 두 값 중 **마지막 값**을 정본으로 택하는 기존 계약 — 순서 의존이 실측으로 확인됐다(`probe_contracts`). 권면총액 260B 와 불일치해도 표지 마지막 값이 이긴다. 변경 없음 — 기록(V222-R03 관측). |

### 5.3 문서 정정 부록 (EXT-V221-16) → `04-ERRATA-V221-REPORTS.md`
- `adv-cases.mjs` 상단 `36건`·"IND-36 실문서" 표기(실제 38건·실문서는 IND-37), `commands.txt` `37건`·`34/37`, 최종 `35/38`(v2.2.1)·`38/38`(v2.2.2).
- 경로 차이(임시 `/workspace/.tmp/d03_v221_indrev` vs 보존 `downloads/…/tests/indrev-v221-adv/results/`).
- 원본 무수정: v2.2.1 `MANIFEST.md` 495/495 · `FINAL-MANIFEST-V221.md` 53/53 · v2.2 `MANIFEST.md` 27/27 SHA256 일치(`results/immutability-check.json`).

### 5.4 별도 강화 평가기 (EXT-V221-13) → `tests/v222-enhanced-eval/`
- 기존 `indrev-v221-adv` 38건 파일·평가기 무수정 보존(해시 일치), 별도 폴더에 강화 평가기·신규 반례 42건·관측 3건.
- 구현: 필수 필드 존재성(키 누락 vs null) · 자료형 · `postMergerAdjustment` 선택 필드 예외 · 복합 객체 · 빈 기대 무효 · `exactReason` 정규화 전체 문자열 + `forbid*` 동시 · `recipientsExact` 배열 전체 비교 · `executionOk`/`validationOk`/`allPass` 분리와 종료 코드 0/1/2.
- 실행: v2.2.2 **exit 0** (legacy 공식 38/38 · legacy 강화 38/38 · 신규 42/42 · 무효 0 · 관측 3); v2.2.1 음성 대조 **exit 1** (legacy 공식 35/38 · 강화 34/38 · 신규 19/42, fail 23).
- `tests/v222-enhanced-eval/SHA256SUMS.txt`·`README.md`·`commands.txt`·`results/` 동봉.

### 5.5 신규 제품 회귀시험 파일
- `patched/test/d03-v222-structural-correction.test.ts` — 37/37 PASS (기존 `test/*.test.mjs` 204파일과 v2.2.1 제품 시험 41건 파일 무수정).
- 기존 v2.2.1 제품 시험 41건: v2.2.2 빌드에서 **41/41 PASS** 유지.

### 5.6 전체 비교 실행 결과 (최종 dist `c9a3fc81…`)
| 시험 | 결과 |
|---|---|
| `tsc --noEmit` / `node build.mjs` | exit 0 / exit 0 |
| 전체 `node --test test/*.test.mjs` | 1264 tests · 1206 pass · **56 fail** · 2 skip — 실패 이름 집합 v2.2.1 과 차집합 0 (DB 부재 54 · V21-12 1 · 골든 스냅샷 8필드 1) |
| `d03-v221-structural-correction.test.ts` | 41/41 |
| `d03-v222-structural-correction.test.ts` | 37/37 |
| 독립 적대 38건(원본 평가기) | **38/38** (v2.2.1 35/38) |
| 강화 평가기(v222) / 음성(v221) | exit 0 (allPass) / exit 1 |
| 재구성 적대 30건 | 30/30 |
| harness-v41 | 116행 · evidenceValid true · v2.2.1 과 행 단위 0차이 |
| 양성 대조군(8문서 10행 + 변형 11) | realPass true · 변형 11/11 FAIL |
| CE-14 대조 행렬(6종) | 6/6 · invarianceHolds true (v2.2.1 동일) |
| 골든 63건(기대값) / `dart-golden` | PASS / PASS — 스냅샷 불일치 8필드 동일(재캡처 없음) |
| 33코호트 전체 `structured` | v2.2.1 대비 **0필드 변화** (파일 SHA256 동일) |

---

## 6. v2.2.2 에서 내린 판단(컨트롤러 확인 후보)

1. **`detailedRoundKey` 상충 해소 규칙**: 상세 후보가 갈리면 "요약 회차와 상위 관계가 맞는 후보 1개"만 채택한다(V222-36). 요약 회차 자체가 없거나 둘 다 맞으면 null.
2. **열형 전환가액 표 판독 허용 범위**: `전환가액(원)` 머리글 칸이 있으면 주식수 열이 없어도 가격 열을 읽고(V222-42), 합병보정 표(`합병비율`·`조정후`)는 제외.
3. **`lastConsistentBondRowTerms` 산술 폴백 조건**: 실제 병합으로 밀린 행(`칸 수 < 머리글` 또는 `rowspan/colspan`)만, 그 행 일치 쌍이 유일할 때만.
4. **`withdrawalReason` 선두 구두점 유지**: 추출값에 `": "` 를 남기고 정규화는 강화 평가기에서만 — 골든 해시 불변을 위한 선택.
5. **IND-19·IND-34·IND-09**: 제품 변경 없음(업무 계약 확인 기록만).
6. **`treasuryBondAcquisition` 유령 객체**(11문서 취득 절 없음)와 `20201014000275` 상위 회차 — v2.2.2 범위 외, 변경 없이 `02` §5 에 후속 과제로 기록.
