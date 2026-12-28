/**
 * 구조화 추출 **정렬·정리 단계** — `dart-client.ts` 추출 함수 꼬리에서 분리한 ④ 후처리
 * (2026-12-06 P2-4 Stage C, ROOT-PROBLEMS R2).
 *
 * 왜 —
 *   추출 함수가 값을 다 만든 뒤에도 서로 다른 표에서 온 값이 어긋난다(정정 전·후 주식수, 표지
 *   조달총액과 본문 목적표, 발행가와 조달금액÷주식수). 이 정렬은 "어느 값이 정본인가"의
 *   우선순위 문제라 필드 추출과 섞이면 순서를 바꿀 때마다 다른 필드가 흔들린다. 정렬만 모아
 *   **입력 → 출력이 같은 한 단계**로 만든다.
 *
 * 순서(바꾸지 마라 — 63건 골든 스냅샷이 이 순서를 잠근다):
 *   정정표 주식수 → 발행가/주식수 뒤바뀜 교정 → 조달금액과 자금사용 항목 정렬 →
 *   발행가 = 조달금액÷신주수 → 신고서 표지 채무 조건 → 표지 조달총액 뒤 자금사용 재정렬
 */
import type { FetchedReportDocument } from "../dart-client";
import { stripMarkup } from "../format";
import { extractUseOfFundsItems } from "./funds";
import { issuanceSectionPlainText } from "./normalize";
import { buildCurrentScopeHtml, buildCurrentScopeText, type DocumentAttribution } from "./document-attribution";
import { blocksRefinement, type FieldDecision } from "./structured-decisions";
import {
  collectPriceEvidence,
  collectTablePriceEvidence,
  hasNumberOfValue,
  isIssuePriceConflictHold,
  resolveTableIssuePriceEvidence,
  supportsCoverUnitPrice,
  supportsIssuePrice,
  type PriceScope,
} from "./price-evidence";
import type { ScopeIdentity } from "./scope-identity";
import { FUNDS_TABLE_MATCH_TOL, PRICE_AMOUNT_TOL } from "./threshold-contracts";

type Structured = FetchedReportDocument["structured"];

/**
 * 정렬 단계의 입장점 — 추출 함수는 이 함수 하나만 부르고, 정렬 규칙은 이 파일이 소유한다.
 * `debug`는 파서 디버그(`DART_PARSE_DEBUG`)에서만 쓰는 값이다.
 */

/**
 * v2.2(V2-E03): 회차 상호 정합 — structured.issueRound 와 exactIssuanceName / treasuryBondAcquisition 구성요소의
 * 회차가 서로 다르면 같은 사건인지 입증되지 않은 혼합 구성요소이므로 이름 쪽을 확정하지 않는다.
 * 정렬(표지·비전환권 사채 정리 포함)이 모두 끝난 **최종 구조**에 적용한다.
 */
function normalizeRoundConsistency(structured: Structured, scopeText?: string | null): Structured {
  // v2.2.1(J7/EXT-V22-17): 불일치라고 무조건 명칭부터 지우지 않는다 — 현재 사건 구역에서 어느 쪽 주장이
  // 원문 근거를 갖는지 비교해 근거가 약한 쪽 후보만 배제한다. 둘 다 근거가 있거나 둘 다 없으면 어느 쪽도
  // 확정하지 않는다(상충은 경합으로 미확정).
  const roundToken = (raw: string | null | undefined): string | null => {
    const m = String(raw ?? "").match(/^\s*(?:제\s*)?(\d{1,3}(?:-\d{1,3})?)\s*회?\s*$/);
    return m ? m[1]! : null;
  };
  const evidenceInScope = (token: string | null): boolean => {
    if (!scopeText || !token) return false;
    const [summary, detail] = token.split("-");
    if (detail) return new RegExp(`제\\s*${summary}\\s*-\\s*${detail}\\s*회`).test(scopeText) || scopeText.includes(`${summary}-${detail}회`);
    // 상위 회차는 상세 회차 표기(`제10-1회`)를 같은 회차 근거로 세지 않는다.
    return new RegExp(`제\\s*${summary}\\s*회`).test(scopeText) || new RegExp(`(?<!-)\\b${summary}\\s*회`).test(scopeText);
  };
  const reconcile = (round: string | null, name: string | null): { round: string | null; name: string | null } => {
    if (!round || !name) return { round, name };
    const r = roundToken(round);
    const n = name.match(/제\s*(\d+)\s*회/)?.[1] ?? null;
    if (!r || !n || r === n) return { round, name };
    const rEv = evidenceInScope(r);
    const nEv = evidenceInScope(n);
    if (nEv && !rEv) return { round: null, name };
    if (rEv && !nEv) return { round, name: null };
    if (!scopeText) return { round, name: null };
    // 둘 다 근거가 있거나 둘 다 근거를 확인할 수 없으면 확정하지 않는다.
    return { round: null, name: null };
  };
  if (typeof structured.issueRound === "string" && typeof structured.exactIssuanceName === "string") {
    const fixed = reconcile(structured.issueRound, structured.exactIssuanceName);
    structured.issueRound = fixed.round;
    structured.exactIssuanceName = fixed.name;
  }
  // v2.2.6(U-R1a): 자기사채 취득·매도 하위 객체 **둘 다** 부모 회차·명칭과 재조정한다.
  // 비적용 문서의 하위 객체는 판정기(resolveTreasuryBondEvent)가 이미 신원을 비웠으므로(null) 여기서
  // 동작하지 않는다 — 즉 이 재조정은 사건이 resolved인 문서에서만 일어난다.
  for (const key of ["treasuryBondAcquisition", "treasuryBondSale"] as const) {
    const raw = structured[key] as { issueRound?: string | null; bondName?: string | null } | null | undefined;
    if (!raw || !raw.issueRound || !raw.bondName) continue;
    const fixed = reconcile(String(raw.issueRound), String(raw.bondName));
    if (fixed.round !== raw.issueRound || fixed.name !== raw.bondName) {
      (structured as unknown as Record<string, unknown>)[key] = { ...(raw as object), issueRound: fixed.round, bondName: fixed.name };
    }
  }
  return structured;
}

