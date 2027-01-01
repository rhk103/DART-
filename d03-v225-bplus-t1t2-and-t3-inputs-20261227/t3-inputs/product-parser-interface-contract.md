# v2.2.5 동결 파서 인터페이스 계약 (실측 기술 자료)

- 작성: 2026-12-27 KST (피클 · 방안 B+ 자료 제출)
- 목적: 외부 감사 v8.15 §10 P0 「제품 파서 호출 인터페이스 및 실행 어댑터」 — 동결 v2.2.5 dist의 **실제 파서 진입점·export 시그니처·입력 HTML 구조·출력 스키마·내부 판정 계측 방법·격리 실행 명령·모듈 로딩 방식**을 실측 코드와 프로브 결과로 정리한다.
- 근거: 동결 dist `dist-v225.mjs`(SHA256 `fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f`, 662,382 bytes), 동결 소스 `src/dart-bot/**`, 기존 시험 `tests/v225-enhanced-eval/*`, `tests/v225-mutation/*`, 236 R2 요청서 §3, T1·T2 증거(`../t1-t2-evidence/`).
- 이 문서는 **기술 사실만** 적는다. 기대값·업무 판정·시험 설계는 여기 없다. 236 R2 §3이 동결 계약이며, 이 문서는 그 계약을 실측으로 보완한다(표기가 다른 곳은 §8에 명시).

## 1. 기준선 지문 (실측)

| 항목 | 값 |
|---|---|
| 동결 dist | `dist-v225.mjs` — 662,382 bytes · SHA256 `fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f` |
| 동결 dist 위치 (격리) | `/workspace/.tmp/d03_v225_impl/dist-v225.mjs` (= `/workspace/.tmp/d03_v225_impl/dart/artifacts/api-server/dist/dart-bot/dart-client.mjs` 와 동일 바이트) |
| 내부 보조 번들 | `dist-internal.mjs` — 78,290 bytes · SHA256 `c57e33cea8c4ad65321c5a57a35d01fd17780c9a4c9c3ca8afd1c3570bae6074` · export 2개: `alignStructuredFields`, `stripMarkup` |
| 격리 api-server 트리 | `/workspace/.tmp/d03_v225_impl/dart/artifacts/api-server/` (`src/`, `dist/`, `test/`, `node_modules/`, `package.json` `"type": "module"`) |
| Node | v22.14.0 · `/workspace/.tools/node22/bin/node` (격리 환경 실행 경로) |
| esbuild | 0.28.2 · `<ISO_API_SERVER>/node_modules/.bin/esbuild` |
| 제품 저장소 HEAD (v2.2.5 미반영) | `2d06f5234018261301610ca72474a69fda299223` |
| v2.2.5 구현 자료 커밋 | `rhk103/DART-` `ef5b59a0bc09bc7114515096ebc75ea954168b74` |
| v2.2.5 원시증거 커밋 | `rhk103/DART-` `fbad00f1689905e93d062b562acc6f5118377205` |

## 2. 모듈 로딩 방식

- 번들은 ESM(`.mjs`)이며 격리 api-server `package.json`은 `"type": "module"`이다.
- 기존 실행기(`run-v225.mjs` 26–27행)는 **동적 import + 파일 URL**로 불러온다:

```js
import { pathToFileURL } from "node:url";
const lib = await import(pathToFileURL(distPath).href);          // 공개 dist
const internal = internalPath ? await import(pathToFileURL(internalPath).href) : null; // 내부 번들(선택)
```

- 경로는 argv로 받는다(cwd·패키지 위치 하드코딩 없음). 동적 import는 비동기 → 러너 최상위 `await import(...)` 후 동기 파싱을 실행한다.
- `dist-v225.mjs`의 export는 75개(실측 `Object.keys(lib).length`)이며 `parseReportDocumentHtml`, `analyzeDocumentSemantics`를 포함한다. **`alignStructuredFields`·`stripMarkup`은 공개 dist에 없다**(`undefined` 실측). 내부 심볼은 별도 번들로만 쓴다(§6.4).

