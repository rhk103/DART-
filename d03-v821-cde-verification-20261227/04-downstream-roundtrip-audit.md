# 04 — EXT-V227-08~09 하류 JSON 왕복 · 기존 오염 객체 · 날짜/요약 검증 보고서

- 작성: 2026-12-27 KST · D-03 v8.21 §17 트랙 E (하류 JSON 왕복 · 기존 오염 객체 · 날짜/요약 검증)
- 승인: `#173058`
- 성격: **격리 하류 감사**. 운영 DB 쓰기·조회 0, 외부 API 0, 실제 발송 0, Gemini 호출 0. 제품·번들·fixture·`/workspace/dart` 무수정.
- 실행 스크립트: `scripts/track_e_downstream_audit.mjs` (`NODE_ENV=production`, 더미 `DATABASE_URL` — pino-pretty 워커 스레드 비활성 목적이며 DB 질의 함수는 호출하지 않음)
- 산출: `04-downstream-roundtrip-audit.json`

## 0. 대상 번들·지문

| 대상 | 경로 | SHA256 |
|---|---|---|
| v227 확정산출 dist | `/workspace/downloads/d03-v227-impl-20261227/dist-v227.mjs` | `aadce063d3ee749f1f69a9421ddd866b78c66a0d504e40849a0c9d30cd1d3608` |
| v227 순수 하류 번들 | `…/tests/bundles/downstream-v227.mjs` | `1e23a6f514a4045a858055d55dcbd0b3825bce98e4f5dcc5736279e331105a3a` |
| v227 저장 계층 번들 | `…/tests/bundles/service-v227.mjs` | `d8b1474db985638dcdd8ead9160d84cb00c1a11b2303ce6a716778d3b832a040` |
| 웹 표시 예정 모델 | `inspector-model.bundle.mjs` (v227 dart-admin `src/lib/inspector-model.ts` + `@/=./src` esbuild) | 실행 JSON `baselines` 기록 |
| v226 기준선 dist | `/workspace/downloads/d03-v226-impl-20261227/dist-v226.mjs` | `249bc7328d75b91c71e9c6a818aa2301be2eda74160a80ec5d9b6b50757bfcb7` |
| 골든 fixture manifest | `/workspace/dart/tests/fixtures/parse/manifest.json` | 실행 JSON `baselines` 기록 |

---

## 1. 한눈 요약

| 감사 ID | 질문 | 실측 결과 |
|---|---|---|
| **EXT-V227-08** | 금액 CONFLICT/HELD(합성 5억)가 저장 예정 객체 → JSON 왕복 → API/웹 표시 예정 객체에서 확정 금액으로 재노출되는가 | **재노출 재현** — 내부 판정 `held`·`CONFLICT`·`keep-identity-hold-amount` → 저장 예정 객체 `recipientDetails[0].investmentAmount=500,000,000`·`fundingAmount=1,000,000,000`·게이트 `applied []`·`invariantIssues 0`. JSON 왕복 후 내부 판정 `null`·심볼 0. API `toPublicExtracted` 예정 객체에 금액 상태 필드 0·`gateIssues` 제거 → 5억 그대로. 웹 `recipientGroupsOf` → amount 500,000,000·total 500,000,000, 보류/충돌 표시 0. 요약은 "10.0억 원 조달"을 확정 표현하고 충돌·보류 미언급 |
| **EXT-V227-08** (기존 오염 병합) | 기존 오염 recipientDetails/subscribers 격리 객체와 v227 교정 출력 병합 시 정상 보존 vs 오염 잔존 | **신규 출력은 정상(7행·3항목·오염0·37/35/29.6/15B), 병합 시 오염 잔존** — 기존 오염 객체(10행·6항목, 오염 3+3)에 증분 병합 → 10행·6항목 유지, 오염 3행·3항목 잔존, 금액도 옛 370/350… 유지. 고립 변형도 각각 3 잔존. `sanitizeRecipients` 단독 0건 제거. 다른 사건 기존 객체 병합 시 옛 사건 recipients/subscribers 유지 + fundingAmount 만 새 사건 값으로 덮임 |
| **EXT-V227-09** | `reportDate` 고정 주입(2026-12-27), 요약 오류/빈 문자열/오류 청크 성공 금지, 오염 이름 양성 대조 | **확인·개선 검증 완료** — 기존 하네스 L49 `reportDate:"2026-12-27"` 고정, 기존 결과 요약 "공시일은 2026년 12월 27일". 실제 manifest `report_date:"2026-05-13"`·원문 `2026년 05월 13일` 주입 시 요약이 "공시일은 2026년 5월 13일, 분류는 기타 공시"로 정상. 요약 실패 3변형(throw→SUMMARY_ERROR·빈 문자열·오류 문자열) 모두 `messageChunks` 길이 1 → naive "청크≥1=성공" 오인(빈 문자열은 `[""]`), strict 판정은 셋 다 실패·정상 대조만 성공. 오염 이름 양성 대조 5샘플 전부 기대대로 검출. 정상정보 존재(7행·3항목·금액·공시일·분류·204.4억) 별도 확인 PASS |