export function alignStructuredFields(input: {
  structured: Structured;
  documentText: string;
  rawDocument: string;
  mainDoc: string;
  plainStockProspectus: boolean;
  coverSaysProspectus: boolean;
  isEquityProspectus: boolean;
  /** D-03 문서 귀속 판정 — 서식·사건·대상 증권의 단일 권위 */
  attribution: Pick<DocumentAttribution, "isCurrentDebtOnly"> & Partial<DocumentAttribution>;
  /** v2.2.3(L1/EXT-V222-03): 금액 후보의 통화 결합 판정 결과(원금×환율 재계산을 독립 근거로 쓰지 않는다). */
  currencyBinding?: { currency: string; exchangeRate: number | null; conflict: boolean; note: string } | null;
  /** v2.2.6(U-R1d): 실제 사건·증권 스코프 식별자 — 가격 근거의 귀속 비교에 쓴다(고정 ID 금지). */
  scope?: ScopeIdentity | null;
  /** D-03 P2-A: 주식 발행(유상증자) 문서인가 — 물리 정정표의 주식종류 `(원)` 행을 발행가 후보로 볼지 결정한다. */
  isRightsIssueDocument?: boolean;
  /** v2.2.5(P07): 상류 판정(Decision) — 하류 정렬은 미확정·경합·제외를 다른 경로로 부활시키지 않는다. */
  decisions?: {
    conversionPrice?: FieldDecision<number> | null;
    conversionShares?: FieldDecision<number> | null;
    funding?: FieldDecision<unknown> | null;
  } | null;
  debug?: Record<string, unknown> | null;
}): Structured {
  const { structured, documentText, rawDocument, mainDoc, plainStockProspectus, coverSaysProspectus, isEquityProspectus, attribution } = input;
  const priceScope: PriceScope = input.scope ? { eventId: input.scope.eventId, securityId: input.scope.securityId } : { eventId: "", securityId: "" };
  if (process.env.DART_PARSE_DEBUG && input.debug) {
    console.error("[PARSE-DEBUG]", JSON.stringify(input.debug));
  }
  const cleaned = stripTermsOfNonConvertibleBonds(
    plainStockProspectus ? stripBondTermsOfStockProspectus(structured) : structured,
    mainDoc,
  );
  // 증권신고서(채무증권)의 `발행가액`은 주당 단가가 아니라 권면 기준 금액이다 — 주당 단가 자리에
  // 두면 증권신고서 본문의 다른 표 숫자(거래량 등)가 들어오고 단가×주식수 검산도 무의미해진다
  // (유니켐 20251002000458: 발행가액 300억 서식에 거래량 212,029가 발행가로 남았다).
  // 2026-12-03: 본문에 `증권신고서`라는 단어가 있다고 신고서로 보면, 정정 공시의 안내문구
  // (`기 제출된 증권신고서는 효력이 정지`) 때문에 유상증자결정의 발행가까지 지워진다
  // (엔케이젠바이오텍코리아 20260107000250 등 5건: 원문 2,375원 → null). 서식 표제로 판별한다.
  // D-03: 전문 정규식 `debtProspectusForm`(다른 규칙으로 문서유형 이중 판정)을 제거하고
  // 문서 귀속 판정의 단일 권위(현재 사건 = 채무증권 발행뿐 ∧ 대상 증권 = 사채)를 소비한다.
  if (coverSaysProspectus && !isEquityProspectus && attribution.isCurrentDebtOnly) cleaned.issuePrice = null;
  const decisions = input.decisions ?? null;
  const withSwaps = alignSwappedPriceAndShares(alignSharesWithCorrectionTable(cleaned, decisions), documentText, decisions);
  const withCorrections = realignFundsWithFunding(withSwaps, documentText, rawDocument, decisions);
  // D-03 P2-A: 물리 표 가격 근거는 과거 인용(Z90-2) 구역을 뺀 현재 사건 구역 HTML 에서만 읽는다.
  const priceScopeHtml = Array.isArray((attribution as DocumentAttribution)?.forbiddenSpans)
    ? buildCurrentScopeHtml(mainDoc, attribution as DocumentAttribution)
    : mainDoc;
  const withFunds = alignIssuePriceWithFunding(alignFundingWithFundsItems(withCorrections, documentText, rawDocument, input.currencyBinding ?? null, decisions), documentText, rawDocument, priceScope, decisions, {
    scopeHtml: priceScopeHtml,
    isRightsIssueDocument: input.isRightsIssueDocument === true,
  });
  if (process.env.DART_PARSE_DEBUG) {
    console.error("[PARSE-DEBUG-2]", JSON.stringify({ cleaned: cleaned.issuePrice, swaps: withSwaps.issuePrice, corr: withCorrections.issuePrice, funds: withFunds.issuePrice }));
  }
  const attributionScopeText = Array.isArray((attribution as DocumentAttribution)?.forbiddenSpans)
    ? buildCurrentScopeText(attribution as DocumentAttribution)
    : null;
  if (!coverSaysProspectus) return normalizeRoundConsistency(withFunds, attributionScopeText);
  // v2.2(CE-14·IR-23): 표지 정렬은 **현재 사건 구역**(과거 인용 Z90-2 제외)만 본다 — 인용된 과거 표지의
  // 회차·종목수·금액이 현재 표지·신주수를 덮지 않는다.
  const scopeText = Array.isArray((attribution as DocumentAttribution)?.forbiddenSpans)
    ? buildCurrentScopeText(attribution as DocumentAttribution)
    : documentText;
  const aligned = alignProspectusBondTerms(withFunds, scopeText, {
    bondTermsApplicable: !plainStockProspectus && withFunds.convertibleBondRights !== false,
    decisions,
    scope: priceScope,
  });
  /**
   * 표지의 `모집 또는 매출총액`이 본문에서 읽은 조달금액을 **다시 되돌릴 수 있다**(미상환 사채
   * 합계 210.96억 → 표지 338.6억). 그렇게 바뀐 조달금액에 맞춰 자금사용 항목도 다시 고른다 —
   * 순서를 뒤집지 않으면 표지 기준 조달금액과 재무 주석 표 항목이 짝을 이루지 않는다
   * (메디콕스 20210223003411).
   */
  return normalizeRoundConsistency(realignFundsWithFunding(aligned, documentText, rawDocument, decisions), scopeText);
}

