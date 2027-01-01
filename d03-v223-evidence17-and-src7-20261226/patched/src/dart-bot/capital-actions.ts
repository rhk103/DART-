/**
 * 자본 변동(합병·주식병합·주식분할·소각·감자) 수집·해석 모듈.
 *
 * 왜 필요한가 —
 *   주식수가 바뀌면 사채의 전환가액·전환가능주식수, 희석률, 원장 잔액의 의미가 함께 바뀐다.
 *   그런데 이 공시들은 `주요사항보고서(회사합병결정)`·`주식병합결정`·`주식소각결정`이라
 *   자금조달 키워드 수집 범위 밖이었고, 원장은 옛 주식수·전환가를 그대로 들고 있었다.
 *   (2026-12-02: 대한항공·아시아나 합병으로 아시아나 CB105·107의 전환대상이 대한항공 주식으로 바뀜)
 *
 * 원칙 —
 *   · 원문에 적힌 비율·금액·일자만 쓴다(추정 금지). 없으면 null로 두고 보류 사유를 남긴다.
 *   · 합병은 전환 **대상**이 바뀌는 사건이라 발행사 주식수를 함부로 바꾸지 않는다 —
 *     사채 조건(전환가·전환가능주식수)만 조정하고 대상 주식을 함께 기록한다.
 */
import { parseDateCell, parseAmount, normalizeText, stripMarkupText } from "./parse/normalize";
import { classifyReportForm, isCapitalEventForm } from "../../../../lib/disclosure-domain/src/report-taxonomy.ts";

export type CorporateActionKind =
  | "merger"
  | "share_merge"
  | "share_split"
  | "cancellation"
  | "capital_reduction";

export type CorporateAction = {
  kind: CorporateActionKind;
  receiptNo: string;
  title: string;
  /** 효력일(합병기일·병합일·소각일). 원문에 없으면 null. */
  effectiveDate: string | null;
  /** 합병비율(신주/구주). 주식병합은 1/n(예: 5:1 → 0.2), 분할은 n. */
  ratio: number | null;
  /** 전환가액 — 병합·분할 전/후. */
  priceBefore: number | null;
  priceAfter: number | null;
  sharesBefore: number | null;
  sharesAfter: number | null;
  /** 전환 대상 주식(합병 후) — 예: `㈜대한항공 기명식 보통주식`. */
  conversionTarget: string | null;
  counterparty: string | null;
  /** 소각 주식수(소각·감자). */
  canceledShares: number | null;
  canceledAmount: number | null;
  sourceText: string | null;
};

/** 제목으로 자본 변동 유형을 판정한다. 자금조달 공시가 아니면 null. */
export function classifyCorporateAction(title: string | null | undefined): CorporateActionKind | null {
  const text = normalizeText(title);
  if (!text) return null;
  // R8(2026-12-06): 자본 변동 서식 판정의 정본은 `report-taxonomy`다. 이 함수는
  // 자금조달 키워드·화면·원장이 각자 정규식으로 판정하던 다섯 번째 사본이었다.
  // 서식이 자본 변동이면 그 서식 이름이 곧 이 모듈의 종류다.
  const form = classifyReportForm(title);
  return isCapitalEventForm(form) ? (form as CorporateActionKind) : null;
}

export type MergerRow = {
  /** 요약 회차 숫자(기존 소비자 호환). 상세 회차(`317-1`)는 roundKey 에 보존한다. */
  round: number | null;
  /** 상세 회차를 보존한 식별자 — `317-1` 또는 `317`. 회차를 숫자로 뭉치지 않는다(J7/EXT-V22-01). */
  roundKey: string | null;
  priceBefore: number | null;
  ratio: number | null;
  priceAfter: number | null;
  sharesBefore: number | null;
  sharesAfter: number | null;
  conversionTarget: string | null;
};

/**
 * v2.2.2(K4/EXT-V221-05) — 합병보정 행의 자료형 범위 가드(경험 임계값).
 *
 * 금액·수량의 단위 오독(날짜·전화번호·계정번호)을 채택 단계에서 거르는 최소 안전 조치다.
 * **후보 수집 단계에서는 버리지 않는다** — 범위 밖 후보를 미리 버리면 같은 회차의 상충 후보가
 * 하나로 줄어 유일 후보가 되어 확정되는 우회가 생긴다(90원 vs 200원). 경합 판정이 끝난 뒤
 * 채택할 후보 하나에만 이 가드를 적용한다.
 */
