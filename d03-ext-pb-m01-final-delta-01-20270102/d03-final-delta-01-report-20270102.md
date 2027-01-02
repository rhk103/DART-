# D-03 FINAL-DELTA-01 — EXT-PC-M01 · EXT-PC-M02 · EXT-PC-M03 · EXT-PC-N01 표적 보완 보고서

- 작업일: 2027-01-02 (KST)
- 승인: `[#187550]` ① `D-03 v8.70` 잔여 표적 보완 4건 (`EXT-PC-M01`·`EXT-PC-M02`·`EXT-PC-M03`·`EXT-PC-N01`)
- 감사 원문: `/workspace/downloads/d03-v870-parser-c1c4-audit-reply-20270102.txt` (§6.3, §7, §8.2~§8.3, §9.2)
- 작업장(격리 복제본): `/workspace/.tmp/d03-final-delta-01-20270102/repo`
- 기준선(무수정): `/workspace/.tmp/d03-pb-m01-20270102/repo` (API dist manifest `5e260840d7084e5ffc21a149e539bfe38fce321f9ce50681390a8070922d7ea2`, 198파일)
- 경계: 운영 `dart2`·운영 DB·텔레그램 실발송·`rhk103/dart`·`rhk103/DART-`·`/workspace/dart` 접촉 0회. 시험 중 외부 네트워크 요청 0회. 기준선 저장소는 읽기만 했고 dist manifest 가 `5e260840…` 그대로임을 재확인했다. 하드코딩(회사명·접수번호·금액 예외) 0건.

---

## 1. 결과 요약

| 항목 | 결과 |
|---|---|
| `EXT-PC-M01` | **PASS** — 한솔아이원스 `20261210000176` `issuePrice` `9,120 → 6,720`, `6,579,000 × 6,720 = 44,210,880,000` 정확 일치 |
| `EXT-PC-M02` | **PASS** — 최저가 문맥 배제·현재 회차 선택·산정가 단독 배제·충돌 보류 반례 4종 수정 전 재현 → 수정 후 PASS |
| `EXT-PC-M03` | **PASS** — 다른 회차·다른 주식 종류 공란은 정상 신주수 보존, 현재 회차 공란은 ACODE·폴백 재승격 0 |
| `EXT-PC-N01` | **PASS** — 미종료 이전 행 셀이 뒤쪽 정정 후 금액을 오염하지 않음(운영자금 20,000,000 보존), 비정상 span 식별 유지 |
| 신규 회귀시험 | `d03-parser-c1c4-final-delta.test.mjs` **15/15** (수정 전 기준선에서 반례 재현 확인) |
| 기존 스위트 | `d03-ext-pb-m01-fail-closed` **7/7** · `d03-pcs-tg02-allowlist-guard` **16/16** · `d03-parser-c1c3-regression` **18/18** (한솔 `issuePrice` 단정 강화) · API 표적 **319/319 rc0** · `R17-G` 27파일 **417/417 rc0** |
| golden63 | 61/63 무변화, 2문서 변동은 C1~C3 기존 개선분 그대로(신규 변동 0; 직전 C1C3 산출 해시와 63/63 동일) |
| 990건 오프라인 재파싱 diff | 예외 0 · `fetchBlocked 0` · 변동 **1건뿐**(`20261210000176` `issuePrice` `9120 → 6720`, 의도한 교정) |
| 타입 검사 | `tsc` libs / API / Admin 모두 `rc 0` |
| API 클린 빌드 | 198파일 manifest SHA-256 `1737ec53efc12adc26eafeff283a49ce532b05db121a5cb545e328a958f2d338` |
| 민감정보 스캔 | `PASS_0_HITS` |

변경 파일(7개, 소스 5 + 시험 2):