/**
 * 자금사용 항목과 조달금액을 맞춘다.
 *
 * 정정 신고서는 정정 전·후 표를 모두 실어 같은 항목이 두 번 들어가고(둘을 더해 조달금액이 부플기도
 * 한다 — 미래산업 20241128000532: 63,654,954,506원 = 정정 전·후 목적의 합, 실제 17,254,477,253원),
 * 조달금액이 정정 전·후를 모두 더한 값이 되기도 한다. 원문에 없는 금액은 항목 합으로 되돌린다.
 */
/**
 * 발행가를 읽지 못한 유상증자 서식 — 조달금액÷신주수가 원문에 있는 금액이면 그것이 1주당 발행가다
 * (로아앤코홀딩스 20210820000477: 36,000,000주 × 1,690원 = 608.4억 — 발행가 칸이 중첩 표라 비었다).
 */
/**
 * 정정사항 표의 **정정 후** 값을 쓴다 — 본문 첫 표에서 정정 전 주식수·발행가를 읽은 서식이 있다
 * (대호에이엘 20200313000934: 9,191,176주 × 2,720원 → 14,577,259주 × 1,715원, 둘 다 250억).
 */
/**
 * 조달금액이 바로잡힌 뒤 자금사용 항목을 다시 고른다 — 처음에는 잘못 읽은 조달금액(미상환 사채 합계)에
 * 맞는 표를 골랐을 수 있다(메디콕스 20210223003411: 210.96억 미상환 표 → 실제 338.6억 목적 표).
 */
type AlignDecisions = {
  conversionPrice?: FieldDecision<number> | null;
  conversionShares?: FieldDecision<number> | null;
  funding?: FieldDecision<unknown> | null;
} | null | undefined;

export function realignFundsWithFunding(
  structured: FetchedReportDocument["structured"],
  documentText: string,
  rawDocument?: string,
  decisions?: AlignDecisions,
): FetchedReportDocument["structured"] {
  if (blocksRefinement(decisions?.funding)) return structured;
  const funding = structured.fundingAmount;
  if (typeof funding !== "number" || funding <= 0) return structured;
  const items = Array.isArray(structured.useOfFundsItems) ? structured.useOfFundsItems : [];
  const sum = items.reduce((total, item) => total + (typeof item?.amount === "number" ? item.amount : 0), 0);
  if (sum > 0 && Math.abs(sum - funding) / funding <= FUNDS_TABLE_MATCH_TOL) return structured;
  /**
   * 본문 절단(`(첨부)` 이전만 쓰는 정정 본문)은 `자금의 사용목적` 표를 잘라낼 수 있다 — 그때는
   * 절단 전 전문에서 다시 읽는다. 전문이 800KB를 넘으면 무거우므로 본문을 먼저 보고, 본문이
   * 조달금액과 맞지 않을 때만 전문을 한 번 더 본다(메디콕스 20210223003411: 본문에 남은 재무
   * 주석 표 21,096,000,000원 vs 전문의 목적 표 33,862,500,000원).
   */
  const sources = rawDocument && rawDocument.length > 0 && rawDocument !== documentText
    ? [documentText, rawDocument]
    : [documentText];
  let best: Array<{ purpose: string; amount: number | null }> | null = null;
  let bestGap = sum > 0 ? Math.abs(sum - funding) : Number.POSITIVE_INFINITY;
  for (const source of sources) {
    const fresh = extractUseOfFundsItems(source, { fundingAmount: funding });
    const freshSum = fresh.reduce((total, item) => total + (typeof item?.amount === "number" ? item.amount : 0), 0);
    if (fresh.length === 0 || freshSum <= 0) continue;
    const gap = Math.abs(freshSum - funding);
    if (gap < bestGap) { best = fresh; bestGap = gap; }
    if (gap / funding <= FUNDS_TABLE_MATCH_TOL) break;
  }
  if (best) structured.useOfFundsItems = best;
  return structured;
}

export function alignSharesWithCorrectionTable(
  structured: FetchedReportDocument["structured"],
  decisions?: AlignDecisions,
): FetchedReportDocument["structured"] {
  // v2.2.5(P07): 전환주식수 판정이 경합·미확정·제외면 정정표 재선택으로 부활시키지 않는다.
  if (blocksRefinement(decisions?.conversionShares)) return structured;
  for (const item of structured.correctionTableItems ?? []) {
    const field = String(item.field ?? "");
    const before = Number(String(item.before ?? "").replace(/,/g, ""));
    const after = Number(String(item.after ?? "").replace(/,/g, ""));
    /**
     * 정정 후 칸이 `보통주식 (주) 2,501,000`처럼 라벨과 값을 함께 담은 서식 — 본문 신주 수 칸에
     * 발행가를 적은 원문 오기가 있으면 정정사항 표의 값이 정본이다(다보링크 20261008000384:
     * 본문 `보통주식 (주) 691`(발행가) vs 정정 후 2,501,000주 × 691원 = 1,728,191,000원).
     */
    if (/신주\s*(?:의\s*)?종류와\s*수|배정주식수/.test(field)) {
      const afterShares = (() => {
        const match = String(item.after ?? "").match(/보통주식\s*\(주\)[\s|]*([\d,]+)/);
        return match ? Number(match[1]!.replace(/,/g, "")) : null;
      })();
      const price = structured.issuePrice;
      const funding = structured.fundingAmount;
      const current = structured.newShares;
      const implausible = typeof price === "number" && price > 0 && typeof funding === "number" && funding > 0
        && (typeof current !== "number" || current <= 0 || Math.abs(price * current - funding) / funding > 0.05);
      if (afterShares !== null && Number.isFinite(afterShares) && afterShares > 0 && implausible) {
        structured.newShares = afterShares;
      }
    }
    if (!Number.isFinite(before) || !Number.isFinite(after) || after <= 0) continue;
    if (/신주[의]?\s*(?:종류와\s*수|수)|배정주식수/.test(field) && structured.newShares === before) {
      structured.newShares = after;
    }
    if (/신주\s*발행가액|발행가액/.test(field) && structured.issuePrice === before) {
      structured.issuePrice = after;
    }
  }
  return structured;
}

