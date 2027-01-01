/**
 * v2.2.6(U-R1a) — 자기사채 **취득·매도 업무 적용성 단일 판정**.
 *
 * 왜 —
 *   v2.2.5 는 `acquisitionGateOpen()`·`saleGateOpen()` 이라는 **라벨 신호 두 개**로만 사건 적용 여부를
 *   정했고, 게이트가 닫힌 객체도 `issueRound`·`bondName`(문서의 발행 회차·명칭)을 그대로 안고 있었다.
 *   그래서 증권신고서(채무증권)의 공급계약·금융상품 주석·타법인 출자현황 같은 문단이 신호를 열면
 *   **취득·매도 사건이 아닌 문서**에 취득·매도 업무 값과 사건 신원이 실렸다(EXT-V225-04·05·06).
 *   또 증권신고서를 발행서식으로만 가르는 `treasuryBondDealDocumentKind` 와 게이트가 서로 다른
 *   기준을 썼다.
 *
 * 계약 —
 *   · 취득·매도 각각을 4상태로 판정한다: `resolved`(사건 문서) · `not-applicable`(사건 아님) ·
 *     `excluded`(신호는 있으나 문서 유형상 배제) · `undetermined`(신호는 있으나 확정 불가).
 *   · 증권신고서(채무·지분)는 **발행 신고서**다 — 취득·매도 사건 문서가 아니다. 그 안에서 걸린
 *     취득·매도 신호는 `excluded` 다(값·신원을 모두 투영하지 않는다).
 *   · 사건 문서 판정은 문서 유형(`treasuryBondDealDocumentKind`: 표지 제목·서식) 또는 강한 사건
 *     신호(사채 취득 라벨 / 자기주식 취득 서식 / 매도 대상 사채 라벨 / 재매각 처분내역)로 한다.
 *   · 약한 신호(`(처분|매도) 금액` 라벨)는 사채 매도 문맥이 함께 있을 때만 사건이다(P-2: 과거 배제·
 *     경합 보존 — 문맥이 없으면 사건이 아니다).
 *   · 이 판정이 하류(게이트·`disposalOnly`·`bondResaleTerms`·신원 투영·저장 복원·정정 승계)의
 *     **단일 소스**다.
 */
import { parseBondResaleTerms, treasuryBondDealDocumentKind } from "./structured-readers";
import { stripMarkup } from "../format";
import { strictNumericCell } from "./normalize";

export type TreasuryBondEventStatus = "resolved" | "not-applicable" | "excluded" | "undetermined";

export interface TreasuryBondEventDecision {
  readonly acquisition: TreasuryBondEventStatus;
  readonly acquisitionReason: string;
  readonly sale: TreasuryBondEventStatus;
  readonly saleReason: string;
  /** 문서 표지 기준 취득·매도 서식 종류(없으면 null). */
  readonly dealKind: "sale" | "acquisition" | null;
  /** 재매각 처분내역 문단(사채 매도 사건의 원문 조건)이 있는가. */
  readonly resaleTerms: boolean;
  /** 증권신고서(발행 신고서)로 판정됐는가. */
  readonly prospectusDocument: boolean;
  readonly signals: {
    readonly bondAcquisition: boolean;
    readonly shareAcquisition: boolean;
    readonly saleBond: boolean;
    readonly saleAmount: boolean;
    readonly saleContext: boolean;
  };
}

/** 사채 매도 문맥 — `(처분|매도) 금액` 약한 신호를 사건으로 인정하는 근거 어휘. */
const BOND_SALE_CONTEXT = /(?:매각\s*대상\s*사채권|사채권의\s*권면\s*총액|만기전\s*사채\s*취득\s*후\s*재매각|재매각|처분\s*대상\s*사채|매도\s*대상\s*사채)/;