| 파일 | 변경 |
|---|---|
| `artifacts/api-server/src/dart-bot/parse/financial-fact-identity.ts` | +70 `resolveConfirmedIssuePrice` 신설 |
| `artifacts/api-server/src/dart-bot/parse/structured-assemble.ts` | +48 −2 확정 물리 셀 정정 후 발행가 통합·충돌/공란 보류 |
| `artifacts/api-server/src/dart-bot/parse/structured-fields/issuance.ts` | +18 −7 `rightsIssuePrice` 확정 물리 셀 우선, held 시 null |
| `artifacts/api-server/src/dart-bot/parse/structured-fields/conversion.ts` | +110 −23 전환가액 후보 문맥/회차/충돌, AFTER_MISSING 가드 범위 |
| `artifacts/api-server/src/dart-bot/parse/tables.ts` | +3 −1 미종료 셀 종료 경계 |
| `artifacts/api-server/test/d03-parser-c1c3-regression.test.mjs` | +2 한솔 `issuePrice`·산술 단정 강화 |
| `artifacts/api-server/test/d03-parser-c1c4-final-delta.test.mjs` | +269 신규 회귀시험 15건 |

소스 합계: 5파일 **+249 −33**. 패치: `/workspace/downloads/d03-final-delta-01-patch-20270102.diff`

---

## 2. EXT-PC-M01 (§7) — 중첩 하위표 정정 후 예정발행가 채택

### 수정 전 결함(반례 재현)
- 기준선 `5e260840` 파서로 `20261210000176`(한솔아이원스)을 파싱하면:
  - `issuePrice = 9,120`(정정 전), `newShares = 6,579,000`, `fundingAmount = 44,210,880,000`.
  - `9,120 × 6,579,000 = 59,976,480,000 ≠ 44,210,880,000` — 금융 MAJOR 모순.
- 원인: 정정 비교표의 `정정 전`/`정정 후` 칸 안에 예정발행가 하위표가 중첩된 서식이다. 기존 `<TR>…</TR>` 텍스트 행 정규식(`correctedIssuePriceRow`)은 하위표의 첫 `</TR>`에서 행이 끊겨 정정 전 값 `9,120`을 현재 행으로 읽었고, 본문 `6. 신주 발행가액` 표는 `ROWSPAN=4`라 `6,720` 행에 라벨이 같은 행에 없어 누락했다. `collectTablePriceEvidence`도 평탄화된 셀 텍스트(`예정발행가 보통주식 (원) 6,720 …`)를 순수 숫자로 보지 못해 발행가 근거를 못 만들었다. 반면 귀속 계층(tables→financialCells)에는 하위표 값이 `ISSUE_PRICE` `BEFORE 9,120` / `AFTER 6,720` `CONFIRMED` 셀로 이미 보존되어 있었다.

### 수정 메커니즘(구조적·일반 규칙)
1. `financial-fact-identity.ts` — `resolveConfirmedIssuePrice(cells)` 신설.
   - `authority === "CONFIRMED"` · `fieldRole === "ISSUE_PRICE"` · **발행가 역할 라벨**(`발행가`/`모집가액`/`공모가`/`단가`)을 가진 물리 셀만 해소 대상으로 삼는다(주식 종류만 적힌 `보통주식 (원)` 셀은 액면가·반복 라벨 표일 수 있어 제외 → 기존 표·문장 판정에 맡김).
   - 같은 사건 그룹·같은 증권 신원의 `revisionSide === "AFTER"` 수치를 해소한다. 보통주식(또는 주식 종류 미상) AFTER 우선.
   - 정정 후 공란(AFTER_MISSING) 보완 금지, 같은 증권의 AFTER 값 충돌, 복수 사건 그룹 경합, AFTER 수치 부재(정정 전만 존재)는 모두 `held-after-missing`/`held-conflict`로 보류. `beforeValues`(BEFORE 값 목록)도 함께 반환해 상류 텍스트가 정정 전 값을 집었는지 판별한다.
2. `issuance.ts` — 유상증자 문서의 `rightsIssuePrice`는 확정 물리 셀이 `resolved`면 그 값을 쓰고, `held-*`면 null, `absent`(역할 라벨 셀 없음)면 종전 폴백을 그대로 유지한다.
3. `structured-assemble.ts` — 기존 `confirmedPriceCells`의 충돌·공란 보정 금지 블록은 유지하고, 그 위에 `confirmedAfterPrice`를 현재 발행가 정본으로 통합한다.
   - `raw`(상류 추출)가 정정 전 값(`beforeValues`)이면 → AFTER 채택.
   - `raw`가 정정 전도 아니고 AFTER와 다른 값이면 → 보류(null).
   - `tableIssuePrice` resolved·`statedIssuePrice`(현재 문장)와 충돌하면 → 보류(null).
   - `raw`가 null이고 `afterMissing`/AFTER 수치가 있으면 정정 후 물리 셀 기준으로 판정(정정 후 공란만 있는 중첩표는 null).