/**
 * 원문이 `6. 신주 발행가액` 칸에 **주식수**를 그대로 적은 서식이 있다(디에이치엑스컴퍼니
 * 20250818000164: 신주 1,037,344주 · 발행가액 1,037,344원 · 운영자금 999,999,616원 = 964원×1,037,344).
 * 발행가로 읽은 값이 원문의 신주 수와 같고 조달금액÷그 값이 정수면 자리를 바꾼다.
 */
export function alignSwappedPriceAndShares(
  structured: FetchedReportDocument["structured"],
  documentText: string,
  decisions?: AlignDecisions,
): FetchedReportDocument["structured"] {
  // v2.2.5(P07): 가격·주식수 판정이 경합·미확정·제외면 자리바꿈으로 값을 되살리지 않는다.
  if (blocksRefinement(decisions?.conversionPrice) || blocksRefinement(decisions?.conversionShares)) return structured;
  const price = structured.issuePrice;
  const shares = structured.newShares;
  const funding = structured.fundingAmount;
  if (typeof price !== "number" || typeof shares !== "number" || typeof funding !== "number") return structured;
  if (price <= 0 || shares <= 0 || funding <= 0) return structured;
  // 이미 `단가×주식수 = 조달금액`이면 바꿀 것이 없다 — 발행가가 우연히 신주 수 목록에 들어 있어도
  // 자리를 바꾸면 멀쩡한 값을 망친다(다보링크 20261008000384: 691×2,501,000이 정확한데 691원×691주로 뒤집혔다).
  if (Math.abs(price * shares - funding) / funding <= PRICE_AMOUNT_TOL) return structured;
  if (price === shares) return structured;
  const shareCounts = [...documentText.matchAll(/보통주식\s*\(주\)[\s|]*([\d,]{4,})/g)]
    .map((match) => Number(match[1]!.replace(/,/g, "")));
  if (!shareCounts.includes(price)) return structured;
  const unit = funding / price;
  if (!Number.isInteger(unit) || unit < 100 || unit > 5_000_000) return structured;
  structured.newShares = price;
  structured.issuePrice = unit;
  return structured;
}

export function alignIssuePriceWithFunding(
  structured: FetchedReportDocument["structured"],
  documentText: string,
  rawDocument?: string,
  scope: PriceScope = { eventId: "", securityId: "" },
  decisions?: AlignDecisions,
  options: { scopeHtml?: string; isRightsIssueDocument?: boolean } = {},
): FetchedReportDocument["structured"] {
  if (structured.issuePrice !== null && structured.issuePrice !== undefined) return structured;
  // D-03 P2-R1-B(PX-02): 조립 단계가 동일 사건 가격 근거 충돌로 보류(issuePrice=null)한 객체는
  //   여기서 조달금액÷주식수로 다시 채우지 않는다 — 충돌 보류가 정렬 단계에서 사라지면 안 된다.
  if (isIssuePriceConflictHold(structured)) return structured;
  // v2.2.6(U-R3b): 전환가액 판정이 경합·미확정·제외면 그 값을 발행가 지지 근거로 쓰지 않는다(간접 null 의존 제거).
  const conversionPriceBlocked = blocksRefinement(decisions?.conversionPrice);
  const shares = structured.newShares;
  const funding = structured.fundingAmount;
  if (typeof shares !== "number" || shares <= 0 || typeof funding !== "number" || funding <= 0) return structured;
  const unit = funding / shares;
  if (!Number.isInteger(unit) || unit < 100 || unit > 5_000_000) return structured;
  const fullText = rawDocument && rawDocument.length <= 800_000 ? stripMarkup(rawDocument).replace(/<[^>]+>/g, " ") : "";
  /**
   * v2.2.5(REV224-M03·EXT-V224-14): 단가는 **발행가(issue-price) 역할**의 적격 원천이 있을 때만 채운다.
   * 문서 어딘가에 같은 숫자가 있다는 사실(부분 문자열·타 역할 숫자 — 예: 전환가액 5,000 이
   * 조달금액÷전환주식수와 우연히 같다는 이유)만으로 발행가를 재생성하지 않는다.
   */
  // D-03 P2-A(EXT-P1-01): 정정 비교표의 물리 셀(정정 후 열·주식종류 (원) 행)에서도 가격 역할 근거를 만든다.
  const tableEvidence = options.scopeHtml
    ? collectTablePriceEvidence(options.scopeHtml, scope, { equityRightsIssue: options.isRightsIssueDocument === true })
    : [];
  const evidence = [
    ...collectPriceEvidence(documentText, scope),
    ...(fullText.length > 0 ? collectPriceEvidence(fullText, scope) : []),
    ...tableEvidence,
  ];
  /**
   * 발행가 후보의 지지 근거는 둘 중 하나다.
   *  ① 발행가 역할의 적격 원천(발행가액·모집가액·공모가액 등)이 그 값을 지지,
   *  ② 이 공시의 **확정 전환가액**과 같은 값이고 전환가액 역할 원천이 그 값을 지지(전환사채에서 조달금액÷주식수
   *     = 전환가액인 조건 — 확정 전환가액과 다른 값이면 지지하지 않는다: EXT-V224-14).
   * D-03 P2-A(PR-08): ②는 사채(전환사채 등) 서식에만 적용한다 — 유상증자 문서의 전환가액을 보통주
   * 발행가로 자동 승격하지 않는다.
   */
  const conversionPrice = structured.conversionPrice;
  // 확정 전환가액(판정 근거를 가진 값)과 같은 값이면 전환 조건과 정합하는 단가다.
  const supportedByConversionTerms = options.isRightsIssueDocument !== true
    && !conversionPriceBlocked
    && typeof conversionPrice === "number"
    && conversionPrice === unit;
  // D-03 P2-A: 물리 표 후보가 서로 다른 발행가로 경합하면 산술 일치로 하나를 골라 부활시키지 않는다(보류).
  if (resolveTableIssuePriceEvidence(evidence, scope).status === "conflict") return structured;
  if (supportsIssuePrice(unit, scope, evidence, documentText) || supportedByConversionTerms) structured.issuePrice = unit;
  return structured;
}