---

## 2. 사례 1 — 금액 CONFLICT/HELD 합성 5억의 JSON 왕복·표시 예정 객체 (`EXT-V227-08`)

합성 문서: `주요사항보고서(유상증자결정)` · 발행가 1,000원 · `모집 총액 : 1,000,000,000` · 대상자 표 `가상투자조합 / 배정주식수 1,000,000 / 납입금액 500,000,000` → 명시 5억 vs 주식수×발행가 10억 충돌. 합성 날짜 `2026-01-01`(합성 사례 전용).

| 단계 | 관측 |
|---|---|
| ① 파싱 직후 내부 판정 | `status held` · row `disposition keep-identity-hold-amount` · `identity VALID` · `amountStatus CONFLICT` · `amountOrigin EXPLICIT` · `reasonCodes [identity-proven, amount-conflict-explicit-vs-derived, identity-kept-amount-held]` · `reconciliation not-computable` |
| ② 저장 예정 객체 (`emptyExtracted` → `applyParsedStructuredToExtracted` → `applyExtractedStoreGuards`) | `recipientDetails[0] = { name:"가상투자조합", investmentAmount:500000000, shares:1000000 }` · `subscribers ["가상투자조합"]` · `fundingAmount 1000000000` · `gateIssues null` · `invariants null` · 저장 게이트 `{ applied: [], clearedRecipients: false, invariantIssues: 0 }` · 객체 심볼 0 · `internalDecisionsOf(객체) null` |
| ③ JSON.stringify → JSON.parse | ②와 동일 값, `internalDecisionsOf null`, 심볼 0 |
| ④ API 응답 예정 객체 (`routes/public.ts` `toPublicExtracted` 규칙: `gateIssues`·`fieldSources` 제거) | `recipientDetails[0].investmentAmount 500000000` 그대로 · `resolveFundingAmount 1000000000` · 금액 상태/보류 필드 0 · `gateIssues` 키 없음 |
| ⑤ 웹 표시 예정 객체 (`dart-admin` `recipientGroupsOf` 실행) | recipients `[{ name:"가상투자조합", amount:500000000 }]` · `total 500000000` · `missing 0` · 보류/충돌 표시 없음 |
| ⑥ 요약·발송 예정 표현 (`buildSummaryForDisclosure` → `messageChunks`) | `"1. 가상회사가 자금조달을 통해 10.0억 원 규모의 자금을 조달합니다. 2. 발행가액은 1,000원 조건입니다. 3. 배정 대상과 납입 일정, 자금 사용 계획을 함께 확인해야 합니다."` 1청크(103자) — 10억 조달을 확정 표현, **충돌·보류 언급 없음**, 투자자별 5억은 요약에 없음 |

**판정:** 내부에서 `CONFLICT/HELD` 로 판정한 5억이 저장 예정 객체 → JSON 왕복 → API 예정 객체 → 웹 표시 예정 객체에서 **확정 금액으로 재노출**된다. 내부 판정은 저장 객체에 심볼/WeakMap 으로 남지 않으며(JSON 왕복 전 이미 `null`), 정적 검색상 `service.ts` 의 `internalDecisions.recipientAllocation` 소비 지점도 0곳(부착만)이다. 저장 게이트·불변식은 이 충돌을 포착하지 못한다(`applied []`·`invariantIssues 0`).

---

## 3. 사례 2 — 기존 오염 객체와 v227 교정 출력 병합 (`EXT-V227-08`·PRF-05)

보존 fixture `20260513000874`(하이퍼코퍼레이션, `증권신고서(지분증권)`) · manifest `report_date 2026-05-13` · zip SHA `58a26fae…7ddc8a90`.

| 객체 | recipientDetails | subscribers | 오염 잔존 | 금액 | 게이트 |
|---|---:|---:|---|---|---|
| v227 신규 출력만(빈 저장 객체) | **7행** (FANATIC×3, 씨사이드×2, 제이케이×2) | **3항목** | **0 + 0** | 37/37/35/29.6/29.6/15/15십억 원 | `applied []` |
| 기존 오염 객체(v226 출력에서 저장 모사) | **10행** | **6항목** | **3행 + 3항목** (`13,335,216주`, `대표이사(대표조합원)`, `(주)제이케이벤처스`) | 370/370/350… (미환산 옛 값) | `applied []` |
| **기존 오염 객체 + v227 교정 출력 증분 병합** (`applyParsedStructuredToExtracted` → `applyExtractedStoreGuards`) | **10행 유지** | **6항목 유지** | **3행 + 3항목 잔존** | 옛 370/370/350… **그대로** | `{ applied: [], clearedRecipients: false, invariantIssues: 0 }` |