## 3. 공개 진입점 · export 시그니처 (동결 dist 실측)

### 3.1 `parseReportDocumentHtml`

```ts
export function parseReportDocumentHtml(document: string, receiptNo: string | null = null): FetchedReportDocument
```

- 구현(`src/dart-bot/dart-client.ts` 2809–2811행): `return documentResult(document, { source: "zip", partial: false, receiptNo });`
- 동기 함수. 입력 HTML 문자열만으로 동작한다(네트워크·DB·파일 쓰기 없음, 문서 캐시 미사용). `receiptNo`는 `contractMeta.sourceReceiptNo`에만 쓰인다.
- 반환 최상위 키(실측):

| 키 | 타입(실측) | 비고 |
|---|---|---|
| `text` | `string` | `stripMarkup(document)` 결과 |
| `html` | `string` | 입력 원문 그대로 |
| `documentSource` | `"zip"` (실측 값) | `parseReportDocumentHtml` 경로는 항상 `"zip"` |
| `partial` | `false` (실측 값) | 이 경로는 항상 `false` |
| `relatedDisclosures` | `Array` | 관련 공시 목록 |
| `structured` | `object` | §4.2 — 계약의 핵심 출력 |
| `contractMeta` | `object` (선택) | 할인율 판정(`disclosed`)이 만들어질 때 존재. 실측 키: `version`(`"v1"`), `parserVersion`, `sourceReceiptNo`, `fields` |

- 참고: `structured`에는 할인율 판정의 후보·탈락·파생(`disclosedDiscountRate`, `contractMeta.fields.disclosedDiscountRate`)이 별도 구조로 담긴다.

### 3.2 `analyzeDocumentSemantics`

```ts
export function analyzeDocumentSemantics(document: string): {
  attribution: DocumentAttribution;
  resolution: DisclosedDiscountResolution;
}
```

- 구현(2917행): `parseReportDocumentHtml`과 같은 내부 경로(`documentResultInternal`)를 한 번 더 실행한다. `resolution`은 `contractMeta.fields.disclosedDiscountRate`(없으면 같은 판정 함수 폴백).
- 실측 반환 키: 최상위 `attribution`, `resolution`.
  - `attribution` 실측 키: `lines`, `headerTitle`, `declaredForm`, `coverSecuritiesText`, `currentBusinessEvent`, `targetSecurity`, `applicability`, `reasons`, `isCurrentEquityProspectus`, `isCurrentRightsIssue`, `isCurrentDebtOnly`, `hasCurrentBondStructure`, `hasCurrentDebtStructure`, `hasCurrentRightsIssueStructure`, `currentShareIssuanceBlock`, `forbiddenSpans`
  - `resolution` 실측 키: `contractVersion`, `state`, `value`, `reason`, `rule`, `applicability`, `evidence`, `derived`, `candidates`
- 기존 v222 시험 사용례: `sem.resolution.state`, `sem.resolution.value`, `sem.attribution.declaredForm`. 실측 예: `<DOCUMENT><P>증권신고서(채무증권)</P></DOCUMENT>` → `declaredForm: "bond_prospectus"`.

### 3.3 공개 경계의 한계

- 공개 dist의 75개 export 중 파서 관측에 쓰는 진입점은 위 둘뿐이다. `makeDecision`·`decisionContext`·`decisionTrace`·`resolvedValue`·`mayRefineDecision`·`collectPriceEvidence`·`supportsIssuePrice`·`supportsCoverUnitPrice`·`alignIssuePriceWithFunding`·`alignStructuredFields`·`buildStructuredContext` 등은 **공개 dist에 export되지 않는다**(§6).

## 4. 입력 HTML 구조 · 출력 스키마

### 4.1 입력 HTML (기존 시험과 동일한 합성 서식)