export function alignFundingWithFundsItems(
  structured: FetchedReportDocument["structured"],
  documentText: string,
  rawDocument?: string,
  currencyBinding?: { currency: string; exchangeRate: number | null; conflict: boolean; note: string } | null,
  decisions?: AlignDecisions,
): FetchedReportDocument["structured"] {
  if (blocksRefinement(decisions?.funding)) return structured;
  const items = Array.isArray(structured.useOfFundsItems) ? structured.useOfFundsItems : [];
  const seen = new Set<string>();
  const deduped: typeof items = [];
  for (const item of items) {
    const key = `${item.purpose}|${item.amount}`;
    if (seen.has(key)) continue;
    seen.add(key);
    deduped.push(item);
  }
  if (deduped.length !== items.length) structured.useOfFundsItems = deduped;
  const sum = deduped.reduce((total, item) => total + (typeof item.amount === "number" ? item.amount : 0), 0);
  if (!sum || sum <= 0) return structured;
  const funding = structured.fundingAmount;
  if (funding === null || funding === undefined) return structured;
  // 본문 절단(`isolateReportBody`) 뒤에는 표지·조항 일부가 documentText에 없다 — 작은 문서는 전문도 본다.
  const fullText = rawDocument && rawDocument.length <= 800_000
    ? stripMarkup(rawDocument).replace(/<[^>]+>/g, " ")
    : "";
  // v2.2.2(K1): 외화 원금 × 기준환율로 환산된 조달금액은 원문에 환산값이 직접 적혀 있지 않아도 근거가 있다 —
  // 자금사용 항목 합으로 되돌리지 않는다(정상 외화 환산 보존).
  // v2.2.3(L1/EXT-V222-03): 다만 그 보호는 **통화 결합 함수가 `bound` 로 판정한 결과**에만 건다 —
  // 원금×환율 재계산이 맞는다는 산술 일치 자체를 적격성의 독립 근거로 쓰지 않는다(잘못 귀속된 원금·환율도
  // 재계산하면 일치하므로 자기검증이 된다).
  const currencyBound = currencyBinding?.note === "bound" && currencyBinding.conflict !== true
    && typeof structured.foreignAmount === "number" && structured.foreignAmount > 0
    && typeof structured.exchangeRate === "number" && structured.exchangeRate > 0
    && typeof structured.currency === "string" && structured.currency !== "KRW";
  const boundForeignFunding = currencyBound && funding === Math.round((structured.foreignAmount as number) * (structured.exchangeRate as number))
    ? funding : null;
  // v2.2.5(P08): 숫자 **토큰 경계**로만 원문 존재를 본다 — 부분 문자열(`110,000` 안의 `10,000`)을 근거로 쓰지 않는다.
  const inDoc = (value: number): boolean => value === boundForeignFunding
    || hasNumberOfValue(documentText, value)
    || (fullText.length > 0 && hasNumberOfValue(fullText, value));
  // 항목 각각이 원문에 있는 합이면 그 합이 이 공시의 조달금액이다 — 합 자체는 원문에 적히지 않는다
  // (드래곤플라이 20210901000372: 시설 20.75억 + 운영 264.8억 + 타법인 43.5억 + 기타 5.8억 = 334.9억).
  const itemsEvidenced = deduped.length > 0 && deduped.every((item) => typeof item.amount !== "number" || inDoc(item.amount));
  if (!inDoc(funding) && (inDoc(sum) || itemsEvidenced)) structured.fundingAmount = sum;
  // 주식수도 같은 원리다 — 원문에 없는 주식수(여러 블록을 더한 값)면 `1. 신주의 종류와 수` 절의
  // 마지막 보통주식 수(정정 후 본문)를 쓴다(미래산업 20241128000532: 38,000,000 + 22,496,059×2).
  const shares = structured.newShares;
  if (typeof shares === "number" && shares > 0 && !hasNumberOfValue(documentText, shares)) {
    // 보통주식 + 기타주식의 **합**이면 원문 두 행의 합이다 — 한쪽 행으로 덮지 않는다
    // (바이오프로테크 20230418000260: 보통 230,590 + 기타 1,537,278 = 1,767,868주).
    const classSection = documentText.match(/1\.\s*신주의\s*종류와\s*수[\s\S]{0,200}?보통주식\s*\(주\)[\s|]*([\d,]{4,})[\s\S]{0,80}?기타주식\s*\(주\)[\s|]*([\d,]{4,})/);
    const classTotal = classSection
      ? Number(classSection[1]!.replace(/,/g, "")) + Number(classSection[2]!.replace(/,/g, ""))
      : null;
    if (classTotal !== null && classTotal === shares) return structured;
    const sections = [...documentText.matchAll(/1\.\s*신주의\s*종류와\s*수[\s\S]{0,200}?보통주식\s*\(주\)[\s|]*([\d,]{4,})/g)];
    const last = sections.at(-1)?.[1];
    const value = last ? Number(last.replace(/,/g, "")) : null;
    if (value !== null && Number.isFinite(value) && value > 0 && hasNumberOfValue(documentText, value)) {
      structured.newShares = value;
    }
  }
  return structured;
}

/**
 * 증권신고서에서 전환가액×주식수가 조달총액과 맞지 않으면 **원문 안에서 맞는 쌍**을 찾아 바로잡는다.
 *
 * 신고서 본문에는 다른 사채의 표(미상환 사채 조건·행사가액 산정표·지분율 시뮬레이션)가 섮여 있어
 * 그 숫자가 전환가액·주식수로 들어온다. 원문에 적힌 가액과 주식수 중 `가액×주식수=조달총액`이
 * 성립하는 쌍은 그 문서 자신의 조건이다(유니켐 20251002000458: 예정 행사가액 1,471원 × 행사
 * 대상주식수 20,394,289주 = 300억 — 종전에는 산정표 거래량 212,029와 매출액 2,302,470이 들어갔다).
 */
