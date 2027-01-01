# D-03 v2.2.5 T3 독립 적대 시험 패키지 설계·사전 해시 고정 요청 (REQUEST)

- 발신: 피클 (검수 조정·전달)
- 수신: 코덱스(VM) — 독립 검수자 (T3 담당)
- 작성 시각: 2026-12-26 23:30 KST (R1) · **개정 R2: 2026-12-26 23:47 KST**
- 승인 근거: 사용자 `hk` 승인 `#170966` — 「D-03 v2.2.5 후속 독립 실행·업무계약 검수(방안 B)」
- 요청 파일: `/home/opc/dart-collab/to-codex/236-d03-v225-t3-independent-test-design.md` (이번 승인의 T3 요청 1건, R2로 같은 파일을 개정)
- 회신: `/home/opc/dart-collab/from-codex/362-reply-d03-v225-t3-independent-test-design.md` (다음 번호 362 · 단일 마크다운 파일 1건)
- 성격: **T3 — 독립 적대 시험 코드·입력 생성기·사전 기대값·평가기·실행기·목표 단언 ID·SHA256 사전 해시 고정**. 제품 실행·수정 없음.
- **개정 이력**: R1(2026-12-26 23:30 KST, 48,987 bytes, sha256 `f964aefa6d9e0ca77d42ac8284a2dc90aa640e8fdc74f095d21e07f3544a9e57`)에 대해 `from-codex/361-reply-…`가 §8 체크섬 규격의 자기참조 충돌(manifest·SHA256SUMS가 자기 해시를 담아야 하는 모순)을 차단 사유로 제기 → **R2에서 §8을 비순환으로 고침**(파일 안 목록은 payload만, manifest·SHA256SUMS 자신의 해시는 회신 §E 표에만). 아울러 §0-5에 235 부록 G/H 선택 열람 구간 표를 넣었다. 361 회신은 원문 그대로 불변 보존한다.

## §0. 경계·독립성 (반드시 먼저 읽을 것)

1. 이번 요청은 사용자 `#170966` 승인에 따른 T1~T5 중 **T3 전용**이다. Codex는 제품 코드 수정, `v2.2.6` 구현, 운영 DB·GitHub 쓰기, 기존 `/home/opc/dart` 대체 실행, 원장 추정 기록을 하지 않는다.
2. **방안 A → 방안 B 전환 사유**: 오라클 VM(코덱스 실행 환경)은 운영 DB·`dart2` 접근 수단이 있어 별도 안전 격리가 입증되지 않는다. 신규 환경 설치·운영 권한 확대 금지 원칙(`#170966`)에 따라 Codex 직접 실행(방안 A)은 불가로 판정했고 **방안 B**로 즉시 전환했다. Codex는 **시험 패키지만 설계·작성**(제품 실행 없음)하고, 피클이 기존 격리 환경에서 **변경 없이** 실행한다.
3. 독립성 표 — 회신 머리말에 그대로 포함하라.

| 항목 | 값 |
|---|---|
| 독립 시험 설계 | YES (코덱스) |
| 독립 기대값 | YES (코덱스, 실행 전 사전 고정) |
| 실행 주체 독립성 | NO (피클이 기존 격리 환경에서 실행) |
| 기준선 무결성 | 별도 증거 (피클이 실행 전후 dist 지문·명령·종료 코드 기록) |
| 결과 독립 판정 | YES (코덱스) |

4. **하지 말 것**: 제품 코드·시험·기대값·기준선 수정, `v2.2.6` 구현, 제품 저장소·GitHub·운영 DB 쓰기·DART 수집, `to-codex/`에 새 파일 생성, 기존 `to-codex/`·`from-codex/` 파일 수정, 원장 추정 기록, 네트워크 접근. `/home/opc/dart`는 이전 기준선(≠v2.2.5)이므로 판정 근거로 쓰지 말라.
5. **배경 원문(필수 열람)**: 같은 VM의 `to-codex/235-d03-v225-independent-adversarial-review.md`(읽기 전용)에 v2.2.5 소스 diff 전문(부록 G)·신규 시험 diff 전문(부록 H)·보고서·결과 원문이 있다. 361 회신에서 "235 부록 G/H 원문 미확인"이라 밝혔으므로, 이번 R2에서는 아래 구간을 **반드시** 읽고 그 어휘·정규식·비교식·fixture 형태를 근거로 fixture와 단언을 작성하라(전체 통독 금지 — 아래 구간만 `sed -n 'a,bp'` 식으로 선택 열람).
   - 235 §2.1 코드 위치 지도: 78–90행
   - `price-evidence.ts` diff(40자 폴백 정규식 109–116행 포함): 1553–1708행
   - `structured-decisions.ts` diff(`makeDecision`·`decisionContext`·trace): 2134–2267행
   - `structured-context.ts` diff(회차·명칭 폴백): 2085–2133행
   - `structured-align.ts` diff(`alignIssuePriceWithFunding` 등): 1709–2040행
   - `structured-fields/funding.ts` diff(1.5배·1% 비교): 2556–3078행
   - `structured-fields/conversion.ts` diff(ACODE·6상태): 2268–2555행
   - `structured-readers.ts` diff(표 경계·1.01·0.01·대상자): 3079–3260행
   - 신규 시험 7파일 diff(fixture·평가기·변이 예시 — 부록 H): 3261–4069행
   - 이번 236 본문에도 필수 범위 원문 표를 부록 A~C로 실었다.
   - 열람으로 얻은 구현 세부는 fixture 입력 형식·필드 경로·연산 정의에만 쓰라. **기대값의 근거로는 쓰지 말라**(그건 구현 관측이다). 기대 근거는 §4에 따라 업무 계약·원칙으로 적고, 정책 근거가 없는 임계·우선순위는 `POLICY_PENDING`/`INSUFFICIENT_EVIDENCE`로 두고 관측은 보존하라.
6. **기대값 독립성**: 기대값은 구현 관측(기존 결과 JSON·보고서의 PASS 수치 등)이 아니라 업무 의미·계약·원칙에서 정한다. 구현 관측 뒤 확정한 기대(`IMPLEMENTATION_OBSERVED`)는 이 패키지에서 금지한다(§4).
7. **시간 제약**: `codex-watch` 1회 `codex exec` 제한은 15분이다. 235 전체(379KB)를 다시 통째로 읽지 말고 필요한 부분만 읽고, 패키지는 간결하게(권장 파일 8~12개, 전체 100KB 이내) 작성하라.
8. **회신**: 한글 마크다운 파일 1건, 머리말 `발신: 코덱스(VM)`. 임시 작업 파일은 `/home/opc/codex-collab/` 아래에서 만들고 끝나면 삭제하라. `from-codex/`에는 회신 파일 1건만 남긴다. 가능하면 네 샌드박스에서 `node --check`·평가기 자체 시험으로 구문·논리 오류를 먼저 잡아라(제품 실행은 금지).

## §1. 고정 기준선 (실행 전후 불변)

| 항목 | 값 |
|---|---|
| v2.2.5 동결 dist | `dist-v225.mjs` — 662,382 bytes, SHA256 `fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f` (= api-server `dist/dart-bot/dart-client.mjs` 빌드 산출물과 동일 바이트) |
| 기존 내부 보조 번들 | `dist-internal.mjs` — 78,290 bytes, SHA256 `c57e33cea8c4ad65321c5a57a35d01fd17780c9a4c9c3ca8afd1c3570bae6074`; export는 `alignStructuredFields`, `stripMarkup` 둘뿐 |
| 제품 HEAD (v2.2.5 미반영) | `2d06f5234018261301610ca72474a69fda299223` |
| v2.2.5 구현 자료 커밋 | `rhk103/DART-` `ef5b59a0bc09bc7114515096ebc75ea954168b74` |
| v2.2.5 원시증거 커밋 | `rhk103/DART-` `fbad00f1689905e93d062b562acc6f5118377205` |
| v2.2.5 변경 소스 11파일 | `dart-bot/dart-client.ts`, `dart-bot/parse/correction-table.ts`, `dart-bot/parse/guards.ts`, `dart-bot/parse/price-evidence.ts`(신규), `dart-bot/parse/structured-align.ts`, `dart-bot/parse/structured-assemble.ts`, `dart-bot/parse/structured-context.ts`, `dart-bot/parse/structured-decisions.ts`(신규), `dart-bot/parse/structured-fields/conversion.ts`, `dart-bot/parse/structured-fields/funding.ts`, `dart-bot/parse/structured-readers.ts` |