고립 변형:

| 변형 | 병합 전 | 병합 후 |
|---|---|---|
| 오염 subscribers 만 있는 기존 객체 + v227 출력 | subscribers 6(오염 3) | recipients 7(v227, 오염 0) · **subscribers 6(오염 3) 유지** — `subscribers` 정책 `only-if-empty-array` 라 새 3항목이 적용되지 않음 |
| 오염 recipientDetails 만 있는 기존 객체 + v227 출력 | 10행(오염 3) | **10행(오염 3) 유지** · subscribers 3(v227) — `recipientDetails` 정책 `composite`: 같은 이름 행에 대표자·최대주주·관계만 보강, 행 교체·제거 없음, 금액도 갱신 없음 |
| `sanitizeRecipients` 단독 적용(오염 객체) | 10행·6항목·오염 3+3 | `cleared false`, 10행·6항목·오염 3+3 **0건 제거**(라벨 패턴에 오염 이름이 걸리지 않음) |

- **다른 사건 혼합 격리**(PRF-06 관련): 스피어 `20260102000446` 기존 객체(recipientDetails `주식회사 백루타` 25,000,000,000 · subscribers 1)에 하이퍼코퍼레이션 v227 출력을 증분 병합 → recipients `주식회사 백루타` 1행 유지(새 사건 대상자 미반영) · subscribers `주식회사 백루타` 유지 · `fundingAmount` 만 20,443,500,000(하이퍼)으로 덮임 — 옛 사건 배열과 새 사건 금액이 섞인다.
- **경로 구분(정적)**: 위 측정은 증분 병합(`applyParsedStructuredToExtracted` = `applyStructuredFields`) 경로다. `refreshStoredDisclosureFromSource` 의 `options.replace` 경로는 `buildReplacedExtracted(stored)` 후 `applyStructuredFields` 를 쓰며 `EXTRACTED_FIELD_POLICY` 상 `subscribers`·`recipientDetails` 의 `onReplace` 는 `"document"` — 저장값에서 물려받지 않고 원문에서 새로 만든다(소스 정적 확인만, 실행 미검증). replace 경로가 실제 오염을 정리하는지 여부는 본 트랙 범위 밖이다.
- **판정:** v227 교정 출력 자체는 정상(7행·3항목·오염 0·금액 환산)이지만, **기존 오염 격리 객체와의 증분 병합 결과는 정상 보존과 오염 잔존이 뒤섞이며 오염 제거 여부를 명시하지 않는다.** 오염 3행·3항목과 옛 미환산 금액이 그대로 남는다.

---

## 4. 사례 3 — `reportDate` 실제 메타데이터 · 요약 실패 · 양성 대조 (`EXT-V227-09`)

### 4.1 공시일 분리

| 항목 | 값 |
|---|---|
| manifest 실제 메타 | `receipt_no 20260513000874` · `report_date 2026-05-13` · `corp_name 하이퍼코퍼레이션` · `title 증권신고서(지분증권)` · `category 기타 공시` |
| 원문 첫 날짜 줄 | `2026년 05월 13일` (manifest 와 일치) |
| 기존 하네스 고정 주입(코드 실측) | `downstream-trace-v227.mjs` — `summary = lib.buildSummaryForDisclosure({ title: spec.title, category: null, corpName: spec.corpName, reportDate: "2026-12-27" }, extracted);` |
| 기존 하네스 결과 요약(동결 결과 파일) | `… 공시일은 2026년 12월 27일 …` · `messageChunkCount 1` · `firstChunkLength 136` |
| **개선(실제 메타 주입) 요약** | `1. 하이퍼코퍼레이션이 증권신고서(지분증권)을 접수했습니다. / 2. 분류는 기타 공시, 공시일은 2026년 5월 13일, 확인된 조달 규모는 204.4억 원입니다. / 3. 세부 조건과 후속 정정 공시 여부를 DART 원문에서 확인해야 합니다.` |
| 실행일 고정 비교 | 같은 객체로 `reportDate:"2026-12-27"` 주입 시 요약에 `공시일은 2026년 12월 27일` 이 나옴 — 요약 날짜는 주입값을 그대로 따른다(실제 공시일 아님) |

### 4.2 요약 실패 3변형 — naive "청크≥1=성공" 오인 vs strict 판정