export function alignProspectusBondTerms(
  structured: FetchedReportDocument["structured"],
  documentText: string,
  options: { bondTermsApplicable?: boolean; decisions?: AlignDecisions; scope?: PriceScope } = {},
): FetchedReportDocument["structured"] {
  // v2.2.6(U-R3a): 표지 블록(coverBondMatch·표지 단가)은 전환가액·전환주식수 판정이 경합·미확정·제외면
  // 실행하지 않는다 — 종전에는 blocksRefinement 가 표지 단가 블록 **뒤**(:480)에 있어 판정을 우회했다.
  if (blocksRefinement(options.decisions?.conversionPrice) || blocksRefinement(options.decisions?.conversionShares)) return structured;
  // v2.2.4(P08/N5): 비전환 사채·주식 신고서에서는 과거 사채의 전환 조건을 재생성하지 않는다.
  const bondTermsApplicable = options.bondTermsApplicable !== false;
  const priceScope: PriceScope = options.scope ?? { eventId: "", securityId: "" };
  const priceEvidence = collectPriceEvidence(documentText, priceScope);
  /**
   * 표지의 `모집 또는 매출 증권의 종류 및 수`가 신고서가 모집하는 사채의 정본이다 — 본문이
   * 과거 회차(미상환 현황·발행 연혁)를 인용한 문장을 먼저 읽으면 회차·종류가 어긋난다
   * (EDGC 20230410002316: 제10회 무보증 신주인수권부사채 신고서인데 제8회 전환사채로 남아
   * 원장에 존재하지 않는 CB:10 회차를 만들었다).
   */
  const coverBond = (documentText.match(/모집\s*또는\s*매출\s*증권의\s*종류(?:\s*및\s*수)?\s*:?\s*([\s\S]{0,120}?)(?:모집\s*또는\s*매출\s*(?:총액|금액)|증권\s*신고서\s*및\s*투자설명서|$)/)?.[1] ?? "")
    .replace(/\s+/g, " ")
    .trim();
  const coverBondMatch = coverBond.match(/제\s*(\d+)\s*회\s*(?:무기명식|기명식|무보증|보증|이권부|무이권부|사모|공모|\s)*((?:전환|신주인수권부|교환)사채)/);
  if (coverBondMatch) {
    structured.issueRound = `${coverBondMatch[1]}회`;
    structured.exactIssuanceName = `제${coverBondMatch[1]}회 ${coverBondMatch[2]}`;
  }
  const funding = structured.fundingAmount;
  const price = structured.conversionPrice;
  const shares = structured.newShares;
  if (!funding || funding < 100_000_000) return structured;
  if (price && shares && Math.abs(price * shares - funding) / funding <= FUNDS_TABLE_MATCH_TOL) return structured;
  const toNumber = (value: string | undefined): number | null => {
    const parsed = Number((value ?? "").replace(/,/g, ""));
    return Number.isFinite(parsed) && parsed > 0 ? parsed : null;
  };
  // 유상증자 신고서는 표지의 `모집 또는 매출 증권의 종류 및 수 : 기명식 보통주 17,000,000주`가
  // 이 공시의 주식수다 — 조달총액÷주식수가 원문에 있는 금액이면 그 짝(모집가액)이 조건이다
  // (드래곤플라이 20210830000918: 17,000,000주 × 2,025원 = 344.25억, 종전 값은 본문 인용 문장의
  // 2,730원 · 최대주주 소유주식수 3,663,005주).
  const coverShares = (() => {
    const match = documentText.match(/모집\s*또는\s*매출\s*증권의\s*종류(?:\s*및\s*수)?\s*:?\s*([\s\S]{0,80}?)([\d,]{4,})\s*주/);
    if (!match) return null;
    const value = Number(match[2]!.replace(/,/g, ""));
    return Number.isFinite(value) && value > 0 ? value : null;
  })();
  // 표지의 `모집 또는 매출총액`이 이 공시의 조달 규모다 — 본문의 다른 표(미상환 사채 합계 등)를
  // 조달금액으로 읽은 경우 표지 값으로 되돌린다(메디콕스 20210310001120: 표지 338.6억 =
  // 21,500,000주 × 1,575원, 종전 값 210.96억은 미상환 전환사채 합계).
  const coverFunding = (() => {
    const matches = [...documentText.matchAll(/모집\s*또는\s*매출\s*총액\s*:?\s*([\d,]{7,})/g)]
      .map((match) => Number(match[1]!.replace(/,/g, "")))
      .filter((value) => Number.isFinite(value) && value > 0);
    if (matches.length === 0) return null;
    // 정정 공시는 맨 앞의 정정 연혁 표가 **정정 전** 표지 금액을 적는다 — 이미 정정 후 금액을
    // 조달금액으로 잡아 두었고 그 값이 표지 표기에도 있으면 그 값을 쓴다(HLB 20221129000540:
    // 정정 연혁 2,935.7억(정정 전) → 확정 2,409.7억, 확정가액 25,200원 × 9,562,408주).
    if (typeof structured.fundingAmount === "number" && matches.includes(structured.fundingAmount)) {
      return structured.fundingAmount;
    }
    return matches[0]!;
  })();
  /**
   * v2.2.5(REV224-M03): 표지 단가(조달총액÷주식수)는 문서에 그 숫자가 있다는 사실이 아니라
   * **가격 역할의 적격 원천**(발행가액·모집가액·전환가액 등)이 그 값을 지지할 때만 채택한다.
   */
  const coverUnitSupported = (unit: number): boolean =>
    supportsCoverUnitPrice(unit, priceScope, priceEvidence, documentText);
  if (coverShares !== null && coverFunding !== null) {
    const unit = coverFunding / coverShares;
    if (Number.isInteger(unit) && unit >= 100 && unit <= 5_000_000 && coverUnitSupported(unit)) {
      structured.fundingAmount = coverFunding;
      structured.newShares = coverShares;
      structured.conversionPrice = null;
      structured.issuePrice = unit;
      // v2.2.5(EXT-V224-09): 표지 금액이 조달금액을 교체하면 **금액이 같거나 기존이 null 이어도**
      // 원천 근거가 바뀐 것이다 — 종속 FX 속성(통화·환율·외화원금)을 다시 판정한다.
      // 새 표지 금액이 기존 외화 환산 근거(외화원금×환율)와 같은 금액일 때만 외화 속성을 보존한다.
      const fxStillSupported = typeof structured.currency === "string" && structured.currency !== "KRW"
        && typeof structured.exchangeRate === "number" && structured.exchangeRate > 0
        && typeof structured.foreignAmount === "number" && structured.foreignAmount > 0
        && Math.round(structured.foreignAmount * structured.exchangeRate) === coverFunding;
      if (!fxStillSupported) {
        structured.currency = "KRW";
        structured.exchangeRate = null;
        structured.foreignAmount = null;
      }
      return structured;
    }
  }
  if (coverShares !== null && Math.abs(coverShares - (shares ?? 0)) > 0) {
    const unit = funding / coverShares;
    if (Number.isInteger(unit) && unit >= 100 && unit <= 5_000_000 && coverUnitSupported(unit)) {
      structured.newShares = coverShares;
      structured.conversionPrice = null;
      structured.issuePrice = unit;
      return structured;
    }
  }
  if (!bondTermsApplicable) return structured;
  /**
   * v2.2.4(P08/N3·N4) → v2.2.5(EXT-V224-08·EXT-V224-16): 전환가액·주식수의 TermLink.
   *
   *  ① 같은 줄에 있다는 물리적 배치만으로 연결하지 않는다 — 그 줄의 **회차·증권 종류·정정 단계**가
   *     두 값이 같은 증권임을 가리켜야 한다(예: `제1회 전환가액 5,000원, 제2회 전환가능주식수 4,000,000주` 금지).
   *  ② 다른 줄이면 같은 절 안이어야 하고, 그 절 전체에서 가격·수량 후보가 각각 하나의 값으로 유일해야 한다
   *     (두 값 사이 구간(span) 국소 유일성이 아니라 절 단위 유일성 — EXT-V224-14 의 span 유일성 결함 교정).
   *  ③ 산술 일치(`가격 × 수량 = 조달금액`)는 연결된 쌍의 보조 확인으로만 쓰고, 연결을 대신 입증하지 않는다.
   *  ④ 연결 쌍이 서로 다른 값으로 둘 이상이면 경합(미확정) — 덮어쓰지 않는다.
   */
  const priceMatches = [...documentText.matchAll(/(?:예정\s*)?(?:전환|행사|교환)\s*가액[^0-9]{0,24}([\d,]{3,})\s*원/g)]
    .map((match) => ({ value: toNumber(match[1]), index: match.index ?? 0 }))
    .filter((entry): entry is { value: number; index: number } => entry.value !== null);
  const shareMatches = [...documentText.matchAll(/(?:행사\s*대상\s*주식수|행사\s*대상주식수|전환\s*가능\s*주식수|권리행사\s*시)[^0-9]{0,30}([\d,]{4,})\s*주/g)]
    .map((match) => ({ value: toNumber(match[1]), index: match.index ?? 0 }))
    .filter((entry): entry is { value: number; index: number } => entry.value !== null);
  if (priceMatches.length === 0 || shareMatches.length === 0) return structured;
  const sectionBoundary = /^(?:\|\s*)?(?:\d+(?:-\d+)?\.\s*[가-힣A-Za-z]|\[\s*[^\]]{1,80}\s*\]\s*$|【[^】]{1,80}】\s*$)/;
  const lineStarts: number[] = [0];
  for (let i = 0; i < documentText.length; i += 1) if (documentText[i] === "\n") lineStarts.push(i + 1);
  const lineIndexAt = (offset: number): number => {
    let low = 0;
    let high = lineStarts.length - 1;
    while (low < high) {
      const mid = Math.ceil((low + high) / 2);
      if (lineStarts[mid]! <= offset) low = mid; else high = mid - 1;
    }
    return low;
  };
  const lineTextOf = (lineIndex: number): string => {
    const start = lineStarts[lineIndex] ?? 0;
    const end = lineIndex + 1 < lineStarts.length ? lineStarts[lineIndex + 1]! - 1 : documentText.length;
    return documentText.slice(start, end);
  };
  /** 오프셋이 속한 절(줄 경계 표제로 나눈 구간)의 시작 줄 번호. */
  const sectionStartLineOf = (offset: number): number => {
    const line = lineIndexAt(offset);
    for (let k = line; k >= 0; k -= 1) {
      if (sectionBoundary.test(lineTextOf(k).trim())) return k;
    }
    return 0;
  };
  const ROUND_TOKEN = /제\s*\d{1,3}(?:\s*-\s*\d{1,3})?\s*회/g;
  const KIND_TOKEN = /(?:상환\s*전환\s*우선주|전환\s*우선주|신주\s*인수권부\s*사채|신주인수권부사채|전환\s*사채|전환사채|교환\s*사채|교환사채|보통\s*주|보통주)/g;
  const STAGE_TOKEN = /(?:정정|변경)\s*[전후]/g;
  const tagsCompatible = (line: string, a: number, b: number, tokenRe: RegExp, normalize: (raw: string) => string): boolean => {
    const tokens = [...line.matchAll(tokenRe)].map((m) => ({ pos: m.index ?? 0, key: normalize(m[0]) }));
    if (tokens.length === 0) return true;
    if (new Set(tokens.map((token) => token.key)).size === 1) return true;
    const nearest = (pos: number): string => {
      const before = tokens.filter((token) => token.pos <= pos).at(-1);
      return (before ?? tokens[0]!).key;
    };
    return nearest(a) === nearest(b);
  };
  const linkedPairs: Array<{ price: number; shares: number }> = [];
  for (const price of priceMatches) {
    for (const sharesEntry of shareMatches) {
      let linked = false;
      const priceLine = lineIndexAt(price.index);
      const sharesLine = lineIndexAt(sharesEntry.index);
      if (priceLine === sharesLine) {
        // ① 같은 줄 — 회차·증권 종류·정정 단계가 모두 같은 증권을 가리킬 때만 연결을 입증한다.
        const line = lineTextOf(priceLine);
        const lineStart = lineStarts[priceLine] ?? 0;
        const p = price.index - lineStart;
        const s = sharesEntry.index - lineStart;
        const sameRound = tagsCompatible(line, p, s, ROUND_TOKEN, (raw) => raw.replace(/\s+/g, ""));
        const sameKind = tagsCompatible(line, p, s, KIND_TOKEN, (raw) => raw.replace(/\s+/g, ""));
        const sameStage = tagsCompatible(line, p, s, STAGE_TOKEN, (raw) => (/후$/.test(raw.replace(/\s+/g, "")) ? "after" : "before"));
        linked = sameRound && sameKind && sameStage;
      } else {
        // ② 다른 줄 — 같은 절이고, 그 절 전체에서 가격·수량 후보가 각각 하나의 값으로 유일할 때만.
        const priceSection = sectionStartLineOf(price.index);
        const sharesSection = sectionStartLineOf(sharesEntry.index);
        if (priceSection === sharesSection) {
          const pricesInSection = new Set(priceMatches.filter((entry) => sectionStartLineOf(entry.index) === priceSection).map((entry) => entry.value));
          const sharesInSection = new Set(shareMatches.filter((entry) => sectionStartLineOf(entry.index) === priceSection).map((entry) => entry.value));
          linked = pricesInSection.size === 1 && sharesInSection.size === 1;
        }
      }
      if (!linked) continue;
      if (Math.abs(price.value * sharesEntry.value - funding) / funding > PRICE_AMOUNT_TOL) continue;
      linkedPairs.push({ price: price.value, shares: sharesEntry.value });
    }
  }
  const distinctLinked = [...new Map(linkedPairs.map((pair) => [`${pair.price}:${pair.shares}`, pair])).values()];
  if (distinctLinked.length === 1) {
    structured.conversionPrice = distinctLinked[0]!.price;
    structured.newShares = distinctLinked[0]!.shares;
  }
  return structured;
}