피클은 실행 전후에 (a) 동결 dist SHA256, (b) 격리 소스 트리 지문, (c) T3 패키지 파일별 SHA256, (d) 실행 명령·시작/종료 시각·종료 코드, (e) 표준출력/오류를 기록한다. T3 패키지는 이 기록과 함께 원문 보존된다.

## §2. T3 산출물이란 (한 번에 제출)

Codex는 **실행 전 사전 해시가 고정된** 독립 시험 패키지를 설계·작성한다. 피클은 회신에서 코드 블록을 그대로 추출해 해시를 검증한 뒤, 기존 격리 환경에서 **한 글자도 고치지 않고** 실행한다.

패키지 구성(권장 디렉터리 — v8.12 §5.1):

```text
independent-review-v225/
├── manifest.json            (패키지 메타: 버전, 작성자, 기준선 해시, payload 파일 목록, sha256sumsFile, 실행 계약, requiresInternalBuild)
├── SHA256SUMS.txt           (payload 파일별 SHA256 — 사전 규격은 §8, 비순환)
├── assertion-map.json       (그룹·fixture·목표 단언·부가 단언·기대 유형 매핑)
├── contracts/               (기대 근거: 업무 계약·원칙·가정, POLICY_PENDING/INSUFFICIENT_EVIDENCE 사유)
├── fixtures/                (독립 입력 생성기 + 정상/음성 대조군; 결정적 HTML 생성)
├── expected/                (사전 기대값·기대 유형 태그·근거 — 실행 전 고정)
├── evaluator/               (독립 평가기: 누락 vs null 엄격 구분)
├── runner/                  (실행기 run-t3.mjs + 자체 시험 selftest-t3.mjs)
└── internal/entry-t3-internal.mjs  (선택 — 내부 심볼 직접 호출이 불가피할 때만, §3.3)
```

Codex는 이 패키지의 모든 파일을 회신 마크다운의 코드 블록으로 제출한다(§8의 추출 규격·SHA256 표 필수).

## §3. 실행 인터페이스 계약 (동결 — 이 계약을 전제로 코드를 작성하라)

### 3.1 실행 환경·배치 경로

- Node.js 22 ESM(`.mjs`). **Node 내장 모듈만** 사용한다(격리 트리에 새 npm 패키지 설치는 금지 전제 — 외부 의존성 0 필수).
- 네트워크 접근 금지. 파일 쓰기는 실행 명령의 `<OUT_JSON>` 인자로 받은 결과 JSON 경로(및 그 임시 파일)만. 제품 소스·dist·기존 시험 파일 수정 금지.
- 피클은 회신의 코드 블록을 추출해 **격리 v2.2.5 api-server 트리 아래 새 디렉터리**에 둔다:
  - 추출 루트 `<T3_ROOT>` = `<ISO_API_SERVER>/t3-236/independent-review-v225/`
    (로컬 기준: `/workspace/.tmp/d03_v225_impl/dart/artifacts/api-server/t3-236/independent-review-v225/`)
  - `<ISO_API_SERVER>`는 v2.2.5 동결 소스·dist(`fdcbc73c…`)가 있는 격리 api-server 트리다. `src/`·`dist/`·`test/`·`node_modules/`(esbuild 포함)가 있다.
- 패키지 코드에 위 절대 경로를 하드코딩하지 말라. 패키지 루트는 `import.meta.url` 기준으로 계산하고, dist·내부 번들·출력 경로는 argv/플래그로 받는다.

### 3.2 공개 경계·동결 번들 (기본 관측 경로)

- 대상 산출물: `dist-v225.mjs`(§1 해시). 피클은 이 파일의 경로를 argv로 넘긴다.
- 공개 API(동결 번들의 export 중 이번 시험에 쓰는 것):
  - `parseReportDocumentHtml(document: string, receiptNo: string | null = null): FetchedReportDocument`
    - 반환 키: `text`, `html`, `documentSource`, `partial`, `relatedDisclosures`, `structured`, `contractMeta`
  - `analyzeDocumentSemantics(document: string): { attribution, resolution }`
    - 기존 v222 시험 사용례: `sem.resolution.state`, `sem.resolution.value`, `sem.attribution.declaredForm`
  - (내부 보조 번들 `dist-internal.mjs` 사용 시) `alignStructuredFields`, `stripMarkup`
- `structured` 키 전체(59개, v2.2.5 실측):
  `treasuryShare`, `issueRound`, `exactIssuanceName`, `issuePrice`, `referencePrice`, `disclosedDiscountRate`, `fundingAmount`, `foreignAmount`, `currency`, `exchangeRate`, `newShares`, `shareCancellation`, `existingShares`, `paymentDate`, `newShareAllotmentDate`, `pricingDate`, `issuanceMethod`, `priceAdjustment`, `equityStockKind`, `preferredStockTerms`, `mergerAdjustment`, `mergerCompletion`, `underlyingIssue`, `priceAdjustmentNotice`, `priceAdjustmentAppliedAt`, `correctionTableItems`, `lowestAdjustmentPrice`, `hasPriceDeclineRefixing`, `correctionTargetTitle`, `originalDisclosureDate`, `correctionReason`, `bondRestriction`, `conversionExercise`, `issuanceResult`, `outstandingBonds`, `treasuryBondAcquisition`, `treasuryBondSale`, `corporateEntities`, `corporateOwners`, `stockPledgeRisk`, `shareholderSubscriptionPeriod`, `publicSubscriptionPeriod`, `subscribers`, `recipientDetails`, `recipientTableRejected`, `callOption`, `putOption`, `refixing`, `isWithdrawal`, `withdrawalTarget`, `withdrawalReason`, `newShareListingDate`, `conversionPrice`, `exchangeTarget`, `subsidiaryContext`, `couponRate`, `maturityRate`, `maturityDate`, `conversionPeriod`, `useOfFundsItems`, `convertibleBondRights`, `useOfFundsTranches`, `borrowingTerms`, `invariants`
- `structured.recipientDetails[]` 항목 형태(필드마다 `null` 가능, 일부 선택 키):
  `name`, `investmentAmount`, `investmentRatio`, `largestShareholder`, `representative`, 선택 `relationship`, `fundLabel`, `shares`, `financials{equity,debt,revenue,netIncome}`
  → `shares`는 **선택 키**다. "키가 없다(undefined)"와 "명시적 null"을 반드시 구분해 기록한다(§3.5).
- `structured.subscribers`: `string[]`.
- `structured.treasuryBondAcquisition` 형태: `issueRound`, `bondName`, `issueDate`, `issuanceMethod`, `faceValue`, `acquisitionAmount`, `acquisitionReason`, `futurePlan`, `fundingSource`, `acquisitionMethod`, `acquisitionDate`, `conversionPrice`, `maturityDate`, 선택 `postAcquisitionBalance`, `initialIssueAmount`, `sellers[]`; `treasuryBondSale`도 같은 계열.
- **입력 문서 형식**(기존 시험과 동일): `const mk = (body) => \`<DOCUMENT>${body}</DOCUMENT>\``, 표는 `<TABLE><TR><TD>…</TD></TR></TABLE>` 조합. 예시 helper(기존 `test/d03-v222-structural-correction.test.ts` 원문):

```js
const mk = (body) => `<DOCUMENT>${body}</DOCUMENT>`;
const table = (rows) => `<TABLE>${rows.map((r) => `<TR>${r.map((c) => `<TD>${c}</TD>`).join("")}</TR>`).join("")}</TABLE>`;
const DEBT_TITLE = "<P>증권신고서(채무증권)</P>";
const RIGHTS_TITLE = "<P>주요사항보고서(유상증자결정)</P>";
```

  신규 픽스처는 **합성**(가상 법인·가상 투자자·가상 접수번호 금지—실제 회사명·실제 접수번호·실명 금지)이며, 결정적이어야 한다(난수·현재 시각·로케일 의존 금지).