### 검증(수정 전 → 수정 후)
| 시험 | 수정 전(기준선 `5e260840`) | 수정 후 | 판정 |
|---|---|---|---|
| PC-01 `20261210000176` 한솔아이원스 | `issuePrice 9120`, `9120×6,579,000 ≠ 44,210,880,000` | `issuePrice 6720`, `newShares 6,579,000`, `fundingAmount 44,210,880,000`, `6,579,000 × 6,720 = 44,210,880,000` 정확 일치 | PASS |
| PC-02a 회사명 치환(`한솔→가상`) 실픽스처 | 9120 | 6720 · 6,579,000 · 44,210,880,000 · 산술 일치 | PASS |
| PC-02b 합성(가상아이원스, 다른 숫자: 6,000/5,000, 2,000,000주, 12,000,000,000/10,000,000,000) | 6,000(정정 전) | **5,000**, 2,000,000주, 10,000,000,000, `5,000×2,000,000 = 10,000,000,000` | PASS |
| PC-02c 합성 정정 후 발행가 공란(`-`) | 6,000(정정 전 유지) | `null`(보류) | PASS |
| C2-01 한솔(시험 강화) | — | `issuePrice === 6_720` 및 `issuePrice × newShares === fundingAmount` 단정 추가, 18/18 | PASS |
| C2-02 한울소재과학 `20261210000667` | 818 | 818 정상 유지 | PASS |

- 하드코딩 없음: 회사명·접수번호·금액 분기 없이 authority·fieldRole·revisionSide·역할 라벨·사건 그룹·증권 신원만 사용한다. 조달금액·주식수로 발행가를 생성하는 규칙도 추가하지 않았다.

---

## 3. EXT-PC-M02 (§8.2~§8.3) — 전환가액 후보 문맥·회차 우선순위와 산정가 배제

### 수정 전 결함(반례 재현)
`correctedConversionPriceFromAfter`가 명시 후보를 **역순으로 마지막 1개** 채택하고 앞 문맥 4글자만 `산정`을 검사했으며 회차 구분이 없었다. 또한 `looseValues`/`conversionUndeterminedConflict`의 산정가 배제 정규식이 `match.index`(매치 시작 `전환가액은`) 기준 12글자만 보아 `산정 전환가액은 2,317원`의 앞 문맥 `산정 `을 놓쳤다.

| 시험 | 문서(합성) | 수정 전 | 수정 후 | 판정 |
|---|---|---|---|---|
| PC-03 | `금번 조정 후 전환가액: 2,500원 최저 조정 후 전환가액: 1,866원` | **1,866**(최저가 오채택) | **2,500** | PASS |
| PC-04 (회차1 문서, SEQ_NO=1) | `제1회 조정 후 전환가액: 2,500원 제2회 조정 후 전환가액: 3,000원` | 3,000(마지막 값) | **2,500** | PASS |
| PC-04 (회차2 문서, SEQ_NO=2) | 위와 동일 | 3,000 | **3,000** | PASS |
| PC-04 (현재 회차 11회 문서) | 위와 동일(1·2회 후보만 존재) | 3,000 | **null**(보류) | PASS |
| PC-05 | `산정 전환가액은 2,317원이나 최종 전환가액은 미확정` | **2,317**(자동 확정) | **null** | PASS |
| PC-05b | 정정 후 칸이 `산정 전환가액은 2,317원` 문장뿐 | 2,317 | **null** | PASS |
| PC-05c | 씨유메디칼 픽스처 정정 후 명시값 9,999 vs 조정안내 `priceAdjustment.after 2,500` | 9,999 | **null**(충돌 보류) | PASS |
| C3-01 씨유메디칼 `20261209900431` | 실제 픽스처 | 2,500 / 최저 1,866 | 2,500 / 최저 1,866 유지 | PASS |