```js
const mk = (body) => `<DOCUMENT>${body}</DOCUMENT>`;
const table = (rows) => `<TABLE>${rows.map((r) => `<TR>${r.map((c) => (/^<T[DH]/i.test(c) ? c : `<TD>${c}</TD>`)).join("")}</TR>`).join("")}</TABLE>`;
const DEBT_TITLE = "<P>증권신고서(채무증권)</P>";
const RIGHTS_TITLE = "<P>주요사항보고서(유상증자결정)</P>";
// 전환사채: <P>주요사항보고서(전환사채 발행 결정)</P>
```

- 블록 태그: `<P>`, `<TABLE>`, `<TR>`, `<TD>`, `<TH>`(기존 헬퍼는 `<T[D|H]`를 그대로 씀). 문서 전체를 `<DOCUMENT>…</DOCUMENT>`로 감싼다.
- 특수 마커: `<!-- ATTACHMENT_ONLY -->`가 있으면 `structured.attachmentOnly = true`와 `structured.attachmentNames[]`(최대 20개)가 추가된다(실측: 첨부 마커 문서에서 키 66개).
- `stripMarkup(document)`가 `text`를 만든다. 표는 셀 구분 자리표시자·줄바꿈이 들어간 텍스트가 되고, 라벨-값 파싱은 이 텍스트와 원문 HTML 양쪽을 쓴다.
- 픽스처 규칙(236 §3.2·§9): **합성만**(실제 회사명·실제 접수번호·실명·개인정보·인증정보 금지), 결정적(난수·현재 시각·로케일 의존 금지).

### 4.2 `structured` 스키마 (실측)

- 최소 문서(`<DOCUMENT><P>안내</P></DOCUMENT>`)와 일반 합성 서식 2종 모두에서 **64개 키**가 같은 이름·같은 순서로 실측됐다(236 R2 §3.2 목록과 64/64 일치).

```text
treasuryShare, issueRound, exactIssuanceName, issuePrice, referencePrice, disclosedDiscountRate,
fundingAmount, foreignAmount, currency, exchangeRate, newShares, shareCancellation, existingShares,
paymentDate, newShareAllotmentDate, pricingDate, issuanceMethod, priceAdjustment, equityStockKind,
preferredStockTerms, mergerAdjustment, mergerCompletion, underlyingIssue, priceAdjustmentNotice,
priceAdjustmentAppliedAt, correctionTableItems, lowestAdjustmentPrice, hasPriceDeclineRefixing,
correctionTargetTitle, originalDisclosureDate, correctionReason, bondRestriction, conversionExercise,
issuanceResult, outstandingBonds, treasuryBondAcquisition, treasuryBondSale, corporateEntities,
corporateOwners, stockPledgeRisk, shareholderSubscriptionPeriod, publicSubscriptionPeriod, subscribers,
recipientDetails, recipientTableRejected, callOption, putOption, refixing, isWithdrawal, withdrawalTarget,
withdrawalReason, newShareListingDate, conversionPrice, exchangeTarget, subsidiaryContext, couponRate,
maturityRate, maturityDate, conversionPeriod, useOfFundsItems, convertibleBondRights, useOfFundsTranches,
borrowingTerms, invariants
```

- 실측 기본 타입 예(전환사채 합성 문서): `issueRound: "10회"`, `conversionPrice: 10000`, `fundingAmount: 10000000000`, `currency: "KRW"`, `exchangeRate: null`, `foreignAmount: null`, `subscribers: []`, `recipientDetails: []`, `recipientTableRejected: false`, `invariants: []`, `priceAdjustment: {}`, `conversionExercise: {}`, `issuanceResult: {}`, `treasuryBondAcquisition: {}`, `treasuryBondSale: {}`, `corporateEntities: {}`, `mergerCompletion: null` 등.
- 형식에 따라 **조건부로만 생기는 키**(실측 문서에서는 없었음): `attachmentOnly`·`attachmentNames`(첨부 전용 마커), 타입 선언상 선택 키 `exchangeTargetPrice`·`exchangeTargetName`·`disposalDate`·`disposalEndDate`·`disposalPeriodText`·`bondListingDate`.
- `recipientDetails[]` 항목(합성 유상증자 문서 실측): `name`, `investmentAmount`, `investmentRatio`, `largestShareholder`, `representative`, `relationship`, `financials`(객체 또는 null). **`shares`는 선택 키**다:
  - `배정주식수(주)` 열이 있는 표 → `shares: 999000`, `Object.hasOwn(item, "shares") === true`
  - `배정주식수(주)` 열이 없는 표 → 항목에 **`shares` 키 자체가 없음**(`Object.hasOwn(...) === false`, `item.shares === undefined`)
  - `배정주식수(주)` 열은 있고 셀이 빈 경우 → 역시 **`shares` 키 없음**(실측)