- 관측은 `lib.parseReportDocumentHtml(doc, null)`(및 필요 시 `lib.analyzeDocumentSemantics(doc)`)로만 한다. `structured`의 필드를 그대로 읽되, 없는 키를 `?? null`로 뭉개지 말라(§3.5).

### 3.3 내부 심볼 직접 호출이 필요한 경우 (EXT-V225-14 등)

`makeDecision`·`decisionContext`·`decisionTrace`·`resolvedValue`·`mayRefineDecision`(`src/dart-bot/parse/structured-decisions.ts`), `collectPriceEvidence`·`supportsIssuePrice`·`supportsCoverUnitPrice`(`src/dart-bot/parse/price-evidence.ts`), `alignIssuePriceWithFunding`(`src/dart-bot/parse/structured-align.ts`) 등은 공개 dist 번들에 export되지 않는다. 두 방법 중 하나를 택한다:

- **(A) 우선**: 공개 경계로 관측 가능한 형태로 시나리오를 재구성한다(합성 HTML → `parseReportDocumentHtml`의 `structured` 필드 결과·`recipientTableRejected`·`subscribers` 등으로 판정).
- **(B) 직접 호출이 불가피하면**: 패키지에 `internal/entry-t3-internal.mjs` 코드 블록을 제출해 내부 모듈을 상대 경로로 re-export 한다. 피클이 동결 소스 트리에서 esbuild(격리 트리 `node_modules`에 있음)로 `--bundle --format=esm` 빌드해 `t3-internal.mjs`를 만들고(제품 소스 무변경), 러너에 `--internal=<t3-internal.mjs>`로 넘긴다.
  - 배치 기준 상대 경로: `<T3_ROOT>/internal/entry-t3-internal.mjs` → `../../../src/dart-bot/parse/structured-decisions.ts` 식(3단계 상위가 `<ISO_API_SERVER>`).
  - 예: `export { makeDecision, decisionContext, decisionTrace, resolvedValue, mayRefineDecision } from "../../../src/dart-bot/parse/structured-decisions.ts";`
  - `manifest.json`에 `requiresInternalBuild: true`, `internalEntry`, `internalSymbols`를 선언하고, `assertion-map.json`에 어떤 목표 단언이 어느 내부 심볼에 의존하는지 적는다. 내부 심볼에 의존하는 단언은 `--internal` 없이 실행되면 `INVALID(INTERNAL_REQUIRED)`로 처리하라(조용히 PASS/FAIL 금지).

### 3.4 러너 CLI·종료 코드 (고정)

실행 명령(피클):

```text
node <T3_ROOT>/runner/run-t3.mjs <DIST_MJS> <OUT_JSON> [--internal=<T3_INTERNAL_MJS>] [--no-gate] [--only=<GROUP,...>]
```

- `run-t3.mjs`는 패키지 루트를 `import.meta.url`로 계산해 다른 파일을 찾는다(cwd 의존 금지).
- 실행 시작 시 `<DIST_MJS>`의 SHA256을 계산해 결과 JSON에 기록한다. 고정값 `fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f`과 다르면 실행하지 않고 `exit 3` + `INVALID(BASELINE_SHA_MISMATCH)`.
- **기본은 합격 게이트**다(요약은 stdout, 상세는 `<OUT_JSON>` 파일):
  - `exit 0` — INVALID 0건, FAIL 0건 (채점 대상 target·ancillary 전부 PASS)
  - `exit 1` — FAIL 1건 이상 (INVALID 0건)
  - `exit 2` — INVALID 1건 이상 (패키지 자체 오류·해시 불일치·관측 경로 부재·평가기 오류·필수 내부 번들 부재 등)
  - `exit 3` — 사용법/설정 오류(인자 없음·dist 파일 없음·기준선 해시 불일치)
  - `--no-gate`는 원시 수집용(항상 `exit 0`, 결과 JSON에 `gateExitCode`를 기록하되 `gateExitCode`는 위 규칙대로 계산된 값을 남긴다).
- 결과 JSON 최상위: `{ packageVersion, startedAt, finishedAt, distSha256, baselineMatch, mode, summary: {targetPass, targetFail, ancillaryPass, ancillaryFail, invalid, held, gateExitCode}, groups: [...], assertions: [...], observations: [...], mutationResults: [...], errors: [...] }`
- **실패·INVALID·사용법 오류는 반드시 비영(non-zero) 종료 코드로 전달**한다. 요약 문자열만 남기고 0으로 끝내는 경로 금지.

### 3.5 관측·평가 규칙 (EXT-V225-09A 필수)

1. **원자 단언 증거(AtomicAssertionEvidence)**: 채점하는 모든 단언은 아래 레코드로 결과 JSON에 남긴다(필수 키).

```text
{
  assertionId,          // §6 규칙
  groupId, fixtureId,
  mutationId | null,
  fieldPath,            // 예: "structured.recipientDetails[0].shares"
  expected,             // 기대값(원시)
  expectedKind,         // "value" | "null" | "missing"
  actual,               // 관측값(누락이면 null + actualKind:"missing")
  actualKind,           // "value" | "null" | "missing"
  fieldPresent,         // 키 존재 여부(boolean)
  isTargetAssertion,    // boolean
  expectationType,      // §4 태그
  scored,               // boolean (§4: POLICY_PENDING/INSUFFICIENT_EVIDENCE는 false)
  passed                // boolean | null (scored=false면 null)
}
```

2. **누락 vs 명시적 null 엄격 구분**: "키 미존재·undefined"와 "명시적 null"을 절대 같은 값으로 정규화하지 말라. `actualKind`·`fieldPresent`로 명시 보존하고, 평가기 비교기는 `expectedKind`/`actualKind`가 다르면 실패로 본다(예: 기대 `null`·관측 `missing` → FAIL; 기대 `value`·관측 `missing` → FAIL). `?? null`, `|| null`, `JSON.stringify`로 undefined가 사라지는 경로 금지.
3. **실제 검사 필드 전부 보존**: §5의 각 시험에서 단언이 참조하는 **모든 목표 필드**를 관측·보존한다. 요약 `summarize()`에서 빠뜨리지 말라. 특히 `recipientDetails[].shares`, `recipientDetails[].investmentAmount`, `recipientDetails[].investmentRatio`, `recipientDetails[].name`, `subscribers`, `foreignAmount`, `exchangeRate`, `currency`, `fundingAmount`, `issuePrice`, `conversionPrice`, `newShares`, `issueRound`, `exactIssuanceName`, `recipientTableRejected`, `treasuryBondAcquisition/Sale`의 `bondName`·`issueRound` 등. 각 fixture의 **원시 관측 스냅샷**(검사 대상 필드 전체의 값/존재 여부)도 `observations[]`에 남긴다. 요약은 스냅샷을 대체하지 못한다.
4. **목표/부가 단언 분리**: 복합 불리언 하나로 뭉치지 말라. 단언별 PASS/FAIL을 따로 기록한다. 변이 검출 판정은 오직 `isTargetAssertion=true` 단언(기준선 PASS → 변이본 FAIL)으로만 한다. `isTargetAssertion=false`(부가) 실패는 별도 필드에 기록하고 검출 집계에서 제외한다.
5. **결정적 비교**: 숫자는 단위 포함 정확 비교, 경계값은 `<`/`<=`/`>`/`>=`를 명시(§5 표의 경계 포함 규칙), 문자열은 정확 일치(부분 포함 PASS 금지), 배열은 순서 기대가 명시된 항목만 순서 비교.

### 3.6 변이 시험 메타데이터 (EXT-V225-08A·09A 필수)

동결 dist는 수정하지 않는다. 변이 시험은 다음 중 하나 이상으로 설계·실행한다.