export function isPlausibleMergerRow(row: Pick<MergerRow, "priceBefore" | "priceAfter" | "sharesBefore" | "sharesAfter" | "ratio">): boolean {
  const validPrice = (v: number | null): boolean => v !== null && Number.isInteger(v) && v >= 100 && v <= 5_000_000;
  const validShares = (v: number | null): boolean => v !== null && Number.isInteger(v) && v >= 1 && v <= 100_000_000_000;
  return row.ratio !== null && validPrice(row.priceBefore) && validPrice(row.priceAfter)
    && validShares(row.sharesBefore) && validShares(row.sharesAfter);
}

/**
 * `[합병에 따른 전환조건 등의 변경내역]` 표를 읽는다.
 *   제105회 영구전환사채 … 10,458 | 0.2736432 | 38,218 | (합병 전) 16,733,601 | (합병 후) 4,578,994
 */
export function parseMergerAdjustmentRows(documentText: string): MergerRow[] {
  const text = normalizeText(stripMarkupText(documentText));
  // v2.2(EXT-V3-01·10-A-1): 발행회사 **자신의** `[합병에 따른 전환조건 등의 변경내역]` 절만 후보로 본다.
  //  `[피흡수합병법인인 …의 전환조건 등의 변경내역]` 같은 타 법인 절, 절 표제 없는 `합병 후 조정 전환가액`
  //  문구(주석·설명)는 금융사건 귀속이 다르므로 채택하지 않는다(20201014000275 오염 차단).
  const sectionMatch = text.match(/\[\s*합병에\s*따른\s*전환조건[^\]]*\]/);
  if (!sectionMatch || sectionMatch.index === undefined) return [];
  const rawSection = text.slice(sectionMatch.index + sectionMatch[0].length);
  // 표 뒤 각주(`주) …`)를 행으로 읽지 않도록 각주 앞에서 자른다. `(주)` 법인격 표기와 구분한다(앞 공백 필수).
  const footnoteAt = rawSection.search(/(?:^|\s)주(?:\s*\d+)?\s*\)/);
  // v2.2.1(J7/EXT-V22-11): 절 종료 경계 — 다음 대괄호 절 표제(`[ … ]`)나 `※ 관련공시` 이후의 다른 절
  // 숫자를 이 합병보정 행으로 끌어오지 않는다.
  const nextSectionAt = rawSection.search(/(?:\[\s*(?!합병)[^\]]{2,60}\s*\])|(?:※\s*관련\s*공시)/);
  const ends = [footnoteAt > 0 ? footnoteAt : Number.POSITIVE_INFINITY, nextSectionAt > 0 ? nextSectionAt : Number.POSITIVE_INFINITY];
  const sectionEnd = Math.min(...ends);
  const section = Number.isFinite(sectionEnd) ? rawSection.slice(0, sectionEnd) : rawSection;
  const blocks = section.split(/(?=제\s*\d{1,3}(?:\s*-\s*\d{1,3})?\s*회)/).slice(1);
  // v2.2.1(J7/EXT-V22-09): 회차 Map 으로 미리 중복을 제거하지 않는다 — 상충 후보를 유일성 판정 전에
  // 보존해야 동일 회차 상충·중복·정정 전후를 구분할 수 있다(원본 후보 전부 반환).
  const rows: MergerRow[] = [];
  for (const block of blocks) {
    const roundMatch = block.match(/^제\s*(\d{1,3})(?:\s*-\s*(\d{1,3}))?\s*회/);
    if (!roundMatch) continue;
    const round = Number(roundMatch[1]);
    const roundKey = roundMatch[2] ? `${roundMatch[1]}-${roundMatch[2]}` : roundMatch[1]!;
    const body = block.slice(roundMatch[0].length, roundMatch[0].length + 400);
    // 사채 종류 표기(전환사채 등)가 먼저 있어야 사채 조건 행이다.
    if (!/(?:전환\s*사채|신주\s*인수권\s*부?\s*사채|교환\s*사채|사채)/.test(body)) continue;
    // 셀 값은 업무 자료형이 맞는 숫자 토큰만: 선행 0 식별자·날짜(점 2개)·비율(%)·괄호 회계금액 제외.
    const numbers = [...body.matchAll(/(?<![\d,.(])(\d[\d,]*(?:\.\d+)?)(?![\d,%])/g)]
      .map((match) => match[1]!)
      .filter((value) => !/^0\d/.test(value)); // 00115694 같은 법인·사업자 식별자 배제
    if (numbers.length < 5) continue;
    const ratioValue = numbers.find((value) => /^0?\.\d+$/.test(value));
    if (!ratioValue) continue;
    const ratioIndex = numbers.indexOf(ratioValue);
    if (ratioIndex < 1 || ratioIndex + 3 >= numbers.length) continue;
    const priceBeforeRaw = numbers[ratioIndex - 1];
    const priceAfterRaw = numbers[ratioIndex + 1];
    const sharesBeforeRaw = numbers[ratioIndex + 2];
    const sharesAfterRaw = numbers[ratioIndex + 3];
    const ratio = Number(ratioValue);
    const targetMatch = body.match(/(?:\(\s*)?합병\s*후\s*\)\s*([^\n]{2,60}?(?:보통주식|우선주식))/);
    const row: MergerRow = {
      round: Number.isFinite(round) ? round : null,
      roundKey,
      priceBefore: parseAmount(priceBeforeRaw ?? null),
      ratio: ratio !== null && Number.isFinite(ratio) && ratio > 0 ? ratio : null,
      priceAfter: parseAmount(priceAfterRaw ?? null),
      sharesBefore: parseAmount(sharesBeforeRaw ?? null),
      sharesAfter: parseAmount(sharesAfterRaw ?? null),
      conversionTarget: targetMatch ? targetMatch[1].trim() : null,
    };
    if (row.ratio === null) continue;
    // v2.2.2(K4/EXT-V221-05): 자료형 범위 밖 후보도 모은다 — 여기서 버리면 같은 회차 상충 판정이 우회된다.
    rows.push(row);
  }
  return rows;
}