- `structured.subscribers`: `string[]`. `structured.invariants`: 배열(불변식 위반 레코드). `structured.recipientTableRejected`: `boolean`(대상자 표 선택 거부 여부).

### 4.3 키 존재와 null의 구분 (관측 필수 규칙)

- 공개 결과 객체에는 "키 미존재(own property 없음)"와 "명시적 `null`"이 **실제로 둘 다 나타난다**(§4.2 `shares` 실측: 미존재 / 일반 스칼라는 `null`).
- 그러므로 관측은 원본 `parsed.structured`에서 **정규화 전에** `Object.hasOwn` / `Object.prototype.hasOwnProperty`로 키 존재를 읽고, 값 종류(`value`/`null`/`missing`/`undefined`)를 함께 기록해야 한다.
- 금지: `s.field ?? null`, `s.field || null`, `JSON.stringify` 왕복(undefined 소실), 구조분해 기본값(`= null`), `Array.isArray(x) ? x : []`로 미존재·null·빈 배열을 한 값으로 합치기.

## 5. 격리 실행 명령 (실측 · 동결 계약)

### 5.1 v2.2.5 구현 패키지에서 실제로 쓴 명령 (`tests/`)

```text
node tests/v225-enhanced-eval/run-v225.mjs <dist.mjs> <out.json> <label> [--no-gate] [--internal=<internal-bundle.mjs>]
node tests/v225-enhanced-eval/selftest-evaluator.mjs <out.json>
node tests/v225-mutation/run-mutations.mjs <mutation-build-tree/api-server> <baseline-dist.mjs> <out.json> [--check-only]
```

- `run-v225.mjs`: 기본 합격 게이트(FAIL·INVALID>0 또는 케이스 0건 → exit 1, 그 외 0). `--no-gate`는 항상 exit 0으로 두고 결과 JSON에 `gateExitCode`를 남긴다. 인자 누락 → exit 2.
- `selftest-evaluator.mjs`: 평가기 자체 시험 10건(제품 dist 불필요).
- `run-mutations.mjs`: 격리 작업 트리에서만 변이하고 try/finally로 원복, 끝에 복구 지문(기준 dist SHA256) 확인.

### 5.2 T3 실행 계약 (236 R2 §3.4 — 동결)

```text
node <T3_ROOT>/runner/run-t3.mjs <DIST_MJS> <OUT_JSON> [--internal=<T3_INTERNAL_MJS>] [--no-gate] [--only=<GROUP,...>]
```

| 종료 코드 | 의미 |
|---:|---|
| 0 | INVALID 0 · FAIL 0 (채점 대상 target·ancillary 전부 PASS) |
| 1 | FAIL 1건 이상 (INVALID 0) |
| 2 | INVALID 1건 이상 (패키지 자체 오류·관측 경로 부재·평가기 오류·필수 내부 번들 부재 등) |
| 3 | 사용법/설정 오류(인자 없음·dist 파일 없음·기준선 해시 불일치 `INVALID(BASELINE_SHA_MISMATCH)`) |