- **(i) 관측 투영 변이(권장·실행 가능)**: 동결 dist의 관측 결과에만 순수 함수를 적용한 **변이본 관측**을 만들어(예: `structured.exactIssuanceName=null`, `recipientDetails[0].shares=null`), 기준선 관측/변이본 관측을 같은 평가기로 채점한다. 목표 단언 FAIL·부가 단언 FAIL을 분리 집계한다.
- **(ii) 소스 패치 변이 선언(T4 인계용)**: `mutationSpec {file, find, replace}`·`expectedChangedField`를 선언만 하고, T3 러너는 실행하지 않는다(`--mutant=source` 요청 시 `NOT_RUN_IN_T3`로 기록).

각 변이 항목에 **설명↔실제 입력·연산 일치 검증 메타데이터**를 반드시 포함한다(EXT-V225-08A):

```text
{
  mutationId,            // 예: "T3-MUT-ADV09-01"
  logicalDefectId,       // 연결 목표 결함(ADV-09 등)
  statedDescription,     // 변이 설명(주석·문서에 적은 목적)
  actualInputId,         // 실제 입력 fixture ID
  actualOperationKind,   // "observation-projection" | "source-patch"(선언만)
  actualOperation,       // 실제 연산 요약(필드·변경 내용)
  targetFieldPaths: [ ... ],
  expectedBaseline: { ... },
  expectedMutant: { ... },
  targetAssertionIds: [ ... ],
  ancillaryAssertionIds: [ ... ],
  descriptionConsistency: {
    claimedEffect: "...", actualEffect: "...",
    consistent: true | false, mismatchReason: null | "..."
  }
}
```

- 설명(`statedDescription`)과 실제 입력·연산(`actualInputId`·`actualOperation`)이 다르면 `consistent:false` + `mismatchReason`을 기록하고, 러너는 `MUTATION_DESCRIPTION_MISMATCH`를 INVALID(exit 2)로 올린다.
- 기준선 무변이 실행에서 모든 **목표** 단언이 PASS여야 그 변이의 검출 판정이 성립한다(기준선 FAIL이면 `INVALID(BASELINE_NOT_PASS)`).

### 3.7 평가기 자체 시험 (제품 없이 실행 — 보강 필수)

`runner/selftest-t3.mjs`를 패키지에 포함하라(실행: `node <T3_ROOT>/runner/selftest-t3.mjs`, 제품 dist 불필요, 종료 코드 규칙 동일). 최소 10개 케이스로 T3 평가기가 아래를 올바르게 거부·보고하는지 검증한다(기존 v225 `selftest-evaluator.mjs`의 10건을 참고하되, 아래 (f)(g)를 반드시 포함):
- (a) 빈 비교 필드 배열 → INVALID
- (b) 미등록·관측에 없는 필드명 → INVALID
- (c) 빈 객체 기대 → INVALID
- (d) 양측 undefined 동등 비교를 PASS로 처리하지 않음 → INVALID
- (e) 실질 검사 0건 → INVALID
- (f) **누락(키 미존재·undefined) vs 명시적 null 구분 보존**: 기대 null·관측 missing → FAIL(또는 기대 불일치), 기대 null·관측 null → PASS, 기대 value·관측 missing → FAIL, `fieldPresent`·`actualKind`가 보존됨
- (g) **종료 코드 전달**: FAIL이 있으면 exit 1, INVALID가 있으면 exit 2, 전부 PASS면 exit 0 (게이트 모드)
- (h) 목표 단언 PASS·부가 단언 FAIL인 변이에서 검출=false, 부가 실패는 별도 기록
- (i) POLICY_PENDING/INSUFFICIENT_EVIDENCE 단언은 `scored:false`·`passed:null`로 기록되고 FAIL 집계·종료 코드에 영향 없음
- (j) 해시/패키지 무결성 실패 시 INVALID

selftest 결과도 회신에 요약(케이스 수·PASS 수)을 적고, 실행 명령을 §8에 명시하라.

## §4. 기대값 유형 태그 (필수 — 모든 단언에 정확히 하나)

| 태그 | 의미 | 채점 |
|---|---|---|
| `PRECOMMITTED` | 신규 입력 실행 전에 기대와 근거를 고정(이번 T3의 신규 적대 입력은 원칙적으로 이 태그) | PASS/FAIL 채점 |
| `INDEPENDENT_RECONCILIATION` | 기존 관측(구현 보고·결과 JSON)을 알고 있으나, 독립 업무계약·원칙으로 재판정한 기대(근거 필수) | PASS/FAIL 채점 |
| `POLICY_PENDING` | 업무 정책 판단 전이라 어느 결과가 옳은지 단정하지 않는 항목 | 채점 안 함(`scored:false`, 관측만; FAIL 집계 제외) |
| `INSUFFICIENT_EVIDENCE` | 근거 부족으로 기대 확정 불가 | 채점 안 함(`scored:false`, 관측만) |

- `IMPLEMENTATION_OBSERVED`(구현 관측에 맞춰 기대 확정)는 **금지**다. 그런 기대는 `PRECOMMITTED`로 쓰지 말고, 독립 근거가 있으면 `INDEPENDENT_RECONCILIATION`, 없으면 `POLICY_PENDING` 또는 `INSUFFICIENT_EVIDENCE`로 표기하라.
- `PRECOMMITTED`는 **근거(`basis`)** 를 반드시 적는다(업무 의미·계약·원칙의 어느 문장/원리에서 나왔는지). 근거 없는 숫자 기대는 금지.
- 기대값을 "관측되면 X일 것"처럼 구현에서 역산하지 말라. 판단이 서지 않으면 기대를 꾸며내지 말고 `POLICY_PENDING`/`INSUFFICIENT_EVIDENCE`로 남겨라.

## §5. 필수 시험 범위 (그룹 1~10 — 전부 포함, 누락 금지)

각 그룹은 **정상 대조군**과 필요한 **음성 대조군·경계·순서 반전·무관 정보 추가**를 포함한다. 그룹마다 fixture ID를 `G01-…`처럼 부여하고, 목표 단언/부가 단언을 분리한다. 정확한 어휘·정규식·경계 정의는 235 부록 G(`v224-to-v225.diff`, `price-evidence.ts` 109–116행 폴백 정규식 등)·부록 H(`v225-new-tests.diff`)의 원문을 기준으로 하라.

### 그룹 1 — Codex `ADV-01~10` (360 제안 + v8.13 §9 보완 반영, `ADV-07`은 2개로 분리)

부록 A(360 ADV 표 원문)·부록 B(v8.13 §9 보완표 원문) 참조. 반드시 포함할 변형:

| ID | 시나리오 요지 | 반드시 포함할 보완·경계 |
|---|---|---|
| ADV-01 | 사건 A의 가격 근거와 사건 B의 증권 ID를 같은 문서에 배치 | ① 동일 숫자 ② 타 사건(다른 회차) ③ 타 증권(다른 종류)을 **각각 분리**. 정상 대조군: 단일 사건·단일 증권 |
| ADV-02 | 현재 사건 전환가와 같은 숫자의 별도 발행가 | **발행가 명시 근거가 전혀 없는 대조군** 추가. 기대: 숫자 일치만으로 발행가 생성 금지(역할 근거 필요) |
| ADV-03 | 전환가 라벨 뒤 20자에 다른 표의 발행가 숫자 | **실제 발행가 폴백을 유발하는 라벨**(발행가액·모집가액·공모가격·주당 발행가액 계열)로도 구성. 정상 대조군: 라벨·숫자가 같은 표/행 |
| ADV-04 | 전환가 라벨 뒤 41자에 값, 다른 역할 라벨은 10자 뒤 | **39·40·41자 및 표 경계(`</TABLE>`)·역할 경계** 분리. 정상 대조군: 라벨+값 39자 뒤(같은 표·같은 역할) |
| ADV-05 | 대상자 파생금액 상한(1.01배, `structured-readers.ts` 1360 부근) | 1.009배·1.011배 + **정확히 1.0100배(경계 포함 규칙 확인)와 1원 차이**(예: 기준 10억원 → 1,009,999,999 / 1,010,000,000 / 1,010,000,001). 대조 1.000배 |
| ADV-06 | 명시 총액 우선 채택(1.5배, `funding.ts` 322 부근) | 1.49배·1.51배 + **정확히 1.5000배 경계** + 직접 명시값의 업무 역할 확인. 대조: 명시값과 파생값 일치 |
| ADV-07A | **금액 상대오차 1%**(가격×수량 합계 vs 명시 총액 등) — 0.99%·1.01% + 원 단위 반올림 경계 | 공시 명시값 보존. 대조: 차이 0% |
| ADV-07B | **주식수 1% 비율**(재계산 주식수 ≥ 기존 주식수 × 0.01, `structured-readers.ts` 1346 부근) | 기존 1,000,000주 기준 **9,999 / 10,000 / 10,001주** 경계. 원문 숫자 토큰 존재 등 다른 조건이 함께 작용함을 fixture에 반영 |
| ADV-08 | 회차 317 본문 + 과거 316-1회 자기 사채 취득 대상 | **업무 사건 자체가 없는 경우** 추가. 기대: 현재 사건 회차와 대상 사채 원발행 회차를 각 필드 의미대로 분리 |
| ADV-09 | 목표 필드는 정상, 비관련 `exactIssuanceName`만 제거한 **변이** | §3.6 변이 메타데이터. 기대: **목표 변이 미검출**(target FAIL 0), 부가(ancillary) FAIL은 별도 기록 |
| ADV-10 | 정정 전/후 같은 회차 행 + 다른 회차 열 존재 | **명시적 정정 전후 표기** 사례와 **단순 행 순서** 사례를 분리. 기대: 수정값은 해당 회차에만 적용 |