/**
 * v2.2.3(L4/REV222-m01) — 합병보정 후보 집합에 대한 **파서 내부 단일 판정**.
 *
 * 같은 후보 집합을 파서(dart-client 후처리)가 `matched → distinctRows` 로, 공개 객체
 * (`structured-context.mergerAdjustment.rows`)는 `isPlausibleMergerRow` 필터로, 원장 소비
 * (`extractCorporateAction`)은 `rows.find(round) ?? rows[0]` 으로 각자 판정하고 있었다.
 * 여기서는 파서 내부 판정만 하나의 함수로 모은다(공개 계약·원장 경로는 별도 승인 전 변경하지 않는다).
 *
 *  · `candidate` — 현재 회차와 맞는 후보가 값까지 하나(같은 값의 중복 행 포함). `plausible=false` 면
 *    자료형 범위 가드에 걸린 후보뿐이라는 뜻이다(채택하지 않는다).
 *  · `conflict`  — 같은 회차 후보가 값이 다른 여럿이다 → 어느 것이 정본인지 입증할 수 없다(미적용).
 *  · `unmatched` — 현재 회차가 없거나 일치하는 행이 없다.
 */
export function resolveMergerAdjustment(
  rows: MergerRow[],
  roundKey: string | null,
): { status: "candidate"; row: MergerRow; plausible: boolean } | { status: "conflict"; rows: MergerRow[] } | { status: "unmatched" } {
  if (!roundKey) return { status: "unmatched" };
  const matched = rows.filter((entry) => entry.roundKey === roundKey);
  if (matched.length === 0) return { status: "unmatched" };
  const semanticKey = (entry: MergerRow): string => JSON.stringify([
    entry.roundKey, entry.priceBefore, entry.ratio, entry.priceAfter, entry.sharesBefore, entry.sharesAfter,
    entry.conversionTarget ?? null,
  ]);
  const distinctRows = [...new Set(matched.map(semanticKey))];
  if (distinctRows.length !== 1) return { status: "conflict", rows: matched };
  const row = matched[0]!;
  return { status: "candidate", row, plausible: isPlausibleMergerRow(row) };
}