### 수정 메커니즘
1. `correctedConversionPriceFromAfter(afterRaw, docRound)` 재작성.
   - 명시 패턴(`조정 후 (전환|행사|교환)가액 : N원`)의 **모든 매치를 수집**(마지막 값 승리 제거).
   - `EXCLUDED_CONVERSION_PRICE_PREFIX`로 역할 문맥(`산정|이론|추정|최저|최대|최고|하한|상한|가정|조정 전|정정 전|변경 전|종전|직전|과거`, 뒤따르는 `조정 후`·`전환가액`·`은/는` 허용)을 매치 앞 24자 접미 검사에서 배제. 매치가 `전환가액은`에서 시작해 앞에 `산정 `만 남는 경우도 잡는다.
   - 매치 앞의 회차 표기(`제1회`·`2회차`)를 읽어 `docRound`와 다른 회차 후보는 제외. 남은 같은 역할의 서로 다른 최종 가액이 2개 이상이면 마지막 값으로 확정하지 않고 null(경합 보류). 남은 후보가 없어도 null.
   - 60자 이하 짧은 정정 후 칸 분기도 같은 수집·문맥·회차·경합 규칙 적용.
2. `looseValues`와 `conversionUndeterminedConflict`의 산정가 배제를 `EXCLUDED_CONVERSION_PRICE_PREFIX` 접미 검사(앞 24자)로 교체 — 실제 매치 시작 위치 기준.
3. `resolvedConversionPrice`: `correctedPrice`(정정 후 명시값)와 `priceAdjustment.after`가 모두 있고 다르면 두 근거를 `excluded` trace로 보존하고 `priceStatus="conflict"`, `conversionPrice=null`.

---

## 4. EXT-PC-M03 (§9.2) — AFTER_MISSING NEW_SHARES 가드 범위

### 수정 전 결함(반례 재현)
`confirmedAfterMissingNewShares`가 문서 전체의 CONFIRMED NEW_SHARES `afterMissing` 셀을 무조건 검사해 다른 회차·다른 주식 종류의 공란 하나가 현재 회차의 정상 신주수 근거를 전부 소거했다. 또 가드가 `primaryConvertibleShares`·`rowTerms`만 막아 두고 `resolvedConvertibleShares` 초입의 ACODE `STK_CNT` 경로는 막지 않아, 현재 회차 공란이어도 ACODE의 정정 전 값을 재승격할 수 있었다.

| 시험 | 문서(합성/실픽스처) | 수정 전 | 수정 후 | 판정 |
|---|---|---|---|---|
| PC-06 다른 회차 | 문서 회차 2회(SEQ_NO=2), 정정표 제1회 `-`·제2회 `250,000`, 조건표 `4,000원·250,000주·총액 1,000,000,000` | `newShares null`(제1회 공란이 전체 차단) | **250,000** · `conversionPrice 4,000` · `fundingAmount 1,000,000,000` · 결정 `resolved`(`row-round-and-price-consistent`) | PASS |
| PC-06b 다른 주식 종류 | 같은 회차, 기타주식 `-`, 보통주식 `250,000` | `newShares null` | **250,000** | PASS |
| PC-07 재승격 차단 | 현재 회차(2회) 정정 후 `-` + `ACODE STK_CNT 100,000` + 본문 폴백 `주식수 100,000` | **100,000** (`resolved`, `acode-stk-cnt`) | **null** (`undetermined`, `after-missing-scoped-guard`, 결정값 null) | PASS |
| C4-01 엑스플러스 `20261230000828`(7회) | 실픽스처 | `newShares null`, AFTER_MISSING 셀 보존 | 동일 유지 | PASS |
| C4-02 제이에스링크 `20261231000476`(14회) | 실픽스처 | `newShares null`, AFTER_MISSING 셀 보존 | 동일 유지 | PASS |
| C4-03 코아스템켐온 `20261208000319`(철회 전체삭제) | 실픽스처 | 조달·전환가·신주수 공란 | 동일 유지 | PASS |

### 수정 메커니즘
1. 가드 입력을 **현재 사건 회차로 한정**한다.
   - CONFIRMED NEW_SHARES 셀 라벨에서 회차 표기(`제N회`/`N회차`)를 읽어 `docRound`와 다른 회차 셀은 가드 대상에서 제외(라벨에 회차 표기가 없는 셀은 종전처럼 문서 전체 범위).
   - 공란 셀이 다른 주식 종류(예: 기타주식)에 속하고, 같은 범위의 확정 정정 후 수치 셀들이 모두 `shareSecurityRelationOf(...) === "DISTINCT"`(예: 보통주식)이면 그 공란은 현재 값을 막지 않는다.