### 그룹 2 — 외부 `EXT-ADV-11~20` (v8.13 §9 원문 — 부록 B)

| ID | 시나리오 | 확인할 구조 |
|---|---|---|
| EXT-ADV-11 | 동일 배정표 1~4회 복제 | 합산과 목록의 중복 처리 분리 |
| EXT-ADV-12 | 동일 투자자·동일 금액·서로 다른 배정 | 정상 별도 배정 보존 |
| EXT-ADV-13 | 정상 대상자 2명·오염 대상자 1명 | 정상 배열 전체 삭제 방지 |
| EXT-ADV-14 | 현재 발행만 존재·취득 및 매도 없음 | 업무 비적용 상태 |
| EXT-ADV-15 | 현재 발행 317회·취득 대상 316-1회 | 대상 증권 원발행 회차 보존 |
| EXT-ADV-16 | 현재 상위 317·과거 317-1·현재 317-2 | 상세 회차 귀속 |
| EXT-ADV-17 | resolved 요청·적격 근거 없음 | 판정 계약 강제 |
| EXT-ADV-18 | 파생 근거는 유효하나 직접 원문값 없음 | 정상 파생값 보존 |
| EXT-ADV-19 | 동일 금액·서로 다른 통화와 정정 근거 | 숫자 동일성에 의한 근거 혼합 방지 |
| EXT-ADV-20 | 물리적 표 분리와 발행가 역할의 조합 | #70 원래 계약(K4 표 경계)과 신규 계약(발행가/전환가 역할) 분리 |

각 시나리오에 정상 대조군과 필요한 경계값 변형을 포함한다.

### 그룹 3 — `EXT-V225-11A` (대상자 중복·합산 임계·전체 배열 삭제 위험)

v8.13 §8.4 원문 요지(요약 아님, 범위 정의):
- 동일 배정표 **1회·2회·3회·4회 복제** 각각.
- **정상 대상자 A·B 2명 + 오염 대상자 C 1명**(C 때문에 합산 임계 초과) — 정상 A·B까지 삭제되는지 확인.
- **동일 투자자·동일 금액·서로 다른 정상 배정**(별도 배정 보존) — EXT-ADV-12와 중복되면 통합 가능하나 미검증 영역을 명시.
- 관측 항목(전부 보존): 총액, 대상자 수, 대상자별 투자금액·주식수(`recipientDetails[].investmentAmount`·`.shares`), 중복 근거, 표 거부 상태(`recipientTableRejected`), 전체 배열 삭제 여부(`recipientDetails.length===0`, `subscribers.length===0`), 하류 재집계 결과.
- 기대: 숫자 임계값이나 이름 중복만으로 정상정보를 삭제하지 않는다(정상 A·B 보존). 단, 최종 기대 판단이 정책 의존이면 `POLICY_PENDING`으로 표기하고 관측은 그대로 보존한다.

### 그룹 4 — `EXT-V225-14` (`makeDecision` 확정 상태 계약)

v8.12 §7.3 원문 표(부록 C)의 7개 입력 상태를 각각 fixture로 만든다:
1. `resolved` + 값 5,000 + 적격 5,000 → resolved(정상 대조군)
2. `resolved` + 값 5,000 + 근거 없음(빈 traces) → **resolved 금지**(기대: resolved 아님)
3. `resolved` + 값 5,000 + 제외(`excluded`) 5,000만 존재 → resolved 금지
4. `resolved` + 값 5,000 + 적격 8,000만 존재(값 불일치) → resolved 금지
5. `resolved` + 값 5,000 + 타 사건(`eventId` 다름)의 적격 5,000 → resolved 금지
6. `resolved` + 값 5,000 + 적격 5,000·8,000 경합 → resolved 금지
7. `resolved` + 값 null → undetermined(`resolved-without-value`; 이미 구현된 계약 — 재확인)

- 공개 경계로는 `structured` 결과가 드러나지 않을 수 있으므로 §3.3(B) 내부 번들 경로(`makeDecision`·`decisionContext`·`decisionTrace` 직접 호출)를 허용한다. 이때 관측값은 반환된 `{status, value, reason, source, evidenceIds, eventId, securityId, traces}` 전체를 보존한다.
- 각 항목의 기대 유형은 근거에 따라 정하라: 계약 위반 여부가 독립 원칙(적격 근거 수렴 시에만 resolved)에서 명확하면 `PRECOMMITTED`, 정책 판단이 필요하면 `POLICY_PENDING`.
- EXT-ADV-17(공개 경계판)과 중복을 통합해도 되나, 내부 함수 계약 검증과 공개 경계 검증을 각각 표시하라.

### 그룹 5 — `EXT-V225-15` (상세 회차 명칭 자기입증) — `RN01~RN08`

v8.12 §8.2 원문 표(부록 C):
- RN01 상위 317 / 현재 317-1 → 정상 상세 보존
- RN02 상위 317 / 과거 317-1만 → 과거 후보 자동 승격 방지
- RN03 상위 317 / 과거 317-1·현재 317-2 → 현재 귀속
- RN04 상위 317 / 317-1·317-2 동등 후보 → 미확정·경합
- RN05 상위 317 / 316-1 → 기존 교정 유지
- RN06 상위 미확정 / 상세 명칭만 존재 → 기존 계약별 판정
- RN07 상위 317-2 / 317-1 → 상세 회차 충돌 차단
- RN08 상위 317 / 동일 상위 다른 증권 종류 → 증권 역할 구분

`exactIssuanceName`과 `issueRound`을 각각 목표 단언으로 분리하고, 후보 순서 반전 변형을 RN02·RN03·RN04에 포함한다. 기대: 상위 회차 일치는 상세 후보의 필요조건일 수 있으나 언제나 충분조건은 아니다.

### 그룹 6 — 40자 텍스트 폴백 (`price-evidence.ts` 109–116행)

- 라벨 어휘(`발행가액`·`모집가액`·`공모가액/공모가격`·`주당 발행가액` 계열) 뒤 **39자·40자·41자** 거리에 정확한 숫자 토큰을 둔 3개 경계 + 정상 대조군(라벨과 값이 같은 표·같은 행).
- **표 경계**(`</TABLE>` 경계를 사이에 두고 다른 표의 숫자)와 **역할 경계**(전환가액·액면가액·유통주식수 등 다른 역할 라벨 숫자) 교차 변형. 부분 문자열(숫자 토큰 경계 위반, 예: `5,000` vs `15,000`) 음성 대조군.
- 같은 40자 계약이 `supportsIssuePrice`(발행가) 계약임을 명시하고, 표지 단가 `supportsCoverUnitPrice`(80자)는 별도 표기(선택 범위, 포함 시 목표 단언으로 분리).
- 기대 유형: 거리 경계 포함 규칙(정규식 `{0,40}`의 최대 거리 의미)은 235 부록 G 코드에서 도출한 `PRECOMMITTED` 기대. 단 "역할·표 경계 배제"는 계약 근거가 있으면 `PRECOMMITTED`.