- 실행 시작 시 `<DIST_MJS>`의 SHA256을 계산해 기준값 `fdcbc73c…d0595f`과 다르면 실행하지 않고 exit 3.
- `--no-gate`는 항상 exit 0으로 두되 결과 JSON에 규칙대로 계산한 `gateExitCode`를 기록한다.
- `<T3_ROOT>` = `<ISO_API_SERVER>/t3-236/independent-review-v225/`(236 §3.1). 패키지는 `import.meta.url` 기준 상대 경로만 쓰고 cwd·절대 경로를 하드코딩하지 않는다. Node 내장 모듈만 사용, 네트워크·난수·현재 시각 비의존, 파일 쓰기는 `<OUT_JSON>`(및 임시 파일)만.

## 6. 내부 판정 계측 방법 (decisions · price evidence)

### 6.1 공개 경계에서 보이는 것/안 보이는 것

- `structured` 출력에는 판정(`FieldDecision`)의 `status`·`reason`·`traces`가 **노출되지 않는다**. `dart-client.ts`가 `extractStructuredFields` 안에서 상류 판정을 만들어 `alignStructuredFields`에 넘기고(1878–1882행 `decisions: { conversionPrice: state.conversionPriceDecision ?? null, conversionShares: state.conversionSharesDecision ?? null, funding: state.fundingDecision ?? null }`), 그 결과값만 `structured`로 나온다.
- 따라서 `EXT-V225-14` 같은 판정 상태 시험은 (A) 공개 경계에서 시나리오를 재구성하거나, (B) 내부 심볼을 별도 번들로 직접 호출한다(236 §3.3).

### 6.2 `src/dart-bot/parse/structured-decisions.ts` export (실측)

| export | 시그니처·동작 |
|---|---|
| `DecisionStatus` (type) | `"resolved" \| "absent" \| "not-applicable" \| "excluded" \| "undetermined" \| "conflict"` (6값) |
| `EvidenceEligibility` (type) | `"eligible" \| "excluded" \| "undetermined"` |
| `DecisionTrace` (interface) | `source, role, value, eligibility, evidenceId, eventId, securityId, reason` |
| `FieldDecision<T>` (interface) | `status, value, reason, source, evidenceIds, eventId, securityId, traces` |
| `decisionContext(eventId?, securityId?)` | 빈 값은 `"current-event"` / `"current-security"`로 대체해 `{eventId, securityId}` 반환 |
| `makeDecision<T>(status, value, reason, source, ctx, traces = [])` | `status==="resolved" && value===null`이면 `undetermined` + reason `"resolved-without-value"`로 강등. `resolved`가 아니면 `value: null`. `evidenceIds`는 resolved면 `eligibility==="eligible" && value===value`인 trace의 `evidenceId`, 아니면 모든 trace의 `evidenceId`를 중복 제거·정렬. `traces`는 그대로 보존 |
| `decisionTrace(input)` | `{source, role, value, eligibility="eligible", evidenceId, ctx, reason}` → trace |
| `resolvedValue(decision)` | `decision.status === "resolved"`일 때만 `value`, 그 외 `null` |
| `mayRefineDecision(decision)` | `decision` null → `true`; `resolved`/`absent` → `true`; 그 외(`conflict`/`undetermined`/`excluded`/`not-applicable`) → `false` |

### 6.3 `src/dart-bot/parse/price-evidence.ts` · `structured-align.ts` export (실측)