2. `confirmedAfterMissingNewShares = relevantAfterMissingNewShares.length > 0`.
3. `resolvedConvertibleShares` 초입에서 가드가 서면 즉시 null 반환 — ACODE `STK_CNT`·표 행(`rowTerms`)·텍스트 폴백(`primaryConvertibleShares`) 어느 경로로도 정정 전 값을 되살리지 않는다.
4. `conversionSharesDecision`은 가드가 선 경우 `undetermined`(`after-missing-scoped-guard`)로 반환 — assemble의 `blocksRefinement`가 하류 보완을 차단해 최종 `newShares=null` 유지.
5. AFTER_MISSING 증거 보존: PC-06에서 제1회 공란 셀이 `authority: CONFIRMED`, `revisionSide: UNRESOLVED`, `afterMissing: true`, `numericValue: null`로 그대로 남고, 제2회 `AFTER 250,000` 셀도 함께 보존됨을 단정했다. 저장 스키마·병합 형식은 이번 작업에서 변경하지 않았고 API 스위트 319건이 통과했다.

---

## 5. EXT-PC-N01 (§6.3) — 닫히지 않은 이전 표 행의 셀 종료 경계

### 수정 전 결함(반례 재현)
`tables.ts` `parseTableRowsWithOffsets`에서 `<TR>`을 만났는데 앞 행이 안 닫힌 경우 `finishCell(html.length)`로 열린 셀 내용을 **표 끝까지** 잡았다. 그 결과 앞 행의 정정 후 금액 셀이 뒤쪽 정상 행 전체 텍스트와 합쳐져 숫자로 인식되지 않았다.

합성 반례(첫 행 `운영자금 (원)`의 `20,000,000`이 `<TR>` 전에 미종료, 다음 정상 행 `시설자금 (원) 40,000,000`):

| 측정 | 수정 전 | 수정 후 |
|---|---|---|
| `expandTableRows` 첫 행 셀 텍스트 | `20,000,000 시설자금 (원) 40,000,000` (오염) | `20,000,000` (정상) |
| `useOfFundsItems` | `[{"purpose":"시설자금","amount":40000000}]` (운영자금 유실) | `[{"purpose":"시설자금","amount":40000000},{"purpose":"운영자금","amount":20000000}]` |
| `expandTableRowsWithEvidence` | 동일 오염 | `expandTableRows`와 동일한 정상 경계 |

### 수정 메커니즘
- `<TR>` 분기의 `if (inRow)`에서 `finishCell(html.length)` → `finishCell(match.index)`로 변경: 미종료 셀은 새 행 시작 태그 직전에서 끝난다. 표 끝의 정상 미종료 셀 처리(`finishCell(html.length)`)는 그대로 둔다.
- 비정상 span 값 식별은 기존 `spanAnomaly` 메커니즘을 그대로 유지·검증했다(PC-09b: `rowspan="0"`, `colspan="abc"` → `spanAnomaly: true`, 유효 span 안전 기본값 1, 정상 셀은 `false`).

---

## 6. 전체 회귀·정합 게이트

### 6.1 시험 스위트
| 스위트 | 결과 |
|---|---|
| `d03-ext-pb-m01-fail-closed.test.mjs` | **7/7** rc0 |
| `d03-pcs-tg02-allowlist-guard.test.mjs` | **16/16** rc0 |
| `d03-parser-c1c3-regression.test.mjs` | **18/18** rc0 (C2-01에 한솔 `issuePrice 6,720`·산술 일치 단정 추가) |
| `d03-parser-c1c4-final-delta.test.mjs` (신규) | **15/15** rc0 (PC-01~PC-09b) |
| API 표적 스위트 전체 (36파일) | **319/319** rc0 |
| `R17-G` 27파일 | **417/417** rc0 |

시험 실행은 실행마다 일회용 임시 PostgreSQL 클러스터(`closeout-db-guard.mjs`)를 띄우고 시험 후 폐기했으며, 운영 DB·외부 호스트에는 접속하지 않았다.