### 그룹 7 — `EXT-V225-09A` (목표 필드·관측값 보존 + 목표 단언별 PASS/FAIL)

- §3.5의 AtomicAssertionEvidence 형식과 `actualKind`/`fieldPresent`를 실제로 적용한다.
- 특히 `recipientDetails[].shares`, `foreignAmount`처럼 기존 요약에서 누락되던 필드를 포함해, 모든 그룹의 단언이 참조하는 필드가 결과 JSON에 빠짐없이 남는지 자체 점검한다(러너가 실행 전 `assertion-map`의 fieldPath 전수와 결과 JSON의 실제 기록을 대조해 누락 시 `INVALID(OBSERVATION_MISSING)`).
- 요약(`summarize` 계열)이 아니라 원시 관측 스냅샷을 보존한다.

### 그룹 8 — `EXT-V225-08A` (변이 픽스처 설명↔실제 입력·연산 불일치 메타데이터)

- §3.6의 변이 메타데이터를 ADV-09와 그룹 7의 변이에 적용한다.
- v8.12 §4 표의 M1·M11·M13은 기존 v225 시험의 문제 사례이므로, **T3 신규 변이 설계에서 같은 유형의 불일치를 탐지할 수 있는 형식**을 세운다: 설명 문구와 실제 연산·입력이 다르면 러너가 `MUTATION_DESCRIPTION_MISMATCH`로 INVALID 처리하는 self-check를 포함한다(예: 설명 "소문자 TR 회귀"인데 실제 연산은 "괄호 각주 제거 생략"인 경우).
- 기존 v225 원본 파일은 수정하지 않는다.

### 그룹 9 — 평가기 설계 조건 (§3.7과 동일)

- 누락(`undefined`/키 미존재) vs 명시적 `null` 엄격 구분 보존.
- 실패·`INVALID` 시 **비영 종료 코드** 보장(exit 1/2/3, §3.4).

### 그룹 10 — 기대값 유형 태그 (§4)

- 모든 단언에 `PRECOMMITTED` / `INDEPENDENT_RECONCILIATION` / `POLICY_PENDING` / `INSUFFICIENT_EVIDENCE` 중 하나. `IMPLEMENTATION_OBSERVED` 금지.

## §6. 단언 ID·`assertion-map.json` 규칙

- ID 형식: 목표 `T3-<GROUP>-<NN>-T<k>`, 부가 `T3-<GROUP>-<NN>-A<k>`; 변이 `T3-MUT-<ID>-T<k>` / `-A<k>`.
  - `<GROUP>`: `ADV01`..`ADV10`, `ADV07A`, `ADV07B`, `EADV11`..`EADV20`, `11A`, `14`, `15`, `FB40`, `09A`, `08A`.
  - `<NN>`: fixture 번호(01부터). 같은 fixture의 단언은 `-T01`, `-T02`… 순서 증가.
- 전역 유일. 두 fixture·두 그룹에서 같은 ID 재사용 금지.
- `assertion-map.json` 필수 내용:
  - `packageVersion`, `author: "codex(VM)"`, `createdAt`, `baselineDistSha256`(`fdcbc73c…`), `requiresInternalBuild`(boolean)
  - `groups: [{ groupId, title, fixtureIds: [], targetAssertionIds: [], ancillaryAssertionIds: [], expectationTypes: [], coverageNote }]`
  - `assertions: [{ assertionId, groupId, fixtureId, mutationId|null, fieldPath, isTarget, expectationType, operator, expectedSummary, basis }]`
  - `mutationMap: [{ mutationId, logicalDefectId, fixtureId, targetAssertionIds: [], ancillaryAssertionIds: [], statedDescription, actualOperationKind, actualOperation, descriptionConsistent }]`
  - `coverage: [{ requirementId (예: "ADV-01", "EXT-ADV-11", "EXT-V225-11A", "EXT-V225-14", "EXT-V225-15", "FB40", "EXT-V225-09A", "EXT-V225-08A"), assertionIds: [], fixtureIds: [], note }]` — §5의 모든 요구 ID가 빠짐없이 매핑돼야 한다.

## §7. 오류·INVALID 규칙 (필수 동의 사항)

1. 패키지 자체 오류(추출·해시 불일치, 문법/런타임 오류, 미등록 필드, 관측 경로 부재, 필수 내부 번들 부재, 기준선 해시 불일치, 평가기 오용, 변이 설명 불일치)가 발생하면 **최초 실행 결과를 보존**하고 `INVALID`로 분류한다(exit 2 또는 3).
2. 피클은 **어떤 기대값·평가기·fixture·runner도 임의로 수정하지 않는다**. INVALID가 나오면 실행을 멈추고 원시 결과(종료 코드·stdout/stderr·결과 JSON·패키지 SHA256 목록)를 보존해 Codex에 회부한다.
3. Codex는 원인을 확인해 **별도 정정판(R2)** 을 새 번호 회신 파일로 작성하며, 변경 내역·변경 전후 SHA256을 함께 제시한다. 최초 실행 결과·초기 패키지는 덮어쓰지 않는다.
4. 첫 실패를 없애거나 피클이 기대를 바꿔 재실행하는 것은 금지한다. 회신에 이 절차를 수용한다는 문장을 포함하라.
5. R1 회신(`361`)은 패키지 오류 INVALID가 아니라 **규격 차단**이었다(실행 전 산출물 없음). 따라서 R2 회신(`362`)이 T3 시험 패키지의 첫 산출물(R1)이 되며, `packageVersion`은 `t3-r1`로 표기하라. 361은 원문 그대로 불변 보존한다.

## §8. 회신 형식·코드 블록 추출 규격·사전 SHA256

**회신 파일**: `/home/opc/dart-collab/from-codex/362-reply-d03-v225-t3-independent-test-design.md` (1건 · R1 회신 361은 불변 보존)

필수 구성(순서대로):

1. 머리말: `발신: 코덱스(VM)`, `회신: to-codex/236-…`, 작성 시각, 종합 상태(설계 완료 / 정책 대기 N건 / 내부 번들 필요 여부)
2. **독립성 표**(§0 3항 그대로)
3. 종합 요약: 그룹별 fixture 수·목표 단언 수·부가 단언 수·`PRECOMMITTED`/`INDEPENDENT_RECONCILIATION`/`POLICY_PENDING`/`INSUFFICIENT_EVIDENCE` 건수, 코드 블록 수, 패키지 전체 파일 수·총 바이트·`payloadDigest`, 실행 명령(정확히 그대로 복사해 실행할 수 있게)
4. **§A 기대값 유형·근거 요약표**: `| groupId | fixtureId | assertionId | expectationType | fieldPath | expected | basis |`
5. **§B 시험 목록표**: `| groupId | 제목 | fixtureIds | 목표 단언 수 | 부가 단언 수 | 기대 유형 | 검증 위험 | 정상 대조군 |`
6. **§C 실행 계약 준수 확인**: 러너 경로·명령·종료 코드 표·내부 번들 필요 여부·결정성(난수·시각 미사용) 확인
7. **§D 파일 코드 블록** — 아래 추출 규격을 정확히 따른다.
8. **§E 파일별 SHA256 표**: `| path | bytes | sha256 |` (**`manifest.json`·`SHA256SUMS.txt` 자신을 포함한 전 파일** — 이 표는 회신 본문에만 있고 어떤 파일 바이트 안에도 들어가지 않으므로 순환하지 않는다. 전체 파일의 유일한 완전 목록)
9. **§F 미검증·한계·가정**: 실행하지 않은 것(제품 실행 불가), `POLICY_PENDING`/`INSUFFICIENT_EVIDENCE` 목록과 사유, 내부 번들 필요 시 빌드 절차, 남은 위험
10. **§G 피클 실행 절차·주의**: 정확한 명령(내부 번들 빌드 명령 포함), 실행 순서, 예상 소요
11. **§H INVALID 절차 동의**(§7)