- `price-evidence.ts`: `collectPriceEvidence(text)` → `PriceEvidence[]`(`{value, role: "issue-price"|"conversion-price"|"share-count"|"reference", eventId, securityId, sourceId, eligibility}`; `eventId: "current-event"`, `securityId: "current-security"` 고정), `supportsIssuePrice(expected, eventId, securityId, candidates, text = "")` (발행가 역할 적격 근거 확인 + **40자 텍스트 폴백**: `발행가액|모집가액|공모가(액|격)|주당 … 가액` 뒤 40자 안의 정확한 숫자 토큰), `supportsCoverUnitPrice(expected, eventId, securityId, candidates, text = "")` (표지 단가 지지, 235 §2.1: 80자 폴백 146행), `quoteForRegExp`, `hasNumberToken`, `hasNumberOfValue`.
- `structured-align.ts`:
  - `alignStructuredFields(input)` 입력 필드: `structured`, `documentText`, `rawDocument`, `mainDoc`, `plainStockProspectus`, `coverSaysProspectus`, `isEquityProspectus`, `attribution`, `currencyBinding?`, `decisions?: {conversionPrice?, conversionShares?, funding?} | null`, `debug?` → `Structured` 반환.
  - 내부 `blocksRefinement(decision)`(170–171행): `status`가 `conflict`·`undetermined`·`excluded`면 하류 재정렬(`realignFundsWithFunding`, `alignSharesWithCorrectionTable`, `alignSwappedPriceAndShares`, `alignFundingWithFundsItems`, `alignProspectusBondTerms`)을 건너뛴다.
  - `alignIssuePriceWithFunding(structured, documentText, rawDocument?)`(279행): `issuePrice`가 이미 있으면 그대로. 없으면 `fundingAmount/newShares`가 양의 정수 단가(100–5,000,000)일 때 `supportsIssuePrice(...)` 또는 `conversionPrice === unit && typeof conversionPrice === "number"`(확정 전환가액과 정합)일 때만 채운다.

### 6.4 내부 번들 빌드 (방법 B)

- 236 R2 §3.3(B) 규격: `<T3_ROOT>/internal/entry-t3-internal.mjs`가 격리 소스의 내부 모듈을 상대 경로로 re-export한다.

```js
export { makeDecision, decisionContext, decisionTrace, resolvedValue, mayRefineDecision } from "../../../src/dart-bot/parse/structured-decisions.ts";
export { collectPriceEvidence, supportsIssuePrice, supportsCoverUnitPrice } from "../../../src/dart-bot/parse/price-evidence.ts";
export { alignIssuePriceWithFunding } from "../../../src/dart-bot/parse/structured-align.ts";
```

- 피클이 동결 소스 트리에서 esbuild(0.28.2, `<ISO_API_SERVER>/node_modules/.bin/esbuild`)로 `--bundle --format=esm` 빌드해 `t3-internal.mjs`를 만들고(제품 소스 무변경), 러너에 `--internal=<t3-internal.mjs>`로 넘긴다.
- `manifest.json`에 `requiresInternalBuild: true`, `internalEntry`, `internalSymbols`를 선언하고, `assertion-map.json`에 내부 심볼 의존 단언을 적는다. 내부 심볼 의존 단언은 `--internal` 없이 실행되면 `INVALID(INTERNAL_REQUIRED)`로 처리한다(조용한 PASS/FAIL 금지).
- 기존 `dist-internal.mjs`의 export는 `alignStructuredFields`, `stripMarkup` 둘뿐이므로(실측) 판정 심볼은 위 진입점으로 따로 번들해야 한다.

## 7. `run-v225.mjs` 관측 어댑터 구조 (실측)

`tests/v225-enhanced-eval/run-v225.mjs`(125행)의 구조를 그대로 옮긴다.

1. **인자 파싱**(17–24행): `node run-v225.mjs <dist.mjs> <out.json> <label=v225> [--no-gate] [--internal=<path>]`. dist/out이 없으면 usage 출력 후 `exit 2`.
2. **로딩**(26–28행): `lib = await import(pathToFileURL(distPath).href)`, `internal = await import(pathToFileURL(internalPath).href)`(옵션). `distSha256`은 `readFileSync(distPath)`의 SHA256.
3. **`observe(doc)`**(30–51행) — `lib.parseReportDocumentHtml(doc, null)`의 `structured`를 15키 관측 객체로 투영한다:

```js
const parsed = lib.parseReportDocumentHtml(doc, null);
const s = parsed?.structured ?? {};
const recipients = Array.isArray(s.recipientDetails) ? s.recipientDetails : [];
return {
  conv: s.conversionPrice ?? null, shares: s.newShares ?? null, issue: s.issuePrice ?? null,
  funding: s.fundingAmount ?? null, currency: s.currency ?? null, exchangeRate: s.exchangeRate ?? null,
  foreignAmount: s.foreignAmount ?? null, round: s.issueRound ?? null, name: s.exactIssuanceName ?? null,
  recipientNames: recipients.map((r) => r?.name ?? null),
  recipientAmounts: recipients.map((r) => r?.investmentAmount ?? null),
  recipientShares: recipients.map((r) => r?.shares ?? null),
  recipientRatios: recipients.map((r) => r?.investmentRatio ?? null),
  subscribers: Array.isArray(s.subscribers) ? [...s.subscribers] : [],
  alignIdempotent: null,
};
```

4. **`alignIdempotence(doc, obs)`**(54–82행): `internal?.alignStructuredFields`·`internal?.stripMarkup`이 없으면 `"unavailable"`. 있으면 `structured = parseReportDocumentHtml(doc, null)?.structured ?? {}`, `documentText = internal.stripMarkup(doc)`, `attribution = analyzeDocumentSemantics(doc)?.attribution ?? { isCurrentDebtOnly: false, forbiddenSpans: [] }`로 정렬 입력 `base`(`documentText`, `rawDocument`, `mainDoc`, `plainStockProspectus: false`, `coverSaysProspectus: true`, `isEquityProspectus: false`, `attribution`, `currencyBinding: null`, `decisions: null`)를 만들고, `structuredClone`해서 `alignStructuredFields`를 두 번 호출(`a1 = align(base+structured)`, `a2 = align(base+a1)`), 8개 필드(`fundingAmount`, `conversionPrice`, `newShares`, `issuePrice`, `currency`, `exchangeRate`, `foreignAmount`, `recipientDetails.length`)를 `JSON.stringify` 비교해 `true`/`false`, 예외 시 `"align-error:<120자>"`를 반환한다. `c.needsAlign`인 케이스에만 호출한다.
5. **채점 루프**(84–106행): 케이스마다 `observe(c.doc)` → 예외 시 `invalid`(`observe_error:…`)로 결과에 넣고 다음; 아니면 `evaluateChecks(c.checks(observation), observation)`로 `status`/`checks`/`invalidReasons`를 얻어 `{id, group, goal, status, checks, invalidReasons, observation}`을 `results[]`에 저장, `PASS/FAIL/INVALID <id> <group>` 한 줄 출력(FAIL이면 기대·실측 요약).
6. **요약·종료**(108–124행): `gateExitCode = (fail > 0 || invalid > 0 || cases.length === 0) ? 1 : 0`. 출력 JSON 최상위: `label`, `distSha256`, `startedAt`, `total`, `pass`, `fail`, `invalid`, `gateExitCode`, `rawChecks`, `substantiveChecks`, `results[]`. `process.exit(noGate ? 0 : gateExitCode)`.

### 7.1 평가기 `evaluate-v225.mjs` 구조 (실측, 81행)

- `REGISTERED_FIELDS`(13–16행) = 관측 15키 중 `alignIdempotent`를 뺀 **14개**: `conv, shares, issue, funding, currency, exchangeRate, foreignAmount, round, name, recipientNames, recipientAmounts, recipientShares, recipientRatios, subscribers` (`alignIdempotent`는 미등록). 미등록 `field`·관측에 없는 `field` → INVALID(`unknown_field` / `field_missing_in_observation`).
- `evaluateChecks(rawChecks, observation)`(43행): 각 검사에서 `expected === undefined || actual === undefined` → INVALID(`undefined_value`), 빈 객체 기대/실측 → `empty_object_expectation`, `field`가 있고 `REGISTERED_FIELDS`에 없거나 관측에 없으면 INVALID, `field` 없이 `expected: []`이면 `empty_pair_array`, 실질 검사 0건이면 `zero_checks`. 판정은 직접 `deepEqual`(null과 undefined를 같다고 보지 않음; 객체는 own key 수·키 일치까지). 하나라도 INVALID가 있으면 전체 `invalid`, 아니면 FAIL 유무로 `fail`/`pass`.
- INVALID로 기록된 검사 행은 `expected: check.expected ?? null, actual: check.actual ?? null`로 저장한다(66행 — 위반 값 자체는 `reasons`로 남지만 undefined는 null로 표시됨).