/**
 * 주식만 모집하는 지분증권 신고서(유상증자·주주배정)는 사채 발행 공시가 아니다.
 * 본문이 회사의 과거 전환사채(재무 주석·미상환 표)를 인용해도 그 회차·조건을 이 공시의 발행 조건으로
 * 쓰지 않는다(삼성제약 20231215000369: 270억 유상증자 신고서가 제31회 사모 전환사채의 CB:31 발행으로 계상).
 */
export function stripBondTermsOfStockProspectus(
  structured: FetchedReportDocument["structured"],
): FetchedReportDocument["structured"] {
  // v2.2.4(P08/B12): 주식만 모집하는 지분증권 신고서에는 사채 회차·명칭이 없다 — 본문이 인용한
  // 과거 전환사채의 회차·명칭을 현재 공시의 사채 정보로 재생성하지 않는다.
  if (structured.exactIssuanceName && /전환\s*사채|신주\s*인수권|교환\s*사채/.test(structured.exactIssuanceName)) {
    structured.exactIssuanceName = null;
    if (structured.issueRound) structured.issueRound = null;
  }
  structured.conversionPrice = null;
  structured.conversionPeriod = null;
  structured.lowestAdjustmentPrice = null;
  structured.couponRate = null;
  structured.maturityRate = null;
  structured.callOption = null;
  structured.refixing = null;
  structured.hasPriceDeclineRefixing = false;
  if (structured.priceAdjustment) {
    // 본문의 `미상환 전환사채 전환가액 조정 내역` 표가 가액조정으로 읽혀 신주 수까지 덮었다
    // (메디콕스 20210310001120: 21,500,000주 → 7,371,669주). 주식 발행 문서에는 가액조정이 없다.
    structured.priceAdjustment = {
      issueRound: null,
      before: null,
      after: null,
      convertibleShares: null,
      adjustments: [],
    };
  }
  return structured;
}