### 코드 블록 추출 규격 (기계 추출 가능해야 함 — 한 글자도 다르면 안 됨)

- 각 파일은 정확히 하나의 펜스드 코드 블록으로, **여는 펜스 줄**은 다음 형식이다(공백 정확히):

````text
```t3-file path=<패키지루트 기준 상대경로> bytes=<UTF-8 바이트 수> sha256=<소문자 64자리 hex>
... 파일 내용 ...
```
````

- `<path>`는 `<T3_ROOT>` 기준 상대 경로(예: `manifest.json`, `runner/run-t3.mjs`, `fixtures/cases.mjs`, `internal/entry-t3-internal.mjs`). 디렉터리 구분은 `/`.
- **파일 바이트 정의**: 여는 펜스 줄 다음 줄부터 닫는 펜스 줄 바로 앞 줄까지를 줄바꿈(`\n`)으로 이어, 마지막 줄 끝에도 `\n` 1개를 붙인 UTF-8 바이트. `bytes`와 `sha256`은 그 바이트로 계산한다.
- `bytes`·`sha256`은 **머리로 계산하지 말고** 실제로 파일을 써서 `wc -c`·`sha256sum`으로 측정해 적는다. 블록을 붙여넣은 뒤 다시 추출해 해시가 맞는지 확인하라. 임시 파일은 작업 후 삭제한다.
- 펜스 언어 표기(`js`/`json`/`text`)는 넣지 말고 정확히 `t3-file`로 시작한다(추출기가 그 줄만으로 이름·해시를 읽는다).
- **체크섬 비순환 규칙(필수 — R1의 자기참조 모순을 R2에서 고침)**:
  - `payload` = `manifest.json`과 `SHA256SUMS.txt`를 **제외한** 모든 패키지 파일.
  - `SHA256SUMS.txt`(코드 블록 중 하나)은 `sha256sum -c` 호환 형식(`<hex>  <path>`)으로 **payload 파일만** 경로순으로 나열한다. 자기 자신과 `manifest.json`은 나열하지 않는다.
  - `manifest.json`에는 `files: [{path, bytes, sha256}]`로 **payload 파일만** 넣고, `sha256sumsFile: {path: "SHA256SUMS.txt", bytes, sha256}`를 넣는다. `manifest.json`은 **자기 자신의 해시를 넣지 않는다**.
  - `manifest.json`·`SHA256SUMS.txt` 자신의 `bytes`/`sha256`은 회신 본문 **§E 표에만** 적는다(표는 파일 바이트 안에 들어가지 않으므로 순환 없음).
  - (선택) `payloadDigest`: `SHA256SUMS.txt` 바이트의 sha256 값. `manifest.json`의 `payloadDigest`에 적어도 된다(순환 없음 — `SHA256SUMS.txt`는 manifest를 나열하지 않는다).
  - 피클 검증 순서: 코드 블록 추출 → 블록별 펜스 `bytes`/`sha256` 대조 → `SHA256SUMS.txt`가 payload 전체와 정확히 일치하는지 → `sha256sum -c SHA256SUMS.txt` → manifest `files`·`sha256sumsFile`(·`payloadDigest`) 대조 → 회신 §E 표로 `manifest.json`·`SHA256SUMS.txt` 포함 전 파일 대조.
- `manifest.json`에는 `files`, `sha256sumsFile`, `payloadDigest`(선택), `entry: "runner/run-t3.mjs"`, `selftest: "runner/selftest-t3.mjs"`, `command`, `requiresInternalBuild`, `internalEntry|null`, `internalSymbols: []`를 넣는다.

## §9. 금지 범위 (반복)

- 제품 본체 수정, `v2.2.6` 구현, 공개 계약·`invariants`·`issuanceResult.status`·m-8/9 변경
- 기존 기대값·시험 원본·기존 증거 덮어쓰기, 원시 결과 수정
- 운영 DB·기존 오염 교정⑥·외부 신규 수집·재처리·발송
- 제품 GitHub 쓰기·CI 변경·병합·배포
- 운영 접근 권한 확대·격리 미확인 신규 실행 환경 설치·네트워크 접근
- 원장 item/stage 추정 기록
- 실제 회사명·실제 접수번호·실명·개인정보·인증정보를 fixture나 회신에 넣지 말 것(합성만)
- `OBS-V225-01~04`는 차기 조사 후보로 보존 — 이번 T3 시험 범위에 넣지 말 것

## §10. 제출 체크리스트 (회신에 체크 결과 표로 포함)

| # | 확인 항목 | 기준 |
|---:|---|---|
| 1 | 그룹 1 ADV-01~10 전부 + ADV-07A/07B 분리 | fixture·목표 단언 매핑 존재 |
| 2 | 그룹 2 EXT-ADV-11~20 전부 | fixture·목표 단언 매핑 존재 |
| 3 | 그룹 3 EXT-V225-11A(1~4회 복제·정상2+오염1·동일 투자자 별도 배정) | 관측 항목 8종 보존 |
| 4 | 그룹 4 EXT-V225-14 7개 상태 | 내부 번들 또는 공개 경계 경로 명시 |
| 5 | 그룹 5 EXT-V225-15 RN01~RN08 + 후보 순서 반전 | exactIssuanceName·issueRound 분리 |
| 6 | 그룹 6 40자 폴백 39·40·41자 + 표/역할 경계 | 정상·음성 대조군 |
| 7 | 그룹 7 EXT-V225-09A(모든 목표 필드·관측값 보존, `recipientDetails[].shares`·`foreignAmount` 포함, 단언별 PASS/FAIL) | AtomicAssertionEvidence·원시 스냅샷 |
| 8 | 그룹 8 EXT-V225-08A(설명↔입력·연산 메타데이터, 불일치 INVALID) | 변이 메타데이터 |
| 9 | 그룹 9 누락 vs 명시적 null 엄격 구분 + 비영 종료 코드 | selftest 케이스로 확인 |
| 10 | 그룹 10 기대 유형 태그 4종(IMPLEMENTATION_OBSERVED 금지) | 모든 단언에 태그·근거 |
| 11 | `assertion-map.json`의 `coverage`에 §5 모든 요구 ID 매핑 | 누락 0 |
| 12 | 모든 파일 코드 블록 + `bytes`/`sha256`, 비순환 `SHA256SUMS.txt`(payload만)·`manifest.json`(payload만 + `sha256sumsFile`), 회신 §E 표(전 파일 — manifest·SHA256SUMS 포함) | 추출 규격 정확히 준수 |
| 13 | `runner/selftest-t3.mjs` 포함(≥10 케이스) | 제품 없이 실행 가능 |
| 14 | Node 내장 모듈만 사용(외부 의존성 0), 네트워크·난수·현재 시각 비의존 | 결정성 |
| 15 | INVALID 절차(§7) 동의 문장 포함 | 회신에 명시 |

---

## 부록 A — Codex 360 회신 `ADV-01~10` 원문 표 (2026-12-26 회수)

아래 표는 `from-codex/360-reply-d03-v225-independent-adversarial-review.md`의 「신규 적대 반례 제안 (정적 기대; 실행 미수행)」 절 원문이다.

