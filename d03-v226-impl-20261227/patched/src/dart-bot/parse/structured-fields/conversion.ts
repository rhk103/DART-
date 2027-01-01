/**
 * 구조화 필드 **③-c 전환·행사·교환 조건** — `dart-client.ts`의 `extractStructuredFields` 몸통에서 분리
 * (2026-12-06 P2-4 Stage C, ROOT-PROBLEMS R2).
 *
 * 왜 —
 *   전환가액·전환주식수는 (1) 양식 코드(ACODE), (2) 발행 조건 표, (3) 정정사항 표,
 *   (4) 미상환 사채 표 순으로 정본이 바뀌고, 조달금액·발행가와 산술적으로 맞아야 한다.
 *   이 우선순위를 필드 조립과 분리해 한 곳에서만 정한다.
 */
import { acodeNumber as acodeNumberFrom, acodeValueEntries } from "../tables";
import {
  TRACE_PRECEDENCE,
  decisionContext,
  decisionTrace,
  makeDecision,
  type DecisionPolicy,
  type DecisionTrace,
  type DecisionStatus,
  type FieldDecision,
} from "../structured-decisions";
import { deriveScopeIdentity } from "../scope-identity";
import { currencySectionAt } from "./funding";
import type { StructuredContext } from "../structured-context";
import type { Correction } from "./correction";
import type { FundingCandidates, FundingResolution, FundsPurpose } from "./funding";
import type { IssuanceNumbers, IssuancePrices } from "./issuance";
import { extractConversionExercise, lastConsistentBondRowTerms, numericTableValue, pickConsistentShares, resolveRoundIdentity, roundMatchesDocument } from "../structured-readers";
import { stripMarkup } from "../../format";
import { IMPLIED_SHARES_FLOOR, PRICE_AMOUNT_TOL, RIGHTS_ISSUE_RECALC_TOL, DEGENERATE_SHARES_RATIO } from "../threshold-contracts";

export function readConversionRestrictions(state: StructuredContext & Correction) {
  const {
    documentText,
    mainDoc,
  } = state;
  const {
    correctionTableItems,
  } = state;
  const conversionRestriction = documentText.match(
    /사채\s*발행일로부터\s*(\d+\s*(?:년|개월))간\s*전환\s*청구권\s*행사\s*및\s*권면\s*분할\s*금지/,
  )?.[1] ?? null;
  const holdingRestriction = documentText.match(
    /사채권자의\s*본\s*사채\s*의무\s*보유[\s\S]{0,300}?행사기간\s*종료일까지[\s\S]{0,180}?발행\s*당시\s*인수금액의\s*(\d+%)\s*에\s*해당하는\s*본\s*사채를\s*미행사\s*상태로\s*보유하여야/,
  )?.[1] ?? null;
  const bondRestriction = [
    conversionRestriction ? `발행일로부터 ${conversionRestriction}간 전환청구권 행사 및 권면분할 금지` : null,
    holdingRestriction ? `매도청구권 행사기간 종료일까지 발행 당시 인수금액의 ${holdingRestriction} 미행사 보유` : null,
  ].filter((value): value is string => Boolean(value)).join(" · ") || null;
  const conversionExercise = extractConversionExercise(mainDoc);
  // 정정으로 **전환청구가 취소**된 공시는 행사 물량이 없다 — 정정사항 표의 `정정 후`가 `-`다
  // (육일씨엔에쓰 20261023900306: 행사주식수 `786,70` → `-`, 사유 `전환청구권 행사 취소`).
  // 그대로 두면 취소된 행사가 원장 주식수로 더해진다.
  const exerciseCanceled = correctionTableItems.some((item) =>
    /행사\s*주식수|전환\s*청구|행사주식/.test(String(item.field ?? "")) && /^[-－—]?$/.test(String(item.after ?? "").trim()));
  if (exerciseCanceled) {
    conversionExercise.shares = null;
    conversionExercise.amount = null;
  }
  return { conversionRestriction, holdingRestriction, bondRestriction, conversionExercise, exerciseCanceled };
}
export type ConversionRestrictions = ReturnType<typeof readConversionRestrictions>;