/**
 * 전환권이 없는 채무증권 신고서에서 다른 사채(과거 발행분)의 조건이 발행 조건으로 들어온 값을 걷어낸다.
 *
 * 근거는 `제1부 모집 또는 매출에 관한 사항`까지의 원문이다 — 값의 표기가 그 구간에 없으면
 * 이 문서의 발행 조건이 아니라 재무제표 주석의 과거 사채 조건이다.
 */
export function stripTermsOfNonConvertibleBonds(
  structured: FetchedReportDocument["structured"],
  mainDoc: string,
): FetchedReportDocument["structured"] {
  if (structured.convertibleBondRights !== false) return structured;
  const issuance = issuanceSectionPlainText(mainDoc);
  const evidence = (needle: string | null | undefined): boolean => {
    if (!needle) return false;
    if (!issuance) return false;
    return issuance.replace(/&cr;|&nbsp;|&#160;/gi, " ").replace(/[\s\u00a0]+/g, "").includes(String(needle).replace(/[\s\u00a0]+/g, ""));
  };
  // 전환권이 없으면 전환 조건 자체가 이 공시의 값일 수 없다 — 원장도 회차를 만들지 않는다.
  structured.conversionPrice = null;
  structured.newShares = null;
  structured.conversionPeriod = null;
  structured.lowestAdjustmentPrice = null;
  if (structured.priceAdjustment) structured.priceAdjustment.adjustments = [];
  structured.hasPriceDeclineRefixing = false;
  // 이름이 다른 사채(과거 전환사채)를 가리키면 회차만 남긴 이름으로 되돌린다(대한전선 `제 153회 전환사채`).
  if (structured.exactIssuanceName && /전환\s*사채|신주\s*인수권|교환\s*사채/.test(structured.exactIssuanceName)) {
    structured.exactIssuanceName = structured.issueRound ? `제${structured.issueRound} 사채` : null;
  }
  // 이자율·콜옵션도 재무 주석의 과거 사채 표에서 온 값일 수 있다 — 발행 조건 구간에 근거가 없으면 지운다.
  if (structured.couponRate && !evidence(structured.couponRate)) structured.couponRate = null;
  if (structured.maturityRate && !evidence(structured.maturityRate)) structured.maturityRate = null;
  if (structured.callOption && !/콜옵션|매수선택권|매도청구권|조기상환/.test(issuance ?? "")) structured.callOption = null;
  if (structured.refixing && !/리픽싱|조정/.test(issuance ?? "")) structured.refixing = null;
  return structured;
}