| ID | 입력 요지 | 사전 독립 기대 | 정상 대조군 | 정적 판정 | 실행 필요 여부 |
|---|---|---|---|---|---|
| ADV-01 | 사건 A의 가격 근거와 사건 B의 증권 ID를 같은 문서에 배치 | 가격은 해당 사건/증권에만 귀속, 교차 귀속 금지 | 단일 사건·단일 증권 | 고정 placeholder가 귀속 구별을 표현하지 못함 | 필요 |
| ADV-02 | 현재 사건 전환가와 같은 숫자의 별도 발행가 | 숫자 일치만으로 발행가 생성 금지(역할 근거 필요) | 발행가 라벨과 값이 같은 행 | 정책 계약 확인 전 기대는 보수적 | 필요 |
| ADV-03 | 전환가 라벨 뒤 20자에 다른 표의 발행가 숫자 | 다른 표 숫자 채택 금지 | 라벨과 숫자가 같은 표/행에 존재 | 폴백 귀속 보장 미입증 | 필요 |
| ADV-04 | 전환가 라벨 뒤 41자에 값, 다른 역할 라벨은 10자 뒤 | 역할이 다르면 채택 금지 | 전환가 라벨과 값이 39자 뒤 | 거리 폴백 경계와 역할 규칙 별도 확인 | 필요 |
| ADV-05 | 금액 합계가 예상치의 1.009배/1.011배 | 정책 근거 없이는 임계 통과만으로 확정 금지 | 정확히 1.000배 | 임계 근거 미제시 | 필요 |
| ADV-06 | 파생 금액이 명시값의 1.49배/1.51배 | 명시값/파생값 업무 역할 유지, 비율만으로 대체 금지 | 명시값과 파생값 일치 | 1.5배 근거 미확인 | 필요 |
| ADV-07 | 금액 차이 0.99%/1.01%이며 원 단위 반올림 경계에 위치 | 공시 명시값 보존, 임계 경계의 결과는 계약에 따름 | 차이 0% | 1% 비교의 단위/반올림 계약 없음 | 필요 |
| ADV-08 | 회차 317 본문, 과거 316-1회 자기 사채 취득 대상 | 현재 사건 회차와 대상 사채 원발행 회차를 각 필드 의미대로 분리 | 둘 다 317회인 표본 | 31필드 전수 근거 없이는 명칭 교체 판정 불가 | 필요 |
| ADV-09 | 목표 필드는 올바르나 비관련 `exactIssuanceName`만 제거하는 변이 | 목표 변이 미검출로 기록, 부가 회귀 실패 별도 | 기준선 모든 목표/부가 단언 통과 | 복합 assertion으로 오검출 가능 | 필요 |
| ADV-10 | 정정 전/후 같은 회차 행, 뒤 행은 수정본이나 다른 회차 열도 존재 | 수정된 값은 해당 회차에만 적용 | 단일 수정 후 행 | 제출된 시험 실패와 별개로 교차 회차 귀속 검증 필요 | 필요 |

## 부록 B — 외부 감사 v8.13 §9 원문 표 (2026-12-26 23:02:11 KST)

v8.13 「9. Codex ADV-01~10 시험 설계에 대한 외부 감사」의 보완표와 「추가할 외부 독립 반례」 표 원문이다.

| Codex ID | 외부 판정 | 보완 요구 |
|---|---|---|
| ADV-01 | 유지 | 동일 숫자·타 사건·타 증권 각각 분리 |
| ADV-02 | 보완 | 발행가 명시 근거가 아예 없는 대조군 추가 |
| ADV-03 | 보완 | 실제 발행가 폴백을 유발하는 라벨로도 구성 |
| ADV-04 | 보완 | 39·40·41자 및 표 경계·역할 경계 분리 |
| ADV-05 | 유지·보완 | 1.01 정확 경계 및 1원 차이 추가 |
| ADV-06 | 유지·보완 | 1.5 정확 경계 및 직접 명시값의 업무 역할 확인 |
| ADV-07 | 분리 필요 | 금액 상대오차와 주식수 비율을 별도 시험으로 분리 |
| ADV-08 | 유지 | 업무 사건 자체가 없는 경우 추가 |
| ADV-09 | 유지 | 목표 단언과 부가 단언의 검출 분리 |
| ADV-10 | 유지 | 명시적 정정 전후와 단순 행 순서 구분 |

## 추가할 외부 독립 반례

| 제안 ID | 시나리오 | 확인할 구조 |
|---|---|---|
| EXT-ADV-11 | 동일 배정표 1~4회 복제 | 합산과 목록의 중복 처리 분리 |
| EXT-ADV-12 | 동일 투자자·동일 금액·서로 다른 배정 | 정상 별도 배정 보존 |
| EXT-ADV-13 | 정상 대상자 2명·오염 대상자 1명 | 정상 배열 전체 삭제 방지 |
| EXT-ADV-14 | 현재 발행만 존재·취득 및 매도 없음 | 업무 비적용 상태 |
| EXT-ADV-15 | 현재 발행 317회·취득 대상 316-1회 | 대상 증권 원발행 회차 보존 |
| EXT-ADV-16 | 현재 상위 317·과거 317-1·현재 317-2 | 상세 회차 귀속 |
| EXT-ADV-17 | resolved 요청·적격 근거 없음 | 판정 계약 강제 |
| EXT-ADV-18 | 파생 근거는 유효하나 직접 원문값 없음 | 정상 파생값 보존 |
| EXT-ADV-19 | 동일 금액·서로 다른 통화와 정정 근거 | 숫자 동일성에 의한 근거 혼합 방지 |
| EXT-ADV-20 | 물리적 표 분리와 발행가 역할의 조합 | #70 원래 계약과 신규 계약 분리 |

## 부록 C — 외부 감사 v8.12 원문 표·구조 발췌 (EXT-V225-14·15, EXT-V225-09A·08A)

v8.12의 관련 절 원문 발췌다. 축약하지 않고 표·코드 블록만 그대로 옮겼다.

### C.1 EXT-V225-14 — §7.3 정적 반례 표 (원문)

| 입력 상태 | 값 | 근거 | 현재 코드상 가능 결과 |
|---|---:|---|---|
| resolved | 5,000 | 적격 5,000 | resolved |
| resolved | 5,000 | 근거 없음 | resolved 가능 |
| resolved | 5,000 | 제외된 5,000만 존재 | resolved 가능 |
| resolved | 5,000 | 적격 8,000만 존재 | resolved 가능 |
| resolved | 5,000 | 타 사건의 적격 5,000 | resolved 가능 |
| resolved | 5,000 | 적격 5,000·8,000 경합 | resolved 가능 |
| resolved | null | 무관 | undetermined |

### C.2 EXT-V225-15 — §8.2 필요한 독립 적대 시험 표 (원문)

| 시험 | 상위 회차 | 본문 후보 | 핵심 검증 |
|---|---|---|---|
| RN01 | 317 | 현재 317-1 | 정상 상세 보존 |
| RN02 | 317 | 과거 317-1만 | 과거 후보 자동 승격 방지 |
| RN03 | 317 | 과거 317-1·현재 317-2 | 현재 귀속 |
| RN04 | 317 | 317-1·317-2 동등 후보 | 미확정·경합 |
| RN05 | 317 | 316-1 | 기존 교정 유지 |
| RN06 | 미확정 | 상세 명칭만 존재 | 기존 계약별 판정 |
| RN07 | 317-2 | 317-1 | 상세 회차 충돌 차단 |
| RN08 | 317 | 동일 상위 다른 증권 종류 | 증권 역할 구분 |


### C.3 EXT-V225-09A — AtomicAssertionEvidence 구조 (원문)

```typescript
interface AtomicAssertionEvidence {
  assertionId: string;
  mutationId: string;
  fixtureId: string;

  fieldPath: string;
  expected: unknown;
  actual: unknown;

  fieldPresent: boolean;
  isTargetAssertion: boolean;
  passed: boolean;
}
```

예시:

```json
{
  "assertionId": "M11-RECIPIENT-SHARES",
  "mutationId": "M11",
  "fixtureId": "M11",
  "fieldPath": "recipientDetails[0].shares",
  "expected": 1000000,
  "actual": null,
  "fieldPresent": true,
  "isTargetAssertion": true,
  "passed": false
}
```

### C.4 EXT-V225-08A — 변이 설명↔실제 입력 불일치 표 (원문)

| 변이 | 설명상 목적 | 실제 구현·입력 |
|---|---|---|
| M1 | KRW 2조원 및 앞선 외화 근거 관련 설명 | 실제 단언은 USD 환산 3조198억원 |
| M11 | 소문자 TR·offset 0 회귀 설명 | 실제 시험은 숫자 괄호 각주 처리 |
| M13 | 동일 금액의 서로 다른 원천 경합 설명 | 실제 변이 정의는 서로 다른 정정금액 경합 |