/** 주식병합·분할 비율 — `5:1`, `1:5`, `5 대 1`, `병합비율 0.2`. 병합은 1/n로 돌려준다. */
export function parseShareRatio(documentText: string, kind: CorporateActionKind): number | null {
  const text = normalizeText(stripMarkupText(documentText));
  const ratioPair = text.match(/(\d+(?:\.\d+)?)\s*[:：]\s*(\d+(?:\.\d+)?)/);
  if (ratioPair) {
    const left = Number(ratioPair[1]);
    const right = Number(ratioPair[2]);
    if (left > 0 && right > 0) {
      const factor = kind === "share_merge" ? right / left : left / right;
      if (Number.isFinite(factor) && factor > 0) return factor;
    }
  }
  const decimal = text.match(/병합\s*비율[^0-9]{0,20}(0?\.\d+)/);
  if (decimal) {
    const factor = Number(decimal[1]);
    if (Number.isFinite(factor) && factor > 0) return factor;
  }
  return null;
}

/** 문서·제목에서 자본 변동 1건을 해석한다. 원문에 없는 값은 만들지 않는다. */
export function extractCorporateAction(input: {
  receiptNo: string;
  title: string;
  documentText: string;
  round?: string | null;
  shareCancellation?: { shares: number | null; amount: number | null; scheduledDate: string | null } | null;
}): CorporateAction | null {
  const kind = classifyCorporateAction(input.title);
  if (!kind) return null;
  const text = normalizeText(stripMarkupText(input.documentText));
  const base: CorporateAction = {
    kind,
    receiptNo: input.receiptNo,
    title: input.title,
    effectiveDate: null,
    ratio: null,
    priceBefore: null,
    priceAfter: null,
    sharesBefore: null,
    sharesAfter: null,
    conversionTarget: null,
    counterparty: null,
    canceledShares: null,
    canceledAmount: null,
    sourceText: null,
  };
  if (kind === "merger") {
    // 공개 행(원장 리플레이 입력)은 기존 계약을 유지한다 — 범위 가드를 통과한 행만 본다.
    const rows = parseMergerAdjustmentRows(text).filter(isPlausibleMergerRow);
    const wanted = input.round ? Number(String(input.round).replace(/\D/g, "")) : null;
    const row = (wanted !== null ? rows.find((entry) => entry.round === wanted) : null) ?? rows[0] ?? null;
    const dateMatch = text.match(/합병\s*기일[^0-9]{0,20}(20\d{2}\s*[.\-/년]\s*\d{1,2}\s*[.\-/월]\s*\d{1,2})/);
    const counterparty = text.match(/㈜?\s*([가-힣A-Za-z0-9]{2,20})\s*(?:이|가)?\s*(?:당사를?\s*)?흡수\s*합병/)?.[1] ?? null;
    return {
      ...base,
      effectiveDate: parseDateCell(dateMatch?.[1] ?? null),
      ratio: row?.ratio ?? null,
      priceBefore: row?.priceBefore ?? null,
      priceAfter: row?.priceAfter ?? null,
      sharesBefore: row?.sharesBefore ?? null,
      sharesAfter: row?.sharesAfter ?? null,
      conversionTarget: row?.conversionTarget ?? null,
      counterparty,
      sourceText: row ? text.slice(0, 0) || null : null,
    };
  }
  if (kind === "share_merge" || kind === "share_split") {
    const ratio = parseShareRatio(text, kind);
    const dateMatch = text.match(/(?:병합|분할)\s*(?:기일|예정일)[^0-9]{0,20}(20\d{2}\s*[.\-/년]\s*\d{1,2}\s*[.\-/월]\s*\d{1,2})/);
    const priceBefore = parseAmount(text.match(/(?:전환|행사)가액[^0-9]{0,20}([\d,]{3,})\s*원/)?.[1] ?? null);
    return {
      ...base,
      effectiveDate: parseDateCell(dateMatch?.[1] ?? null),
      ratio,
      priceBefore,
      priceAfter: priceBefore !== null && ratio !== null ? Math.round(priceBefore * ratio) : null,
    };
  }
  if (kind === "cancellation" || kind === "capital_reduction") {
    const dateMatch = text.match(/소각\s*(?:예정)?일[^0-9]{0,20}(20\d{2}\s*[.\-/년]\s*\d{1,2}\s*[.\-/월]\s*\d{1,2})/);
    return {
      ...base,
      effectiveDate: parseDateCell(dateMatch?.[1] ?? null) ?? input.shareCancellation?.scheduledDate ?? null,
      canceledShares: input.shareCancellation?.shares ?? null,
      canceledAmount: input.shareCancellation?.amount ?? null,
    };
  }
  return base;
}