export function readConversionTerms(state: StructuredContext & IssuancePrices & IssuanceNumbers & FundsPurpose & FundingCandidates & FundingResolution & Correction & ConversionRestrictions) {
  const {
    documentText,
    acodeDocument,
    plainStockProspectus,
    mainDoc,
    isRightsIssueDocument,
    issueRound,
    detailedRoundKey,
  } = state;
  // v2.2.3(L2/M05): 현재 증권의 회차 정체성 — 열형·표 행 후보의 적격성을 먼저 가른다.
  const docRound = {
    summary: String(issueRound ?? "").match(/(\d+)/)?.[1] ?? null,
    detail: detailedRoundKey && detailedRoundKey.includes("-") ? detailedRoundKey.split("-")[1] ?? null : null,
  };
  // v2.2(EXT-V2-02·CE-13): `documentText.includes` 보정은 부분문자열 전문 검색을 폐기하고 현재 사건 구역만 본다.
  const scopeText = state.currentDocumentText ?? documentText;
  const scopeMainDoc = state.currentMainDoc ?? mainDoc;
  // 숫자 토큰 경계 일치 — `500,000` 이 `1,500,000` 의 부분 문자열로 통과하지 않게 한다(EXT-V22-04).
  const hasNumberToken = (haystack: string, formatted: string): boolean => {
    const escaped = formatted.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    return new RegExp(`(?<![\\d,])${escaped}(?![\\d,])`).test(haystack);
  };
  const {
    correctionTableItems,
    convertibleShareValues,
    resolvedFundingAmount,
    sharePriceForConsistency,
    convertibleSharesFallback,
    rightsIssueShares,
    firstIssueShares,
    firstIssuePrice,
    rightsIssuePrice,
    rightsIssueFundingAmount,
  } = state;
  /**
   * `(전환·행사·교환)가액은 청약일전 3거래일에 확정될 예정` — 이 신고서에는 발행 조건이 아직 없다.
   * 미상환 사채 표의 **과거 회차** 가액·주식수를 이 문서의 조건으로 쓰면 원장에 없는 약정이 생긴다
   * (대유에이피 20230516000217: 제9회 공모 BW 200억 행사가액 미정 — 미상환 표의 5,070원·158,356주가 들어왔다).
   */
  // v2.2.1(J6): 미확정 문구도 현재 사건 구역에서만 본다 — 과거 인용의 미확정 서술이 현재 조건을 막지 않는다.
  const conversionTermsUndetermined = /(?:전환|행사|교환)가액[^.]{0,80}?확정될\s*예정/.test(scopeText);
  // v2.2.6(U-R1d): 표시용 회차 문자열이 아니라 실제 사건·증권 스코프 식별자로 판정 컨텍스트를 만든다.
  const scopeIdentity = state.scopeIdentity ?? deriveScopeIdentity({
    attribution: state.attribution ?? null,
    issueRound: issueRound ?? null,
    detailedRoundKey,
  });
  const decisionCtx = decisionContext(scopeIdentity, "security");
  /** v2.2.6(U-R3a): 업무 역할·귀속 범위를 판정 생성 단일 경계에서 강제한다. */
  const conversionPricePolicy: DecisionPolicy = { roles: ["conversion-price"], requiredScope: "security" };
  const conversionSharesPolicy: DecisionPolicy = { roles: ["conversion-shares"], requiredScope: "security" };
  /**
   * v2.2.5(P05/AC05): ACODE 양식 값이 **타 사건(foreignEvent) 절** 안에 있으면 이 공시의 조건이 아니다.
   * ACODE 셀의 문서 오프셋을 텍스트 오프셋으로 옮겨 절 귀속만 본다(값을 다른 곳에서 재검색하지 않는다).
   */
  const acodeCodeInForeignSection = (code: string): boolean => {
    const entries = acodeValueEntries(acodeDocument, code).filter((entry) => entry.value && !/^[-－–—]$/.test(entry.value));
    const last = entries.at(-1);
    if (!last) return false;
    const fullText = stripMarkup(acodeDocument);
    const before = stripMarkup(acodeDocument.slice(0, last.index));
    const offset = before.length === 0 ? 0 : before.length + 1;
    if (offset > fullText.length) return false;
    return currencySectionAt(fullText, offset).foreignEvent;
  };
  const priceTraces: DecisionTrace[] = [];
  let priceStatus: DecisionStatus = "absent";
  let priceReason = "no-conversion-price-candidate";
  let priceSource = "extract";
  const resolvedConversionPrice = (() => {
    // v2.2.5(P05/AC08): 상류의 전환조건 미확정(`확정될 예정`)이 먼저다 — ACODE 양식 값이라도
    // 미확정 상태를 우회해 확정으로 승격하지 않는다.
    if (conversionTermsUndetermined && !plainStockProspectus) {
      priceStatus = "undetermined"; priceReason = "conversion-terms-undetermined"; priceSource = "upstream";
      return null;
    }
    // ACODE `EXE_PRC` — 이 사건의 양식 값일 때만 적격(타 사건 절 ACODE 는 제외).
    const coded = acodeNumberFrom(acodeDocument, "EXE_PRC");
    const codedValid = coded !== null && coded >= 100 && coded <= 5_000_000;
    if (codedValid) {
      const foreign = acodeCodeInForeignSection("EXE_PRC");
      priceTraces.push(decisionTrace({
        source: "acode:EXE_PRC", role: "conversion-price", value: coded,
        eligibility: foreign ? "excluded" : "eligible", evidenceId: "acode:EXE_PRC", ctx: decisionCtx,
        reason: foreign ? "acode-in-foreign-section" : "acode-exe-prc",
      }));
      if (!foreign) {
        priceStatus = "resolved"; priceReason = "acode-exe-prc"; priceSource = "acode:EXE_PRC";
        return coded;
      }
      priceStatus = "excluded"; priceReason = "acode-in-foreign-section"; priceSource = "acode:EXE_PRC";
    }
    // 정정으로 가액이 바뀐 공시는 **정정 후** 값을 쓴다. 정정사항 표의 `정정 전` 칸에 있는 옛 가액을
    // 먼저 읽으면 저장·원장에 폐기된 값이 남는다(모아데이타 20261113901992: 행사가액 1,751 → 8,755).
    const correctedPrice = (() => {
      for (const item of correctionTableItems) {
        const after = String((item as { after?: unknown }).after ?? "");
        const reason = String((item as { reason?: unknown }).reason ?? "");
        // 정정사항 표의 사유 칸이 라벨(`전환가액 (원/주)`)이고 정정 후 칸이 값 하나면 그것이 정정 후 가액이다
        // (국보 20200226003767: 2,223 → 1,838).
        if (/(?:전환|행사|교환)가액/.test(reason) && /^[\d,]+$/.test(after.trim())) {
          const value = Number(after.replace(/[^\d]/g, ""));
          if (Number.isFinite(value) && value >= 100 && value <= 5_000_000) return value;
        }
        // 정정 후 칸이 **문단**이면 그 안의 `전환가액의 조정한도는 액면가(500원)` 같은 문장을 가액으로 읽는다 —
        // 가액 표기는 짧은 칸에만 있다.
        if (after.length > 60) continue;
        const match = after.match(/(?:전환|행사|교환)가액[^\d]{0,14}([\d,]+)\s*원/);
        if (!match) continue;
        const value = Number(match[1]!.replace(/,/g, ""));
        if (Number.isFinite(value) && value > 0) return value;
      }
      return null;
    })();
    if (correctedPrice !== null) {
      priceTraces.push(decisionTrace({ source: "correction", role: "conversion-price", value: correctedPrice, eligibility: "eligible", evidenceId: "correction:conversion-price", ctx: decisionCtx, reason: "correction-after", precedence: TRACE_PRECEDENCE.explicitCorrection }));
      priceStatus = "resolved"; priceReason = "correction-after"; priceSource = "correction";
      return correctedPrice;
    }
    // 2026-12-01 인산가 20261201900876: 본문 4항이 "조정된 행사가액은 13,587원"이라고 명시했는데
    // 표의 옛 행사가(1,941원·1,359원)를 먼저 읽어 화면·원장에 병합 전 값이 남았다.
    // **본문이 명시한 조정가**가 표보다 우선한다.
    const candidates: number[] = [];
    // ① 본문이 "조정된 …가액은 N원"이라고 명시한 값 — 표보다 우선한다.
    const adjusted = scopeText.match(/조정된\s*(?:전환|행사|교환)가액(?:은|는)?\s*:?\s*([\d,]+)\s*원/);
    if (adjusted) {
      const value = Number(adjusted[1]!.replace(/,/g, ""));
      if (Number.isFinite(value) && value > 0) {
        candidates.push(value);
        priceTraces.push(decisionTrace({ source: "plaintext:adjusted", role: "conversion-price", value, eligibility: "eligible", evidenceId: "plaintext:adjusted", ctx: decisionCtx, reason: "adjusted-stated", precedence: TRACE_PRECEDENCE.explicitCurrentCondition }));
      }
    }
    // ② 발행 조건 표의 `전환·교환·행사가액 (원/주)` 칸 — 발행 조건의 정본이다.
    const tableCells: number[] = [];
    for (const m of scopeMainDoc.matchAll(/>\s*(?:[0-9.-]+\s*)?(?:전환|교환|행사)가액\s*\(원(?:\/주)?\)\s*</gi)) {
      if (m.index === undefined) continue;
      const rest = scopeMainDoc.slice(m.index + m[0].length);
      const cell = rest.match(/<(?:TD|TH|TE|TU)[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/i);
      if (cell) {
        const val = stripMarkup(cell[1]).trim();
        const num = Number(val.replace(/[^\d]/g, ""));
        if (Number.isFinite(num) && num > 0) tableCells.push(num);
      }
    }
    // 같은 표에 여러 값이 있으면 `가액 × 주식수 = 조달금액`이 맞는 칸을 고른다.
    const sharesForCheck = convertibleShareValues.find((value) => value !== null) ?? null;
    const consistentWithin = (list: number[]) => {
      if (list.length <= 1 || sharesForCheck === null || resolvedFundingAmount === null || resolvedFundingAmount < 100_000_000) return list[0];
      return list.find((candidate) => candidate > 0
        && Math.abs(candidate * sharesForCheck - resolvedFundingAmount) / resolvedFundingAmount <= PRICE_AMOUNT_TOL) ?? list[0];
    };
    if (tableCells.length > 0) candidates.push(consistentWithin(tableCells)!);
    // v2.2.2(K4/EXT-V221-11): 머리글 행이 역할 열(`전환가액(원)`·`전환가능주식수(주)`)을 가진 **열형 표**에서
    // 가격 열 값을 읽는다. 라벨과 값이 한 행에 붙은 표만 읽던 종전 경로는 열형 표의 정상 전환가액
    // (예: `회차 | 전환가액(원) | 전환가능주식수(주)` 아래 `10,000`)을 null로 두는 정상정보 손실이 있었다.
    // 역할 열이 확인된 표에서만 읽는다(무관 재무표의 숫자를 가격으로 읽지 않는다).
    // v2.2.3(L2/M05·EXT-V222-05): 열형 전환가격 후보를 숫자 배열로만 모으지 않는다 — 회차·행 근거를
    // 함께 보존하고, 현재 증권의 회차와 맞는 행만 적격으로 본다. 적격 후보가 갈리면 첫 값·산술 일치로
    // 자동 확정하지 않는다(경합 → 미채택).
    const columnarCandidates: Array<{ value: number; round: { summary: string; detail: string | null } | null }> = [];
    {
      const priceRole = /^(?:\d+(?:-\d+)?\.?)?(?:전환|행사|교환)(?:\((?:행사|전환|교환)\))?가액\(?원(?:\/주)?\)?$/;
      for (const tableXml of scopeMainDoc.split(/<\/TABLE>/i)) {
        let priceCol = -1;
        let roundCol = -1;
        let headerLen = -1;
        const tableCandidates: Array<{ value: number; round: { summary: string; detail: string | null } | null }> = [];
        let labelValueSeen = false;
        for (const row of tableXml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
          const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
            .map((cell) => stripMarkup(cell[1]).replace(/[\u00a0]+/g, " ").trim());
          if (cells.length === 0) continue;
          const compact = cells.map((cell) => cell.replace(/\s+/g, ""));
          const pIdx = compact.findIndex((cell) => priceRole.test(cell));
          let labelValueRow = false;
          if (pIdx >= 0 && compact.length >= 2) {
            // 라벨-값 한 행(`전환가액 (원) | 10,000`)은 머리글이 아니다 — 바로 다음 칸이 숫자면 그 행은 위 tableCells가 읽는다.
            // 합병보정 표(`합병비율`·`조정후 전환가액`)의 가격 열은 현재 발행 조건이 아니다 — 합병보정 경로가 따로 판정한다.
            const mergerTableHeader = compact.some((cell) => /합병|조정\s*후/.test(cell));
            const nextCell = compact[pIdx + 1];
            labelValueRow = nextCell !== undefined && /^[\d,]+$/.test(nextCell.replace(/,/g, ""));
            if (mergerTableHeader) { priceCol = -1; roundCol = -1; headerLen = -1; continue; }
            // v2.2.6(U-R1b 정합): 라벨-값 행이 머리글보다 **먼저** 오는 표에서도 "그 표에 라벨-값 행이 있으면
            // 그 값이 정본"(열형 후보 미채택) 규칙이 성립하도록, priceCol 확인보다 먼저 기록한다.
            if (labelValueRow) labelValueSeen = true;
            if (!labelValueRow) {
              priceCol = pIdx;
              roundCol = compact.findIndex((cell) => /^(?:회차|발행\s*회차|구분)$/.test(cell));
              headerLen = compact.length;
              continue;
            }
          }
          if (priceCol < 0) continue;
          // v2.2.4(P05): 라벨-값 행(`전환가액(원) | 8,000`)은 열형 데이터가 아니다 — 열 위치가 어긋나
          // 가격 열 자리의 다른 열 숫자를 가격으로 읽지 않는다(라벨-값 경로가 따로 읽는다).
          if (labelValueRow) { labelValueSeen = true; continue; }
          // 다른 머리글 행을 만나면 역할 열 상태를 버린다(같은 표 안의 다른 구획 열을 가격으로 읽지 않는다).
          if (compact.some((cell) => /^(?:구분|회차|종류|항목|계정과목|과목|내역|발행회차)$/.test(cell))) { priceCol = -1; roundCol = -1; headerLen = -1; continue; }
          // v2.2.4(P05): 병합(ROWSPAN·COLSPAN)으로 칸이 밀린 행은 열 위치가 어긋난다 — 가격 열 자리의
          // 숫자를 가격으로 읽지 않는다.
          if (headerLen >= 0 && compact.length !== headerLen) continue;
          const raw = compact[priceCol]?.replace(/,/g, "");
          if (!raw || !/^\d+$/.test(raw)) continue;
          const value = Number(raw);
          if (!Number.isFinite(value) || value < 100 || value > 5_000_000) continue;
          const round = roundCol >= 0 ? resolveRoundIdentity(compact[roundCol]) : resolveRoundIdentity(compact[0]);
          tableCandidates.push({ value, round });
        }
        // 같은 표에 라벨-값 행이 있으면 그 값이 정본이다(열형 후보를 이 표에서 채택하지 않는다).
        if (!labelValueSeen) columnarCandidates.push(...tableCandidates);
      }
    }
    const eligibleColumnar = columnarCandidates.filter((candidate) => roundMatchesDocument(candidate.round, docRound) !== false
      // v2.2.4(P05/B03): 문서 회차가 입증되지 않았는데 회차를 단 표의 행이면, 그 행이 현재 증권의
      // 조건임을 입증할 수 없다 — 과거 회차 표의 가액을 현재 가격으로 자동 채택하지 않는다.
      && !(docRound.summary === null && candidate.round !== null));
    const columnarPrices = [...new Set(eligibleColumnar.map((candidate) => candidate.value))];
    if (columnarPrices.length === 1) {
      candidates.push(columnarPrices[0]!);
      priceTraces.push(decisionTrace({ source: "columnar:round-match", role: "conversion-price", value: columnarPrices[0]!, eligibility: "eligible", evidenceId: "columnar:conversion-price", ctx: decisionCtx, reason: "columnar-eligible", precedence: TRACE_PRECEDENCE.roundScopedEvidence }));
    }
    // v2.2.4(P05/P01): 적격 열형 후보가 상충하면 미확정(conflict)이다 — 뒤의 일반 표·평문 폴백으로
    // 되살리지 않는다(첫 값·다른 표로의 우회 금지).
    if (columnarPrices.length > 1) {
      priceStatus = "conflict"; priceReason = "columnar-conflict"; priceSource = "columnar:round-match";
      return null;
    }
    const tableValue = numericTableValue(scopeMainDoc, /(?:전환|교환|행사)가액\s*\(원(?:\/주)?\)|(?:전환|교환|행사)가액/);
    if (tableValue !== null && tableValue > 0) candidates.push(tableValue);
    // ③ 마지막 »— 다른 사채를 설명하며 인용한 문장(상환대상 사채 설명 등). 표에 값이 없을 때만 쓴다.
    // v2.2(10-A-3): `최대 리픽싱(70%)이 되었을 때 행사가액은 3,625원` 처럼 가정·최대 시나리오 문장은
    // 현재 행사가액 후보가 아니다(문맥의 리픽싱·가정 표지를 확인한다).
    // v2.2.1(J6/M06): 평문 문장 폴백은 **현재 사건 구역**에서만 읽는다 — 과거 인용의 `전환가액은 5,000원` 이
    // 현재 확정값이 되지 않는다. 같은 구역에 서로 다른 평문 가격이 둘 이상이면 경합으로 미확정(null).
    const looseValues: number[] = [];
    for (const loose of scopeText.matchAll(/(?:전환|행사|교환)가액(?:은|는)\s*([\d,]{4,})\s*원/g)) {
      const at = loose.index ?? 0;
      const around = scopeText.slice(Math.max(0, at - 60), at + (loose[0]?.length ?? 0) + 30);
      if (/리픽싱|최대\s*전환|될\s*때|되었을\s*때|될\s*경우|경우의\s*(?:가액|가격)|최저\s*조정|최대\s*행사/.test(around)) continue;
      const value = Number(loose[1]!.replace(/,/g, ""));
      if (Number.isFinite(value) && value > 0 && !looseValues.includes(value)) looseValues.push(value);
    }
    if (candidates.length > 0) {
      priceStatus = "resolved";
      priceReason = priceTraces.length > 0 ? priceTraces[0]!.reason : "table-candidate";
      priceSource = priceTraces.length > 0 ? priceTraces[0]!.source : "table";
      if (!priceTraces.some((trace) => trace.value === candidates[0]!)) {
        // v2.2.6(U-R3a): 발행조건 표의 라벨-값 칸(전환가액 (원) | N원)은 그 문서의 명시 현재 조건이다 —
        // 같은 스코프의 열형(회차 일치) 후보보다 높은 해소 근거를 가진다(V222-31·IND224-20 계약 유지).
        priceTraces.push(decisionTrace({ source: "table", role: "conversion-price", value: candidates[0]!, eligibility: "eligible", evidenceId: "table:conversion-price", ctx: decisionCtx, reason: "table-candidate", precedence: TRACE_PRECEDENCE.explicitCurrentCondition }));
      }
      return candidates[0]!;
    }
    if (looseValues.length === 1) {
      priceStatus = "resolved"; priceReason = "plaintext-stated"; priceSource = "plaintext";
      priceTraces.push(decisionTrace({ source: "plaintext", role: "conversion-price", value: looseValues[0]!, eligibility: "eligible", evidenceId: "plaintext:conversion-price", ctx: decisionCtx, reason: "plaintext-stated" }));
      return looseValues[0]!;
    }
    if (looseValues.length > 1) {
      // 복수 평문 후보 — `가액 × 주식수 = 조달금액` 으로 하나만 입증되면 그 값, 아니면 경합(미확정).
      const sharesCheck = convertibleShareValues.find((value) => value !== null) ?? null;
      if (sharesCheck !== null && resolvedFundingAmount !== null && resolvedFundingAmount >= 100_000_000) {
        const consistent = looseValues.filter((candidate) => Math.abs(candidate * sharesCheck - resolvedFundingAmount) / resolvedFundingAmount <= PRICE_AMOUNT_TOL);
        if (consistent.length === 1) {
          priceStatus = "resolved"; priceReason = "plaintext-consistent-with-shares"; priceSource = "plaintext";
          priceTraces.push(decisionTrace({ source: "plaintext", role: "conversion-price", value: consistent[0]!, eligibility: "eligible", evidenceId: "plaintext:conversion-price", ctx: decisionCtx, reason: "plaintext-consistent-with-shares" }));
          return consistent[0]!;
        }
      }
      priceStatus = "conflict"; priceReason = "plaintext-conflict"; priceSource = "plaintext";
      return null;
    }
    if (priceStatus !== "excluded") { priceStatus = "absent"; priceReason = "no-conversion-price-candidate"; }
    return null;
  })();
  // 전환가액 판정은 문서 유형과 무관하게 실제 추출 결과를 그대로 담는다(비적용 정리는 후처리
  // `stripBondTermsOfStockProspectus`·`stripTermsOfNonConvertibleBonds`가 맡는다 — 기존 계약 유지).
  const conversionPriceDecision: FieldDecision<number> = makeDecision(
    priceStatus === "absent" && resolvedConversionPrice !== null ? "resolved" : priceStatus,
    resolvedConversionPrice,
    priceReason,
    priceSource,
    decisionCtx,
    priceTraces,
    conversionPricePolicy,
  );
  if (process.env.V226_DEBUG) console.error('[V226-DEC] price', JSON.stringify({ status: conversionPriceDecision.status, reason: conversionPriceDecision.reason, value: conversionPriceDecision.value, ctx: { e: decisionCtx.eventId, s: decisionCtx.securityId, ep: decisionCtx.eventProven, sp: decisionCtx.securityProven }, traces: priceTraces.map((t) => ({ src: t.source, role: t.role, v: t.value, el: t.eligibility, e: t.eventId, s: t.securityId, eid: t.evidenceId })) }));
  // v2.2.1(J6/J7): 평문 가격 후보가 둘 이상 상충해 미확정(null)으로 남은 경우 — 후처리(합병보정)가 이
  // 미확정 사유를 사후 확정으로 승격하지 않도록 사실을 올린다.
  const conversionUndeterminedConflict = (() => {
    const coded = acodeNumberFrom(acodeDocument, "EXE_PRC");
    if (coded !== null && coded >= 100 && coded <= 5_000_000) return false;
    if (conversionTermsUndetermined && !plainStockProspectus) return false;
    if (resolvedConversionPrice !== null) return false;
    const corrected = correctionTableItems.some((item) => {
      const after = String((item as { after?: unknown }).after ?? "");
      return after.length <= 60 && /(?:전환|행사|교환)가액[^\d]{0,14}[\d,]+\s*원/.test(after);
    });
    if (corrected) return false;
    const loose = [...scopeText.matchAll(/(?:전환|행사|교환)가액(?:은|는)\s*([\d,]{4,})\s*원/g)]
      .filter((m) => {
        const at = m.index ?? 0;
        const around = scopeText.slice(Math.max(0, at - 60), at + m[0].length + 30);
        return !/리픽싱|최대\s*전환|될\s*때|되었을\s*때|될\s*경우|경우의\s*(?:가액|가격)|최저\s*조정|최대\s*행사/.test(around);
      })
      .map((m) => Number(m[1]!.replace(/,/g, "")))
      .filter((v) => Number.isFinite(v) && v > 0);
    return new Set(loose).size > 1;
  })();
  const primaryConvertibleShares = pickConsistentShares(
    convertibleShareValues,
    sharePriceForConsistency ?? resolvedConversionPrice,
    resolvedFundingAmount,
  ) ?? convertibleSharesFallback;
  // 발행 조건 표(단가×주식수=조달금액)가 이미 맞으면 미상환 표(현재 조정된 전환가·주식수)로
  // 덮지 않는다. 미상환 표는 리피싱된 후 값이라 발행 당시 조건과 다르다(2026-11-20 씨엔플로스).
  const primarySharesConsistent = primaryConvertibleShares !== null
    && resolvedConversionPrice !== null && resolvedConversionPrice > 0
    && resolvedFundingAmount !== null && resolvedFundingAmount >= 100_000_000
    && Math.abs(resolvedConversionPrice * primaryConvertibleShares - resolvedFundingAmount) / resolvedFundingAmount <= PRICE_AMOUNT_TOL;
  /**
   * v2.2.5(P05/P07): 전환주식수 판정을 후보(ACODE·열형/행·명시 수량)별 적격성과 함께 내린다.
   *  · 상류 전환조건 미확정은 ACODE 도 우회 채택하지 않는다(AC08).
   *  · 타 사건 절 ACODE 는 제외한다(AC05).
   *  · ACODE 와 현재 회차 행(산술 일치)의 값이 다르면 경합(미확정) — 한쪽을 우선 채택하지 않는다(AC03·AC07).
   *  · 같은 표 행의 가격이 확정 전환가액과 다른 행의 수량만 살려 쓰지 않는다(EXT-V224-14).
   */
  const shareTraces: DecisionTrace[] = [];
  let sharesRowConflict = false;
  let sharesRowValues: number[] = [];
  const resolvedConvertibleShares = (() => {
    if (conversionTermsUndetermined && !plainStockProspectus) {
      return null;
    }
    const coded = acodeNumberFrom(acodeDocument, "STK_CNT");
    const codedValid = coded !== null && coded > 0;
    if (codedValid) {
      const foreign = acodeCodeInForeignSection("STK_CNT");
      shareTraces.push(decisionTrace({
        source: "acode:STK_CNT", role: "conversion-shares", value: coded,
        eligibility: foreign ? "excluded" : "eligible", evidenceId: "acode:STK_CNT", ctx: decisionCtx,
        reason: foreign ? "acode-in-foreign-section" : "acode-stk-cnt",
      }));
    }
    const acodeShares = codedValid && !acodeCodeInForeignSection("STK_CNT") ? coded : null;
    const rowDiagnostics: { conflict?: boolean; sharesValues?: number[] } = {};
    const rowTerms = resolvedFundingAmount !== null && resolvedFundingAmount >= 100_000_000
      ? lastConsistentBondRowTerms(scopeMainDoc, resolvedFundingAmount, docRound, rowDiagnostics)
      : null;
    sharesRowConflict = rowDiagnostics.conflict === true;
    sharesRowValues = rowDiagnostics.sharesValues ?? [];
    const rowPriceConsistent = rowTerms !== null
      && (conversionPriceDecision.status !== "resolved" || rowTerms.price === conversionPriceDecision.value);
    if (rowTerms) {
      // v2.2.5(EXT-V224-14): 같은 행의 가격이 확정 전환가액과 다르면 사유를 남긴다(추적).
      //  다만 수량은 같은 행 TermLink(회차 일치·산술 일치)의 근거로 남긴다 — 기존 계약(V222-31) 유지.
      shareTraces.push(decisionTrace({
        source: "table-row:round-match", role: "conversion-shares", value: rowTerms.shares,
        eligibility: "eligible", evidenceId: `table-row:${rowTerms.price}:${rowTerms.shares}`, ctx: decisionCtx,
        reason: rowPriceConsistent ? "row-round-and-price-consistent" : "row-termlink-arithmetic-consistent-price-differs",
        precedence: TRACE_PRECEDENCE.roundScopedEvidence,
      }));
    }
    const rowShares = rowTerms ? rowTerms.shares : null;
    const primaryShares = primarySharesConsistent ? primaryConvertibleShares : null;
    if (primaryShares !== null) {
      shareTraces.push(decisionTrace({ source: "convertible-shares", role: "conversion-shares", value: primaryShares, eligibility: "eligible", evidenceId: "convertible-shares", ctx: decisionCtx, reason: "shares-times-price-consistent", lineage: "arithmetic:price×shares=funding" }));
    }
    const distinct = [...new Set([acodeShares, rowShares, primaryShares].filter((value): value is number => value !== null))];
    if (distinct.length > 1) return null;
    // v2.2.5(P05/AC07): 표의 적격 조건이 서로 상충하는데 ACODE 값이 그 어느 후보와도 다르면
    // ACODE 단독으로 확정하지 않는다(경합). ACODE 값이 표 후보 중 하나와 같으면 그 값으로 본다(기존 계약 유지).
    if (sharesRowConflict && acodeShares !== null && !sharesRowValues.includes(acodeShares)) return null;
    if (distinct.length === 1) return distinct[0]!;
    // 후보 없음 — 기존 폴백(전환에 따라 발행할 주식 수 후보)은 남긴다.
    // v2.2.6(U-R3a): 폴백 값이 원문 표의 `전환에 따라 발행할 주식의 수` 칸(
    // convertibleShareValues)에서 온 것이면 그 라벨-값 칸을 적격 trace 로 남긴다(근거 없는 resolved 금지).
    // 산술 일치(primarySharesConsistent)로 trace 가 이미 있으면 중복으로 넣지 않는다.
    if (primaryConvertibleShares !== null && shareTraces.length === 0
      && convertibleShareValues.length > 0 && primaryConvertibleShares === convertibleShareValues.at(-1)) {
      shareTraces.push(decisionTrace({
        source: "convertible-shares-cell",
        role: "conversion-shares",
        value: primaryConvertibleShares,
        eligibility: "eligible",
        evidenceId: "convertible-shares:cell",
        ctx: decisionCtx,
        reason: "convertible-share-count-cell",
        precedence: TRACE_PRECEDENCE.explicitCurrentCondition,
      }));
    }
    return primaryConvertibleShares;
  })();
  const conversionSharesDecision: FieldDecision<number> = (() => {
    if (isRightsIssueDocument) {
      return makeDecision<number>("not-applicable", null, "rights-issue-document", "applicability", decisionCtx, [], conversionSharesPolicy);
    }
    if (plainStockProspectus) {
      return makeDecision<number>("not-applicable", null, "stock-prospectus", "applicability", decisionCtx, shareTraces, conversionSharesPolicy);
    }
    if (conversionTermsUndetermined) {
      return makeDecision<number>("undetermined", null, "conversion-terms-undetermined", "upstream", decisionCtx, shareTraces, conversionSharesPolicy);
    }
    if (resolvedConvertibleShares !== null) {
      const eligibleTraces = shareTraces.filter((trace) => trace.eligibility === "eligible" && trace.value === resolvedConvertibleShares);
      const source = eligibleTraces[0]?.source
        ?? (primarySharesConsistent ? "convertible-shares" : "convertible-shares-fallback");
      const reason = eligibleTraces[0]?.reason ?? (primarySharesConsistent ? "shares-times-price-consistent" : "convertible-shares-fallback");
      return makeDecision<number>("resolved", resolvedConvertibleShares, reason, source, decisionCtx, shareTraces, conversionSharesPolicy);
    }
    const exclusions = shareTraces.filter((trace) => trace.eligibility === "excluded");
    const conflictCandidates = [...new Set(shareTraces.filter((trace) => trace.eligibility === "eligible").map((trace) => trace.value))];
    if (conflictCandidates.length > 1 || (sharesRowConflict && shareTraces.some((trace) => trace.source === "acode:STK_CNT" && trace.eligibility === "eligible"))) {
      return makeDecision<number>("conflict", null, "conversion-shares-disagree", "candidates", decisionCtx, shareTraces, conversionSharesPolicy);
    }
    if (exclusions.length > 0) {
      return makeDecision<number>("excluded", null, exclusions[0]!.reason, exclusions[0]!.source, decisionCtx, shareTraces, conversionSharesPolicy);
    }
    return makeDecision<number>("absent", null, "no-conversion-shares-candidate", "extract", decisionCtx, shareTraces, conversionSharesPolicy);
  })();
  // 유상증자 본문 표가 발행가×주식수 = 자금조달액과 맞지 않는 경우(원문 자체 오기 포함)는
  // 조달금액/발행가로 주식수를 복원한다. 다보링크 2026-10-08은 본문에 주식수 691주(발행가와 같은 값)로
  // 적혀 있고, 정정사항 표의 정정 후 값·자금조달액은 2,501,000주다(2026-11-20).
  const resolvedRightsIssueShares = (() => {
    const shares = rightsIssueShares ?? firstIssueShares;
    if (!isRightsIssueDocument) return shares;
    /**
     * 정정사항 표의 `정정 후` 신주 수 × 발행가액이 조달금액과 정확히 맞으면 그 쌍이 정본이다 —
     * 본문 신주 수 칸에 발행가를 그대로 적은 원문 오기가 있다(다보링크 20261008000384:
     * 본문 `보통주식 (주) 691`(발행가) vs 정정 후 2,501,000주 × 691원 = 1,728,191,000원).
     */
    const correctedPairShares = (() => {
      let afterShares: number | null = null;
      let afterPrice: number | null = null;
      for (const item of correctionTableItems) {
        const label = `${String((item as { field?: unknown }).field ?? "")} ${String((item as { reason?: unknown }).reason ?? "")}`;
        const after = String((item as { after?: unknown }).after ?? "");
        if (/신주\s*(?:의\s*)?종류와\s*수|배정주식수/.test(label)) {
          const match = after.match(/보통주식\s*\(주\)[\s|]*([\d,]+)/);
          if (match) afterShares = Number(match[1]!.replace(/,/g, ""));
        }
        if (/발행\s*가액/.test(label) && /^[\d,]+$/.test(after.trim())) {
          afterPrice = Number(after.replace(/[^\d]/g, ""));
        }
      }
      if (afterShares === null || afterPrice === null || afterShares <= 0 || afterPrice <= 0) return null;
      const amount = resolvedFundingAmount;
      if (amount === null || amount < 100_000_000) return null;
      return Math.abs(afterShares * afterPrice - amount) / amount <= PRICE_AMOUNT_TOL ? afterShares : null;
    })();
    if (correctedPairShares !== null) return correctedPairShares;
    /**
     * 신주 수 칸에 **발행가를 그대로 적은 오기** — 표의 발행가와 신주 수가 같은 값이면 조달금액÷발행가가
     * 신주 수다(다보링크 20261008000384: 본문 `보통주식 (주) 691` = 발행가 691원,
     * 1,728,191,000원 ÷ 691원 = 2,501,000주 — 정정사항 표의 정정 후 값과 같다).
     */
    if (shares !== null && shares > 0) {
      const amount = resolvedFundingAmount;
      // 신주 수 × **본문에 적힌 발행가** 어느 것이 조달금액과 맞으면 신주 수가 맞는 것이다(발행가 칸이 오기).
      // 그런 단가가 없을 때만 신주 수 칸이 발행가를 옹긴 것으로 본다(디에이치엑스컴퍼니 20250818000164
      // 1,037,344주×964원 vs 다보링크 20261008000384 691×691 ≠ 1,728,191,000원).
      const statedPrices = [...scopeText.matchAll(/발행\s*가액[^0-9]{0,30}?([\d,]{3,})\s*원?/g)]
        .map((match) => Number((match[1] ?? "").replace(/,/g, "")))
        .filter((value) => Number.isFinite(value) && value > 0);
      const sharesIsStatedPrice = statedPrices.includes(shares);
      const sharesFitSomePrice = amount !== null && amount > 0
        && statedPrices.some((value) => Math.abs(value * shares - amount) / amount <= PRICE_AMOUNT_TOL);
      const impliedFromBodyPrice = amount !== null && amount > 0 && sharesIsStatedPrice && !sharesFitSomePrice
        ? Math.round(amount / shares)
        : null;
      if (impliedFromBodyPrice !== null && impliedFromBodyPrice > 0 && Number.isFinite(impliedFromBodyPrice)
        && hasNumberToken(scopeText, impliedFromBodyPrice.toLocaleString("en-US"))) {
        return impliedFromBodyPrice;
      }
    }
    // 정정사항 표가 같은 라벨을 두 번 적으면 뒤의 값이 정정 후다
    // (`보통주식 (주) 580,551 보통주식 (주) 649,350` — 한주에이알티 20260731000458).
    const doubleLabel = scopeText.match(/보통주식\s*\(주\)[\s|]*([\d,]{4,})[\s|]*보통주식\s*\(주\)[\s|]*([\d,]{4,})/);
    if (doubleLabel && shares !== null) {
      const beforeValue = Number(doubleLabel[1]!.replace(/,/g, ""));
      const afterValue = Number(doubleLabel[2]!.replace(/,/g, ""));
      if (Number.isFinite(afterValue) && afterValue > 0 && beforeValue === shares) return afterValue;
    }
    /**
     * 정정사항 표가 발행가액을 `정정 전 → 정정 후`로 적었으면 정정 후 값이 이 공시의 발행가다 —
     * 본문 머리 표의 발행가가 정정 전 값으로 남아 있으면 주식수 되돌리기 계산이 어긋난다
     * (다보링크 20261008000384: 728원(정정 전) → 691원, 691×2,501,000 = 1,728,191,000원).
     */
    const correctedIssuePrice = (() => {
      for (const item of correctionTableItems) {
        const label = `${String((item as { field?: unknown }).field ?? "")} ${String((item as { reason?: unknown }).reason ?? "")}`;
        if (!/발행\s*가액/.test(label)) continue;
        const digits = String((item as { after?: unknown }).after ?? "").replace(/[^\d]/g, "");
        const value = Number(digits);
        if (Number.isFinite(value) && value >= 100 && value <= 5_000_000) return value;
      }
      return null;
    })();
    // D-03: `unitPrice`(P6)는 가격 계산 입력에서 제외한다(U3).
    const price = correctedIssuePrice ?? (firstIssuePrice ?? rightsIssuePrice);
    const amount = rightsIssueFundingAmount;
    if (shares === null || !price || price <= 0 || !amount || amount < 100_000_000) return shares;
    const implied = Math.round(amount / price);
    if (implied > 0 && shares < implied * DEGENERATE_SHARES_RATIO) return implied;
    // 정정 신고서의 **정정 전** 주식수를 읽은 경우: 원문에 정정 후 주식수(금액÷발행가)가 적혀
    // 있고 현재 값과 2% 넘게 어긋나면 그 값이 이 공시의 주식수다(한주에이알티 20260731000458:
    // 580,551(정정 전) 대신 649,350주 — 3,080원 × 649,350 = 1,999,998,000원).
    if (implied > 0 && Math.abs(price * shares - amount) / amount > RIGHTS_ISSUE_RECALC_TOL) {
      /**
       * 발행가 칸이 원문 오기일 수 있다 — 신주 수와 곱해 조달금액이 되는 단가가 본문에 적혀 있으면
       * 틀린 것은 주식수가 아니라 발행가다(디에이치엑스컴퍼니 20250818000164: `6. 신주 발행가액`
       * 보통주식(원) 칸에 신주 수와 같은 1,037,344가 적혀 있고, 실제 발행가는 964원 =
       * 999,999,616원 ÷ 1,037,344주). 이때 주식수를 조달금액÷발행가(964주)로 줄이면 안 된다.
       */
      const statedUnit = [...scopeText.matchAll(/발행\s*가액[^0-9]{0,30}?([\d,]{2,})\s*원?/g)]
        .map((match) => Number((match[1] ?? "").replace(/,/g, "")))
        .find((value) => Number.isFinite(value) && value > 0 && value !== price
          && Math.abs(value * shares - amount) / amount <= PRICE_AMOUNT_TOL);
      if (statedUnit !== undefined) return shares;
      const formatted = implied.toLocaleString("en-US");
      // 부분 문자열 일치 방지 — `500,000` 이 `1,500,000` 안에서 맞지 않게 숫자 토큰 경계로 확인한다(EXT-V22-04).
      // v2.2.5(EXT-V224-02): 되돌린 주식수가 관측 주식수의 1% 미만이면 발행가 칸 오기(총액)로 만든
      // 퇴화 값이다 — 주식수를 1주 같은 값으로 바꾸지 않는다.
      if (implied >= shares * IMPLIED_SHARES_FLOOR && hasNumberToken(scopeText, formatted)) return implied;
    }
    return shares;
  })();
  return {
    conversionTermsUndetermined,
    conversionUndeterminedConflict,
    resolvedConversionPrice,
    primaryConvertibleShares,
    primarySharesConsistent,
    resolvedConvertibleShares,
    resolvedRightsIssueShares,
    conversionPriceDecision,
    conversionSharesDecision,
  };
}
export type ConversionTerms = ReturnType<typeof readConversionTerms>;