## 8. `?? null` 누락/null 소실 현상 메모 (실측 · T3 설계 주의)

1. **관측기 경계에서 소실**: §7 3항 `observe()`가 스칼라 9개(`conv`, `shares`, `issue`, `funding`, `currency`, `exchangeRate`, `foreignAmount`, `round`, `name`)와 대상자 4개 배열 원소를 모두 `?? null`로 투영한다. 그래서 공개 결과의 "키 미존재"와 "명시적 null"이 관측 객체에서는 **둘 다 `null`**이 된다. 실측으로 `recipientDetails[0].shares`는 배정주식수 열이 없거나 빈 셀이면 own property 자체가 없는데, 이 어댑터에서는 `recipientShares: [null]`로 보인다.
2. **구조 소실**: `Array.isArray(s.recipientDetails) ? s.recipientDetails : []`은 미존재·null·빈 배열을 모두 `[]`로, `Array.isArray(s.subscribers) ? [...s.subscribers] : []`도 미존재·null·`[]`를 모두 `[]`로 합친다. `alignIdempotent: null`(미실행)과 `false`(비멱등)도 구분 불가.
3. **관측에서 빠진 필드**: `observe()`의 15키에는 `recipientTableRejected`, `invariants`, `contractMeta`, 판정(`decisions`)·`state`가 없다. `executed` 요약(`run-mutations.mjs`의 `summarize`)은 `recipientDetails[].shares`, `foreignAmount` 등을 빼고 기록했다(T1·T2 증거 `04-ext08a-09a-and-evaluator-meta.md` §1.1·§3).
4. **평가기 입력 수준 vs 관측기 경계**: T1·T2 검증 결과는 "평가기 입력 수준은 누락 vs null 보존 ✓, 실제 관측기(`?? null`) 경계는 소실 ✗ — 빈 structured가 null-기대 8건 PASS"로 기록돼 있다(`../t1-t2-evidence/04-ext08a-09a-and-evaluator-meta.md` §3).
5. **T3에 요구되는 처리**(236 §3.5): 원본 `parsed.structured`(정규화 전)에서 `Object.hasOwn`으로 키 존재를 읽어 `fieldPresent`, `actualKind`(`value`/`null`/`missing`), 원시 `actual`을 `AtomicAssertionEvidence`에 보존하고, `expectedKind`/`actualKind`가 다르면 FAIL로 본다. `?? null`, `|| null`, `JSON.stringify`로 undefined가 사라지는 경로를 쓰지 않는다.

## 9. 236 R2 표기와 실측의 차이 (정직한 기록)

| 항목 | 236 R2 표기 | 실측 |
|---|---|---|
| `structured` 키 수 | 본문 「(59개, v2.2.5 실측)」 | 나열된 목록은 **64개**, 동결 dist 프로브에서도 **64개**가 그대로 실측됨(누락·추가 0). 수치 표기(59)만 오기 |
| `recipientDetails[].shares` | 선택 키 | 실측 확인: 배정주식수 열 없음/빈 셀 → 키 자체 없음(own property false), 값 있음 → number |
| 235 부록 G/H 줄 범위 | 3079–3260, 3261–4069 등 | 내용 줄 기준 3079–3255, 3264–4064 (제목·펜스 포함 여부 차이). `235-appendix-gh-diff-map.md` §4 참조 |
| `REGISTERED_FIELDS` | (236은 관측 필드 목록을 예시) | 실측 14개(§7.1). 관측 15키 중 `alignIdempotent` 미등록 |

그 밖의 236 §3 사실(진입점 이름·시그니처·반환 키·내부 번들 경로·종료 코드)은 실측과 일치했다.