/**
 * 회사 단위 시간순 리플레이 — 자본 변동을 **날짜 순서대로** 각 회차 조건에 적용한다.
 *
 * 원칙: 발행 이후 발생한 변동만, 각 변동의 효력일 순서대로 적용한다(합병이 둘이면 순차 적용).
 * 원문이 합병 후 값을 직접 적었으면(priceAfter) 그 값을 정본으로 쓰고, 없으면 비율로 계산한다.
 * 적용 내역은 `termsDetail.corporateActions`에 남겨 화면·검증이 근거를 되짚을 수 있게 한다.
 */
export function replayCorporateActions<T extends TrancheLike>(
  tranches: T[],
  actions: CorporateAction[],
): T[] {
  if (actions.length === 0) return tranches;
  const ordered = [...actions]
    .filter((action) => action.kind !== "cancellation" && action.kind !== "capital_reduction")
    .sort((a, b) => (a.effectiveDate ?? "9999-12-31").localeCompare(b.effectiveDate ?? "9999-12-31"));
  if (ordered.length === 0) return tranches;
  return tranches.map((tranche) => {
    let price = tranche.currentConversionPrice ?? tranche.initialConversionPrice;
    let shares = tranche.potentialShares;
    let floor = tranche.floorPrice;
    const applied: Array<Record<string, unknown>> = [];
    for (const action of ordered) {
      if (tranche.issueDate && action.effectiveDate && action.effectiveDate < tranche.issueDate) continue;
      // 이미 반영된 변동(합병 후 값이 저장돼 있는 경우)은 다시 적용하지 않는다.
      if (action.priceAfter !== null && price === action.priceAfter) continue;
      const next = applyCorporateActionToTerms({ price, shares }, action);
      if (!next.applied) continue;
      const scale = next.price !== null && price !== null && price > 0 ? next.price / price : null;
      floor = floor !== null && scale !== null ? Math.round(floor * scale) : floor;
      applied.push({
        kind: action.kind,
        receiptNo: action.receiptNo,
        effectiveDate: action.effectiveDate,
        ratio: action.ratio,
        priceBefore: price,
        priceAfter: next.price,
        sharesBefore: shares,
        sharesAfter: next.shares,
      });
      price = next.price;
      shares = next.shares;
    }
    if (applied.length === 0) return tranche;
    return {
      ...tranche,
      currentConversionPrice: price,
      potentialShares: shares,
      floorPrice: floor,
      termsDetail: { ...tranche.termsDetail, corporateActions: applied },
    } as T;
  });
}

type TrancheLike = {
  issueDate: string | null;
  initialConversionPrice: number | null;
  currentConversionPrice: number | null;
  potentialShares: number | null;
  floorPrice: number | null;
  termsDetail: Record<string, unknown>;
};
export function applyCorporateActionToTerms(
  terms: { price: number | null; shares: number | null },
  action: Pick<CorporateAction, "kind" | "ratio" | "priceAfter" | "sharesAfter">,
): { price: number | null; shares: number | null; applied: boolean } {
  if (action.priceAfter !== null || action.sharesAfter !== null) {
    return {
      price: action.priceAfter ?? terms.price,
      shares: action.sharesAfter ?? terms.shares,
      applied: true,
    };
  }
  if (action.ratio === null || action.ratio <= 0) return { ...terms, applied: false };
  const price = terms.price !== null ? Math.round(terms.price / action.ratio) : null;
  const shares = terms.shares !== null ? Math.round(terms.shares * action.ratio) : null;
  return { price, shares, applied: true };
}