| 모드 | 요약 값 | `messageChunks` | naive `청크 수 ≥ 1` | strict `success` (사유) |
|---|---|---|---|---|
| throw → `SUMMARY_ERROR:forced summary failure` (v227 하네스 동작 재현) | `"SUMMARY_ERROR:forced summary failure"` | 1청크 | **true (오인)** | **false** (`error-string`) |
| 빈 문자열 | `""` | `[""]` (길이 1) | **true (오인)** | **false** (`empty-string`) |
| 오류 문자열 | `"SUMMARY_ERROR:forced failure"` | 1청크 | **true (오인)** | **false** (`error-string`) |
| 정상 요약(대조) | 3줄 정상 | 1청크 | true | **true** (`ok`) |

- strict 판정식: `typeof summary==='string' && trim.length>0 && !/SUMMARY_ERROR|^ERROR\b|Error:|error:/ && chunks.length>0 && every chunk trim.length>0 && no error pattern`.
- **판정:** v227 하네스의 "청크 수 1 = 요약 성공" 방식은 요약 실패(예외→오류 문자열·빈 문자열·오류 청크)를 모두 성공으로 오인한다. strict 판정은 3변형 모두 거부하고 정상 대조만 수용한다.

### 4.3 오염 이름 양성 대조 (`detectContaminated`)

| 샘플 | 기대 | 검출 |
|---|---|---|
| 양성-1 `13,335,216주` 포함 | true | `[13,335,216주]` PASS |
| 양성-2 `대표이사(대표조합원)` 포함 | true | `[대표이사(대표조합원)]` PASS |
| 양성-3 `(주)제이케이벤처스` 포함 | true | `[(주)제이케이벤처스]` PASS |
| 양성-객체(오염 recipients/subscribers JSON) | true | `[13,335,216주, 대표이사(대표조합원)]` PASS |
| 음성-정상(오염 이름 없음) | false | `[]` PASS |
| 실제 하이퍼 v227 요약 | (음성 기대) | `[]` — 오염 0 |

- 검출기가 양성 샘플을 실제로 잡으므로 실제 요약의 `[]` 는 의미 있는 음성 증거다. 다만 오염 이름 부재만으로 금융정보 정확성을 입증하지 않는다 — 정상정보 존재를 별도로 확인했다.

### 4.4 정상정보 존재 여부 별도 검사 (v227 저장 예정 객체·요약)

| 항목 | 기대 | 관측 | 결과 |
|---|---|---|---|
| recipientDetails | 7행 · 금액 `[37, 37, 35, 29.6, 29.6, 15, 15]`십억 원 | 동일 | PASS |
| 고유 투자자 | FANATIC STRATEGIC HOLDINGS PTE. LTD. · 씨사이드투자조합 · 제이케이(JK)신기술투자조합제12호 | 동일 | PASS |
| subscribers | 3항목(위 3개) | 동일 | PASS |
| fundingAmount | 20,443,500,000 | 동일 | PASS |
| 요약 포함 | 회사명·제목·분류(기타 공시)·공시일(2026년 5월 13일)·조달 규모(204.4억 원) | 전부 포함 | PASS |

---

## 5. 미확인·경계·한계

1. API 응답 예정 객체는 `routes/public.ts` `toPublicExtracted` 원문 규칙을 재현한 것이고 실제 HTTP 응답·실 DB row JSONB 수신이 아니다. 웹 표시 예정 객체는 v227 `dart-admin` `recipientGroupsOf` 를 번들해 실행한 결과다.
2. 운영 DB·실제 API·실제 텔레그램 발송·외부 LLM(Gemini) 요약 경로는 호출하지 않았다. 정형 요약(`buildSummaryForDisclosure`)만 관측했다.
3. 기존 오염 객체 병합은 증분 병합 경로 측정이다. replace 재파싱 경로는 소스 정적 확인(`onReplace: "document"`)만 했고 실행하지 않았다.
4. 사례 1의 합성 날짜 `2026-01-01` 은 합성 사례 전용이며, 실제 fixture(하이퍼코퍼레이션)에는 manifest·원문 날짜(2026-05-13)를 사용했다.
5. `service-v227.mjs` import 는 `NODE_ENV=production`·더미 `DATABASE_URL` 로 했으며 DB 질의/쓰기 함수는 호출하지 않았다(로거 pino-pretty 워커 스레드 비활성 목적).

## 6. 변경·삭제 확인

- `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 무변경. 동결 번들·fixture·v226 dist 무수정.
- 임시 `/workspace/.tmp/d03_v821_cde/` 는 제출·검증 후 삭제 확인.
- 이 폴더 `SHA256SUMS.txt` 는 비순환(자기 자신 제외)·`sha256sum -c` 검증 완료.