export function gateRows(mainDoc: string): string[][] {
  return [...mainDoc.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map((row) =>
    [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
      .map((cell) => stripMarkup(cell[1]).replace(/[\r\n\t]+/g, " ").trim()));
}
const GATE_PREFIX = String.raw`^\s*(?:\d+(?:-\d+)?\.\s*)?-?\s*`;
export function labelPositiveValue(rows: string[][], label: RegExp): boolean {
  for (const cells of rows) {
    for (let i = 0; i < cells.length - 1; i++) {
      if (!label.test(cells[i])) continue;
      // 값은 라벨 다음 셀, 또는 종류 셀(보통주식 등) 하나를 건넌 셀에 있다.
      for (const next of [cells[i + 1], cells[i + 2]]) {
        const val = next === undefined ? null : strictNumericCell(next);
        if (val !== null && val > 0) return true;
      }
    }
  }
  return false;
}
export function labelTextValue(rows: string[][], label: RegExp): boolean {
  for (const cells of rows) {
    for (let i = 0; i < cells.length - 1; i++) {
      if (!label.test(cells[i])) continue;
      const text = cells[i + 1].trim();
      if (text && text !== "-" && text !== "해당사항없음") return true;
    }
  }
  return false;
}
/**
 * 계열 A15 (612D039, 설계 673 §2-2) — 취득 게이트를 사채 갈래와 자기주식 갈래로 분리한다.
 * 게이트 전체 판정(사채∨자기주식)은 계열 J와 동일하게 유지하되, 일반 라벨
 * `^발행방법$` 폴백은 사채 갈래가 열릴 때만 허용한다. 자기주식 취득결정·신탁계약은
 * 같은 취득 칸을 재사용하는 실제 취득이지만 사채가 아니므로, 그 문서의 `발행방법`
 * 셀을 당초 사채 발행방법으로 읽으면 오염이다.
 */
export function bondAcquisitionSignal(mainDoc: string): boolean {
  const rows = gateRows(mainDoc);
  if (labelPositiveValue(rows, new RegExp(`${GATE_PREFIX}(?:취득\\s*대상|취득한)\\s*사채의\\s*권면(?:\\(전자등록\\))?\\s*(?:총액|금액)?\\s*(?:\\(원\\))?\\s*$`))) return true;
  if (labelPositiveValue(rows, new RegExp(`${GATE_PREFIX}취득\\s*후\\s*(?:사채의\\s*)?권면(?:\\(전자등록\\))?\\s*(?:잔액|총액|금액)\\s*(?:\\(원\\)|\\(통화단위\\))?\\s*$`))) return true;
  const reason = labelTextValue(rows, new RegExp(`${GATE_PREFIX}만기전\\s*취득사유\\s*$`));
  if (reason && (labelPositiveValue(rows, new RegExp(`${GATE_PREFIX}취득금액(?:\\s*금액)?\\s*(?:\\(원\\))?\\s*$`))
    || labelTextValue(rows, new RegExp(`${GATE_PREFIX}취득일자\\s*$`)))) return true;
  return false;
}
export function shareAcquisitionSignal(mainDoc: string, documentText: string): boolean {
  const rows = gateRows(mainDoc);
  // 자기주식 취득결정·신탁계약은 같은 칸을 쓰는 실제 취득 공시다(기존 계약 유지).
  if (/취득\s*예정\s*주식/.test(documentText)
    && labelPositiveValue(rows, new RegExp(`${GATE_PREFIX}취득\\s*예정\\s*금액\\s*(?:\\(원\\))?\\s*$`))) return true;
  // v2.2.6(U-R1a): 신탁계약+자기주식 단어만으로는 게이트를 열지 않는다 — **문서 머리가 자기주식
  // 취득·처분·소각 서식**일 때만 자기주식 갈래다(증권신고서의 공급계약·신탁계약 문단 오염 차단).
  const headCompact = (documentText ?? "").replace(/\s+/g, "").slice(0, 2500);
  if (/신탁\s*계약/.test(documentText) && /자기주식/.test(documentText)
    && /자기주식(?:취득|처분|소각)/.test(headCompact)
    && labelPositiveValue(rows, new RegExp(`${GATE_PREFIX}계약\\s*금액\\s*\\(\\s*원\\s*\\)\\s*$`))) return true;
  return false;
}
export function acquisitionGateOpen(mainDoc: string, documentText: string): boolean {
  return bondAcquisitionSignal(mainDoc) || shareAcquisitionSignal(mainDoc, documentText);
}
/** 강한 매도 신호 — `(처분|매도) 대상 사채의 권면…` 라벨 + 양수 값. 사채 매도 사건 자체를 뜻한다. */
export function saleBondSignal(mainDoc: string): boolean {
  const rows = gateRows(mainDoc);
  return labelPositiveValue(rows, new RegExp(`${GATE_PREFIX}(?:처분|매도)\\s*대상\\s*사채의\\s*권면(?:\\(전자등록\\))?\\s*(?:총액|금액)?\\s*(?:\\(원\\))?\\s*$`));
}
/** 약한 매도 금액 신호 — `(처분|매도) 금액` 라벨. 사채 매도 문맥(매각대상 사채권·재매각·사채권 권면총액)과 함께일 때만 사건이다. */
export function saleAmountSignal(mainDoc: string): boolean {
  const rows = gateRows(mainDoc);
  return labelPositiveValue(rows, new RegExp(`${GATE_PREFIX}(?:처분|매도)\\s*금액(?:\\s*금액)?\\s*(?:\\(원\\))?\\s*$`));
}
export function saleGateOpen(mainDoc: string): boolean {
  return saleBondSignal(mainDoc) || saleAmountSignal(mainDoc);
}



export function resolveTreasuryBondEvent(input: {
  mainDoc: string;
  documentText: string;
  declaredForm?: string | null;
}): TreasuryBondEventDecision {
  const mainDoc = input.mainDoc ?? "";
  const documentText = input.documentText ?? "";
  const compactHead = documentText.replace(/\s+/g, "").slice(0, 3_000);
  const declaredForm = input.declaredForm ?? null;
  // 증권신고서(채무·지분)는 발행 신고서 — 자기사채 취득·매도 사건 문서가 아니다
  // (treasuryBondDealDocumentKind 와 같은 기준: 문서 머리의 `증권신고서` 표지 또는 서식 분류).
  const prospectusDocument = /증권신고서/.test(compactHead)
    || declaredForm === "bond_prospectus"
    || declaredForm === "equity_prospectus"
    || declaredForm === "other_prospectus";
  const dealKind = treasuryBondDealDocumentKind(documentText);
  // v2.2.6(U-R1a): 사건 판정에 쓰는 서식 근거는 **문서 머리 제목**뿐이다 — 전체 문서 텍스트에 라벨이
  // 있다는 이유(느슨한 `매도대상사채의권면 && 매도금액`)로 사건 문서가 되면 빈 템플릿 절(값 `-`)의
  // 문서까지 매도 사건이 된다(계열 J 경계 위반). 느슨한 단서로 사건이 되는 길은 아래 양수 라벨 신호·재매각 문단이 맡는다.
  const headDeal = documentText.replace(/\s+/g, "").slice(0, 2_500);
  const dealKindByTitle: "sale" | "acquisition" | null = (() => {
    if (/발행결정/.test(headDeal) && !/만기전취득결정|매도결정|매수결정/.test(headDeal)) return null;
    if (/자기(?:전환|신주인수권부|교환)?사채매도결정|자기전환사채매도/.test(headDeal)) return "sale";
    if (/자기(?:전환|신주인수권부|교환)?사채만기전취득결정|자기사채취득결정|전환사채\(해외전환사채포함\)발행후만기전사채취득/.test(headDeal)) return "acquisition";
    return null;
  })();
  const bondAcquisition = bondAcquisitionSignal(mainDoc);
  const shareAcquisition = shareAcquisitionSignal(mainDoc, documentText);
  const saleBond = saleBondSignal(mainDoc);
  const saleAmount = saleAmountSignal(mainDoc);
  const resaleTerms = parseBondResaleTerms(documentText, null) !== null;
  const saleContext = BOND_SALE_CONTEXT.test(documentText);

  let acquisition: TreasuryBondEventStatus;
  let acquisitionReason: string;
  let sale: TreasuryBondEventStatus;
  let saleReason: string;

  if (prospectusDocument) {
    // 발행 신고서 안에서 걸린 취득·매도 신호는 다른 사건·주석·계약 문단의 오염이다 — 배제한다.
    acquisition = bondAcquisition || shareAcquisition ? "excluded" : "not-applicable";
    acquisitionReason = acquisition === "excluded" ? "acquisition-signal-in-prospectus" : "prospectus-document";
    sale = saleBond || saleAmount || resaleTerms ? "excluded" : "not-applicable";
    saleReason = sale === "excluded" ? "sale-signal-in-prospectus" : "prospectus-document";
  } else {
    // v2.2.6(U-R1a): `disposalOnly` 특례를 판정으로 흡수한다 — 처분내역이 있고 `취득 후 … 권면잔액`을
    // 밝힌 곳이 없는 문서(재매각)는 과거 취득 이력이 본문에 있어도 취득 사건 문서가 아니다.
    const disposalOnly = /처분\s*내역/.test(documentText) && /매각|매도/.test(documentText)
      && !/취득\s*후\s*사채의\s*권면/.test(documentText);
    const saleResolved = saleBond
      || dealKindByTitle === "sale"
      || resaleTerms
      || (saleAmount && saleContext && dealKindByTitle !== "acquisition" && !bondAcquisition);
    const acquisitionResolved = !disposalOnly
      && (bondAcquisition || dealKindByTitle === "acquisition" || (shareAcquisition && dealKindByTitle !== "sale"));
    if (acquisitionResolved) {
      acquisition = "resolved";
      acquisitionReason = bondAcquisition ? "acquisition-bond-signal"
        : dealKindByTitle === "acquisition" ? "acquisition-deal-form"
          : "acquisition-share-form";
    } else if (disposalOnly || saleResolved) {
      acquisition = "excluded";
      acquisitionReason = disposalOnly ? "disposal-only-resale" : "sale-event-document";
    } else {
      acquisition = "not-applicable";
      acquisitionReason = "no-acquisition-event";
    }
    if (saleResolved) {
      sale = "resolved";
      saleReason = saleBond ? "sale-bond-signal"
        : dealKindByTitle === "sale" ? "sale-deal-form"
          : resaleTerms ? "sale-resale-terms"
            : "sale-amount-with-bond-context";
    } else if (acquisitionResolved) {
      sale = "excluded";
      saleReason = "acquisition-event-document";
    } else {
      sale = "not-applicable";
      saleReason = "no-sale-event";
    }
  }
  return {
    acquisition,
    acquisitionReason,
    sale,
    saleReason,
    dealKind,
    resaleTerms,
    prospectusDocument,
    signals: { bondAcquisition, shareAcquisition, saleBond, saleAmount, saleContext },
  };
}