### 6.2 golden63 (정직 공개)
- 63문서 중 **61문서 무변화**, 2문서·2필드 변동:
  - `20261026800139` 한진 `conversionPrice` ∅ → 16,690 (근거: `⑦ 조정 후 전환가액 : 16,690원(호가단위 절상)`)
  - `20261117900359` 에이팩트 `conversionPrice` ∅ → 4,776 (근거: `3) 조정후 행사가액: 4,776원`)
- 위 2건은 직전 C1~C3 작업에서 이미 공개된 개선분이며, 이번 최종 빌드의 63문서 필드 해시는 직전 C1C3 산출(`after-golden63b.json`)과 **63/63 완전 동일** — 이번 작업으로 인한 신규 golden 변동은 0건이다.

### 6.3 990건 오프라인 재파싱 diff (기준선 `5e260840` vs 최종 빌드)
- 기준선: `disclosures 990, ok 990, failed 0, fetchBlocked 0, chosenZip 144, chosenViewer 846, attachmentOnly 0, shortText 8`
- 최종: `disclosures 990, ok 990, failed 0, fetchBlocked 0, chosenZip 144, chosenViewer 846, attachmentOnly 0, shortText 8`
- 비교: 990행 전수, 예외 0, 누락 0, `rowsAnyFieldChanged = 1`, 필드 변동 `issuePrice: 1`
  - `20261210000176` `issuePrice`: `9120 → 6720` (본 교정의 의도한 변경)
  - `newlyEmptied = 0`, `newlyFilled = 0`, 그 밖의 필드 변동 0 — 의도치 않은 새 회귀 0.

### 6.4 타입 검사·빌드·dist 결속
- `tsc --build`(libs) `rc 0`, `api-server tsc --noEmit` `rc 0`, `dart-admin tsc --noEmit` `rc 0` (로그 0바이트).
- API 클린 빌드: `version=20270102-1739`, `commit=d03-fdelta01`, `buildTime=2027-01-02T17:39:10+09:00`
- 새 API dist manifest: **198파일**, SHA-256 **`1737ec53efc12adc26eafeff283a49ce532b05db121a5cb545e328a958f2d338`**
- 기준선 dist manifest: 198파일, SHA-256 `5e260840d7084e5ffc21a149e539bfe38fce321f9ce50681390a8070922d7ea2` (무수정 확인)

---

## 7. 산출물 (로컬 저장, 게시 보류)

| 파일 | 내용 |
|---|---|
| `/workspace/downloads/d03-final-delta-01-patch-20270102.diff` | 기준선 `5e260840` 트리 → 최종 트리 unified diff (7파일, 751줄) |
| `/workspace/downloads/d03-final-delta-01-report-20270102.md` | 본 보고서 |
| `/workspace/downloads/d03-final-delta-01-result-20270102.json` | 기계 판독용 결과 요약 |
| `/workspace/.tmp/d03-final-delta-01-20270102/data/sensitive-scan.json` | 민감정보 스캔 상세 |
| `/workspace/.tmp/d03-final-delta-01-20270102/data/PASS_0_HITS.txt` | `PASS_0_HITS` |

민감정보 스캔: 산출물 3종(diff·report·result) 전 파일에 대해 봇 토큰·GitHub/OpenAI/Google 키·JWT/Bearer·PEM·이메일·휴대폰·주민번호형·IPv4(루프백 허용)·개인 경로·자격증명 리터럴·자격증명 URL·장문 chat_id 형 패턴 2층 스캔 → 히트 0, **`PASS_0_HITS`**.

---

## 8. 잔여·한계 (정직 명시)
- 본 작업은 로컬 격리 교정·검증이며 운영 배포·게시는 하지 않았다. 운영 반영은 별도 승인 후 진행해야 한다.
- golden63 2건(한진·에이팩트)의 기대 해시를 쓰는 다른 파이프라인이 있다면 직전 C1C3 때와 같이 2건 갱신이 필요하다(이번 작업 신규 변동은 0).
- 990건 표본은 기존 오프라인 표본 `sample-990` 기준이며, 전체 운영 DB 재파싱·반영은 범위 밖(운영 접촉 0)이다.
- `EXT-PC-M03`의 AFTER_MISSING **저장·병합 경로**는 파서 근거 셀 보존과 결정 상태(`undetermined`)·최종 `newShares=null`을 시험으로 확인했고, 저장 스키마 변경은 없다. 별도 DB 저장 왕복 시험은 이번 작업 범위에 포함하지 않았다.
