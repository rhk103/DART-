/**
 * 원문 독자(reader) 계층 — `dart-client.ts`에서 옮겨 온 **문자열 → 값** 순수 함수 모음
 * (2026-12-06 P2-4 Stage C, ROOT-PROBLEMS R2).
 *
 * 왜 —
 *   `dart-client.ts`가 HTTP 클라이언트와 원문 해석기를 함께 들고 있어 8,600줄이 됐고,
 *   구조화 추출 함수 하나가 2,555줄이었다. 여기 있는 함수는 모두 (원문 문자열, 라벨/코드)를
 *   받아 값 하나를 돌려주는 **부작용 없는 독자**다. 표 격자·ACODE·정정 전후 열처럼 읽는 규칙만
 *   모아 두면, 도메인 추출기(`structured-fields/`)는 "무엇을 읽을지"만 정한다.
 *
 * 계약 —
 *   · DB·네트워크·전역 상태를 쓰지 않는다(입력이 같으면 출력이 같다).
 *   · 값을 못 읽으면 `null`/`[]`를 돌려준다. 원문에 없는 값을 만들지 않는다(Zero-Fallback).
 *   · `dart-client`를 런타임으로 import하지 않는다 — 타입만 가져온다(esbuild TDZ 방지).
 */
import { entityNameAliasKey, entityNameKey } from "../../../../../lib/entity-identity/src/index.ts";
import { stripMarkup } from "../format";
import { numericCellValue, parseDateCell, strictNumericCell } from "./normalize";
import type { CorporateOwnerLink, ExtractedDisclosure } from "../types";
import type { FetchedReportDocument } from "../dart-client";
import { guardScaledAmount } from "./amount-guard";
import { DERIVED_AMOUNT_CAP, DERIVED_UNIT_PRICE_ROUNDING, FUNDS_TABLE_MATCH_TOL, PRICE_AMOUNT_ABS_TOL, PRICE_AMOUNT_TOL, STATED_TOTAL_PREF } from "./threshold-contracts";

export function compactDateValue(value: string | null | undefined): string | null {
  if (!value) return null;
  const match = value.match(/(20\d{2})\D*(\d{1,2})\D*(\d{1,2})/);
  return match
    ? `${match[1]}${String(Number(match[2])).padStart(2, "0")}${String(Number(match[3])).padStart(2, "0")}`
    : null;
}

export function tableCellsAfterLabel(xml: string, label: RegExp): string[] {
  for (const row of xml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
    const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
      .map((cell) => stripMarkup(cell[1]));
    const labelIndex = cells.findIndex((cell) => label.test(cell));
    if (labelIndex < 0) continue;
    return cells.slice(labelIndex + 1).filter((cell) => cell.trim() && cell.trim() !== "-");
  }
  return [];
}

/**
 * 라벨 오른쪽 칸이 '또 다른 표 머리글'인지 판별한다.
 *
 * 사채·유상증자 문서에는 `종목 | 차입처 | 차입금액 | 차입일 | 만기일 | 이자율` 같은
 * 대차거래 표가 섞여 있는데, 이 표에서 '차입처' 라벨의 오른쪽 칸은 값이 아니라 머리글
 * '차입금액'이다. 그대로 값으로 채택하면 borrowingTerms.lender="차입금액",
 * borrowingTerms.decisionDate="만기일" 같은 오염이 생긴다(2026-11-20 원천차단).
 */
const HEADER_LIKE_CELL = /^(?:차입\s*금액(?:\(원\))?|만기일|차입일|차입처(?:\s*명칭)?|대출기관|이자율|합계|총\s*액|종목|종류|회\s*차|주식수(?:\(주\))?|금액(?:\(원\))?|비율(?:\(%\))?|시작일|종료일|회사\s*또는\s*최대주주와의\s*관계|회사와의\s*관계|선정\s*경위|배정\s*주식수|증권신고서\s*등의\s*자금\s*사용\s*계획)$/;

export function isHeaderLikeCell(value: string | null | undefined): boolean {
  if (value === null || value === undefined) return true;
  const normalized = value.replace(/[\s\u00a0]+/g, " ").trim();
  if (!normalized) return true;
  return HEADER_LIKE_CELL.test(normalized);
}

/**
 * 라벨이 있는 행의 **바로 다음 칸**을 공란·`-`까지 그대로 돌려준다.
 *
 * `tableCellsAfterLabel`은 `-`·빈 칸을 걸러 내므로 "값이 없다"와 "이 행이 없다"를 구분하지 못한다.
 * 2026-12-06: 자기신주인수권부사채만기전취득의 `취득후 … 권면 잔액`이 `-`(전액 취득)인데,
 * 걸러진 빈 배열 때문에 텍스트 폴백이 셀 경계를 넘어 `※ 관련공시 2025-07-25`의 **2025**를
 * 잔액으로 읽었다(애드바이오텍 20251030000558 → `2,025원`).
 */
export function valueCellAfterLabel(
  xml: string,
  label: RegExp,
): { found: boolean; raw: string | null } {
  for (const row of xml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
    const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
      .map((cell) => stripMarkup(cell[1]).trim());
    const labelIndex = cells.findIndex((cell) => label.test(cell));
    if (labelIndex < 0) continue;
    return { found: true, raw: cells[labelIndex + 1] ?? null };
  }
  return { found: false, raw: null };
}

/** 1900~2100은 금액이 아니라 연도다 — 셀/줄 경계를 넘어 읽은 값을 거른다. */
export function isYearLikeAmount(value: number): boolean {
  return Number.isInteger(value) && value >= 1900 && value <= 2100;
}

export function tableValueAfterLabel(xml: string, label: RegExp): string | null {
  const first = tableCellsAfterLabel(xml, label)[0] ?? null;
  if (first === null) return null;
  // 오른쪽 첫 칸이 표 머리글이면 이 행은 값 행이 아니다.
  return isHeaderLikeCell(first) ? null : first;
}

/**
 * 한 행 안에서 '값 라벨'(예: 보통주식 (원)) 바로 뒤 셀의 숫자를 읽는다.
 * 유상증자 결정 표는 `6. 신주 발행가액 | 보통주식 (원) | 1,290,133`처럼 행 라벨과
 * 값 라벨이 같은 행에 있어, 문서 전체에서 '보통주식 (원)'의 마지막 값을 잡으면
 * 기준주가(7. 기준주가)를 발행가로 오인한다. 그래서 행 라벨로 행을 먼저 고정한다.
 */
export function rowNumberAfterLabel(xml: string, rowLabel: RegExp, valueLabel: RegExp): number | null {
  for (const row of xml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
    const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
      .map((cell) => stripMarkup(cell[1]).trim());
    if (!cells.some((cell) => rowLabel.test(cell))) continue;
    const valueIndex = cells.findIndex((cell) => valueLabel.test(cell));
    if (valueIndex < 0) continue;
    for (let index = valueIndex + 1; index < cells.length; index += 1) {
      const value = numericCellValue(cells[index]);
      if (value !== null && value > 0) return value;
    }
  }
  return null;
}

export function paymentDateAfterCorrectionLabel(xml: string): string | null {
  for (const row of xml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
    const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
      .map((cell) => stripMarkup(cell[1]))
      .filter((cell) => cell.trim() && cell.trim() !== "-");
    const labelIndex = cells.findIndex((cell) => /^(?:\d+\.\s*)?납입일\s*$/.test(cell));
    if (labelIndex < 0) continue;
    const values = cells.slice(labelIndex + 1);
    const dates = values.filter((value) => /20\d{2}\s*[년./-]\s*\d{1,2}/.test(value));
    return dates.at(-1) ?? values[0] ?? null;
  }
  return null;
}

export function maturityDateAfterCorrectionLabel(xml: string): string | null {
  for (const row of xml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
    const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
      .map((cell) => stripMarkup(cell[1]))
      .filter((cell) => cell.trim() && cell.trim() !== "-");
    const labelIndex = cells.findIndex((cell) => /(?:사채\s*)?만기일(?:\s*자)?/.test(cell));
    if (labelIndex < 0) continue;
    const values = cells.slice(labelIndex + 1);
    const dates = values.filter((value) => isDateOnlyCell(value) && !/정정|사유|연기|내용|추가/.test(value));
    return dates.at(-1) ?? null;
  }
  return null;
}

/**
 * 칸 전체가 날짜 하나인가 — 표 머리글의 `(2020.04.24) 잔액` 같은 칸을 만기일로 읽지 않는다
 * (2020-05-07 공시 20200507000402: 장단기차입금 표 머리행).
 */
export function isDateOnlyCell(value: string): boolean {
  const trimmed = value.replace(/&cr;|&nbsp;/gi, " ").replace(/\s+/g, " ").trim();
  return /^(?:\(\s*)?20\d{2}\s*[년./-]\s*\d{1,2}\s*[월./-]\s*\d{1,2}\s*일?\s*(?:\))?$/.test(trimmed);
}

/**
 * 같은 이름을 찾되 **부분일치는 쓰지 않는다**.
 * 예전 양방향 `includes` 매칭은 대상자 `한국`을 표의 `한국투자증권` 행과 붙여
 * 다른 회사의 최대주주·재무를 메시지에 찍었다(2026-11-21 F32).
 */
export function matchEntityNameKey(name: string, candidates: readonly string[]): string | undefined {
  const key = entityNameKey(name);
  if (!key) return undefined;
  const exact = candidates.find((candidate) => entityNameKey(candidate) === key);
  if (exact) return exact;
  // 같은 조합을 `줌위 코리아 조합`과 `줌위코리아(Zoomwe Korea) 조합`으로 다르게 적은 문서가 있다.
  // 영문 병기만 다른 경우를 이어 붙이지 않으면 그 대상자의 대표·최대출자자가 통째로 빠졌다
  // (2026-12-02 오늘이엔엠 20261202900552). 정본 키가 먼저이고, 이 비교는 보조 수단이다.
  const aliasKey = entityNameAliasKey(name);
  if (!aliasKey) return undefined;
  return candidates.find((candidate) => entityNameAliasKey(candidate) === aliasKey);
}

export function numericTableValue(xml: string, label: RegExp): number | null {
  const numericCell = tableCellsAfterLabel(xml, label)
    .filter((cell) => /^[-+]?\s*[\d,]+(?:\.\d+)?\s*(?:원|주|%)?$/.test(cell.trim()))
    .at(-1);
  if (!numericCell) return null;
  return strictNumericCell(numericCell);
}

/**
 * 표 머리글에서 '정정 후'(또는 '변경 후') 열의 위치를 찾는다. 정정 전·후가 함께 있는
 * 표가 아니면 null.
 */
export function correctionAfterColumnIndex(headerCells: string[]): number | null {
  const normalized = headerCells.map((cell) => cell.replace(/\s+/g, ""));
  const before = normalized.findIndex((cell) => /^(?:정정|변경)?전$|정정전|변경전/.test(cell));
  const after = normalized.findIndex((cell) => /^(?:정정|변경)?후$|정정후|변경후/.test(cell));
  if (before < 0 || after < 0 || before === after) return null;
  return after;
}

/**
 * 정정 전/후 두 열로 제시되는 표에서 **정정 후** 값을 고른다.
 *
 * 기재정정 문서는 `취득금액 | 1,045,909,000 | 1,052,810,418`처럼 두 값을 나란히 두는데,
 * 기존 코드는 라벨 오른쪽 첫 숫자(정정 전)를 집었다(2026-11-21 신테카바이오).
 * 머리글에 정정 전/후가 없으면 null을 돌려주고 호출부가 기존 규칙으로 폴백한다.
 */
/** 사채 이름에서 (회차, 종류)를 뽑는다 — 표시 문자열 변형에 흔들리지 않는 식별자. */
export function bondRoundParts(name: string): { round: number | null; kind: string } {
  const round = Number(name.match(/제\s*(\d+)\s*회/u)?.[1] ?? Number.NaN);
  const kind = name
    .replace(/제\s*\d+\s*회/u, "")
    .replace(/무기명식|이권부|무이권부|무보증|사모|공모|일반|신주인수권부|전환|교환/gu, (token) => (/전환|교환|신주인수권부/u.test(token) ? token : ""))
    .replace(/사채/g, "")
    .replace(/[\s()]/gu, "")
    .trim();
  return { round: Number.isFinite(round) ? round : null, kind };
}

export function numericAfterCorrectionColumn(
  xml: string,
  rowLabel: RegExp,
  minValue = 1,
): number | null {
  for (const table of xml.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
    const rows = [...table[1].matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map((row) =>
      [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
        .map((cell) => stripMarkup(cell[1]).replace(/[\r\n\t]+/g, " ").trim()));
    let afterIndex: number | null = null;
    for (const cells of rows) {
      if (afterIndex === null) afterIndex = correctionAfterColumnIndex(cells);
      if (afterIndex === null) continue;
      const labelIndex = cells.findIndex((cell) => rowLabel.test(cell) && !/지급|정정|전후|산정|방법|사유/.test(cell));
      if (labelIndex < 0 || labelIndex === afterIndex) continue;
      const value = numericCellValue(cells[afterIndex]);
      if (value !== null && Math.abs(value) >= minValue) return value;
    }
  }
  return null;
}

export function firstNumericTableValue(xml: string, label: RegExp): number | null {
  const numericCell = tableCellsAfterLabel(xml, label)
    .find((cell) => /^[-+]?\s*[\d,]+(?:\.\d+)?\s*(?:원|주|%)?$/.test(cell.trim()));
  if (!numericCell) return null;
  return strictNumericCell(numericCell);
}

/**
 * 같은 행에서 라벨 오른쪽 첫 숫자 — 라벨이 그 행의 첫 칸일 때만 쓴다(다음 행 숫자를 물어오지 않게).
 * `1. 계약금액(원)` 처럼 번호가 붙은 라벨도 받도록 정규식은 호출부가 준다.
 */
export function rowAmountAfterLabel(xml: string, label: RegExp): number | null {
  for (const row of xml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
    const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
      .map((cell) => stripMarkup(cell[1]).replace(/[\r\n\t]+/g, " ").trim());
    const labelIndex = cells.findIndex((cell) => label.test(cell));
    if (labelIndex < 0) continue;
    for (let i = labelIndex + 1; i < cells.length; i += 1) {
      const value = strictNumericCell(cells[i]);
      if (value !== null && value > 0) return value;
    }
  }
  return null;
}

export function codedValue(xml: string, code: string): string | null {
  const pattern = new RegExp(
    `<(?:TD|TH|TE|TU)\\b(?=[^>]*\\b(?:ACODE|AUNIT)=["']${code}["'])[^>]*>([\\s\\S]*?)<\\/(?:TD|TH|TE|TU)>`,
    "i",
  );
  const value = xml.match(pattern)?.[1];
  return value === undefined ? null : stripMarkup(value);
}

export function numericCodedValue(xml: string, code: string): number | null {
  const value = codedValue(xml, code);
  if (!value || value === "-") return null;
  return strictNumericCell(value);
}




/**
 * 증권신고서의 `주권상장법인의 전환사채 또는 신주인수권부사채 여부` — 이 사채가 전환권을 가졌는지.
 *
 * `아니오`인 무보증사채 신고서에도 본문 배경 설명이 과거 전환사채의 전환가액(4,706원)이나
 * 과거 유상증자(10,430,102주·485억)를 인용한다. 그 값을 이 공시의 전환가액·신주수로 읽으면
 * 잔존 사채의 희석률이 이 발행의 것으로 둔갑한다(SK리츠 20260916000474 원문 확인).
 */
/**
 * 증권신고서 `제1부 모집 또는 매출에 관한 사항` 구간의 평문 — 발행 조건의 근거는 여기까지다.
 *
 * 제2부(발행인에 관한 사항) 이후는 재무제표와 그 주석이라, 회사가 과거에 발행한 전환사채의
 * `전환사채에 대한 세부 정보 공시` 표(전환가액·표면이자율·사채종류)와 지분상품 평가표가
 * **이 문서의 발행 조건처럼** 읽힌다(대한전선 20250912000385: 무보증 공모사채 1,550억 신고서에
 * 제153회 전환사채 주석의 전환가 11,524원·표면이자율 0%·신주수 17,575,273주가 붙었다).
 */


export function extractConvertibleBondRights(document: string): boolean | null {
  for (const table of document.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
    const rows = [...(table[1] ?? "").matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map((row) =>
      [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
        .map((cell) => stripMarkup(cell[1]).replace(/\s+/g, " ").trim()),
    );
    for (let rowIndex = 0; rowIndex < rows.length; rowIndex += 1) {
      const cells = rows[rowIndex]!;
      const labelAt = cells.findIndex((cell) => /전환사채\s*또는\s*신주인수권부사채\s*여부/.test(cell));
      if (labelAt < 0) continue;
      // 같은 행에 값이 있는 서식과, 머리행(THEAD)에 라벨만 있고 값은 다음 행에 있는 서식이 있다.
      const inline = cells.slice(labelAt + 1).map((cell) => cell.replace(/\s+/g, "")).filter(Boolean).at(-1) ?? "";
      const candidates = [inline];
      for (let next = rowIndex + 1; next < rows.length && next <= rowIndex + 2; next += 1) {
        candidates.push((rows[next]?.[labelAt] ?? "").replace(/\s+/g, ""));
      }
      for (const answer of candidates) {
        if (/^예$/.test(answer)) return true;
        if (/^아니오?(요)?$/.test(answer)) return false;
      }
    }
  }
  // 표지의 `모집 또는 매출 증권의 종류 및 수`가 전환·교환·신주인수권 없는 사채만 적은 서식.
  // `여부` 칸을 두지 않는 공모 회사채 신고서는 이 줄이 유일한 근거다 — 무기명식 이권부
  // 무보증 공모사채는 전환권이 없다(대한전선 20250912000385).
  const plain = stripMarkup(document);
  const securities = plain.match(/모집\s*또는\s*매출\s*증권의\s*종류\s*및\s*수([\s\S]{0,800}?)(?:모집\s*또는\s*매출\s*총액|증권\s*신고서\s*및\s*투자설명서)/);
  if (securities) {
    const line = (securities[1] ?? "").replace(/\s+/g, " ");
    if (/사채/.test(line) && !/전환\s*사채|신주\s*인수권|교환\s*사채/.test(line)) return false;
  }
  return null;
}

export function extractPriceAdjustment(document: string): FetchedReportDocument["structured"]["priceAdjustment"] {
  const empty: FetchedReportDocument["structured"]["priceAdjustment"] = {
    issueRound: null,
    before: null,
    after: null,
    convertibleShares: null,
    adjustments: [],
  };
  const rows = [...document.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map((row) =>
    [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
      .map((cell) => stripMarkup(cell[1])),
  );
  const adjustments: Array<{
    issueRound: string | null;
    before: number | null;
    after: number | null;
    convertibleShares: number | null;
    convertibleSharesBefore?: number | null;
  }> = [];

  for (let r = 0; r < rows.length; r++) {
    const cells = rows[r];
    const isHeader = cells.some((cell) => /조정\s*전\s*(?:(?:전환|행사|교환)\s*)?가액/.test(cell))
      && cells.some((cell) => /조정\s*후\s*(?:(?:전환|행사|교환)\s*)?가액/.test(cell));
    if (!isHeader) continue;
    // 값은 **머리글이 가리키는 열**에서 읽는다. 표 뒤쪽에 `미전환사채 권면총액`·`조정 후 전환가능주식수`
    // 열이 있어, 마지막 두 숫자를 쓰면 권면 150억을 조정 전 가액으로, 주식수 2,820,079주를 조정 후
    // 가액으로 읽는다(금호에이치티 20230914000303 — 저장 전환가가 282만원이 될 뻔했다).
    const pickCol = (matcher: RegExp) => cells.findIndex((cell) => matcher.test(cell));
    const beforeCol = pickCol(/조정\s*전\s*(?:(?:전환|행사|교환)\s*)?가액/);
    const afterCol = pickCol(/조정\s*후\s*(?:(?:전환|행사|교환)\s*)?가액/);

    for (const dataCells of rows.slice(r + 1, r + 10)) {
      if (dataCells.some((cell) => /^\d+\./.test(cell.trim()) || /조정사유|이사회결의일|근거|담당자|주식수/.test(cell.replace(/\s+/g, "")))) break;
      const round = dataCells.find((cell) => /^\d+$/.test(cell.trim()))
        ?? dataCells.find((cell) => /제?\s*\d+\s*회차?/.test(cell.trim()));
      const roundStr = round ? `${round.replace(/[^\d]/g, "") || round.trim()}회` : null;
      const numericValues = dataCells
        .map((cell) => numericCellValue(cell))
        .filter((value): value is number => value !== null);
      let before: number | null;
      let after: number | null;
      if (beforeCol >= 0 && afterCol >= 0) {
        // 머리 행에만 있는 라벨 열(rowspan)만큼 데이터 행이 짧다 — 그만큼 왼쪽으로 당겨 읽는다.
        // (엠젠솔루션 20261016900598: 머리 `1. 조정에 관한 사항 | 회차 | 상장여부 | 조정전 | 조정후`,
        //  데이터 `22 | 비상장 | 2,148 | 2,138`.)
        const shift = Math.max(0, cells.length - dataCells.length);
        const beforeIdx = Math.max(0, beforeCol - shift);
        const afterIdx = Math.max(0, afterCol - shift);
        before = beforeIdx < dataCells.length ? numericCellValue(dataCells[beforeIdx]) : null;
        after = afterIdx < dataCells.length ? numericCellValue(dataCells[afterIdx]) : null;
        // 가액은 100원~500만원 범위다 — 권면총액·주식수를 가액으로 오인하지 않는다.
        const priceLike = (value: number | null): value is number => value !== null && value >= 100 && value <= 5_000_000;
        if (!priceLike(before) || !priceLike(after)) continue;
      } else {
        if (numericValues.length < 2) continue;
        before = numericValues.at(-2) ?? null;
        after = numericValues.at(-1) ?? null;
      }
      // 조정 전·후가 **같은** 행은 가액조정이 아니다 — 증권신고서의 행사가액 산정표(일자·종가·
      // 거래량·거래대금)처럼 조정 표와 비슷한 모양의 시세 표가 같은 숫자 두 개를 남긴다
      // (유니켐 20251002000458: 거래량 212,029가 `조정 전=조정 후` 가액으로 들어와 전환가를 덮었다).
      if (before !== null && after !== null && before === after) continue;
      if (!adjustments.some((a) => a.issueRound === roundStr && a.before === before && a.after === after)) {
        adjustments.push({
          issueRound: roundStr,
          before,
          after,
          convertibleShares: null,
        });
      }
    }
  }

  if (adjustments.length > 0) {
    return {
      issueRound: adjustments[0].issueRound,
      before: adjustments[0].before,
      after: adjustments[0].after,
      convertibleShares: null,
      adjustments,
    };
  }
  return empty;
}

/**
 * R7 — 전환가액·신주인수권행사가액·교환가액 조정 안내공시의 본문 표.
 *
 * 안내공시에는 `4. 전환·행사·교환가능 주식수 변동` 표가 있고 그 안에
 *   회차 | 미행사증권의 권면(전자등록)총액(원) | 조정전 …주식수(주) | 조정후 …주식수(주)
 * 가 그대로 적혀 있다(2026-11-28 금호전기 20260921800353 원문 확인).
 * 예전 파서는 `3. 조정에 관한 사항`(전환가액)만 읽어, 이 공시만 있는 회차는 원장에서
 * 권면·잔액을 못 찾아 `missing_issuance_evidence`로 남았다.
 */
export function extractPriceAdjustmentNotice(
  document: string,
): Array<{
  round: number;
  unexercisedFaceAmount: number;
  sharesBefore: number | null;
  sharesAfter: number | null;
  priceBefore: number | null;
  priceAfter: number | null;
}> {
  const numbersOf = (value: string | undefined): number | null => {
    const digits = (value ?? "").replace(/[^\d]/g, "");
    if (!digits) return null;
    const parsed = Number(digits);
    return Number.isFinite(parsed) && parsed > 0 ? parsed : null;
  };
  // `3. 조정에 관한 사항` 표(회차 | 조정전 가액 | 조정후 가액) — 가격을 표에서 직접 읽는다.
  const prices = new Map<number, { before: number | null; after: number | null }>();
  for (const table of document.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
    const rows = [...table[1]!.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map((row) =>
      [...row[1]!.matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
        .map((cell) => stripMarkup(cell[1]).replace(/\s+/g, " ").trim()),
    );
    for (let index = 0; index < rows.length; index += 1) {
      const cells = rows[index]!;
      // 가액 칸만 찾는다 — `조정전 …가능주식수` 칸을 가액으로 읽으면 주식수가 가격이 된다.
      const isPriceCell = (cell: string, side: "전" | "후") =>
        new RegExp(`조정\\s*${side}`).test(cell) && /가액|가격/.test(cell) && !/주식수/.test(cell);
      const beforeCol = cells.findIndex((cell) => isPriceCell(cell, "전"));
      const afterCol = cells.findIndex((cell) => isPriceCell(cell, "후"));
      if (beforeCol < 0 || afterCol < 0) continue;
      for (const dataRow of rows.slice(index + 1)) {
        // 다음 섹션(`4. …`)이나 다른 표의 머리행이 나오면 이 표는 끝난 것이다 —
        // 계속 읽으면 아래 주식수 표의 값을 가액으로 덮어쓴다.
        if (/^\d+\.\s/.test((dataRow[0] ?? "").trim()) || dataRow.some((cell) => /^회\s*차$/.test(cell.replace(/\s+/g, "")))) break;
        // 바로 위 첫 열(`3. 조정에 관한 사항`)은 데이터 행에 없는 라벨 칸이다 — 그만큼 열이 당겨진다.
        const shift = Math.max(0, cells.length - dataRow.length);
        const round = Number(dataRow[0]?.match(/\d+/)?.[0] ?? NaN);
        if (!Number.isFinite(round) || round <= 0) break;
        prices.set(round, { before: numbersOf(dataRow[beforeCol - shift]), after: numbersOf(dataRow[afterCol - shift]) });
      }
      break;
    }
  }

  const entries: Array<{
    round: number;
    unexercisedFaceAmount: number;
    sharesBefore: number | null;
    sharesAfter: number | null;
    priceBefore: number | null;
    priceAfter: number | null;
  }> = [];
  const seen = new Set<number>();
  for (const table of document.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
    const html = table[1]!;
    const flat = stripMarkup(html).replace(/\s+/g, "");
    // 미행사증권의 권면총액 열과 조정 전·후 주식수 열이 함께 있는 표만 대상이다.
    if (!/권면(?:\(전자등록\))?총액/.test(flat) || !/조정전["\s\S]{0,40}?주식수/.test(flat) || !/조정후/.test(flat)) continue;
    const rows = [...html.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map((row) =>
      [...row[1]!.matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
        .map((cell) => stripMarkup(cell[1]).replace(/\s+/g, " ").trim()),
    );
    let headerIndex = -1;
    let roundCol = -1;
    let amountCol = -1;
    let beforeCol = -1;
    let afterCol = -1;
    for (let index = 0; index < rows.length; index += 1) {
      const cells = rows[index]!;
      const amount = cells.findIndex((cell) => /권면(?:\s*\(전자등록\))?\s*총액/.test(cell));
      const before = cells.findIndex((cell) => /조정\s*전/.test(cell) && /주식수/.test(cell));
      const after = cells.findIndex((cell) => /조정\s*후/.test(cell) && /주식수/.test(cell));
      if (amount >= 0 && after >= 0) {
        headerIndex = index;
        amountCol = amount;
        beforeCol = before;
        afterCol = after;
        roundCol = cells.findIndex((cell) => /^회\s*차$/.test(cell.replace(/\s+/g, "")));
        break;
      }
    }
    if (headerIndex < 0) continue;
    for (const row of rows.slice(headerIndex + 1)) {
      // 헤더의 첫 칸(`4. 전환·행사·교환가능 주식수 변동`)은 데이터 행에 없다 — 그만큼 열이 당겨진다.
      // `통화단위` 칸(3S·한울반도체: `KRW : South-Korean Won`)은 헤더의 권면총액 열에 속한
      // 설명값이다 — 데이터 행에서만 빼고, 그만큼 열을 당겨 맞춘다.
      const headerCells = rows[headerIndex]!;
      const keptRow = row.filter((cell) => !/^[A-Z]{3}\s*[:：]/.test(cell));
      const shift = Math.max(0, headerCells.length - keptRow.length);
      const cellAt = (col: number): string | undefined => (col >= 0 ? keptRow[col - shift] : undefined);
      const roundText = roundCol >= 0 ? cellAt(roundCol) ?? "" : keptRow[0] ?? "";
      // 회차 칸은 숫자만 있는 칸이다 — 금액 칸(`3,000,000,000`)을 회차로 읽지 않는다.
      const round = /^\d{1,4}$/.test(roundText.trim()) ? Number(roundText.trim()) : NaN;
      const faceAmount = numbersOf(cellAt(amountCol));
      if (!Number.isFinite(round) || round <= 0 || faceAmount === null) continue;
      if (seen.has(round)) continue;
      seen.add(round);
      const price = prices.get(round);
      entries.push({
        round,
        unexercisedFaceAmount: faceAmount,
        sharesBefore: beforeCol >= 0 ? numbersOf(cellAt(beforeCol)) : null,
        sharesAfter: afterCol >= 0 ? numbersOf(cellAt(afterCol)) : null,
        priceBefore: price?.before ?? null,
        priceAfter: price?.after ?? null,
      });
    }
  }
  return entries;
}

/** `7. 조정가액 적용일` — 그 표의 금액·주식수가 어느 날 기준인지. */
export function extractPriceAdjustmentAppliedAt(document: string): string | null {
  const text = stripMarkup(document);
  const match = text.match(/조정\s*가액\s*적용\s*일[\s\S]{0,60}?(\d{4})\s*[-.년]\s*(\d{1,2})\s*[-.월]\s*(\d{1,2})/);
  if (!match) return null;
  return `${match[1]}-${match[2]!.padStart(2, "0")}-${match[3]!.padStart(2, "0")}`;
}

export function extractAdjustedConvertibleShares(document: string): { before: number | null; after: number | null } | number | null {
  const rows = [...document.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map((row) =>
    [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
      .map((cell) => stripMarkup(cell[1])),
  );
  let headerIndex = rows.findLastIndex((cells) =>
    cells.some((cell) => /조정\s*전\s*(?:(?:(?:전환|행사|교환)\s*(?:[ㆍ·/,]\s*)?)+)?가능\s*주식수/.test(cell))
    && cells.some((cell) => /조정\s*후\s*(?:(?:(?:전환|행사|교환)\s*(?:[ㆍ·/,]\s*)?)+)?가능\s*주식수/.test(cell)),
  );
  if (headerIndex < 0) {
    headerIndex = rows.findIndex((cells) =>
      cells.some((cell) => /조정\s*전\s*(?:(?:(?:전환|행사|교환)\s*(?:[ㆍ·/,]\s*)?)+)?가능\s*주식수/.test(cell))
      || cells.some((cell) => /조정\s*후\s*(?:(?:(?:전환|행사|교환)\s*(?:[ㆍ·/,]\s*)?)+)?가능\s*주식수/.test(cell)),
    );
  }
  if (headerIndex < 0) return null;
  for (const cells of rows.slice(headerIndex + 1, headerIndex + 4)) {
    const numericValues = cells
      .map((cell) => numericCellValue(cell))
      .filter((value): value is number => value !== null);
    if (numericValues.length >= 2) {
      return {
        before: numericValues.at(-2) ?? null,
        after: numericValues.at(-1) ?? null,
      };
    }
    if (numericValues.length === 1) return numericValues[0];
  }
  return null;
}

/**
 * 이 문서가 **권리 행사** 공시인가 — 발행결정 신고서의 `전환에 따라 발행할 주식수`·과거 행사 이력
 * 문단은 이 공시의 행사가 아니다(바이오솔루션 20260805000524: 발행결정 기재정정의 옵션 설명이
 * 인용한 2026-03-11 전환청구권 행사 1,631,833주를 이 공시의 행사로 만들어 원장에 사건이 생겼다).
 */
export function exerciseDisclosureDocument(document: string): boolean {
  // 문서 머리의 **서식 이름**만 본다 — 본문 `※관련공시` 목록에 `전환사채권발행결정`이 붙어 있어도
  // 그것은 행사 공시가 발행결정을 인용한 것이다(풍원정밀 전환청구권행사).
  const head = stripMarkup(document.replace(/<style\b[\s\S]*?<\/style>/gi, " ").slice(0, 20_000))
    .replace(/\s+/g, "");
  if (/발행결정|발행조건확정/.test(head.slice(0, 160))) return false;
  return /(?:전환청구권|신주인수권|교환청구권)행사|전환청구서|교환청구서/.test(head.slice(0, 1_500));
}

export function extractConversionExercise(document: string): FetchedReportDocument["structured"]["conversionExercise"] {
  const claimantMatch = document.match(/(?:전환\s*청구\s*(?:사채권자|자|인)|행사\s*(?:사채권자|자|인)|청구\s*(?:사채권자|자|인))\s*[:：]?\s*([가-힣A-Za-z0-9㈜(주) ]{2,30})/);
  const claimant = claimantMatch ? stripMarkup(claimantMatch[1]).replace(/^[-:：\s]+/, "").trim() : null;

  // '납입'만으로 라벨을 잡으면 바로 옆 '납입일' 칸의 날짜를 납입방법으로 읽는다
  // (2026-11-20 두산퓨얼셀: paymentMethod="2026년 11월 12일"). 라벨을 좁히고 날짜는 버린다.
  const paymentMethod = (() => {
    const value = tableValueAfterLabel(document, /^납입(?:\s*방법|\s*수단)?$|납입\s*(?:방법|수단)/)
      ?? (/대용\s*납입/i.test(document) ? "사채 대용납입 (현금 유입 없음 · 사채 소멸)" : /현금\s*납입/i.test(document) ? "현금 납입 (신규 현금 유입)" : null);
    if (value && /^\s*20?\d{2}\s*[년./-]/.test(value)) return null;
    return value;
  })();

  const empty = {
    amount: null,
    price: null,
    shares: null,
    totalShares: null,
    ratio: null,
    exerciseDate: null,
    claimant: claimant || null,
    paymentMethod: paymentMethod || null,
    initialIssueAmount: null,
    listingDate: null,
  };

  // 2026-12-06: `-발행주식총수(주)`는 전환청구 표의 `전환청구 후 총 발행주식수`다. 유상증자 결정·정정
  // 문서의 `증자전 발행주식총수`도 같은 라벨을 쓰므로, 권리행사 서식일 때만 읽는다
  // (아니면 유상증자 공시의 conversionExercise.totalShares에 증자전 주식수가 들어간다).
  const exerciseContext = exerciseDisclosureDocument(document);
  const totalShares = exerciseContext ? numericTableValue(document, /-?\s*발행주식총수\s*\(주\)/) : null;
  const rawRatio = exerciseContext ? tableValueAfterLabel(document, /-?\s*발행주식총수\s*대비\s*\(%\)/) : null;
  const ratio = rawRatio ? (rawRatio.endsWith("%") ? rawRatio : `${rawRatio}%`) : null;
  // 2026-12-01 파인엠텍 20261201900812: 전환우선주 전환청구 공시는 **표가 아니라 문단**으로
  //  "전환으로 발행될 주식수 : 보통주 1,607,818주"를 적는다. 표만 읽어 `newShares`가 비었고,
  //  화면 요약에는 1,607,818주가 나와 구조화 값이 어긋났다. 문단 표기를 함께 읽는다.
  const parsedShares = numericTableValue(document, /전환청구권\s*행사주식수(?:\s*누계)?\s*\(주\)/)
    ?? (exerciseDisclosureDocument(document) ? (() => {
      const text = stripMarkup(document).replace(/\s+/g, " ");
      const match = text.match(/전환(?:청구권)?\s*행사\s*주식수(?![가-힣])[^0-9]{0,30}?([\d,]{3,})/)
        ?? text.match(/전환으로\s*발행(?:될|할)?\s*(?:보통)?주식수[^0-9]{0,20}?([\d,]{3,})/);
      if (!match) return null;
      const value = Number(match[1]!.replace(/,/g, ""));
      return Number.isFinite(value) && value > 0 ? value : null;
    })() : null);

  // 권리 행사 공시가 아니면 행사 표를 읽지 않는다 — 지분증권 신고서의 재무재표·주가 표를
  // `청구금액·전환가액·발행주식수` 머리행으로 오인해 엉뚱한 사건이 생겼다(상지건설 20250425000485:
  // 신주 471,247,306,680주).
  const headerIndex = exerciseDisclosureDocument(document)
    ? [...document.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)]
      .findIndex((row) => {
        const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
          .map((cell) => stripMarkup(cell[1]));
        return cells.some((cell) => /청구금액|행사금액|교환금액/.test(cell))
          && cells.some((cell) => /전환가액|행사가액|교환가액/.test(cell))
          && cells.some((cell) => /발행[한할]?\s*주식수/.test(cell));
      })
    : -1;

  let sumAmount = 0;
  let sumShares = 0;
  let latestPrice: number | null = null;
  let latestDate: string | null = null;
  let listingDate: string | null = null;
  let hasValidRow = false;
  const rounds: Array<{
    round: number | null;
    bondKind?: string | null;
    amount: number | null;
    price: number | null;
    shares: number | null;
    listingDate?: string | null;
    exerciseDate?: string | null;
    initialIssueAmount?: number | null;
  }> = [];

  if (headerIndex >= 0) {
    const rows = [...document.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)];
    for (const row of rows.slice(headerIndex + 1)) {
      const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
        .map((cell) => stripMarkup(cell[1]));
      if (cells.length < 5 || !/^\d{4}[-.]\d{1,2}[-.]\d{1,2}$/.test(cells[0] ?? "")) continue;

      const dateStr = cells[0].trim();
      if (!latestDate || dateStr > latestDate) {
        latestDate = dateStr;
      }

      let rowListingDate: string | null = null;
      if (cells.length >= 6) {
        // R3: 날짜 필드는 **날짜로 파싱되는 값만** 받는다. 표 칸에 수수료 문구(코스닥 상장규정 별표 등)가
        // 들어 있는 서식(SG 20260720000162·20260901000272)이 상장일 자리에 저장됐다.
        const dateCell = cells.slice(5).map((c) => parseDateCell(c)).find((value) => value !== null) ?? null;
        if (dateCell) {
          rowListingDate = dateCell;
          if (!listingDate || rowListingDate > listingDate) {
            listingDate = rowListingDate;
          }
        }
      }

      let amt: number | null = null;
      let pr: number | null = null;
      let sh: number | null = null;
      let rowRound: number | null = null;
      let rowKind: string | null = null;

      if (cells.length >= 7 && /^\d+$/.test(cells[1]) && cells[3] && cells[4] && cells[5]) {
        rowRound = Number(cells[1]);
        rowKind = cells[2] || null;
        amt = strictNumericCell(cells[3]);
        pr = strictNumericCell(cells[4]);
        sh = strictNumericCell(cells[5]);
      } else {
        const nums = cells.slice(1).map((c) => {
          if (/\d{4}[-./]\d{1,2}/.test(c)) return null;
          return strictNumericCell(c);
        }).filter((n): n is number => n !== null && n > 0);

        const dataNums = (nums.length >= 4 && nums[0] < 100) ? nums.slice(1) : nums;
        amt = dataNums.find((n) => n >= 10_000_000) ?? dataNums[0] ?? null;
        pr = dataNums.find((n) => n >= 100 && n < 10_000_000 && n !== amt) ?? dataNums[1] ?? null;
        sh = dataNums.find((n) => n > 0 && n !== amt && n !== pr) ?? dataNums[2] ?? null;
      }

      if (amt) sumAmount += amt;
      if (sh) sumShares += sh;
      if (pr) latestPrice = pr;
      if (amt || sh || pr) {
        hasValidRow = true;
        rounds.push({
          round: rowRound,
          bondKind: rowKind,
          amount: amt,
          price: pr,
          shares: sh,
          exerciseDate: dateStr,
          listingDate: rowListingDate ?? listingDate,
        });
      }
    }
  }

  // 발행당시 사채의 권면총액
  let initialIssueAmount: number | null = null;
  const initialAmtStr = tableValueAfterLabel(document, /발행당시\s*사채의\s*권면(?:\(전자등록\))?총액/);
  if (initialAmtStr) {
    const num = Number(initialAmtStr.replace(/[^\d]/g, ""));
    if (Number.isFinite(num) && num > 0) initialIssueAmount = num;
  }

  const finalShares = parsedShares ?? (sumShares > 0 ? sumShares : null);
  const finalAmount = sumAmount > 0 ? sumAmount : null;
  const finalPrice = latestPrice;

  if (!hasValidRow && parsedShares === null && totalShares === null) {
    return empty;
  }

  return {
    amount: finalAmount,
    price: finalPrice,
    shares: finalShares,
    totalShares,
    ratio,
    exerciseDate: latestDate,
    claimant: claimant || null,
    paymentMethod: paymentMethod || null,
    initialIssueAmount,
    listingDate,
    rounds: rounds.length > 0 ? rounds : undefined,
  };
}

export function extractCorporateFinancials(
  document: string,
  targetName: string,
  options: { allowUnscoped?: boolean } = {},
): {
  equity: number | null;
  debt: number | null;
  revenue: number | null;
  netIncome: number | null;
} | null {
  if (!targetName || targetName === "-" || /개인|사채권자/.test(targetName)) return null;
  // 재무 표는 대상자 한 곳의 것만 붙는다. 문서 안의 첫 재무 표를 이름과 무관하게 붙이면
  // 발행 대상 전원이 같은 숫자(사실은 한 법인의 재무)를 갖게 되어 페이퍼컴퍼니 판단이 틀어진다.
  const nameKey = targetName
    .replace(/(?:\(주\)|㈜|주식회사|유한회사|유한책임회사)/g, "")
    .replace(/[\s()（）\[\]{}.,·'"`ㆍ]/g, "")
    .toLowerCase();
  if (nameKey.length < 2) return null;

  const financialTables = [...document.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)]
    .map((tbl) => tbl[1])
    .filter((tHtml) => /자본총계/.test(tHtml) && (/부채총계/.test(tHtml) || /자산총계/.test(tHtml) || /재무사항/.test(tHtml)));
  const namedTables = financialTables.filter((tHtml) => {
    const tableKey = stripMarkup(tHtml)
      .replace(/(?:\(주\)|㈜|주식회사|유한회사|유한책임회사)/g, "")
      .replace(/[\s()（）\[\]{}.,·'"`ㆍ]/g, "")
      .toLowerCase();
    return tableKey.includes(nameKey);
  });
  // 이름이 붙은 재무 표를 우선한다. 문서에 재무 표가 하나뿐이고 대상자도 한 곳이면
  // 그 표가 곧 그 대상자의 재무다(이름이 표 밖 머리글에만 있는 서식).
  const scopedTables = namedTables.length > 0
    ? namedTables
    : (options.allowUnscoped && financialTables.length === 1 ? financialTables : []);

  for (const tHtml of scopedTables) {
    {
      let equity: number | null = null;
      let debt: number | null = null;
      let revenue: number | null = null;
      let netIncome: number | null = null;

      for (const row of tHtml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
        const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
          .map((c) => stripMarkup(c[1]).replace(/[\r\n\t]+/g, " ").trim());
        for (let i = 0; i < cells.length; i++) {
          const c = cells[i];
          if (/자본총계/.test(c) && i + 1 < cells.length) {
            const rawVal = cells[i + 1].replace(/&nbsp;/g, "").trim();
            const v = strictNumericCell(rawVal);
            if (v !== null) equity = v;
          }
          if (/부채총계/.test(c) && i + 1 < cells.length) {
            const rawVal = cells[i + 1].replace(/&nbsp;/g, "").trim();
            if (rawVal === "-" || rawVal === "- 원" || rawVal === "") {
              debt = 0;
            } else {
              const v = strictNumericCell(rawVal);
              if (v !== null) debt = v;
            }
          }
          if (/매출액/.test(c) && i + 1 < cells.length) {
            const rawVal = cells[i + 1].replace(/&nbsp;/g, "").trim();
            if (rawVal === "-" || rawVal === "- 원" || rawVal === "") {
              revenue = 0;
            } else {
              const v = strictNumericCell(rawVal);
              if (v !== null) revenue = v;
            }
          }
          if (/당기순(?:손)?익/.test(c) && i + 1 < cells.length) {
            const rawVal = cells[i + 1].replace(/&nbsp;/g, "").trim();
            if (rawVal === "-" || rawVal === "- 원" || rawVal === "") {
              netIncome = 0;
            } else {
              const v = strictNumericCell(rawVal);
              if (v !== null) netIncome = v;
            }
          }
        }
      }
      if (equity !== null || debt !== null || revenue !== null) {
        return { equity, debt, revenue, netIncome };
      }
    }
  }
  return null;
}

const RECIPIENT_HEADER_LABELS = new Set([
  "회사또는최대주주와의관계",
  "회사와의관계",
  "최대주주와의관계",
  "최대주주등과의관계",
  "관계",
  "구분",
  "발행대상자",
  "발행대상자명",
  "배정대상자",
  "배정대상자명",
  "대상자",
  "인수인",
  "인수인명",
  "성명",
  "명칭",
  "법인명",
  "기관명",
  "비고",
]);

const RECIPIENT_BLANK_LABELS = new Set(["정정전", "정정후", "정정내용", "-", "－", "해당없음", "없음", "미정"]);

/**
 * 대상자 표가 아닌 **다른 표의 라벨** — 보증·약정·신용보강 열 제목이 이름 칸에 들어온 경우.
 * 상지건설 20260515002980은 과거(2022~2023) 유상증자 변경내역 표의 `보증금액`·`연대보증`·
 * `약정금액`·`신용보강 종류`를 발행 대상자로 읽어 187억 공모를 480원짜리 14곳으로 표시했다.
 */
const RECIPIENT_TABLE_LABEL_PATTERN = /^(?:보증금액|연대보증|약정금액|신용보강(?:의?\s*종류)?|보증기관|보증한도|채권최고액|담보종류|납입기일|납입일|청약일|행사기간|[36]개월\s*(?:초과|이내)|12개월\s*(?:초과|이내)|1년\s*(?:초과|이내)|공모|주관회사|대표주관회사)$/;

/**
 * v2.2.2(K3/REV221-m02) — 대상자 **역할 라벨** 판정.
 *
 * 특정 문구(`배정주식수 (주)`)를 블랙리스트로 막지 않는다. 표의 열 제목·역할 어휘(이름·수량·금액·사유·일자·
 * 관계·선정경위 등)로 끝나는 칸은 데이터 행의 대상자 이름이 아니라 머리글·역할 라벨이다.
 *  · 같은 표의 머리글 행에 쓰인 칸(반복 머리글 포함)은 역할 라벨이다.
 *  · 법인·자연인 이름(㈜…, …(주), ○○○, 사람/기관명)은 이 어휘로 끝나지 않는다.
 */
const RECIPIENT_ROLE_LABEL_RE = /^(?:배정|발행|인수|납입|청약|모집|증자|전환|행사|교환|변경|정정|납입예정)?(?:주식수|수량|물량|금액|납입(?:예정)?금액|인수(?:대가|금액|수수료)|발행가액|주당가액|액면가액|사유|일자|예정일|납입(?:예정)?일(?:자)?|청약일(?:자)?|배정기준일|대상자(?:명)?|회사와의관계|최대주주와의관계|관계|선정경위|비고|구분|합계|총계|소계)(?:\([^)]{1,12}\))?$/;
export function isRecipientRoleLabel(value: string, headerCells?: Set<string>): boolean {
  const normalized = (value ?? "").replace(/\s+/g, "");
  if (!normalized) return false;
  if (headerCells && headerCells.has(normalized)) return true;
  return RECIPIENT_ROLE_LABEL_RE.test(normalized);
}

/** 발행대상 표의 머리글 셀·정정 빈값은 투자자 이름이 아니다. */
export function isRecipientHeaderLabel(value: string): boolean {
  const normalized = (value ?? "").replace(/\s+/g, "");
  if (!normalized) return false;
  if (RECIPIENT_HEADER_LABELS.has(normalized) || RECIPIENT_BLANK_LABELS.has(normalized)) return true;
  if (RECIPIENT_TABLE_LABEL_PATTERN.test(normalized)) return true;
  if (isRecipientRoleLabel(normalized)) return true;
  return /(?:회사|최대주주|최대출자자)?와의관계$/.test(normalized);
}

export function extractTargetRecipients(
  document: string,
  defaultAmount: number | null,
  /** 1주당 발행가액 — 원문 표에 금액 열이 없을 때 배정주식수×발행가액으로 대상자별 금액을 만든다. */
  issuePrice: number | null = null,
  /**
   * 증권신고서(공모) 여부. 공모 신고서의 `인수인` 표는 **주관회사 명단**이지 배정 대상자가 아니다
   * (KB금융 20261102000262: 구분=대표·인수 / 명칭=키움증권·하나증권 / 고유번호가 투자금액으로 읽혔다).
   */
  options: { prospectus?: boolean } = {},
): {
  subscribers: string[];
  recipientDetails: Array<{
    name: string;
    investmentAmount: number | null;
    investmentRatio: number | null;
    largestShareholder: string | null;
    representative: string | null;
    relationship?: string | null;
    /** 자격 괄호의 펀드 구분(본건 펀드1 등) — 같은 법인 여러 행의 구분 근거. */
    fundLabel?: string | null;
    /** 배정주식수(주) — 원문 표에 금액 열이 없을 때 금액의 근거로 남긴다. */
    shares?: number | null;
    financials?: { equity: number | null; debt: number | null; revenue: number | null; netIncome: number | null } | null;
  }>;
  /** 표 선택이 틀렸다고 판정해 목록을 비웠는가 — replace 재파싱 복원 차단용. */
  rejected: boolean;
  /** v2.2.5(P06): 조달금액에서 파생(전체 배정 입증)으로 부여한 대상자 인덱스 — 순환 근거 차단용 내부 기록. */
  allocationProvenIndexes?: number[];
  /** v2.2.5(P06): 배정주식수×발행가로 파생한 금액 인덱스. */
  derivedAmountIndexes?: number[];
  /** v2.2.6(U-R2a): 행별 소속 표 id(내부 — 공개 형태 아님). */
  rowTableIds?: number[];
  /** v2.2.6(U-R2a): 표별 서명·블록·절 문맥(내부 — 판정기 입력). */
  tableMeta?: Array<{ tableId: number; signature: string; blockKey: string; section: string }>;
} {
  const recipients: Array<{
    name: string;
    investmentAmount: number | null;
    investmentRatio: number | null;
    largestShareholder: string | null;
    representative: string | null;
    relationship?: string | null;
    fundLabel?: string | null;
    shares?: number | null;
    financials?: { equity: number | null; debt: number | null; revenue: number | null; netIncome: number | null } | null;
  }> = [];
  /**
   * v2.2.4(P03/N4·P06): 금액의 생성 근거를 분리한다 — 원문에 명시된 금액(declared)과
   * 배정주식수×발행가로 파생한 금액(derived)을 구분해야, 파생 금액만 재계산하도록 할 수 있다.
   * 반환 객체의 공개 형태는 바꾸지 않는다(내부 색인 집합만 둔다).
   */
  const derivedAmountIndexes = new Set<number>();
  const allocationProvenIndexes: number[] = [];
  const subscribers: string[] = [];
  /** v2.2.6(U-R2a): 대상자 행별 소속 표 id — 복제표 판정 입력. */
  const recipientTableIds: number[] = [];

  /**
   * v2.2.5(EXT-V224-13): 행마다 **속한 표의 식별자**를 함께 보존한다 — 대상자 표의 경계를 넘어
   * 뒤따르는 정정표·참고표의 행이 대상자로 유입되지 않게 하려면 행 소속(표)이 필요하다.
   */
  const rows: string[][] = [];
  const rowTableIds: number[] = [];
  /** v2.2.6(U-R2a): 표 블록 서명·절 문맥 — 복제표 판정(same-fact/unresolved)의 근거. */
  const tableBlockKeys = new Map<number, string>();
  const tableSections = new Map<number, string>();
  {
    const tokenRe = /<TABLE\b[^>]*>|<\/TABLE>|<TR\b[^>]*>([\s\S]*?)<\/TR>/gi;
    const tableStack: number[] = [];
    let nextTableId = 0;
    let lastTableSection = "";
    for (let m = tokenRe.exec(document); m; m = tokenRe.exec(document)) {
      const token = m[0];
      if (/^<TABLE\b/i.test(token)) {
        const tableId = nextTableId;
        tableStack.push(tableId);
        nextTableId += 1;
        // 표 블록 서명(공백 제거)과 표 앞 절 문맥(직전 표 뒤~이 표 앞의 제목 글)을 표마다 남긴다.
        const close = document.indexOf("</TABLE>", m.index + token.length);
        const rawBlock = close >= 0 ? document.slice(m.index, close + 8) : document.slice(m.index);
        tableBlockKeys.set(tableId, rawBlock.replace(/\s+/g, ""));
        const before = document.slice(0, m.index);
        const lastClose = before.lastIndexOf("</TABLE>");
        const headingText = stripMarkup(lastClose >= 0 ? before.slice(lastClose + 8) : before).replace(/\s+/g, " ").trim().slice(-80);
        const section = headingText.length > 0 ? headingText : lastTableSection;
        tableSections.set(tableId, section);
        lastTableSection = section;
        continue;
      }
      if (/^<\/TABLE/i.test(token)) { tableStack.pop(); continue; }
      const cells = [...(m[1] ?? "").matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
        .map((cell) => stripMarkup(cell[1]).trim());
      rows.push(cells);
      rowTableIds.push(tableStack.at(-1) ?? -1);
    }
  }
  /** 다른 역할 표의 머리글 행(정정표 등) — 대상자 데이터 행이 아니다. 특정 문자열이 아니라 열 역할 구성으로 판한다. */
  const isForeignRoleHeaderRow = (cells: string[]): boolean => {
    const compact = cells.map((cell) => cell.replace(/\s+/g, ""));
    const hasBefore = compact.some((cell) => /^(?:정정|변경)?전$/.test(cell));
    const hasAfter = compact.some((cell) => /^(?:정정|변경)?후$/.test(cell));
    const hasReason = compact.some((cell) => /^(?:정정)?(?:사유|이유)$/.test(cell));
    const hasItem = compact.some((cell) => /^(?:(?:정정|변경))?(?:항목|사항|구분)$/.test(cell));
    return (hasBefore && hasAfter) || (hasItem && (hasReason || hasBefore || hasAfter));
  };

  let headerIdx = -1;
  let nameCol = -1;
  let relCol = -1;
  let amtCol = -1;
  let sharesCol = -1;

  /**
   * 표 머리글 후보를 **우선순위**로 고른다. 문서에는 대상자 표가 여럿이고, 매도청구권(콜옵션) 계약의
   * `인 수 인 | 금액`(의무보유 대상 금액) 표가 본문 앞에 먼저 나온다. 예전에는 첫 머리글을 그대로 써서
   * 의무보유 금액이 투자금액으로 저장됐다(LB세미콘 20251020000284: 163억 vs 조달 600억).
   * `발행대상자명`·`배정대상자`(강한 머리글)가 있으면 그것을, 없으면 `인수인`(약한 머리글)을 쓴다.
   */
  const isStrongHeaderCell = (norm: string) => /^(?:(?:제?3자)?(?:발행|배정)대상자(?:명)?)$/.test(norm);
  const isWeakHeaderCell = (norm: string) => /^(?:인수인(?:명)?)$/.test(norm);
  let strongHeader: { idx: number; nameCol: number } | null = null;
  let weakHeader: { idx: number; nameCol: number } | null = null;
  for (let idx = 0; idx < rows.length; idx++) {
    const r = rows[idx];
    for (let c = 0; c < r.length; c++) {
      const norm = r[c].replace(/\s+/g, "");
      if (!strongHeader && isStrongHeaderCell(norm)) strongHeader = { idx, nameCol: c };
      if (!weakHeader && isWeakHeaderCell(norm) && !options.prospectus) weakHeader = { idx, nameCol: c };
    }
  }
  /**
   * `인수인`(약한 머리글) 표가 이 공시의 배정 대상자 표인지 금액으로 확인한다. 발행결정 서식은
   * `인수인` 표가 실제 배정 대상자(㈜상상인저축은행 20억)이고, `발행 대상자명` 표는 같은 대상자를
   * 법인 정식 명칭으로 다시 적은 표다 — 첫 표의 이름 표기를 보존한다(아이엘 20251023000367).
   * 반대로 콜옵션 계약 표(`인 수 인 | 금액`)처럼 합계가 조달금액과 다른 표는 강한 머리글을 쓴다
   * (LB세미콘 20251020000284).
   */
  const weakMeetsFunding = (() => {
    if (!weakHeader || !strongHeader || defaultAmount === null || defaultAmount <= 0) return false;
    const header = rows[weakHeader.idx] ?? [];
    let amtCol = -1;
    header.forEach((cell, c) => {
      const norm = cell.replace(/\s+/g, "");
      if (/최고액|담보/.test(norm)) return;
      if (/총액|권면|금액|투자금액/.test(norm)) amtCol = c;
    });
    if (amtCol < 0) return false;
    let sum = 0;
    for (let i = weakHeader.idx + 1; i < rows.length; i += 1) {
      const r = rows[i] ?? [];
      const first = r.find((cell) => cell.length > 0) ?? "";
      if (/^【|^※|^\[|^\(?단위/.test(first)) break;
      if (isStrongHeaderCell(first.replace(/\s+/g, ""))) break;
      if (/^총\s*계|^합\s*계|^소\s*계/.test(first)) continue;
      const value = (r[amtCol] ?? "").replace(/[^\d]/g, "");
      if (value) sum += Number(value);
    }
    return sum > 0 && Math.abs(sum - defaultAmount) / defaultAmount <= FUNDS_TABLE_MATCH_TOL;
  })();
  if (strongHeader && weakHeader && !weakMeetsFunding) {
    headerIdx = strongHeader.idx;
    nameCol = strongHeader.nameCol;
  } else if (weakHeader) {
    headerIdx = weakHeader.idx;
    nameCol = weakHeader.nameCol;
  } else if (strongHeader) {
    headerIdx = strongHeader.idx;
    nameCol = strongHeader.nameCol;
  }
  if (headerIdx >= 0) {
    const r = rows[headerIdx] ?? [];
    {
      for (let c = 0; c < r.length; c++) {
        const norm = r[c].replace(/\s+/g, "");
        if (/관계/.test(norm)) {
          relCol = c;
        } else if (/배정\s*주식수|주식수\s*\(?주\)?|^주식수$/.test(norm)) {
          sharesCol = c;
        } else if (/총액|배정금액|발행권면|권면액|권면\s*금액|금액|투자금액/.test(norm)) {
          // `인수인 | 사채 권면액(원) | 채권최고액(원)` 처럼 금액 열 이름이 '권면액'인 표가 있다.
          // 종전에는 '권면액'을 금액 열로 보지 않아 이름만 남고 금액이 비었다(아이엘 20251023000367).
          // 채권최고액(담보 한도)은 금액 열이 아니다 — '권면액'과 '최고액'을 구분한다.
          if (/최고액|담보/.test(norm) && amtCol < 0) continue;
          if (amtCol < 0 || !/최고액|담보/.test(norm)) amtCol = c;
        }
      }
    }
  }

  if (headerIdx >= 0 && nameCol >= 0) {
    const isHeaderOrBlankLabel = (value: string): boolean => isRecipientHeaderLabel(value);
    /**
     * v2.2.4(P03/R10): 대상자 표의 금액·주식수 칸은 **단일 숫자 토큰**일 때만 값이다 —
     * 주석(`(주1)`·각주)·회차·비율이 섞인 칸의 숫자를 이어 붙여 금액을 만들지 않는다.
     */
    const numericCellValue = (raw: string | undefined): number | null => {
      if (!raw) return null;
      // v2.2.5(Q2): 숫자만 있는 괄호 주석(`(1)`·`(2)`)도 각주 표기다 — 걷어낸 뒤 단일 숫자 토큰일 때만 값이다.
      const stripped = raw.replace(/\(\s*[^)]*[가-힣%][^)]*\s*\)|\(\s*\d+\s*\)|주\s*\d+\s*\)|\[\s*주\s*\d+\s*\]/g, " ");
      const tokens = stripped.match(/\d[\d,]*(?:\.\d+)?/g) ?? [];
      if (tokens.length !== 1) return null;
      const value = Number(tokens[0]!.replace(/,/g, ""));
      return Number.isFinite(value) && value > 0 ? value : null;
    };
    // 같은 표의 머리글 행 칸(반복 머리글 포함)은 데이터 행의 이름이 아니다 — 열 역할 구분.
    const headerCellLabels = new Set((rows[headerIdx] ?? []).map((cell) => cell.replace(/\s+/g, "")).filter((cell) => cell.length > 0));
    const headerTableId = rowTableIds[headerIdx];
    let blockedTableId = -999999;
    for (let rowIndex = headerIdx + 1; rowIndex < rows.length; rowIndex += 1) {
      const r = rows[rowIndex]!;
      // v2.2.5(EXT-V224-13): 대상자 표가 페이지·블록 경계로 여러 <TABLE> 로 나뉜 서식은 ** 같은 구조의 연속 표**로
      // 이어 받는다. 다만 뒤따르는 표가 다른 역할 표(정정표 등 — 정정 전/후·사유 열)면 거기서 대상자 구획이 끝난다
      // (`항 목` 같은 정정표 머리글이 투자자로 유입되는 경로의 구조적 차단).
      if (headerTableId !== undefined && rowTableIds[rowIndex] !== headerTableId) {
        const newTableId = rowTableIds[rowIndex];
        if (newTableId !== blockedTableId) {
          const tableFirstRow = rows[rowIndex] ?? [];
          const tableRows = rows.filter((_, idx) => rowTableIds[idx] === newTableId);
          const foreignTable = isForeignRoleHeaderRow(tableFirstRow)
            || tableRows.some((cells) => isForeignRoleHeaderRow(cells))
            || tableFirstRow.some((cell) => /정정\s*사유|정\s*정\s*전|정\s*정\s*후|변경\s*전|변경\s*후/.test(cell.replace(/\s+/g, " ")));
          if (foreignTable) { blockedTableId = newTableId; break; }
        }
      }
      // 같은 표 안의 다른 역할 머리글(정정 전/후·사유 열)도 대상자 구획의 끝이다.
      if (isForeignRoleHeaderRow(r)) break;
      if (!r || r.length <= nameCol) continue;
      const rawName = r[nameCol]?.trim();
      // 표 머리글 보조행(이름 칸은 비고 관계·성명 등 머리글만 있는 행)은 건너뛴다.
      if (!rawName && recipients.length === 0 && r.some((cell) => /관계|구분|성명|명칭|주식수|금액/.test(cell))) {
        continue;
      }
      if (
        !rawName
        || rawName === "-"
        || /총\s*계|합\s*계|소\s*계|^계$|선정경위|약칭|주석|^【|^\[|법인\s*또는\s*단체|재무사항|자금\s*용도|사용\s*목적|구체적\s*사용|운영\s*자금|시설\s*자금|기타\s*자금|채무\s*상환|타법인|^\'\d{2}년|^\d{4}년|^구분$|^본건\s*펀드|^펀드\s*\d+|^비고$|^주\s*\d+\)?/.test(rawName)
      ) break;
      // 표 머리글 줄(회사 또는 최대주주와의 관계 등)과 정정 빈값(정 정 전)은 대상자가 아니다.
      // v2.2.2(K3): 이름 칸에 다른 열의 역할 라벨(주식수·금액·사유·일자 등)이나 머리글 칸이 들어온 행은
      // 머리글·역할 라벨이므로 데이터 행에서 건너된다(전체 표 거부가 아니라 이 행만 배제 — 혼합 표의 정상 행 보존).
      if (isHeaderOrBlankLabel(rawName)) continue;
      if (isRecipientRoleLabel(rawName, headerCellLabels)) continue;
      // 표 줄바꿈·연결 기호만 남은 칸(`" + "`)은 대상자 이름이 아니다(2026-11-22 삼보산업).
      // 다만 `○○○`처럼 이름을 가린 표기는 대상자다 — 빼면 그 배정금액이 합계에서 사라진다
      // (엔케이젠바이오텍코리아 20230908000520: ○○○ 10행 20억).
      if (!/[0-9A-Za-z가-힣○●◯]/.test(rawName)) continue;
      if (recipients.length > 0 && amtCol >= 0 && (!r[amtCol] || !/\d/.test(r[amtCol])) && r.length < 4) {
        break;
      }
      const rel = relCol >= 0 && r[relCol] ? r[relCol].trim() : null;
      if (rel && /세부내역|'\d{2}년/.test(rel)) break;
      const relationshipValue = rel && !isHeaderOrBlankLabel(rel) ? rel : null;
      // 괄호 안 `…지위에서` 설명을 지우면 집합투자업자·신탁업자 두 법인이 붙어 버린다
      // (셀리버리 20210930000583: "밸류시스템자산운용 주식회사 중소기업은행"). 지위 설명 앞의
      // 첫 법인만 대상자 이름이다.
      // 지위 설명이 **이름 앞**에 오는 서식도 있다("(본건 펀드1의 …지위에서) 에스피자산운용 (…지위에서) 삼성증권").
      // 조각으로 나눠 첫 번째 비어 있지 않은 법인명을 쓴다.
      const qualifierSegments = rawName
        .split(/\s*\([^)]*(?:신탁업자|수탁자|집합투자업자|투자일임업자|일임업자|투자업자|업무집행자|업무집행사원|지위에서|지위로|본건\s*펀드|대신하여|투자자를\s*대신)[^)]*\)/i)
        .map((segment) => segment.trim())
        .filter((segment) => segment.length > 1);
      const qualifierStripped = qualifierSegments[0] ?? rawName;
      const cleanName = (qualifierStripped.length > 1 ? qualifierStripped : rawName)
        .replace(/[\r\n\t]+/g, " ")
        .replace(/\s*\([^)]*(?:신탁업자|수탁자|집합투자업자|투자일임업자|일임업자|투자업자|업무집행자|업무집행사원|지위에서|지위로|본건\s*펀드|대신하여|투자자를\s*대신)[^)]*\)/gi, "")
        .replace(/^\s*\([^)]*(?:신탁업자|수탁자|집합투자업자|투자일임업자|일임업자|투자업자|업무집행자|업무집행사원|지위에서|지위로|본건\s*펀드|대신하여|투자자를\s*대신)[^)]*\)\s*/gi, "")
        .trim();
      const finalName = cleanName || rawName;
      // v2.2.2(K3): 자격 괄호 제거 뒤에도 역할 라벨이면 이름이 아니다.
      if (isRecipientRoleLabel(finalName, headerCellLabels)) continue;
      /**
       * 표 칸이 밀려 **문장 조각**이 이름이 된 행은 건너뛴다 — 이름에 표 구분자(`|`)나 공시 서식명이
       * 섞인다(SK 20261201000380: `유상증자결정 | 자회사인`, 관계 칸은 `에스케이온(주)`).
       */
      if (/\|/.test(finalName) || /(?:유상증자결정|증권신고서|자회사인|합병\s*관련)\s*$/.test(finalName)) continue;
      const parsedAmt = amtCol >= 0 ? numericCellValue(r[amtCol]) : null;
      const investmentAmount = parsedAmt;

      // 배정주식수만 적힌 표(금액 열 없음) — 발행가액을 곱해 금액을 채우고 그 사실을 shares로 남긴다.
      const parsedShares = sharesCol >= 0 ? numericCellValue(r[sharesCol]) : null;
      const shares = parsedShares;
      const derivedAmount = investmentAmount === null && shares !== null && issuePrice !== null && issuePrice > 0
        ? Math.round(shares * issuePrice)
        : null;
      // 같은 이름이 여러 행으로 나뉜 표(한 증권사가 여러 펀드의 신탁업자로 참여 — 엔케이젠바이오텍코리아
      // 20230908000520: NH투자증권 7행, 아스플로 케이비증권 펀드1/펀드2)는 원문 행을 그대로 보존한다
      // (배치 3 D-016·D-032). 이름 병합은 행 수를 줄여 원문 대조를 깨뜨렸고 합계는 행 분리로도 불변이다.
      // 자격 괄호의 펀드 구분은 fundLabel로 남겨 표시 children에서 구분한다.
      const fundLabel = rawName.match(/본건\s*펀드\s*\d+/)?.[0].replace(/\s+/g, " ") ?? null;
      recipients.push({
        name: finalName,
        investmentAmount: investmentAmount ?? derivedAmount,
        investmentRatio: null,
        largestShareholder: null,
        representative: null,
        relationship: relationshipValue,
        ...(fundLabel ? { fundLabel } : {}),
        ...(shares !== null ? { shares } : {}),
      });
      if (investmentAmount === null && derivedAmount !== null) derivedAmountIndexes.add(recipients.length - 1);
      recipientTableIds.push(rowTableIds[rowIndex] ?? -1);
      if (!subscribers.includes(finalName)) {
        subscribers.push(finalName);
      }
    }
  }

  // v2.2.6(U-R2a) — 표 선택·합계·복제 판정은 여기서 **삭제하지 않는다**. 판정은 `resolveTargetAllocation`
  // 단일기가 조달금액이 확정된 뒤(파이프라인 funding 단계) 행별로 한다 — 표 전체 삭제로 정상 행까지
  // 사라지던 3중 규칙(리더·펀딩·저장 게이트)을 하나로 합쳤다.

  // 표 밖 각주까지 보는 보완(2026-11-30) — `주1) '조합명'의 조합원 정보는 비밀정보로서 … 기재를 생략합니다.`
  // 처럼 각주가 TABLE 밖 <P>에 있으면 scopeText(표 안 행)로는 잡지 못해, 최대출자자가 `-`인
  // 조합에 업무집행자 이름이 '최다출자자'로 붙었다(시선AI 20250919000372 → 20261130901237 인스펙터).
  const plainDocumentText = stripMarkup(document);
  const hasOmissionNoteForRecipient = (name: string): boolean => {
    const key = (name ?? "").replace(/\s+/g, "");
    if (!key) return false;
    for (const match of plainDocumentText.matchAll(/(?:비밀정보|비밀유지의무)[^.]{0,160}?기재를\s*생략/g)) {
      const index = match.index ?? 0;
      const window = plainDocumentText.slice(Math.max(0, index - 240), index + 40).replace(/\s+/g, "");
      if (window.includes(key)) return true;
    }
    return false;
  };

  // Extract largest shareholders for recipients if available in subsequent detail tables
  for (let idx = 0; idx < rows.length; idx++) {
    const r = rows[idx];
    if (r.some((c) => /최대\s*주주|최대\s*출자자/.test(c)) && r.some((c) => /명\s*칭/.test(c))) {
      // 같은 법인의 최대출자자가 둘 이상이면 표가 `- | - | - | - | - | - | 최준원 | 50`처럼
      // 첫 칸을 비운 이어지는 행으로 적힌다. 예전에는 첫 칸이 `-`인 행을 버려 공동 최대출자자가
      // 한 명만 남았다(2026-12-02 오늘이엔엠 줌위코리아 조합 — 홍현석·최준원 각 50%).
      let carriedName: string | null = null;
      for (let offset = 1; offset <= 3; offset++) {
        if (idx + offset >= rows.length) break;
        const dataRow = rows[idx + offset];
        if (dataRow.some((c) => /성명/.test(c)) && dataRow.some((c) => /지분/.test(c))) continue;
        if (dataRow.length >= 3) {
          const firstCell = dataRow[0].trim();
          const candName = firstCell && firstCell !== "-" ? firstCell : (carriedName ?? "");
          if (firstCell && firstCell !== "-") carriedName = firstCell;
          let shName: string | null = null;
          let shPct: string | null = null;
          let gpName: string | null = null;
          let gpPct: string | null = null;

          // If table has 8 columns: [0: 명칭, 1: 출자자수, 2: 대표이사 성명, 3: 대표 지분, 4: 업무집행자 성명, 5: 업무 지분, 6: 최대주주 성명, 7: 최대주주 지분]
          if (dataRow.length >= 8) {
            const rawSh = dataRow[6]?.trim();
            const rawShPct = dataRow[7]?.trim();
            if (rawSh && rawSh !== "-" && !/성명|명칭/.test(rawSh)) {
              shName = rawSh;
              if (rawShPct && /^\d+(?:\.\d+)?$/.test(rawShPct)) shPct = rawShPct;
            }
            const rawGp = dataRow[4]?.trim() ?? dataRow[2]?.trim();
            const rawGpPct = dataRow[5]?.trim() ?? dataRow[3]?.trim();
            if (rawGp && rawGp !== "-" && !/성명|명칭/.test(rawGp)) {
              gpName = rawGp;
              if (rawGpPct && /^\d+(?:\.\d+)?$/.test(rawGpPct)) gpPct = rawGpPct;
            }
          } else {
            for (let ci = dataRow.length - 1; ci >= 1; ci--) {
              if (/^\d+(?:\.\d+)?$/.test(dataRow[ci].trim())) {
                shPct = dataRow[ci].trim();
                shName = dataRow[ci - 1]?.trim() ?? null;
                break;
              }
            }
          }

          if (candName) {
            // 비밀유지·기재생략 표기는 **그 대상자 행(과 이어지는 칸)에 있을 때만** 붙인다.
            // 문서 전체를 검색하던 규칙 때문에 엉뚱한 조합에 붙고 정작 생략된 펀드에는 빠졌다(프로티나 2번 피드백).
            let scopeText = dataRow.join(" ");
            for (let k = idx + offset + 1; k < rows.length; k++) {
              const firstCell = (rows[k][0] ?? "").trim();
              if (firstCell && firstCell !== "-") break;
              scopeText += ` ${rows[k].join(" ")}`;
            }
            const hasConfidentialNote = /비밀정보|비밀유지|기재를\s*생략/.test(scopeText);
            let shValue: string | null = null;

            if (shName && /기재\s*생략|비밀유지/.test(shName)) {
              // 최대출자자 칸 자체가 "규약상 비밀유지의무로 기재생략"인 경우 — 이름으로 쓰지 않는다.
              const gpSuffix = gpName
                ? ` · 업무집행자: ${gpName}${gpPct ? ` (${gpPct}%)` : ""}`
                : "";
              shValue = `규약상 비밀유지의무로 기재생략${gpSuffix}`;
            } else if (shName && !/^\d/.test(shName) && !/성명|명칭|-/.test(shName)) {
              const confSuffix = (hasConfidentialNote && /조합/.test(candName))
                ? " · 조합원 정보는 규약상 비밀유지의무로 기재생략"
                : "";
              shValue = shPct ? `${shName} (${shPct}%${confSuffix})` : `${shName}${confSuffix}`;
            } else if (hasConfidentialNote && /조합/.test(candName)) {
              const gpSuffix = gpName
                ? ` · 업무집행자: ${gpName}${gpPct ? ` (${gpPct}%)` : ""}`
                : "";
              shValue = `규약상 비밀유지의무로 기재생략${gpSuffix}`;
            } else if (hasOmissionNoteForRecipient(candName) && /조합|신탁|펀드/.test(candName)) {
              // 원문이 조합원 정보를 비밀유지로 생략했다면 업무집행자 이름을 최대출자자로 쓰지 않는다.
              const gpSuffix = gpName
                ? ` · 업무집행자: ${gpName}${gpPct ? ` (${gpPct}%)` : ""}`
                : "";
              shValue = `규약상 비밀유지의무로 기재생략${gpSuffix}`;
            } else if (gpName) {
              shValue = gpPct ? `${gpName} (${gpPct}%)` : gpName;
            }

            if (shValue) {
              const target = recipients.find((rec) => matchEntityNameKey(rec.name, [candName]) !== undefined);
              if (target && !target.largestShareholder) {
                target.largestShareholder = shValue;
              } else if (target && target.largestShareholder && shName && shPct) {
                // 동률 최고 지분율이면 공동 최대출자자를 모두 남긴다(25% + 25% → 둘 다).
                const existingPct = target.largestShareholder.match(/\((\d+(?:\.\d+)?)%/)?.[1];
                if (existingPct === shPct && !target.largestShareholder.includes(shName)) {
                  const names = target.largestShareholder.replace(/\s*\([^)]*\)/g, "").trim();
                  target.largestShareholder = `${names} · ${shName} (${shPct}%)`;
                }
              }
            }
          }
          continue;
        }
      }
    }
  }

  /**
   * 발행가 칸에 **주당 가액이 아니라 총액**을 적은 서식이 있다(한주에이알티 20211222000538: 978,000,000원).
   * 그러면 `배정주식수 × 발행가`로 만든 대상자별 금액이 1,000배 넘게 부풀어 오른다
   * (666,000주 × 978,000,000 = 651조). 조달금액 ÷ 전체 배정주식수로 단가를 되돌려 다시 계산한다.
   */
  const totalRecipientShares = recipients.reduce((total, recipient) => total + (recipient.shares ?? 0), 0);
  if (issuePrice !== null && issuePrice > 0 && defaultAmount !== null && defaultAmount > 0 && totalRecipientShares > 0
    && issuePrice * totalRecipientShares > defaultAmount * STATED_TOTAL_PREF) {
    const unitPrice = defaultAmount / totalRecipientShares;
    const roundedUnit = Math.round(unitPrice);
    if (roundedUnit > 0 && Math.abs(unitPrice - roundedUnit) < DERIVED_UNIT_PRICE_ROUNDING) {
      for (let i = 0; i < recipients.length; i += 1) {
        const recipient = recipients[i]!;
        if (!recipient.shares) continue;
        // v2.2.4(P03/N4·P06): 원문에 **명시된** 금액은 파생 재계산으로 덮어쓰지 않는다 —
        // 발행가 칸이 총액으로 오기된 경우에도 다시 계산할 수 있는 것은 파생 금액뿐이다.
        if (!derivedAmountIndexes.has(i)) continue;
        const derived = recipient.shares * issuePrice;
        if (recipient.investmentAmount !== null && Math.abs(recipient.investmentAmount - derived) > Math.max(1, derived * PRICE_AMOUNT_ABS_TOL)) continue;
        recipient.investmentAmount = recipient.shares * roundedUnit;
      }
    }
  }

  /**
   * v2.2.5(EXT-V224-02): 단가 보정 뒤에도 파생 금액이 확정 총액을 넘으면 그 금액은 금액이 아니다 —
   * 발행가 칸에 총액이 잘못 들어온 서식(666,000주 × 978,000,000원 = 651조) 같은 오염 산식을 지운다.
   */
  if (defaultAmount !== null && defaultAmount > 0) {
    for (let i = 0; i < recipients.length; i += 1) {
      if (!derivedAmountIndexes.has(i)) continue;
      const amount = recipients[i]!.investmentAmount;
      if (typeof amount === "number" && amount > defaultAmount * DERIVED_AMOUNT_CAP) recipients[i]!.investmentAmount = null;
    }
  }
  // v2.2.4(P03/P06): 단독 대상자에게 총액을 자동 부여하려면 **전체 배정이 입증**돼야 한다 —
  // 배정표에 합계 행이 있고 그 합이 조달금액과 맞거나, 배정표의 명시·파생 금액 합이 조달금액과 맞을 때만.
  // 근거 없는 `대상자 한 명 = 전액` 폴백을 금지한다(부분 배정표의 대상자에게 총액을 주지 않는다).
  const allocationCoversFunding = (() => {
    if (defaultAmount === null || defaultAmount <= 0) return false;
    const near = (value: number): boolean => value > 0 && Math.abs(value - defaultAmount) / defaultAmount <= PRICE_AMOUNT_ABS_TOL;
    if (headerIdx >= 0) {
      for (const r of rows.slice(headerIdx + 1)) {
        if (!r) continue;
        const first = (r.find((cell) => cell.trim().length > 0) ?? "").trim();
        if (!/^(?:총\s*계|합\s*계|소\s*계|계)$/.test(first.replace(/\s+/g, " "))) continue;
        if (amtCol < 0) continue;
        const value = Number((r[amtCol] ?? "").replace(/[^\d]/g, ""));
        if (near(value)) return true;
      }
    }
    const amounts = recipients
      .map((recipient) => recipient.investmentAmount)
      .filter((value): value is number => typeof value === "number" && value > 0);
    if (amounts.length === recipients.length && amounts.length > 0) {
      return near(amounts.reduce((total, value) => total + value, 0));
    }
    return false;
  })();
  if (recipients.length === 1 && recipients[0].investmentAmount === null && defaultAmount && defaultAmount > 0
    && allocationCoversFunding) {
    // 대상자가 한 곳이고 배정표가 조달금액 전체를 덮는다는 근거가 있을 때만 총액이 그 대상자의 투자금액이다.
    recipients[0].investmentAmount = defaultAmount;
    recipients[0].investmentRatio = 100;
    allocationProvenIndexes.push(0);
  }

  if (recipients.length === 0) {
    const targetName = tableValueAfterLabel(document, /(?:제3자\s*배정\s*대상자|배정\s*대상자)\s*(?:성명|명칭)?\s*:?$/);
    if (
      targetName
      && targetName !== "-"
      && targetName.length > 1
      && targetName.length < 50
      && !isRecipientHeaderLabel(targetName)
      && !isRecipientRoleLabel(targetName)
    ) {
      // v2.2.5(P06/REV224-M05): 이름은 원문 관측 그대로 보존하되, 전체 배정 입증 없이는 금액·비율을
      // 부여하지 않는다(라벨-값 한 줄만으로 조달금액 전액·100%를 자동 부여하던 경로 제거).
      const provenFullAllocation = allocationCoversFunding;
      recipients.push({
        name: targetName,
        investmentAmount: provenFullAllocation ? defaultAmount : null,
        investmentRatio: provenFullAllocation ? 100 : null,
        largestShareholder: null,
        representative: null,
        relationship: tableValueAfterLabel(document, /회사와의\s*관계\s*:?$/),
      });
      if (provenFullAllocation) allocationProvenIndexes.push(0);
      recipientTableIds.push(-1);
      subscribers.push(targetName);
    }
  }

  if (subscribers.length === 0) {
    const tableCells = tableCellsAfterLabel(document, /배정\s*(?:대상자|대상자별|내역)/);
    for (const cell of tableCells) {
      const trimmed = cell.trim();
      if (trimmed && trimmed.length > 1 && trimmed.length < 40 && !/^\d+$/.test(trimmed) && !/성명|명칭|관계|주식수|금액/.test(trimmed) && !isRecipientRoleLabel(trimmed)) {
        subscribers.push(trimmed);
      }
    }
  }

  const entityInfoMap = extractCorporateEntitiesInfo(document);
  for (const rec of recipients) {
    if (!rec.financials) {
      rec.financials = extractCorporateFinancials(document, rec.name, { allowUnscoped: recipients.length === 1 });
    }
    const matchedKey = matchEntityNameKey(rec.name, Object.keys(entityInfoMap));
    if (matchedKey) {
      const ent = entityInfoMap[matchedKey];
      if (ent.shareholders.length > 0 && !rec.largestShareholder) {
        // 동률 최고 지분율은 공동 최대출자자로 함께 표기한다(ent.shareholders[0]만 쓰면 1명이 사라졌다).
        const top = tiedTopShareholders(ent.shareholders);
        const ratio = top[0]?.ratio ?? null;
        const names = top.map((holder) => holder.name).join(" · ");
        rec.largestShareholder = ratio !== null ? `${names} · 지분율 ${ratio.toFixed(1)}%` : names;
      }
      if (ent.ceos.length > 0 && !rec.representative) {
        const ceo = ent.ceos[0];
        const ratioStr = ceo.ratio !== null ? ` · 지분율 ${ceo.ratio.toFixed(1)}%` : "";
        rec.representative = `${ceo.name}${ratioStr}`;
      }
    }
  }

  // v2.2.6(U-R2a): 표별 정규화 서명(행 튜플) — 복제표 분류 입력.
  const tableMeta = (() => {
    const grouped = new Map<number, typeof recipients>();
    for (let i = 0; i < recipients.length; i += 1) {
      const id = recipientTableIds[i] ?? -1;
      const list = grouped.get(id) ?? [];
      list.push(recipients[i]!);
      grouped.set(id, list);
    }
    return [...grouped.entries()].map(([tableId, list]) => ({
      tableId,
      signature: list.map((rec) => `${String(rec.name ?? "").replace(/\s+/g, "")}|${rec.shares ?? ""}|${rec.investmentAmount ?? ""}`).join(";"),
      blockKey: tableBlockKeys.get(tableId) ?? "",
      section: tableSections.get(tableId) ?? "",
    }));
  })();
  return {
    subscribers,
    recipientDetails: recipients,
    // 표 선택 거부는 아래 판정기(`resolveTargetAllocation`)가 정한다 — 여기서는 거부하지 않는다.
    rejected: false,
    allocationProvenIndexes,
    derivedAmountIndexes: [...derivedAmountIndexes],
    rowTableIds: recipientTableIds,
    tableMeta,
  };
}

/**
 * 원문 할인율/할증률 칸이 비었을 때 `기준주가`와 `발행가액`만으로 요율을 계산한다.
 * `((발행가액 - 기준주가) / 기준주가) * 100` — 발행가가 낮으면 음수(할인)다.
 */
export function discountRateFromReferencePrice(
  referencePrice: number | null | undefined,
  issuePrice: number | null | undefined,
): number | null {
  if (typeof referencePrice !== "number" || !Number.isFinite(referencePrice) || referencePrice <= 0) return null;
  if (typeof issuePrice !== "number" || !Number.isFinite(issuePrice) || issuePrice <= 0) return null;
  const rate = ((issuePrice - referencePrice) / referencePrice) * 100;
  return Number.isFinite(rate) ? Math.round(rate * 10) / 10 : null;
}

/**
 * 원문의 할인율/할증률을 부호까지 맞춰 읽는다.
 * `할인율 10`처럼 부호 없이 적힌 값은 문맥상 할인이므로 음수로 보정한다
 * (지엔코 유상증자 1번 피드백: 현재가 아래 `기준주가 대비 할인율 -10%`).
 */
export function parseDisclosedDiscountRate(documentText: string): number | null {
  if (!documentText) return null;
  // E1 D-005: 정정 문서는 정정사항 표(정정 전)가 본문(정정 후)보다 앞에 실리므로
  // 본문 쪽 마지막 값을 읽는다. 정정이 아니면 기존처럼 첫 값을 읽는다.
  const isCorrection = /정\s*정\s*신\s*고\s*\(\s*보\s*고\s*\)/.test(documentText);
  // 계열 D: 확정발행가 하한·상한 조건절 안의 %는 본건 요율이 아니다. 할인·할증
  // 후보를 같은 문맥으로 먼저 거른 뒤에만 기존 premium-first를 적용한다.
  const isBoundaryClauseCandidate = (match: RegExpMatchArray): boolean => {
    const start = match.index ?? 0;
    const end = start + match[0].length;
    const sentenceStart = Math.max(
      documentText.lastIndexOf(".", start - 1),
      documentText.lastIndexOf("\n", start - 1),
      documentText.lastIndexOf("。", start - 1),
    ) + 1;
    const sentenceEndCandidates = [".", "\n", "。"]
      .map((mark) => documentText.indexOf(mark, end))
      .filter((index) => index >= 0);
    const sentenceEnd = sentenceEndCandidates.length > 0 ? Math.min(...sentenceEndCandidates) : documentText.length;
    const sentenceBefore = documentText.slice(sentenceStart, start);
    const sentenceAfter = documentText.slice(end, sentenceEnd);
    // 확정가 하한·상한 조건절: 후보 뒤에 `적용하여 산정한 가격/가액보다 낮은/높은
    // 경우`가 오고, 후보와 그 구 사이에 다른 요율 라벨이 없으면 조건절 후보다.
    // 같은 문장의 실제값 절(`다만` 앞)은 사이에 하한 후보 라벨이 있어 살아남는다.
    const floorPhrase = /적용하여\s*산정한\s*(?:가격|가액)(?:보다\s*(?:낮은|높은)\s*경우|이[^.。\n]*?초과하는\s*경우)/.exec(sentenceAfter);
    if (
      floorPhrase &&
      !/(?:할인율|할증률)/.test(sentenceAfter.slice(0, floorPhrase.index)) &&
      (/확정\s*발행가액/.test(sentenceBefore) || /다만/.test(sentenceBefore) ||
        /확정\s*발행가액/.test(sentenceAfter.slice(floorPhrase.index)))
    ) {
      return true;
    }
    // MAX·MIN 하한 산식 설명 절 + 확정가 하한 기준 구간.
    const range = /청약일\s*전?\s*과거\s*제\s*3\s*거래일[^.。\n]*제\s*5\s*거래일/.exec(
      documentText.slice(sentenceStart, sentenceEnd),
    );
    if (range && /\b(?:MAX|MIN)\b/.test(documentText.slice(sentenceStart, sentenceEnd))) {
      if (start >= sentenceStart + range.index) return true;
    }
    // 요율 자체의 경계를 명시하는 어휘가 후보 바로 뒤/앞에 붙은 경우.
    if (/^\s*(?:이내|한도|상한|하한|범위\s*내|(?:을|를)?\s*초과하지\s*않음)/.test(sentenceAfter)) return true;
    if (/(?:상한|하한|한도)\s*[:：]?\s*$/.test(documentText.slice(Math.max(0, start - 16), start))) return true;
    return false;
  };
  // A27: 후보를 제외/발행 문맥/중립 3등급으로 나눈다. 문맥 구간은 후보를
  // 포함하는 문장·표 행(경계: 줄바꿈·문장 종결·절 구분, 소수점 제외)이며
  // 창은 구간 ∩ [후보-160자, 후보+80자]다. 구간 밖 신호는 무시한다.
  // 우선순위는 제외 > 발행 > 중립, 선택은 등급 우선 후 등급 안에서
  // premium-first·정정 마지막·비정정 첫 후보를 유지한다.
  const isSegmentBoundary = (index: number): boolean => {
    const ch = documentText[index];
    if (ch === "\n" || ch === "。" || ch === ";" || ch === "；") return true;
    if (ch === ".") {
      const before = documentText[index - 1] ?? "";
      const after = documentText[index + 1] ?? "";
      return !(/\d/.test(before) && /\d/.test(after));
    }
    return false;
  };
  type Grade = "excluded" | "issuance" | "neutral";
  const gradeOf = (match: RegExpMatchArray): Grade => {
    const start = match.index ?? 0;
    const end = start + match[0].length;
    let segmentStart = start;
    while (segmentStart > 0 && !isSegmentBoundary(segmentStart - 1)) segmentStart -= 1;
    let segmentEnd = end;
    while (segmentEnd < documentText.length && !isSegmentBoundary(segmentEnd)) segmentEnd += 1;
    const windowStart = Math.max(segmentStart, start - 160);
    const windowEnd = Math.min(segmentEnd, end + 80);
    const windowText = documentText.slice(windowStart, windowEnd);
    const windowBefore = documentText.slice(windowStart, start);
    const after = documentText.slice(end, windowEnd);
    // 제외: 라벨 밀착 접두·값 밀착 접미·구간 안 제외 어휘·과거 추이 문맥.
    if (/(?:세후|연|공모희망|보험수리적)\s*$/.test(documentText.slice(Math.max(0, start - 12), start))) return "excluded";
    if (/^\s*~\s*-?\d+(?:\.\d+)?\s*%/.test(after) || /^\s*p(?![A-Za-z])/.test(after)) return "excluded";
    if (/보험수리적|퇴직급여|확정급여|기대임금상승률|미래임금상승률|사외적립자산|영구성장률|회수가능액|사용가치|추정순이익|현가|선택약정|요금|멤버십/.test(windowText)) return "excluded";
    if (/추이/.test(windowBefore) || /\d{4}\s*년\s*증자비율/.test(windowBefore)) return "excluded";
    // 발행 문맥: 후보 자체 산식 또는 구간 안 발행 어휘.
    if (/^\s*(?:을|를)?\s*적용/.test(after)) return "issuance";
    if (/기준주가|증자비율|예정발행가액/.test(windowText)) return "issuance";
    return "neutral";
  };
  const candidates = (label: string) =>
    [...documentText.matchAll(new RegExp(`${label}\\s*(?:\\([A-Za-z%]+\\))?\\s*(?:은|는)?\\s*[:：|]?\\s*(-?\\d+(?:\\.\\d+)?)\\s*%`, "g"))]
      .filter((match) => !isBoundaryClauseCandidate(match))
      .map((match) => ({ match, grade: gradeOf(match) }))
      .filter((candidate) => candidate.grade !== "excluded");
  const all = [
    ...candidates("할증률").map((candidate) => ({ ...candidate, premium: true })),
    ...candidates("할인율").map((candidate) => ({ ...candidate, premium: false })),
  ];
  const issuancePool = all.filter((candidate) => candidate.grade === "issuance");
  const pool = issuancePool.length > 0 ? issuancePool : all;
  const pick = (premium: boolean) => {
    const matches = pool.filter((candidate) => candidate.premium === premium);
    return (isCorrection ? matches.at(-1) : matches[0])?.match ?? null;
  };
  const premium = pick(true);
  if (premium) {
    const parsed = Number(premium[1]);
    if (Number.isFinite(parsed)) return parsed < 0 ? Math.abs(parsed) : parsed;
  }
  const discount = pick(false);
  if (discount) {
    const parsed = Number(discount[1]);
    if (Number.isFinite(parsed)) return parsed <= 0 ? parsed : -parsed;
  }
  return null;
}

export function isolateReportBody(document: string): string {
  if (!/정\s*정\s*신\s*고\s*\(\s*보고\s*\)|정정대상\s*공시서류|정정관련\s*공시서류/.test(document)) {
    return document;
  }
  // 문서 자체가 증권신고서면 전문을 그대로 쓴다 — 신고서는 본문이 곱 정정 후 전문이다.
  // 정정신고 공문(보고)의 「주요사항보고서」 표제를 찾아 그 뒤로 자르면, 본문 끝에 있는
  // `주요사항보고서 제출 이력` 문장에서 잘려 모집총액·신주수가 통째로 사라진다
  // (형지I&C 20260515001566: 130.8억 유상증자 신고서의 조달금액·신주수·발행가 전부 미검출).
  if (/증권\s*신고서/.test(stripMarkup(document.slice(0, 20_000)))) return document;
  const bodyMatches = [...document.matchAll(/<(?:P|TITLE|SECTION-?\d*|BODY|DOCUMENT|TABLE-GROUP|DIV|H\d|TD|TH|TE|TU|SPAN)\b[^>]*>(?:<[^>]+>)*\s*(?:【\s*)?(?:주요사항보고서\s*[\/\s]*거래소\s*신고의무\s*사항|전환사채권\s*발행결정|신주인수권부사채권\s*발행결정|교환사채권\s*발행결정|유상증자\s*결정|단기차입금\s*증가결정|전환청구권\s*행사|신주인수권\s*행사|교환청구권\s*행사|자기\s*전환사채\s*만기전\s*취득\s*결정|만기전\s*사채\s*취득|전환사채(?:\([^\)]*\))?\s*발행후\s*만기전\s*사채취득|자기\s*전환사채\s*매도\s*결정|자기\s*사채\s*매도\s*결정|자기전환사채매도)/gi)];
  if (bodyMatches.length > 0) {
    // 서식 표제(`주요사항보고서 / 거래소 신고의무 사항`)가 있으면 **그 뒤**가 본문이다. 표제 없이
    // 하위 절 제목(`신주인수권행사` 등)까지 같은 패턴에 걸리는데, 그중 마지막을 자르면 본문 앞부분의
    // 발행 조건 표가 사라진다(두산퓨얼셀 20261111000278: 20,061자의 하위 절에서 잘려 권면 1,000억 미검출).
    const primary = bodyMatches.filter((match) => /주요사항보고서/.test(match[0]));
    const anchor = (primary.length > 0 ? primary : bodyMatches).at(-1)!;
    const body = document.slice(anchor.index!);
    // 표제가 발행조건 **표 뒤**에 오는 서식이 있다 — 그때 자르면 조건표를 잃는다.
    // ACODE 정본(DNM_SUM·EXE_PRC)이 잘라낸 부분에만 있으면 전문을 쓴다(한울소재과학 20261019000213).
    const codePattern = /ACODE=["'](?:DNM_SUM|EXE_PRC|STK_CNT)["']/i;
    if (codePattern.test(document) && !codePattern.test(body)) return document;
    return body;
  }
  return document;
}

/**
 * 동률 최고 지분율 최대출자자 — 지분율이 가장 높은 사람이 여럿이면 전부 돌려준다.
 * 한 명만 쓰면 25% + 25% 공동 최대출자자가 1명으로 줄어든다(프로티나 2번 피드백).
 */
export function tiedTopShareholders(
  shareholders: Array<{ name: string; ratio: number | null }>,
): Array<{ name: string; ratio: number | null }> {
  if (shareholders.length === 0) return [];
  const withRatio = shareholders.filter((holder) => holder.ratio !== null && Number.isFinite(holder.ratio));
  if (withRatio.length === 0) return shareholders.slice(0, 1);
  const max = Math.max(...withRatio.map((holder) => holder.ratio as number));
  return withRatio.filter((holder) => holder.ratio === max);
}

const CORPORATE_ENTITY_NOISE_LABELS = new Set([
  "계", "합계", "총계", "소계", "구분", "단위", "비고", "명칭", "성명",
  "법인또는단체", "기본정보", "재무사항", "회계연도", "자산총계", "부채총계",
  "자본총계", "자본금", "매출액", "당기순이익", "영업이익", "주주", "기타",
]);

/** `계`·날짜·비율 같은 값이 법인 이름으로 들어오지 않게 걸러낸다(오탐 표 필터, P5). */
export function isCorporateEntityNameCandidate(value: string): boolean {
  const text = value.replace(/\s+/g, " ").trim();
  if (!text || text === "-" || text === "－") return false;
  if (!/[\p{L}]/u.test(text)) return false;
  if (/^[\d.,%()（）\s-]+$/u.test(text)) return false;
  if (CORPORATE_ENTITY_NOISE_LABELS.has(text.replace(/\s+/g, ""))) return false;
  if (/^\d{4}\s*[년./-]/u.test(text) || /^\d{1,2}\s*(?:월|일)/u.test(text)) return false;
  if (/^(?:단위|비고|주\s*\d|\(\d+\))/u.test(text)) return false;
  return true;
}

/** 헤더 1~3행에서 대표이사·업무집행자·최대주주 묶음이 시작되는 열을 찾는다(다단 헤더 방어, P6). */
export function corporateEntityColumns(rows: string[][]): {
  ceo: number | null;
  gp: number | null;
  shareholder: number | null;
} {
  const columns = { ceo: null as number | null, gp: null as number | null, shareholder: null as number | null };
  for (const row of rows.slice(0, 3)) {
    for (let index = 0; index < row.length; index += 1) {
      const cell = row[index] ?? "";
      if (columns.ceo === null && /대표이사|대표조합원/.test(cell)) columns.ceo = index;
      if (columns.gp === null && /업무집행자|업무집행조합원/.test(cell)) columns.gp = index;
      if (columns.shareholder === null && /최대주주|최대출자자/.test(cell)) columns.shareholder = index;
    }
  }
  return columns;
}

/**
 * 한 행의 `start` 열(이름)과 바로 다음 열(지분율)을 읽는다.
 * 다른 묶음 열로 넘어가 이름을 잘못 집지 않도록 **정확히 그 열만** 본다.
 */
export function corporateEntityCellPair(
  row: string[],
  start: number | null,
): { name: string; ratio: number | null } | null {
  if (start === null) return null;
  const cell = (row[start] ?? "").trim();
  if (!isCorporateEntityNameCandidate(cell)) return null;
  if (/성명|명칭|지분|대표이사|최대주주|최대출자자|업무집행자/.test(cell)) return null;
  const next = (row[start + 1] ?? "").trim();
  return { name: cell, ratio: /^\d+(?:\.\d+)?$/.test(next) ? parseFloat(next) : null };
}

export function extractCorporateEntitiesInfo(document: string): Record<string, {
  ceos: Array<{ name: string; ratio: number | null }>;
  gps: Array<{ name: string; ratio: number | null }>;
  shareholders: Array<{ name: string; ratio: number | null }>;
}> {
  const entities: Record<string, {
    ceos: Array<{ name: string; ratio: number | null }>;
    gps: Array<{ name: string; ratio: number | null }>;
    shareholders: Array<{ name: string; ratio: number | null }>;
  }> = {};

  for (const tbl of document.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
    const tHtml = tbl[1];
    if (!((/최대주주|최대출자자/
      .test(tHtml) || /대표이사|대표조합원/.test(tHtml))
      && (/출자자수|기본정보|지분|명칭|명\s*칭/.test(tHtml)))) {
      continue;
    }

    const rows: string[][] = [];
    for (const r of tHtml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
      const cells = [...r[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
        .map((cell) => stripMarkup(cell[1]).replace(/[\r\n\t]+/g, " ").trim());
      rows.push(cells);
    }

    // 표 전체 머리글을 보고 ‘법인 기본정보 표’인지 확인한다.
    // 최대주주 변동표·종속기업 현황표도 '최대주주·지분'을 담고 있어 키워드만으로는 오탐이 났다(P5).
    const headerText = rows.slice(0, 3).map((row) => row.join(" ")).join(" ");
    const looksLikeEntityTable = /출자자수\s*\(?\s*명/.test(headerText)
      || ((/대표이사|대표조합원/.test(headerText)) && (/최대주주|최대출자자/.test(headerText)))
      || ((/최대주주|최대출자자/.test(headerText)) && /명\s*칭/.test(headerText) && /지분\s*\(?\s*%/.test(headerText));
    if (!looksLikeEntityTable) continue;

    const columns = corporateEntityColumns(rows);
    const expandedRow = rows.some((row) => row.length >= 8);

    let currentEntity: string | null = null;
    for (const row of rows) {
      if (!row || row.every((c) => c === "-" || !c)) continue;
      const rowText = row.join(" ");
      if (/출자자수\(명\)|성명|대표이사|업무집행자|최대주주|최대출자자|기본정보|재무사항|회계연도/.test(rowText)) continue;

      const candName = row[0];
      if (row.length >= 4 && candName && isCorporateEntityNameCandidate(candName)) {
        if (row.length >= 6 || (row.length >= 2 && /^\d+$/.test(row[1]))) {
          currentEntity = candName;
          if (!entities[currentEntity]) {
            entities[currentEntity] = { ceos: [], gps: [], shareholders: [] };
          }
        } else if (currentEntity && row.length >= 2 && /^\d+(?:\.\d+)?$/.test(row[1])) {
          entities[currentEntity].ceos.push({ name: candName, ratio: parseFloat(row[1]) });
          continue;
        }
      }

      if (currentEntity && row.length >= 4) {
        // 펼쳐진 8칸 표는 기존 고정 열, 압축된 표는 헤더에서 찾은 묶음 시작 열을 쓴다.
        const ceoPair = expandedRow
          ? corporateEntityCellPair(row, 2)
          : corporateEntityCellPair(row, columns.ceo);
        if (ceoPair && !entities[currentEntity].ceos.some((c) => c.name === ceoPair.name)) {
          entities[currentEntity].ceos.push(ceoPair);
        }
        const gpPair = expandedRow
          ? corporateEntityCellPair(row, 4)
          : corporateEntityCellPair(row, columns.gp);
        if (gpPair && !entities[currentEntity].gps.some((g) => g.name === gpPair.name)) {
          entities[currentEntity].gps.push(gpPair);
        }
        const shareholderPair = expandedRow
          ? corporateEntityCellPair(row, 6)
          : corporateEntityCellPair(row, columns.shareholder);
        if (
          shareholderPair
          && entityNameKey(shareholderPair.name) !== entityNameKey(currentEntity)
          && !entities[currentEntity].shareholders.some((s) => s.name === shareholderPair.name)
        ) {
          entities[currentEntity].shareholders.push(shareholderPair);
        }
      }
    }
  }

  return entities;
}

/** 원문 표에서 대상자부터 이어 붙이는 소유 고리의 최대 깊이(대상자 자신 = 1). */
export const MAX_CORPORATE_OWNER_DEPTH = 4;

/**
 * 법인·조합 기본정보 표들을 대상자부터 재귀적으로 이어 다단 소유 관계를 만든다.
 *
 * 왜 필요한가 — 대상자 이름과 일치하는 표 1개만 쓰면 `중앙첨단소재 ← 어퓰런스투자조합 ←
 * (주)아틀라스팔천 ← 오정강(53.0%)`처럼 문서 **안에 표가 연속으로 있는데도** 둘째 표가 버려진다.
 * 여기서는 최대출자자(shareholder) 고리만 따라 올라가고, 대표자·업무집행자는 그 법인의
 * 지배 관계로 남길 뿐 더 올라가지 않는다(대표직은 소유 고리가 아니다). 순환은 경로로 막는다.
 */
export function buildCorporateOwnerLinks(
  entities: Record<string, {
    ceos: Array<{ name: string; ratio: number | null }>;
    gps: Array<{ name: string; ratio: number | null }>;
    shareholders: Array<{ name: string; ratio: number | null }>;
  }>,
  seeds: readonly string[],
): CorporateOwnerLink[] {
  const keys = Object.keys(entities);
  if (keys.length === 0) return [];
  const links: CorporateOwnerLink[] = [];
  const seen = new Set<string>();
  const queue: Array<{ key: string; depth: number; root: string; path: string[] }> = [];

  const pushSeed = (name: string): void => {
    const key = matchEntityNameKey(name, keys);
    if (!key) return;
    if (queue.some((item) => item.key === key && item.depth === 1)) return;
    queue.push({ key, depth: 1, root: name, path: [entityNameKey(key)] });
  };
  for (const seed of seeds) pushSeed(seed);
  if (queue.length === 0) {
    // 대상자 이름이 표와 맞지 않는 문서(자기 사채 매수자 표 등)는 다른 표에 상위로 등장하지 않는
    // 법인을 뿌리로 삼는다 — 그 법인의 표가 곧 이 문서의 기본정보 표다.
    const ownerKeys = new Set(keys.flatMap((key) =>
      [...entities[key]!.ceos, ...entities[key]!.gps, ...entities[key]!.shareholders]
        .map((entry) => entityNameKey(entry.name))));
    for (const key of keys) {
      if (!ownerKeys.has(entityNameKey(key))) pushSeed(key);
    }
  }

  while (queue.length > 0) {
    const item = queue.shift()!;
    const entity = entities[item.key];
    if (!entity) continue;
    const entries: Array<{ owner: string; ratio: number | null; relation: CorporateOwnerLink["relation"] }> = [
      ...entity.shareholders.map((entry) => ({ owner: entry.name, ratio: entry.ratio, relation: "shareholder" as const })),
      ...entity.ceos.map((entry) => ({ owner: entry.name, ratio: entry.ratio, relation: "representative" as const })),
      ...entity.gps.map((entry) => ({ owner: entry.name, ratio: entry.ratio, relation: "gp" as const })),
    ];
    for (const entry of entries) {
      const owner = entry.owner.trim();
      if (!isCorporateEntityNameCandidate(owner)) continue;
      const ownerKey = entityNameKey(owner);
      if (ownerKey === entityNameKey(item.key)) continue;
      const linkKey = `${entityNameKey(item.key)}|${entry.relation}|${ownerKey}|${entityNameKey(item.root)}`;
      if (seen.has(linkKey)) continue;
      seen.add(linkKey);
      links.push({
        entity: item.key,
        owner,
        relation: entry.relation,
        ratio: entry.ratio,
        depth: item.depth,
        root: item.root,
      });
      if (entry.relation !== "shareholder" || item.depth >= MAX_CORPORATE_OWNER_DEPTH) continue;
      if (item.path.includes(ownerKey)) continue;
      const nextKey = matchEntityNameKey(owner, keys);
      if (!nextKey || item.path.includes(entityNameKey(nextKey))) continue;
      if (queue.some((queued) => queued.key === nextKey && queued.depth === item.depth + 1)) continue;
      queue.push({
        key: nextKey,
        depth: item.depth + 1,
        root: item.root,
        path: [...item.path, entityNameKey(nextKey)],
      });
    }
  }

  return links;
}

type BondResaleTerms = {
  issueRound: string | null;
  bondName: string | null;
  issuanceMethod: string | null;
  initialBondAmount: number | null;
  faceValue: number | null;
  saleAmount: number | null;
  salePurpose: string | null;
  receiptDate: string | null;
  conversionPrice: number | null;
  convertibleShares: number | null;
  buyers: Array<{
    name: string;
    saleAmount: number | null;
    relationship: string | null;
    largestShareholder: string | null;
    representative: string | null;
    financials: { equity: number | null; debt: number | null; revenue: number | null; netIncome: number | null } | null;
  }>;
};

export function parseBondResaleTerms(documentText: string, issueRound: string | null): BondResaleTerms | null {
  if (!documentText) return null;
  const text = documentText.replace(/\s*\|\s*/g, " ").replace(/\s+/g, " ").trim();
  if (!/(?:취득\s*후\s*재매각|매각금액)/.test(text)) return null;
  if (!/처분\s*내역|처분금액/.test(text)) return null;

  const toAmount = (value: string | undefined | null): number | null => {
    if (!value) return null;
    const cleaned = value.replace(/[^\d]/g, "");
    if (!cleaned) return null;
    const parsed = Number(cleaned);
    return Number.isFinite(parsed) && parsed > 0 ? parsed : null;
  };
  const lastMatch = (pattern: RegExp): RegExpMatchArray | null => {
    const matches = [...text.matchAll(pattern)];
    return matches.length > 0 ? matches[matches.length - 1] : null;
  };

  const nameMatch = text.match(/매각\s*대상\s*사채권\s*:\s*([\s\S]{0,180}?)(?:\s\d\s*\.\s|\s*2\.\s*주권|$)/);
  let bondName = nameMatch?.[1]?.trim() ?? null;
  if (bondName) {
    const roundIdx = bondName.search(/제\s*\d+\s*회/);
    if (roundIdx > 0) bondName = bondName.slice(roundIdx);
    bondName = bondName
      .replace(/^제\s*(\d+)\s*회차\s*/, "제$1회 ")
      .replace(/\s+/g, " ")
      .trim();
  }
  const parsedRound = (bondName ?? text).match(/제\s*(\d+)\s*회/)?.[1] ?? issueRound?.match(/(\d+)/)?.[1] ?? null;
  const initialBondAmount = toAmount(text.match(/사채권의\s*권면\s*총액\s*:?\s*([\d,]+)/)?.[1]);
  // 2026-12-01 인산가 20261201900876: 처분금액(16.5억)을 `faceValue`(권면)에도 넣어
  // 원장·화면에 "권면 16.5억"이 표시됐다. 권면은 `사채권의 권면총액`, 대금은 `처분금액`이다.
  const dispositionAmount = toAmount(text.match(/처분\s*금액\s*:?\s*([\d,]+)/)?.[1]);
  const faceValue = toAmount(text.match(/(?:매각|처분)\s*대상\s*사채(?:권)?의?\s*권면(?:\s*총액)?\s*:?\s*([\d,]+)/)?.[1])
    ?? initialBondAmount;
  const saleAmount = dispositionAmount
    ?? toAmount(text.match(/매각\s*금액\s*:?\s*([\d,]+)/)?.[1]);
  if (!initialBondAmount && !faceValue && !saleAmount) return null;

  const purposeMatch = text.match(/처분\s*목적\s*:?\s*([^:]{2,60}?)\s*(?=\d\s*\.\s*처분|처분\s*내역|$)/);
  const salePurpose = purposeMatch?.[1]?.replace(/\s+/g, " ").trim() || null;
  const receiptMatch = lastMatch(/처분\s*완료일\s*:?\s*(\d{4})\s*년\s*(\d{1,2})\s*월\s*(\d{1,2})\s*일/g);
  const receiptDate = receiptMatch
    ? `${receiptMatch[1]}-${String(Number(receiptMatch[2])).padStart(2, "0")}-${String(Number(receiptMatch[3])).padStart(2, "0")}`
    : null;
  const priceMatch = lastMatch(/(?:조정된\s*)?(?:전환|행사|교환)\s*가액(?:은|는)?\s*:?\s*([\d,]+)\s*원/g);
  const conversionPrice = toAmount(priceMatch?.[1]);
  const buyerMatch = text.match(/매수자\s*:?\s*([가-힣A-Za-z0-9()주·\s]{2,40}?)\s*(?:-|권면|$)/);
  const buyerName = buyerMatch?.[1]?.replace(/\s+/g, " ").trim() || null;
  const buyerSegment = buyerMatch?.index !== undefined ? text.slice(buyerMatch.index) : text;
  const buyerFaceValue = toAmount(buyerSegment.match(/권면\s*금액\s*:?\s*([\d,]+)/)?.[1]);
  /**
   * `5. 거래상대방 1) 엑셀시어 신기술 투자조합 - 매각채권(권면금액): 23.4억 - … - 매각금액: 8.25억`
   * 처럼 **번호 붙은 거래상대방** 형태를 읽는다. 예전에는 `매수자 :`만 찾아 매수자가 비었다(2026-12-01 인산가).
   */
  const numberedBuyers: BondResaleTerms["buyers"] = (() => {
    const section = text.match(/거래\s*상대방([\s\S]{0,1200}?)(?=\s6\s*\.\s|\s3\s*\.\s*결정|$)/);
    if (!section) return [];
    const list: BondResaleTerms["buyers"] = [];
    for (const chunk of (section[1] ?? "").split(/\s\d\s*\)\s*/).slice(1)) {
      const name = chunk.split(/\s*-\s*/)[0]?.trim() ?? "";
      if (!name || name.length > 40) continue;
      const face = toAmount(chunk.match(/매각\s*채권\(\s*권면\s*금액\s*\)\s*:[^\d]{0,40}?([\d,]{4,})/)?.[1])
        ?? toAmount(chunk.match(/권면\s*금액\s*\)?\s*:[^\d]{0,40}?([\d,]{4,})/)?.[1]);
      const amount = toAmount(chunk.match(/매각\s*금액[^:]{0,20}:\s*([\d,]{4,})/)?.[1]);
      list.push({
        name,
        saleAmount: amount,
        relationship: face ? `매각채권 권면 ${face.toLocaleString("ko-KR")}원` : null,
        largestShareholder: null,
        representative: null,
        financials: null,
      });
    }
    return list;
  })();
  const buyers: BondResaleTerms["buyers"] = numberedBuyers.length > 0
    ? numberedBuyers
    : buyerName
    ? [{
      name: buyerName,
      saleAmount: buyerFaceValue ?? faceValue,
      relationship: null,
      largestShareholder: null,
      representative: null,
      financials: null,
    }]
    : [];

  return {
    issueRound: parsedRound ? `${parsedRound}회` : null,
    bondName,
    issuanceMethod: bondName && /사모/.test(bondName) ? "사모" : bondName && /공모/.test(bondName) ? "공모" : null,
    initialBondAmount,
    faceValue,
    saleAmount,
    salePurpose,
    receiptDate,
    conversionPrice,
    convertibleShares: null,
    buyers,
  };
}


/**
 * '전환/행사/교환에 따라 발행할 주식'의 주식수를 표 구조로 읽는다.
 *
 * 표준 서식은 라벨(`전환에 따라 발행할 주식`)이 rowspan으로 첫 행에만 있고,
 * 주식수는 다음 행의 `주식수 | 값`으로 떨어져 있다. 텍스트 정규식만 쓰면
 * 값이 `-`인 행에서 다음 항목 번호(12·13)를 주식수로 읽었다(2026-11-20 원천차단 3번).
 */
export function convertibleShareCandidates(xml: string): number[] {
  const rows = [...xml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map((row) =>
    [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
      .map((cell) => stripMarkup(cell[1]).replace(/[\u00a0]+/g, " ").trim()),
  );
  const candidates: number[] = [];
  for (let index = 0; index < rows.length; index += 1) {
    const joined = rows[index].join(" ");
    if (!/(?:전환|행사|교환)에\s*따라|발행할\s*주식/.test(joined)) continue;
    for (let offset = 0; offset < 4 && index + offset < rows.length; offset += 1) {
      const cells = rows[index + offset];
      // 표 머리글형 `주식수` 칸과, 라벨 한 칸에 붙은 `전환에 따라 발행할 주식의 수 | 100,000` 행 모두 읽는다.
      const labelIndex = cells.findIndex((cell) => /^주식\s*수(?:\s*\(\s*주\s*\))?$/.test(cell)
        || (/(?:전환|행사|교환)\s*에\s*따라[^|]{0,20}발행할\s*주식(?:의)?\s*수/.test(cell) && cells.length >= 2));
      if (labelIndex < 0) continue;
      for (let cursor = labelIndex + 1; cursor < cells.length; cursor += 1) {
        const value = cells[cursor].replace(/[\s,]/g, "");
        if (!value) continue;
        if (value === "-" || value === "—") break;
        if (!/^[\d]+$/.test(value)) break;
        const parsed = Number(value);
        if (Number.isFinite(parsed) && parsed > 0) candidates.push(parsed);
        break;
      }
      break;
    }
  }
  return candidates;
}

/**
 * 정정 공시가 정정 전·후 표를 함께 싣는 경우, 같은 표에서 고른 단가·주식수가
 * 조달금액과 맞는 조합을 고른다(예: 애드바이오텍 1,000원 × 2,000,000주 = 20억).
 * 맞는 조합이 없으면 마지막 값(정정 후)을 쓴다.
 */
export function pickConsistentShares(
  candidates: number[],
  price: number | null,
  fundingAmount: number | null,
): number | null {
  if (candidates.length === 0) return null;
  if (price !== null && price > 0 && fundingAmount !== null && fundingAmount >= 1_000_000) {
    const matched = candidates.filter((shares) => Math.abs(price * shares - fundingAmount) / fundingAmount <= PRICE_AMOUNT_TOL);
    if (matched.length > 0) return matched.at(-1) ?? null;
  }
  return candidates.at(-1) ?? null;
}

/**
 * v2.2.3(L2/M05·EXT-V222-05) — 회차 토큰의 한 단위 판독(`제10회` → { summary: "10", detail: null }).
 * `2026-1-1` 같은 연도형 3단 표기는 회차가 아니다(토큰 경계가 아니다 — null).
 */
export function resolveRoundIdentity(raw: string | null | undefined): { summary: string; detail: string | null } | null {
  const text = String(raw ?? "").trim();
  if (!text || text === "-" || text.length > 24) return null;
  const match = text.match(/^(?:제\s*)?(\d{1,4})(?:\s*-\s*(\d{1,3}))?\s*회?(?:\s*차)?$/);
  if (!match) return null;
  if (match[1]!.length === 4) return null; // 연도(`2026`)·날짜형은 회차가 아니다
  return { summary: String(Number(match[1])), detail: match[2] !== undefined ? String(Number(match[2])) : null };
}

/** 후보 회차가 문서의 현재 회차(요약·상세)와 같은 증권인가. 문서 회차를 모르면(null) 판정하지 않는다. */
export function roundMatchesDocument(
  candidate: { summary: string; detail: string | null } | null,
  doc: { summary: string | null; detail: string | null } | null,
): boolean | null {
  if (!candidate || !doc || !doc.summary) return null;
  if (candidate.summary !== doc.summary) return false;
  if (doc.detail !== null && candidate.detail !== doc.detail) return false;
  return true;
}

/**
 * 미상환 사채 표의 한 행에서 `권면금액 = 전환가액 × 주식수`가 성립하는 조합을 찾는다.
 *
 * 정정 공시는 정정 전·후 표를 모두 실어 같은 회차가 두 번 나온다(애드바이오텍:
 * 정정 전 1,999원×1,000,500주, 정정 후 1,000원×2,000,000주). 항목별로 마지막 값을
 * 취하면 가격은 정정 후, 주식수는 정정 전이 섮여 `단가×주식수≠조달금액`이 된다.
 * 그래서 한 행 안에서 서로 맞는 (가격, 주식수)만 채택한다.
 *
 * v2.2.3(L2/M05): `matched` 를 행마다 덮어쓰지 않는다 — 적격 행을 **모아** 판정한다.
 *  · 문서 회차가 입증되면 다른 회차 행은 적격하지 않다(과거 회차 표의 가격·주식수 배제).
 *  · 서로 다른 회차의 적격 행이 둘 이상이면 경합 → 미확정(null).
 *  · 같은 회차가 정정 전·후로 두 번 나온 경우만 마지막(정정 후) 행을 쓴다.
 */
export function lastConsistentBondRowTerms(
  xml: string,
  fundingAmount: number | null,
  docRound?: { summary: string | null; detail: string | null } | null,
  diagnostics?: { conflict?: boolean; sharesValues?: number[] },
): { price: number; shares: number } | null {
  if (fundingAmount === null || fundingAmount < 100_000_000) return null;
  // v2.2.1(J6/EXT-V22-13): 사채 관련 단어가 행에 있다는 사실만으로 그 행의 숫자들을 가격·주식수로 쓰지 않는다.
  // 표 **머리글**에 가격 역할 열·주식수 역할 열이 있는 표만 후보로 본다(역할 열이 없는 재무제표·요약표 차단).
  // v2.2.2(K4/EXT-V221-03):
  //  · 물리적 `</TABLE>` 경계마다 역할 열 상태를 **초기화**한다(다른 표의 열 자격 상속 금지).
  //  · 역할 열 칸이 비어 있거나 숫자가 아닌 행(단순 셀 누락)은 다른 열 숫자로 대체하지 않는다.
  //  · 실제 `rowspan/colspan` 병합 속성이 확인된 행만 같은 행 숫자 쌍의 산술 일치를 본다 —
  //    일치하는 쌍이 둘 이상 갈리면 임의 채택하지 않는다(셀 수 부족만으로 병합 추정 금지, v2.2.3).
  const compactCell = (cell: string): string => cell.replace(/\s+/g, "");
  const isPriceRole = (cell: string): boolean => /^(?:\d+(?:-\d+)?\.?)?(?:전환|행사|교환)(?:\((?:행사|전환|교환)\))?가액(?:\(?원(?:\/주)?\)?)?$/.test(cell);
  const isSharesRole = (cell: string): boolean => /^(?:\d+(?:-\d+)?\.?)?(?:전환|행사|교환)(?:\((?:행사|전환|교환)\))?(?:가능)?주식수(?:\(?주\)?)?$/.test(cell)
    || /^(?:전환|행사|교환)주식수(?:\(?주\)?)?$/.test(cell);
  const headerLike = /^(?:구분|회차|종류|항목|계정\s*과목|과목|내역|발행\s*회차|사채\s*종류)$/;
  interface RowMatch { price: number; shares: number; roundKey: string | null; round: { summary: string; detail: string | null } | null }
  const rowMatches: RowMatch[] = [];
  let rowRound: { summary: string; detail: string | null } | null = null;
  const consider = (price: number, shares: number): void => {
    if (!Number.isFinite(price) || !Number.isFinite(shares)) return;
    if (price < 100 || shares < 1 || shares === price || shares < price) return;
    if (Math.abs(price * shares - fundingAmount) / fundingAmount > 0.005) return;
    const eligible = roundMatchesDocument(rowRound, docRound ?? null);
    if (eligible === false) return; // 다른 회차 행 — 적격성 탈락
    rowMatches.push({ price, shares, roundKey: rowRound ? (rowRound.detail ? `${rowRound.summary}-${rowRound.detail}` : rowRound.summary) : null, round: rowRound });
  };
  /** 병합으로 밀린 행의 숫자 쌍 중 산술 일치가 **유일**할 때만 그 쌍을 돌려준다. */
  const uniqueRowPair = (numbers: number[]): { price: number; shares: number } | null => {
    const found = new Map<string, { price: number; shares: number }>();
    for (let a = 0; a < numbers.length; a += 1) {
      for (let b = 0; b < numbers.length; b += 1) {
        if (a === b) continue;
        const price = numbers[a]!;
        const shares = numbers[b]!;
        if (!Number.isFinite(price) || !Number.isFinite(shares)) continue;
        if (price < 100 || shares < 1 || shares === price || shares < price) continue;
        if (Math.abs(price * shares - fundingAmount) / fundingAmount <= 0.005) found.set(`${price}:${shares}`, { price, shares });
      }
    }
    return found.size === 1 ? [...found.values()][0]! : null;
  };
  for (const tableXml of xml.split(/<\/TABLE>/i)) {
    let tableHasRoleHeader = false;
    let priceCol: number | null = null;
    let sharesCol: number | null = null;
    let roundCol: number | null = null;
    // v2.2.3(L2/EXT-V222-06): 셀 수가 적다는 사실만으로 병합으로 추정하지 않는다 — 실제 ROWSPAN/COLSPAN
    // 속성(이 행 또는 이전 행의 ROWSPAN 잔량)이 있는 행만 '병합으로 밀린 행'으로 본다.
    let pendingRowspan = 0;
    for (const row of tableXml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
      const rawCells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
        .map((cell) => stripMarkup(cell[1]).replace(/[\u00a0]+/g, " ").trim());
      if (rawCells.length === 0) continue;
      const compact = rawCells.map(compactCell);
      // v2.2.3(L2/EXT-V222-06): 셀 수가 적다는 사실만으로 병합으로 추정하지 않는다 — 실제 ROWSPAN/COLSPAN
      // 속성(이 행 또는 앞 행의 ROWSPAN 잔량)이 있는 행만 '병합으로 밀린 행'으로 본다.
      const rowSpanAttr = /rowspan\s*=\s*["']?(\d+)/i.exec(row[0]);
      const colspanAttr = /colspan\s*=\s*["']?\d+/i.test(row[0]);
      const coveredByRowspan = pendingRowspan > 0;
      if (pendingRowspan > 0) pendingRowspan -= 1;
      if (rowSpanAttr) pendingRowspan = Math.max(pendingRowspan, (Number(rowSpanAttr[1]) || 1) - 1);
      const hasMergedCellAttr = Boolean(rowSpanAttr) || colspanAttr || coveredByRowspan;
      const priceIdx = compact.findIndex(isPriceRole);
      const sharesIdx = compact.findIndex(isSharesRole);
      if (priceIdx >= 0 && sharesIdx >= 0 && priceIdx !== sharesIdx) {
        tableHasRoleHeader = true;
        priceCol = priceIdx;
        sharesCol = sharesIdx;
        roundCol = compact.findIndex((cell) => /^(?:회차|발행\s*회차|구분)$/.test(cell));
        continue;
      }
      // 역할 열이 없는 새 머리글/구획(재무표 등)을 만나면 이 표의 자격을 버린다.
      const hasLabelCell = compact.some((cell) => /[가-힣]/.test(cell) && !/^[\d,]+$/.test(cell));
      const looksLikeHeader = compact.some((cell) => headerLike.test(cell)) || compact.some((cell) => /가액|주식\s*수/.test(cell) && !/^[\d,]+$/.test(cell));
      if (looksLikeHeader) {
        const alignedRoleRow = tableHasRoleHeader && priceCol !== null && sharesCol !== null
          && compact.length > Math.max(priceCol, sharesCol)
          && /^[\d,]+$/.test(compact[priceCol]!.replace(/,/g, "")) && /^[\d,]+$/.test(compact[sharesCol]!.replace(/,/g, ""));
        if (!alignedRoleRow) { tableHasRoleHeader = false; priceCol = null; sharesCol = null; roundCol = null; continue; }
      }
      if (!tableHasRoleHeader) continue;
      rowRound = roundCol !== null ? resolveRoundIdentity(compact[roundCol]) : (resolveRoundIdentity(compact[0]) ?? null);
      const numbers = compact
        .map((cell) => cell.replace(/,/g, ""))
        .filter((cell) => /^\d+$/.test(cell))
        .map((cell) => Number(cell));
      if (numbers.length < 2) continue;
      // 역할 열 위치가 그대로 맞는 행(두 칸 모두 숫자)은 그 열만 본다.
      const priceCell = priceCol !== null ? compact[priceCol]?.replace(/,/g, "") : undefined;
      const sharesCell = sharesCol !== null ? compact[sharesCol]?.replace(/,/g, "") : undefined;
      if (priceCell && sharesCell && /^\d+$/.test(priceCell) && /^\d+$/.test(sharesCell)) {
        consider(Number(priceCell), Number(sharesCell));
        continue;
      }
      // 역할 열 칸이 비어 있거나 숫자가 아닌 행 — 단순 셀 누락이면 다른 열 숫자로 대체하지 않는다.
      // v2.2.3(L2/EXT-V222-06·17): 병합 속성이 없는 '셀 수 부족'(태그 하나 누락)은 병합이 아니다.
      const shiftedByMerge = hasMergedCellAttr;
      if (!shiftedByMerge) continue;
      if (!hasLabelCell && numbers.length <= 2) continue;
      const pair = uniqueRowPair(numbers);
      if (pair) {
        const eligible = roundMatchesDocument(rowRound, docRound ?? null);
        if (eligible !== false) {
          rowMatches.push({ price: pair.price, shares: pair.shares, roundKey: rowRound ? (rowRound.detail ? `${rowRound.summary}-${rowRound.detail}` : rowRound.summary) : null, round: rowRound });
        }
      }
    }
  }
  if (rowMatches.length === 0) return null;
  const distinctPairs = new Map<string, RowMatch>();
  for (const entry of rowMatches) distinctPairs.set(`${entry.price}:${entry.shares}`, entry);
  const distinct = [...distinctPairs.values()];
  if (distinct.length === 1) return { price: distinct[0]!.price, shares: distinct[0]!.shares };
  // v2.2.4(P03): 조건이 다른 적격 행이 둘 이상이면 경합(미확정) — 같은 회차라도 마지막 행을 자동으로
  // 채택하지 않는다(정정 전·후 관계는 직접 입증된 대체만 허용).
  if (diagnostics) {
    // v2.2.5(P05/AC07): 표 조건 경합 사실과 경합 후보 수량 값을 판정으로 전달한다.
    diagnostics.conflict = true;
    diagnostics.sharesValues = distinct.map((entry) => entry.shares);
  }
  return null;
}

/**
 * 문서 말미 `※관련공시` 목록을 잘라낸 본문 — 서식 판별에만 쓴다.
 * 관련공시에는 다른 공시의 제목이 들어 있어("유상증자결정" 등) 서식 오판의 원인이 된다.
 * 본문 추출 자체는 원문 전체를 그대로 쓴다.
 */
export function withoutRelatedDisclosureTail(text: string): string {
  const matches = [...text.matchAll(/※\s*관련\s*공시/g)];
  const last = matches.at(-1);
  return last?.index === undefined ? text : text.slice(0, last.index);
}

/**
 * `주식소각 결정` 서식 — 소각할 주식수·소각예정금액·소각예정일.
 * 소각은 신주 발행도 사채 발행도 아니므로 발행/사채 템플릿으로 그리면 값이 전부 어긋난다.
 */
export function extractShareCancellation(document: string): {
  shares: number | null;
  amount: number | null;
  scheduledDate: string | null;
  postShares: number | null;
  beforeShares: number | null;
} | null {
  const text = stripMarkup(document);
  if (!/주식\s*소각|소각\s*결정/.test(text) || !/소각할\s*주식|소각\s*주식수/.test(text)) return null;

  const shares = (() => {
    // `1. 소각할 주식의 종류와 수` 표는 보통주식·종류주식 행의 숫자를 모두 더한다(빈 칸은 '-'로 온다).
    const start = text.search(/소각할\s*주식의\s*종류와\s*수/);
    if (start >= 0) {
      const tail = text.slice(start + 10);
      const endMatch = tail.search(/발행주식\s*총수|1주당\s*가액/);
      const section = endMatch >= 0 ? tail.slice(0, endMatch) : tail.slice(0, 400);
      const total = [...section.matchAll(/([\d,]{3,})/g)]
        .map((match) => Number(match[1].replace(/,/g, "")))
        .filter((value) => Number.isFinite(value) && value > 0)
        .reduce((sum, value) => sum + value, 0);
      if (total > 0) return total;
    }
    const labeled = text.match(/소각(?:할)?\s*주식(?:의)?\s*(?:수|주식수)\s*\(?\s*주\s*\)?[\s|:：]*([\d,]{3,})/);
    return labeled ? Number(labeled[1].replace(/,/g, "")) : null;
  })();

  const amountMatch = text.match(/소각\s*예정\s*금액\s*\(?\s*원\s*\)?[\s|:：]*([\d,]{4,})/)
    ?? text.match(/소각\s*금액\s*\(?\s*원\s*\)?[\s|:：]*([\d,]{4,})/);
  const amount = amountMatch ? Number(amountMatch[1].replace(/,/g, "")) : null;

  const dateMatch = text.match(/소각\s*예정일[\s|:：]*(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/);
  const scheduledDate = dateMatch ? compactDateValue(dateMatch[1]) : null;

  // P2-9: 소각 전·후 발행주식총수 — 월덱스 20261202900164는 16,510,993 → 15,787,440주.
  const beforeShares = (() => {
    const match = text.match(/2\.\s*발행주식\s*총수[\s\S]{0,200}?보통주식\s*\(?\s*주\s*\)?[\s|:：]*([\d,]{3,})/);
    if (match) return Number(match[1].replace(/,/g, ""));
    const labeled = text.match(/발행주식\s*총수\s*\(?\s*주\s*\)?[\s|:：]*([\d,]{3,})/);
    return labeled ? Number(labeled[1].replace(/,/g, "")) : null;
  })();
  const postSharesRaw = text.match(/소각\s*완료\s*후의?\s*발행주식\s*총수는[^\d]{0,40}([\d,]{3,})\s*주/)?.[1]
    ?? text.match(/소각\s*후\s*발행주식\s*총수[^\d]{0,40}([\d,]{3,})\s*주/)?.[1];
  const postShares = postSharesRaw ? Number(postSharesRaw.replace(/,/g, "")) : null;

  if (shares === null && amount === null && scheduledDate === null) return null;
  return {
    shares: shares !== null && Number.isFinite(shares) && shares > 0 ? shares : null,
    amount: amount !== null && Number.isFinite(amount) && amount > 0 ? amount : null,
    scheduledDate: scheduledDate === null ? null : `${scheduledDate.slice(0, 4)}-${scheduledDate.slice(4, 6)}-${scheduledDate.slice(6, 8)}`,
    postShares: postShares !== null && Number.isFinite(postShares) && postShares > 0 ? postShares : null,
    beforeShares: beforeShares !== null && Number.isFinite(beforeShares) && beforeShares > 0 ? beforeShares : null,
  };
}

/**
 * 자기주식(자사주) 취득·처분 서식 — 결정·결과보고서·신탁계약의 핵심 수치.
 *
 * 2026-12-03 D2·D6: 자사주 서식은 신주 발행도 사채 발행도 아니다. 종전에는 기본 템플릿이
 * 원문에 없는 `자금 사용 목적 : 운영자금 등`을 지어내고, 취득 360,305주 / 250.0억 원 같은
 * 실제 결과값은 구조화 필드·발송문·원장 어디에도 남기지 않았다(한화 20261203000058).
 * 서식 판정과 수치 추출을 이 함수 하나가 맡고, 렌더러·원장이 같은 값을 읽는다.
 *
 * 값의 출처를 지켜 읽는다 —
 *  · 결정문: `취득(처분)예정주식`·`취득(처분)예정금액`·`취득(처분)예정(예상)기간`·`목적`
 *  · 신탁계약: `계약금액`이 취득 금액, `취득하고자 하는 주식의 가격`이 주당 가격
 *  · 결과보고서: `3. 취득(처분)내용` 표의 **계** 행(주문수량≠취득수량)과 `4. 예정금액`
 */
/** P2-3: 합병등종료보고서 본문 추출 — 원문에 적힌 값만 읽는다. */
export function extractMergerCompletion(documentText: string): ExtractedDisclosure["mergerCompletion"] {
  if (!/합병등\s*종료\s*보고서/.test(documentText.slice(0, 4_000))) return null;

      const head = documentText.slice(0, 4_000);
      const kind: "merger" | "asset_transfer" = /자\s*산\s*양\s*수\s*도/.test(head) ? "asset_transfer" : "merger";
      const dateOf = (raw: string | undefined): string | null => {
        if (!raw) return null;
        const compact = compactDateValue(raw);
        return compact ? `${compact.slice(0, 4)}-${compact.slice(4, 6)}-${compact.slice(6, 8)}` : null;
      };
      const effectiveDate = kind === "asset_transfer"
        ? dateOf(documentText.match(/(?:주식\s*수령일\s*\/\s*)?거래\s*종료일[\s|:：]*\n?\s*(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/)?.[1]
          ?? documentText.match(/(20\d{2}\s*년\s*\d{1,2}\s*월\s*\d{1,2}\s*일)[^\n]{0,20}양수\s*완료/)?.[1])
        : dateOf(documentText.match(/합병\s*기일[은는이가]?[\s|:：]*\n?\s*(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/)?.[1]);
      const counterparty = kind === "asset_transfer"
        ? (documentText.match(/발행회사[\s|:：]*\n?\s*(주식회사\s*[가-힣A-Za-z]{2,20})/)?.[1]?.trim() ?? null)
        : (documentText.match(/\(주\)\s*([가-힣A-Za-z]{2,20})\s*(?:과|와)의?[^\n]{0,20}합병/)?.[1]?.trim()
          ?? documentText.match(/소멸회사인\s*\(주\)\s*([가-힣A-Za-z]{2,20})/)?.[1]?.trim()
          ?? null);
      const ratioMatch = documentText.match(/합병\s*비율[^\d]{0,10}([\d.]+)\s*[:：]\s*([\d.]+)/);
      const dissentHolders = documentText.match(/반대의사를\s*통지한\s*주주는\s*총\s*([\d,]+)\s*명/)?.[1];
      const dissentShares = documentText.match(/반대의사표시\s*주식수는\s*총\s*([\d,]+)\s*주[^()]{0,40}\([^()]{0,60}?([\d.]+)\s*%\)/);
      const creditorCount = documentText.match(/채권자\s*([\d,]+)\s*건이\s*있었/)?.[1];
      const creditorWithdrawn = /이의\s*제출을\s*철회|이의제출을\s*철회/.test(documentText) ? true : (creditorCount ? false : null);
      const assetShares = documentText.match(/양수\s*주식수[\s\S]{0,120}?([\d,]{3,})\s*주/)?.[1];
      const assetRatio = documentText.match(/의결권\s*지분율\s*([\d.]+)\s*%/)?.[1]
        ?? documentText.match(/([\d.]+)\s*%\)?\s*(?:를\s*)?(?:보유|취득)/)?.[1];
      const assetAmount = (() => {
        const direct = documentText.match(/지급금액\s*\(?\s*원\s*\)?[\s\S]{0,80}?([\d,]{9,})/)?.[1];
        if (direct) return Number(direct.replace(/,/g, ""));
        const withDate = documentText.match(/(?:20\d{2}\s*년\s*\d{1,2}\s*월\s*\d{1,2}\s*일)[\s|]*([\d,]{9,})[\s|]*현금지급/)?.[1];
        return withDate ? Number(withDate.replace(/,/g, "")) : null;
      })();
      const assetPaymentDate = dateOf(documentText.match(/(20\d{2}\s*년\s*\d{1,2}\s*월\s*\d{1,2}\s*일)[\s|]*[\d,]{9,}[\s|]*현금지급/)?.[1]);
      const assetsAfter = (() => {
        const row = documentText.match(/\[\s*자산총계\s*\][\s\S]{0,120}/)?.[0] ?? "";
        const numbers = [...row.matchAll(/([\d,]{9,})/g)].map((match) => Number(match[1].replace(/,/g, "")));
        // 표 열: (존속) 합병 전 | (소멸) 합병 전 | 합병 후 — 세 번째 값이 합병 후 자산총계다.
        if (numbers.length >= 3) return numbers[2]!;
        return numbers.length > 0 ? numbers.at(-1)! : null;
      })();
      if (!effectiveDate && !counterparty && !ratioMatch) return null;
      return {
        kind,
        effectiveDate,
        counterparty,
        ratio: ratioMatch ? `${ratioMatch[1]} : ${ratioMatch[2]}` : null,
        noNewShares: /무증자|합병\s*신주를\s*발행하지\s*않는/.test(documentText) ? true : null,
        dissentHolders: dissentHolders ? Number(dissentHolders.replace(/,/g, "")) : null,
        dissentShares: dissentShares ? Number(dissentShares[1].replace(/,/g, "")) : null,
        dissentRatio: dissentShares ? Number(dissentShares[2]) : null,
        creditorObjections: creditorCount ? Number(creditorCount.replace(/,/g, "")) : null,
        creditorWithdrawn,
        assetShares: assetShares ? Number(assetShares.replace(/,/g, "")) : null,
        assetRatio: assetRatio ? Number(assetRatio) : null,
        assetAmount: Number.isFinite(assetAmount as number) ? assetAmount : null,
        assetPaymentDate,
        assetCompletionDate: kind === "asset_transfer" ? effectiveDate : null,
        assetsAfter,
      };
    }

/** P2-1: 종류주식(전환우선주) 전환 조건 — 원문 표에서 읽는다. */
export function extractPreferredStockTerms(documentText: string, equityStockKind: "RCPS" | null): ExtractedDisclosure["preferredStockTerms"] {
  if (equityStockKind !== "RCPS") return null;

      const ratio = documentText.match(/전환\s*비율\s*\(?\s*%\s*\)?[\s|:：]*([\d.]+)/)?.[1] ?? null;
      const dividendRaw = documentText.match(/이익\s*배당에\s*관한\s*사항[\s|:：]*([^\n]{5,240})/)?.[1]?.trim() ?? null;
      const votingRaw = documentText.match(/의결권에\s*관한\s*사항[\s|:：]*([^\n]{2,80})/)?.[1]?.trim() ?? null;
      const maturityRaw = documentText.match(/존속\s*기간[^0-9]{0,40}(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/)?.[1] ?? null;
      const compact = maturityRaw ? compactDateValue(maturityRaw) : null;
      if (!ratio && !dividendRaw && !votingRaw && !compact) return null;
      return {
        conversionRatio: ratio ? `${ratio}%` : null,
        dividend: dividendRaw ? dividendRaw.slice(0, 160) : null,
        voting: votingRaw && !/^-$/.test(votingRaw) ? votingRaw : null,
        maturity: compact ? `${compact.slice(0, 4)}-${compact.slice(4, 6)}-${compact.slice(6, 8)}` : null,
      };
    }

/**
 * P2-4: 철회사유 전문 — 라벨 위치부터 다음 절(결정(발생)일자·기타 투자판단·관련공시) 전까지.
 * 원문 표기가 라벨 앞 문장에 붙거나 `|` 셀로 갈라져도 1)2)3) 항목을 모두 남긴다.
 */
export function withdrawalReasonFromText(documentText: string): string | null {
  // 2026-12-04 R2 — **라벨과 본문이 같은 줄에 있는 서식**을 공통 규칙으로 읽는다.
  //
  // 모바일어플라이언스 20261027900394 본문: `7) 철회일자 : 2026년 10월 27일 3. 사유 제3자배정
  // 대상자의 유상증자 일정을 재차 조정하였으나 … 철회를 하게 되었습니다.`
  // 종전 규칙(`철회사유`·`취소사유` 라벨)만 찾아 이 문서는 사유가 `원문에서 확인`으로 남았다.
  // 셀 구분자(`|`)를 줄 경계로 바꿔 `N. 사유` 라벨을 표 안에서도 찾는다.
  const text = String(documentText ?? "").replace(/<[^>]+>/g, " ").replace(/\|/g, "\n");
  const labelPatterns = [/(?:철회|취소)\s*사유/, /(?:^|[\s\n])\d+\.\s*사유(?![가-힣])/];
  for (const pattern of labelPatterns) {
    const label = text.match(pattern);
    if (!label || label.index === undefined) continue;
    const from = label.index + label[0].length;
    const tail = text.slice(from, from + 1_500);
    const stop = tail.search(/\n\s*\d+\.\s*(?:결정\(발생\)일자|결정일자|기타\s*투자판단)|기타\s*투자판단|※\s*관련\s*공시/);
    const body = (stop >= 0 ? tail.slice(0, stop) : tail)
      .replace(/\n+/g, " · ")
      .replace(/\s+/g, " ")
      .trim()
      .replace(/^[·\s]+|[·\s]+$/g, "");
    if (!body || body.length < 5) continue;
    return body.slice(0, 1_500);
  }
  return null;
}

export type OtherCorpDisposalPeriod = {
  disposalDate: string | null;
  disposalEndDate: string | null;
  disposalPeriodText: string | null;
};

const DISPOSAL_LABEL_CELL = /^(?:\d+\.)?처분예정(?:일자|일|기간)(?:\(.*\))?$/;

function tableRowsOf(xml: string): string[][] {
  return [...xml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map((row) =>
    [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
      .map((cell) => stripMarkup(cell[1]).replace(/\s+/g, " ").trim()));
}

function validIsoDate(year: number, month: number, day: number): string | null {
  if (month < 1 || month > 12 || day < 1 || day > 31) return null;
  const probe = new Date(Date.UTC(year, month - 1, day));
  if (probe.getUTCFullYear() !== year || probe.getUTCMonth() !== month - 1 || probe.getUTCDate() !== day) {
    return null;
  }
  return `${year}-${String(month).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
}

/**
 * 처분예정 셀 한쪽 날짜 토큰 파싱.
 *  - 전연도(`2026-12-23`·`2026년 12월 23일`·`2026.12.23`)는 그대로.
 *  - 연도 생략(`12월 23일`)은 기준 연도(시작이면 이사회결의일 연도,
 *    종료이면 시작 연도 — 종료월<시작월이면 +1)를 쓴다.
 *  - 일만(`31일`, 종료 전용)은 시작 연·월을 쓰고, 시작일보다 작으면 다음 달로 넘긴다.
 * 기준이 없으면 null — 추측 보정 금지.
 */
function parseDisposalDateToken(
  token: string,
  context: { fallbackYear: number | null; start: string | null },
): string | null {
  const text = token.trim().replace(/[()]/g, " ").replace(/\s+/g, " ").trim();
  const full = parseDateCell(text);
  if (full) return full;
  const monthDay = text.match(/^(\d{1,2})\s*월\s*(\d{1,2})\s*일?$/)
    ?? text.match(/^(\d{1,2})[-./](\d{1,2})$/);
  if (monthDay) {
    const month = Number(monthDay[1]);
    const day = Number(monthDay[2]);
    let year = context.fallbackYear;
    if (year === null) return null;
    if (context.start && month < Number(context.start.slice(5, 7))) year += 1;
    return validIsoDate(year, month, day);
  }
  const dayOnly = text.match(/^(\d{1,2})\s*일$/);
  if (dayOnly && context.start) {
    let year = Number(context.start.slice(0, 4));
    let month = Number(context.start.slice(5, 7));
    const day = Number(dayOnly[1]);
    if (day < Number(context.start.slice(8, 10))) {
      month += 1;
      if (month > 12) {
        month = 1;
        year += 1;
      }
    }
    return validIsoDate(year, month, day);
  }
  return null;
}

/**
 * E3 D-013 — 타법인주식및출자증권처분결정의 처분예정일/기간 3필드.
 *
 * 실측(2026-12-13) 타법인 6행은 전부 단일일(`5. 처분예정일자`)이고
 * 기간형 실물은 0건이다. 기간 파싱은 미래 서식 변형·무누락 방어다.
 * 자기주식 처분은 `treasuryShare.periodStart/End`가 정본이라 여기서
 * 복제하지 않고, 자산양수도 종료보고서(실제 완료일)와도 분리한다.
 *
 * 게이트를 통과하지 못하면 null(서식 아님 — 저장값 유지), 통과하면
 * 값이 없어도 3필드 객체를 돌려준다(미기재·파싱 실패도 원문 보존).
 * 다른 날짜(납입일·결의일·공시일)로 빈 칸을 채우지 않는다.
 */
export function extractOtherCorpDisposalPeriod(
  mainDoc: string,
  documentText: string,
  correctionTableItems: ReadonlyArray<{ field: string; after: unknown }> = [],
): OtherCorpDisposalPeriod | null {
  const compactHead = documentText.slice(0, 2_000).replace(/\s+/g, "");
  const compactAll = documentText.replace(/\s+/g, "");
  const rows = tableRowsOf(mainDoc);
  const hasDisposalLabelRow = rows.some((cells) =>
    cells.some((cell) => DISPOSAL_LABEL_CELL.test(cell.replace(/\s+/g, ""))));
  const isOtherCorpForm = compactHead.includes("타법인주식및출자증권처분결정");
  const labelGate = hasDisposalLabelRow && compactAll.includes("처분내역");
  if (!isOtherCorpForm && !labelGate) return null;
  if (!isOtherCorpForm) {
    // 자기주식 처분·자산양수도 종료보고서는 라벨이 겹쳐도 이 서식이 아니다.
    if (/자기주식처분|자사주처분/.test(compactHead)) return null;
    if (/자산양수도/.test(compactHead) && /종료보고서/.test(compactHead)) return null;
  }

  // 값 출처 ① correctionItems after(마지막 항목) — 정정 후 값이 정본이다.
  let raw: string | null = null;
  for (const item of correctionTableItems) {
    if (!/처분예정(?:일자|일|기간)/.test(String(item.field ?? "").replace(/\s+/g, ""))) continue;
    if (typeof item.after === "string" && item.after.trim()) raw = item.after.trim();
  }
  // 값 출처 ② 본문 표 라벨 행의 오른쪽 셀. 각주 문장 속 인용은 표 행이
  // 아니므로 집지 않는다(라벨 셀 전체 일치만 인정).
  if (raw === null) {
    const candidates: string[][] = [];
    for (const cells of rows) {
      const labelIndex = cells.findIndex((cell) => DISPOSAL_LABEL_CELL.test(cell.replace(/\s+/g, "")));
      if (labelIndex < 0) continue;
      candidates.push(cells.slice(labelIndex + 1));
    }
    // 본문 행(라벨|값)을 정정사항 행(항목|사유|전|후)보다 먼저 본다.
    const bodyRow = candidates.find((values) => values.length === 1);
    if (bodyRow) {
      raw = bodyRow[0]?.trim() || null;
    } else if (candidates.length > 0) {
      const values = candidates[0]!.filter((value) => value.trim());
      raw = values.at(-1)?.trim() || null;
    }
  }
  if (raw === null || raw === "") {
    return { disposalDate: null, disposalEndDate: null, disposalPeriodText: null };
  }
  const periodText = raw.replace(/\s+/g, " ").trim();
  if (periodText === "-") {
    return { disposalDate: null, disposalEndDate: null, disposalPeriodText: "-" };
  }

  // 시작 연도 생략 보정 기준 — 이사회결의일 연도만 쓴다(공시일 대체 금지).
  const boardDate = (() => {
    for (const cells of rows) {
      const labelIndex = cells.findIndex((cell) => /이사회결의일/.test(cell.replace(/\s+/g, "")));
      if (labelIndex < 0) continue;
      const parsed = parseDateCell(cells[labelIndex + 1] ?? null);
      if (parsed) return parsed;
    }
    const match = documentText.match(/이사회\s*결의일[^0-9]{0,20}(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/);
    return parseDateCell(match?.[1] ?? null);
  })();
  const boardYear = boardDate ? Number(boardDate.slice(0, 4)) : null;

  const periodMatch = periodText.match(/^(.+?)부터\s*(.+?)까지\.?$/)
    ?? periodText.match(/^(.+?)\s*[~∼～]\s*(.+)$/);
  if (!periodMatch) {
    // 표지 없이 날짜가 둘 이상이면 어느 쪽이 처분일인지 단정하지 않는다.
    const fullDates = periodText.match(/20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2}/g) ?? [];
    const single = fullDates.length > 1
      ? null
      : parseDisposalDateToken(periodText, { fallbackYear: boardYear, start: null });
    return { disposalDate: single, disposalEndDate: null, disposalPeriodText: periodText };
  }

  const start = parseDisposalDateToken(periodMatch[1]!, { fallbackYear: boardYear, start: null });
  const end = parseDisposalDateToken(periodMatch[2]!, {
    fallbackYear: start ? Number(start.slice(0, 4)) : boardYear,
    start,
  });
  // 불변식: 종료가 시작보다 앞이면 날짜 둘 다 비우고 원문만 남긴다(확인 필요).
  if (start && end && end < start) {
    return { disposalDate: null, disposalEndDate: null, disposalPeriodText: periodText };
  }
  // 부분 파싱은 읽힌 쪽만 남긴다 — 표시층이 단일일로 단정하지 않는다.
  return { disposalDate: start, disposalEndDate: end, disposalPeriodText: periodText };
}

export function extractTreasuryShare(
  mainDoc: string,
  documentText: string,
  title: string,
  bodyDocument: string = mainDoc,
): NonNullable<ExtractedDisclosure["treasuryShare"]> | null {
  const compactTitle = (title ?? "").replace(/\s+/g, "");
  // 자기사채(전환사채·신주인수권부사채·교환사채) 취득·매도는 별도 서식이다.
  // 단, 문서 머리글에서 읽은 제목은 `(2026.12.03)` 뒤 문단 전체를 물어 오는 경우가 있어
  // (대창 20261203000165 → 교환사채 각주가 제목이 됐다) **서식명을 찾은 경우에만** 제목을 신뢰한다.
  const formName = documentText.slice(0, 2_000).match(/자기주식\s*(?:취득|처분)\s*(?:신탁계약\s*(?:체결|해지)\s*)?(?:결정|결과\s*보고서|보고서)/)?.[0] ?? null;
  if (!formName && (/사채/.test(compactTitle) || compactTitle.length > 60)) return null;
  if (!formName && !/자기주식|자사주/.test(compactTitle) && !/자기주식|자사주/.test(documentText.slice(0, 2_000))) return null;
  // 서식명(또는 공시 제목)만으로 취득/처분·결정/결과·신탁을 가른다.
  // 본문 앞부분을 섞으면 `자기주식 처분`이 각주에 한 번 나오는 취득결정이 처분으로 뒤집힌다.
  const label = (formName ?? compactTitle).replace(/\s+/g, "");
  const action = /처분/.test(label)
    ? "dispose" as const
    : /취득|신탁/.test(label)
      ? "acquire" as const
      : null;
  if (!action) return null;
  // P1-3(2026-12-03): 신탁계약 **해지** 결정은 체결 결정과 다른 서식이다.
  // 종전에는 해지도 `decision + trustContract`로 분류돼 '신탁계약 체결'로 그리고 해지 내용을 전부 빠뜨렸다
  // (SNT에너지 20261202000353·월덱스 20261202000096).
  const trustTermination = /신탁\s*계약/.test(label) && /해지/.test(label);
  const stage = trustTermination
    ? "termination" as const
    : /결과\s*보고서|결과보고|처분결과|취득결과/.test(label)
      ? "result" as const
      : "decision" as const;
  const trustContract = /신탁\s*계약/.test(label);

  const rows: string[][] = [...bodyDocument.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map((row) =>
    [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
      .map((cell) => stripMarkup(cell[1]).replace(/[\r\n\t]+/g, " ").replace(/\s+/g, " ").trim()));
  // 행이 속한 표 id — 정정사항 표 스캔이 본문 표까지 넘어가지 않게 하는 경계다.
  // 개수가 행 수와 어긋나면(깨진 마크업) 경계 판정을 쓰지 않는다.
  const rowTableId: number[] = (() => {
    const ids: number[] = [];
    const stack: number[] = [];
    let nextId = 0;
    for (const tag of bodyDocument.matchAll(/<(\/?)(TABLE|TR)\b[^>]*>/gi)) {
      if (tag[2]!.toUpperCase() === "TABLE") {
        if (tag[1]) stack.pop();
        else stack.push(++nextId);
      } else if (!tag[1]) {
        ids.push(stack.at(-1) ?? 0);
      }
    }
    return ids.length === rows.length ? ids : [];
  })();
  const isNumberCell = (cell: string) => /^[-+]?\s*[\d,]{2,}(?:\.\d+)?\s*(?:주|원|%)?$/.test(cell.trim());
  const numericCells = (cells: readonly string[]) => cells
    .map((cell) => strictNumericCell(cell))
    .filter((value): value is number => value !== null && value > 0);
  const actionLabel = action === "acquire" ? "취득" : "처분";
  /** 라벨이 든 행의 오른쪽 첫 숫자. 라벨이 그 행에 없으면 null. */
  const rowNumber = (labelPattern: RegExp): number | null => {
    for (const cells of rows) {
      const index = cells.findIndex((cell) => labelPattern.test(cell));
      if (index < 0) continue;
      for (let i = index + 1; i < cells.length; i += 1) {
        if (!isNumberCell(cells[i])) continue;
        const value = strictNumericCell(cells[i]);
        if (value !== null && value > 0) return value;
      }
    }
    return null;
  };
  /** 라벨 행(또는 바로 다음 행)의 값 텍스트 — 목적·방법처럼 문장인 칸. */
  const rowText = (labelPattern: RegExp): string | null => {
    for (const [index, cells] of rows.entries()) {
      const labelIndex = cells.findIndex((cell) => labelPattern.test(cell));
      if (labelIndex < 0) continue;
      const sameRow = cells.slice(labelIndex + 1).find((cell) => cell && cell !== "-" && !labelPattern.test(cell));
      if (sameRow) return sameRow;
      // 라벨만 있는 행은 값이 다음 행에 있다(ROWSPAN 서식).
      const next = rows[index + 1]?.[0] ?? "";
      if (next && !/^\d+\.\s/.test(next) && next !== "-" && !/^[가-힣]\s*차$/.test(next)) return next;
    }
    return null;
  };
  /**
   * 기간(시작일·종료일) — 원문 평문에서 라벨 뒤 첫 두 날짜를 읽는다.
   * 공개 뷰어 HTML은 라벨(`나. 취득기간 :`)을 표 밖 `<P>`로 두고 날짜만 표 행에 두기도 해,
   * 행 기준으로 찾으면 다음 표의 첫 데이터 날짜를 종료일로 집는다(한화: 11/13~11/30 → 11/16).
   */
  const dateToIso = (raw: string) => {
    const compact = compactDateValue(raw);
    return compact ? `${compact.slice(0, 4)}-${compact.slice(4, 6)}-${compact.slice(6, 8)}` : null;
  };
  const fullDates = (text: string) => [...text.matchAll(/(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/g)]
    .map((found) => dateToIso(found[1]!))
    .filter((value): value is string => Boolean(value));
  /** 연도 생략 종료일(`31일까지`·`1월 15일까지`) — 시작 연·월 기준, end<start면 다음 달/해. */
  const omittedEnd = (text: string, start: string): string | null => {
    // N-2: 시작 날짜 매치 이후에서만 탐색한다.
    const startAt = text.search(/20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2}/);
    const scope = startAt >= 0 ? text.slice(startAt).replace(/^20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2}\s*일?/, "") : text;
    const m = scope.match(/(?:(\d{1,2})\s*월\s*)?(\d{1,2})\s*일\s*까지/);
    if (!m) return null;
    let year = Number(start.slice(0, 4));
    let month = m[1] ? Number(m[1]) : Number(start.slice(5, 7));
    const day = Number(m[2]);
    const iso = () => `${year}-${String(month).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
    if (iso() < start) {
      if (m[1]) year += 1;
      else { month += 1; if (month > 12) { month = 1; year += 1; } }
    }
    // C-2: 2월 30일·11월 90일 같은 무효 날짜는 만들지 않는다.
    return validIsoDate(year, month, day);
  };
  const rowPeriod = (labelPattern: RegExp): { start: string | null; end: string | null } => {
    const global = new RegExp(labelPattern.source, "g");
    let first: { start: string | null; end: string | null } | null = null;
    let lastFull: { start: string | null; end: string | null } | null = null;
    // N-1: 마지막 매치 우선은 정정사항 헤더가 있을 때만. 비정정 공시는 첫 매치 유지.
    const hasCorrectionHeader = rows.some((cells) => {
      const compact = cells.map((cell) => cell.replace(/\s+/g, ""));
      return compact.some((cell) => /^(?:정정|변경)?전$|정정전|변경전/.test(cell))
        && compact.some((cell) => /^(?:정정|변경)?후$|정정후|변경후/.test(cell));
    });
    for (const match of documentText.matchAll(global)) {
      const tail = documentText.slice(match.index ?? 0, (match.index ?? 0) + 260);
      // 라벨이 문장 속에 섞인 경우(`상기 취득기간은 …`, `취득기간 중 주가 변동에 따라 …`,
      // `상기 '4. 처분예정기간'은 …`)는 기간 행이 아니다 — 꼬리의 다른 표 날짜·작성일을 집는다
      // (한국알콜 20261209000538: 각주 라벨 → 취득내용 표 일자·작성일 오선택).
      // 따옴표로 감싼 인용 라벨도 문장이므로 벗겨서 판정한다.
      const afterLabel = documentText
        .slice((match.index ?? 0) + match[0].length)
        .replace(/^[\s|'"‘’“”]+/, "");
      if (/^[가-힣]/.test(afterLabel) && !/^(?:시작|종료|부터|까지)/.test(afterLabel)) continue;
      const dates = fullDates(tail);
      let candidate: { start: string | null; end: string | null } | null = null;
      if (dates.length >= 2) candidate = { start: dates[0]!, end: dates[1]! };
      else if (dates.length === 1) candidate = { start: dates[0]!, end: omittedEnd(tail, dates[0]!) };
      if (!candidate) continue;
      if (!hasCorrectionHeader) return candidate;
      // 정정본은 정정사항 표가 본문보다 앞 — 마지막(본문) 후보를 본문 값으로 쓴다.
      // 단 기간은 시작·종료 두 날짜가 한 쌍인 경우가 정상이므로 **두 날짜짜리 후보를 우선**한다.
      // 각주 문장(`취득기간 중 주가 변동에 따라…`)의 라벨을 기간 행으로 오인해, 그 꼬리에 있는
      // 보고서 작성일을 시작일로 집던 회귀(한국알콜 20261209000538: 11-02~12-07 → 12-09)를 막는다.
      if (dates.length >= 2) lastFull = candidate;
      if (!first) first = candidate;
    }
    return lastFull ?? first ?? { start: null, end: null };
  };
  /**
   * D-013: 정정사항 표 after 셀 경계 파싱. 날짜 2개면 전체 교체, 1개면 종료일만 교체.
   * 정정 표에 기간 행이 없으면 null(본문 폴백).
   */
  const correctedPeriod = (labelPattern: RegExp, body: { start: string | null; end: string | null }) => {
    let inTable = false;
    let afterIndex = -1;
    let tableId = -1;
    for (const [rowIndex, cells] of rows.entries()) {
      const compactCells = cells.map((cell) => cell.replace(/\s+/g, ""));
      const before = compactCells.findIndex((cell) => /^(?:정정|변경)?전$|정정전|변경전/.test(cell));
      const after = compactCells.findIndex((cell) => /^(?:정정|변경)?후$|정정후|변경후/.test(cell));
      if (before >= 0 && after >= 0) { inTable = true; afterIndex = after; tableId = rowTableId[rowIndex] ?? -1; continue; }
      if (!inTable) continue;
      // 정정사항 표 경계 밖(본문 표)은 스캔하지 않는다 — 기간 행 없는 정정 표에서
      // 본문 시작일 행을 "정정 후 날짜 1개"로 오인해 종료일이 붕괴하던 회귀 차단.
      if (tableId >= 0 && (rowTableId[rowIndex] ?? -1) !== tableId) break;
      // 표 경계를 못 가르는 마크업에서도 본문 기간 행(라벨|시작일|날짜)은 정정 행이 아니다.
      if (/^(?:시작일|종료일)$/.test(compactCells[1] ?? "")) continue;
      if (!cells.some((cell) => labelPattern.test(cell))) continue;
      const afterCell = cells[afterIndex] ?? cells.at(-1) ?? "";
      const dates = fullDates(afterCell);
      if (dates.length >= 2) return { start: dates[0]!, end: dates[1]! };
      // C-1: 단일 날짜는 라벨이 시작/종료를 말할 때만 그쪽만 교체. 둘 다 없으면 본문 폴백.
      const labelCell = cells.find((cell) => labelPattern.test(cell)) ?? "";
      const startOnly = /시작/.test(labelCell) && !/종료/.test(labelCell);
      const endOnly = /종료/.test(labelCell) && !/시작/.test(labelCell);
      if (dates.length === 1) {
        if (startOnly) return { start: dates[0]!, end: body.end };
        if (endOnly) return { start: body.start, end: dates[0]! };
        return null;
      }
      if (body.start && !startOnly) {
        const end = omittedEnd(afterCell, body.start);
        if (end) return { start: body.start, end };
      }
      return null;
    }
    return null;
  };

  // 결과보고서 — `3. 취득내용`/`3. 처분내용` 표의 계 행.
  // 주문수량(360,550)과 취득수량(360,305)이 나란히 있고, 정정본은 정정 전·후 표가 모두 실린다.
  // 숫자만으로 읽되 `금액 = 수량 × 단가`가 성립하는 조합을 골라 열 밀림에 흔들리지 않게 한다.
  const resultTotals = (() => {
    if (stage !== "result") return null;
    let picked: { shares: number; amount: number; averagePrice: number | null; orderQuantity: number | null } | null = null;
    let inContentTable = false;
    for (const cells of rows) {
      const joined = cells.join(" ");
      // `3. 취득내용`/`3. 처분내용` 표의 머리글 — 이 표의 `계` 행만 실적으로 읽는다.
      // (5. 보유상황 표에도 `계` 행이 있어, 문서 전체에서 찾으면 50,020백만원·1,255,598주를 집는다.)
      // 각주 문단이 `1주당 취득가액`·`수량`을 함께 담고 있어 머리글 행의 모양(일자·종류·짧은 칸)도 본다.
      if (/(?:취득|처분)가액\s*총\s*액/.test(joined)
        && (/(?:1\s*)?주당|수\s*량/.test(joined))
        && cells.length <= 10
        && cells.some((cell) => /^(?:일\s*자|종\s*류|수\s*량)$/.test(cell))) {
        inContentTable = true;
        continue;
      }
      if (!inContentTable) continue;
      if (!/^계$/.test((cells[0] ?? "").replace(/\s+/g, ""))) continue;
      const numbers = numericCells(cells);
      if (numbers.length < 3) continue;
      const amountIndex = numbers.reduce((best, value, index) => (value > numbers[best]! ? index : best), 0);
      const amount = numbers[amountIndex]!;
      if (amount < 1_000_000) continue;
      // 계 행의 열 순서: … 주문수량 | 취득수량 | 1주당가액 | 가액총액.
      // (주문수량과 취득수량은 다를 수 있고 — 한화 360,550 vs 360,305 — 두 수의 곱이 같아
      //  값만으로는 순서를 알 수 없다. 금액 바로 앞이 단가, 그 앞이 취득수량이다.)
      const price = amountIndex >= 1 ? numbers[amountIndex - 1]! : null;
      const shares = amountIndex >= 2 ? numbers[amountIndex - 2]! : null;
      const orderQuantity = amountIndex >= 3 ? numbers[amountIndex - 3]! : null;
      const consistent = price !== null && shares !== null && price > 0 && shares > 0
        && Math.abs(shares * price - amount) / amount <= 0.005;
      picked = consistent
        ? { shares: shares!, amount, averagePrice: price, orderQuantity: orderQuantity !== null && orderQuantity >= shares! ? orderQuantity : null }
        : {
          shares: numbers.filter((value) => value < amount && value < 100_000_000).sort((a, b) => b - a)[0] ?? numbers[0]!,
          amount,
          averagePrice: null,
          orderQuantity: null,
        };
      // 한 표에는 계 행이 하나다. 정정본은 정정 전·후 표를 모두 실으므로 **마지막(정정 후)** 값이 남는다.
      inContentTable = false;
    }
    return picked;
  })();

  const sharesLabel = action === "acquire" ? /취득\s*예정\s*주식/ : /처분\s*예정\s*주식/;
  const amountLabel = action === "acquire" ? /취득\s*예정\s*금액/ : /처분\s*예정\s*금액/;
  /**
   * 기재정정본의 정정사항 표에서 **정정 후** 값을 읽는다.
   * 사유 칸이 ROWSPAN으로 생략된 행(농심 20261203000030 `3.처분예정금액`)은 칸 수가 모자라
   * 열 위치로 값을 찾을 수 없다 — 그 행의 **마지막 숫자**가 정정 후 값이다.
   */
  const correctedNumber = (labelPattern: RegExp): number | null => {
    let inTable = false;
    for (const cells of rows) {
      const compactCells = cells.map((cell) => cell.replace(/\s+/g, ""));
      const before = compactCells.findIndex((cell) => /^(?:정정|변경)?전$|정정전|변경전/.test(cell));
      const after = compactCells.findIndex((cell) => /^(?:정정|변경)?후$|정정후|변경후/.test(cell));
      if (before >= 0 && after >= 0) {
        inTable = true;
        continue;
      }
      if (!inTable) continue;
      if (!cells.some((cell) => labelPattern.test(cell))) continue;
      const numbers = numericCells(cells);
      if (numbers.length === 0) return null;
      return numbers.at(-1) ?? null;
    }
    return null;
  };
  const shares = resultTotals?.shares
    ?? correctedNumber(sharesLabel)
    ?? numericAfterCorrectionColumn(bodyDocument, sharesLabel)
    ?? rowNumber(sharesLabel);
  const amount = resultTotals?.amount
    ?? correctedNumber(amountLabel)
    ?? numericAfterCorrectionColumn(bodyDocument, amountLabel)
    ?? rowNumber(amountLabel);
  const plannedAmount = stage === "result"
    ? rowNumber(action === "acquire" ? /취득\s*예정\s*금액/ : /처분\s*예정\s*금액/)
    : null;
  // 결정문의 `예정금액 ÷ 예정주식수`는 원문에 없는 계산값이라 평균단가로 쓰지 않는다.
  // (평균단가는 결과보고서의 `1주당취득가액`만 신뢰한다.)
  const averagePrice = resultTotals?.averagePrice ?? null;
  const periodLabel = new RegExp(`(?:${actionLabel})\\s*(?:예정|예상)?\\s*기간`);
  const periodBody = rowPeriod(periodLabel);
  const periodRaw = correctedPeriod(periodLabel, periodBody) ?? periodBody;
  // N-3: 종료<시작 역전이면 종료일을 버린다(오염 전파 차단).
  const period = periodRaw.start && periodRaw.end && periodRaw.end < periodRaw.start
    ? { start: periodRaw.start, end: null } : periodRaw;
  const purpose = rowText(new RegExp(`(?:${actionLabel})\\s*목적`)) ?? (trustContract ? rowText(/계약\s*목적/) : null);
  const pricePerShare = rowNumber(action === "acquire" ? /취득하고자\s*하는\s*주식의\s*가격/ : /처분\s*대상\s*주식가격/);
  const contractAmount = trustContract ? rowNumber(/계약\s*금액/) : null;
  const contractLabel = trustTermination ? /해지\s*전\s*계약\s*기간/ : /계약\s*기간/;
  const contractBody = trustContract ? rowPeriod(contractLabel) : { start: null, end: null };
  const contractRaw = trustContract ? (correctedPeriod(contractLabel, contractBody) ?? contractBody) : contractBody;
  const contractPeriod = contractRaw.start && contractRaw.end && contractRaw.end < contractRaw.start
    ? { start: contractRaw.start, end: null } : contractRaw;
  const trustee = trustContract
    ? (rowText(/계약\s*체결\s*기관/) ?? rowText(/해지\s*기관/) ?? rowText(/위탁\s*투자\s*중개업자/))
    : null;
  /** 신탁계약 해지(P1-3) — 해지사유·해지예정일·반환(취득 완료) 주식수·해지 전 보유. */
  const terminationReason = trustTermination
    ? (rowText(/해지\s*(?:목적|사유)/) ?? null)
    : null;
  const terminationDate = trustTermination
    ? (() => {
      const raw = rowText(/해지\s*(?:예정)?\s*일(?:자)?/)
        ?? documentText.match(/해지\s*(?:예정)?\s*일(?:자)?[\s|:：]*(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/)?.[1]
        ?? null;
      if (!raw) return null;
      const compact = compactDateValue(raw);
      return compact ? `${compact.slice(0, 4)}-${compact.slice(4, 6)}-${compact.slice(6, 8)}` : null;
    })()
    : null;
  const acquiredShares = trustTermination
    ? (rowNumber(/해지\s*예정\s*주식/) ?? rowNumber(/취득\s*완료\s*(?:주식|주식수)/))
    : null;
  const preHolding = trustTermination
    ? (() => {
      const sharesValue = rowNumber(/해지\s*전\s*자기주식\s*보유현황/);
      const ratioMatch = documentText.match(/해지\s*전\s*자기주식\s*보유현황[\s\S]{0,500}?비율\s*\(%?\)?[\s|:：]*([\d.]+)/);
      return {
        shares: sharesValue,
        ratio: ratioMatch ? Number(ratioMatch[1]) : null,
      };
    })()
    : { shares: null, ratio: null };
  const method = trustContract
    ? "신탁계약에 의한 취득"
    : action === "dispose"
      ? (() => {
        // `6. 처분방법`은 하위 선택지(주주균등처분/시간외대량매매/장외처분/기타)를 나열하고
        // 실제 수량이 적힌 항목만 유효하다. 첫 칸의 라벨(주주균등처분)이 아니라 **값이 있는 항목**이다.
        // 정정사항 표의 `6.처분방법-기타(주)` 행이 먼저 걸리지 않도록 본문의 `6. 처분방법` 머리 행을 찾는다.
        const startIndex = rows.findIndex((cells) => cells.some((cell) => /^\s*\d*\.?\s*처분\s*방법\s*$/.test(cell)));
        if (startIndex < 0) return rowText(/처분\s*방법/);
        for (let i = startIndex; i < rows.length && i <= startIndex + 8; i += 1) {
          const cells = rows[i]!;
          const labelIndex = cells.findIndex((cell) => /(?:주주균등처분|시간외대량매매|장외처분|기\s*타)\s*\(?\s*주\s*\)?/.test(cell));
          if (labelIndex < 0) continue;
          const numbers = numericCells(cells.slice(labelIndex + 1));
          if (numbers.length === 0 || !(numbers[0]! > 0)) continue;
          return cells[labelIndex]!.replace(/\s*\(?\s*주\s*\)?\s*$/, "").replace(/\s+/g, "").trim();
        }
        return null;
      })()
    : (() => {
      const raw = rowText(new RegExp(`(?:${actionLabel})\\s*방법`));
      if (!raw) return null;
      // `취득방법` 표의 머리글(취득방법 | 주식의 종류 …)이 값으로 새어 들어오는 서식을 막는다(P4-1).
      if (/^(?:주식의\s*종류|기초수량|변동\s*수량|기말수량|비고|수량|금액|비율)$/.test(raw)) return null;
      if (/(?:주식의\s*종류|기초수량|변동\s*수량|기말수량)/.test(raw)) return null;
      return raw;
    })();
  const counterparty = action === "dispose"
    ? (() => {
      const raw = rowText(/처분\s*상대방/);
      return raw && raw.replace(/\s+/g, "") !== "-" ? raw : null;
    })()
    : null;
  /**
   * 결과/결정문의 `취득(처분) 후 보유상황` — 정정본은 **마지막**(정정 후·본문 결과) 표를 쓴다.
   * 라벨이 표 밖 문단으로 오는 서식이 있어 평문에서 찾는다(한화: `5. 취득후 자기주식등의 보유상황`).
   */
  const postHolding = (() => {
    const labelPattern = new RegExp(`${actionLabel}\\s*(?:후|전)\\s*자기주식등?의?\\s*보유상황`, "g");
    let last: { postShares: number | null; postRatio: number | null; postAmount: number | null } | null = null;
    for (const match of documentText.matchAll(labelPattern)) {
      const startAt = (match.index ?? 0) + match[0].length;
      const section = documentText.slice(startAt, startAt + 900);
      const row = section.match(/보통주식[\s|]*([\d,]{3,})[\s|]*([\d.]+)[\s|]*([\d,]{1,})/);
      if (!row) continue;
      const unitFactor = /백만\s*원/.test(section.slice(0, 200)) ? 1_000_000 : /천\s*원/.test(section.slice(0, 200)) ? 1_000 : 1;
      last = {
        postShares: Number(row[1]!.replace(/,/g, "")),
        postRatio: Number(row[2]),
        // CP-16(2026-12-09): 단위 곱셈 직후 상한(100조) 가드 — 표에 원 단위 값이 섮인 문서에서
        // 1e6배 오독이 그대로 저장되지 않게 한다. 상한을 넘으면 값을 버린다(빈 칸이 틀린 값보다 낫다).
        postAmount: guardScaledAmount(Number(row[3]!.replace(/,/g, "")), unitFactor, null).amount,
      };
    }
    return last;
  })();

  const effectiveDate = period.end;
  const decisionDate = rowText(/(?:취득|처분)\s*결정일/);
  const normalizedDecisionDate = decisionDate ? compactDateValue(decisionDate) : null;

  if (shares === null && amount === null && contractAmount === null && period.start === null) return null;
  return {
    action,
    stage,
    method,
    trustContract,
    trustee,
    shares,
    amount: amount ?? contractAmount,
    averagePrice,
    plannedAmount,
    pricePerShare,
    periodStart: period.start,
    periodEnd: period.end,
    purpose,
    postShares: postHolding?.postShares ?? null,
    postRatio: postHolding?.postRatio ?? null,
    postAmount: postHolding?.postAmount ?? null,
    contractAmount,
    contractStart: contractPeriod.start,
    contractEnd: contractPeriod.end,
    counterparty,
    effectiveDate: effectiveDate
      ?? (normalizedDecisionDate
        ? `${normalizedDecisionDate.slice(0, 4)}-${normalizedDecisionDate.slice(4, 6)}-${normalizedDecisionDate.slice(6, 8)}`
        : null),
    terminationReason,
    terminationDate,
    acquiredShares,
    preHoldingShares: preHolding.shares,
    preHoldingRatio: preHolding.ratio,
  };
}

/**
 * 자기사채 매도·만기 전 취득 서식 판정 (2026-11-30).
 *
 * 두 서식 모두 `사채의 권면(전자등록) 총액`(= 발행 당시 사채 전체 권면)을 담고 있고,
 * 매도는 `매도 대상 사채의 권면금액`·`매도금액`, 취득은 `취득 대상 사채의 권면금액`·
 * `취득 후 사채의 권면 잔액`을 따로 적는다. 새 발행이 아니므로 조달금액·신주 계산의
 * 근거가 될 수 없다 — 서식 판정을 한 곳에 두고 금액 해석이 이 함수 하나를 본다.
 */
export function treasuryBondDealDocumentKind(documentText: string): "sale" | "acquisition" | null {  const compact = (documentText ?? "").replace(/\s+/g, "");
  if (!compact) return null;
  // 증권신고서는 발행 신고서다 — 투자위험요소가 다른 공시의 사채 매도·취득을 인용해도 매도·취득
  // 서식이 아니다(상지건설 20250425000485: 위험요소 (주1)의 제20회 CB 매도 계약 문단 때문에
  // 조달금액 91,400,000,000이 null이 됐다).
  if (/증권신고서/.test(compact.slice(0, 3_000))) return null;
  /**
   * 서식 판정은 문서 머리(제목·표지)만 본다.
   * 예전에는 문서 전체에서 `자기사채취득결정`·`자기전환사채매도`를 찾았다. 그래서 말미
   * `※ 관련공시` 목록에 그 제목이 있는 **발행결정** 공시까지 취득·매도 서식으로 오판했고,
   * `bondDealKind !== null`이 조달금액을 통째로 null로 비웠다(성호전자 20260413003081 300억,
   * 모아데이타 20260227008678 20억, 한울소재과학 20261019000213 300억).
   */
  const head = compact.slice(0, 2_500);
  if (/발행결정|발행\s*결정/.test(head) && !/만기전\s*취득결정|매도결정|매수결정/.test(head)) return null;
  if (/자기(?:전환|신주인수권부|교환)?사채매도결정|자기전환사채매도/.test(head)) return "sale";
  if (/매도대상사채의권면/.test(compact) && /매도금액/.test(compact)) return "sale";
  if (/자기(?:전환|신주인수권부|교환)?사채만기전취득결정|자기사채취득결정|전환사채\(해외전환사채포함\)발행후만기전사채취득/.test(head)) return "acquisition";
  if (/취득대상사채의권면/.test(compact) && /취득금액/.test(compact)) return "acquisition";
  return null;
}

/** 매도청구권 한도 후보에서 빼야 하는 문맥 — 조기상환·매수대금 표의 **상환가액 비율**이다. */
const CALL_LIMIT_EXCLUDE_CONTEXT = /조기\s*상환|상환\s*(?:가액|금액|이율|율)|매수\s*대금|할증/;

/**
 * 매도청구권(콜옵션) **한도 비율**만 꼴라낸다 (2026-11-30).
 *
 * 같은 문서에 두 종류의 비율이 있다.
 *   - 한도: `본 사채의 원금 기준 50%를 초과하지 않는 범위`, `발행 당시 인수금액의 30%를 초과하여 행사할 수 없다`
 *   - 상환가액 비율: `전자등록총액의 104.0909%`(이자·할증이 붙은 상환금액), `매수대금 105.1327%`
 * 종전에는 둘을 구분하지 않고 문서 전체에서 첫 비율을 집어, 아이엘 매도·발행 공시의 한도 50%가
 * 상환가액 104.0909%로 둔갑했다. 한도는 100%를 넘을 수 없고, 조기상환·매수대금 문맥의 비율은 버린다.
 */
export function matchCallOptionLimitRate(text: string): string | null {
  if (!text) return null;
  const patterns = [
    // 1) 'X%를 초과하지 않는' · 'X%를 초과하여 행사할 수 없다' — 한도 문장이 가장 분명하다.
    /(\d+(?:\.\d+)?)\s*%\s*(?:를|을)?\s*초과(?:하지\s*않|하여[\s\S]{0,80}?수\s*없|할\s*수\s*없)/,
    // 2) '권면총액의 X%' · '발행 당시 인수금액의 X%' · '원금의 X%'
    // v2.2.1(J4/M04): 인수인 표의 인수대가(`인수금액의 0.30%`)·배정비율은 콜옵션 한도율 자격이 없다 —
    // 옵션 계약 역할이 명시된 표현(발행 당시 인수금액의 · 권면총액의 · 본 사채 원금 기준 …)만 인정한다.
    /(?:발행\s*당시\s*(?:본\s*사채\s*)?인수금액의|최대\s*권면총액의|권면총액의|사채\s*발행\s*(?:가액|총액)의|전자등록\s*총액의|본\s*사채\s*(?:원금|총액)(?:인)?\s*[^:\d]{0,12}?기준|원금의)[^:\d]{0,40}?(\d+(?:\.\d+)?)\s*%/,
    // 3) 'X% 이내' · '한도 X%'
    /(\d+(?:\.\d+)?)\s*%\s*(?:이내|한도)/i,
    // 4) 'Call Option 30%' · '콜옵션 30%'
    /(?:Call\s*Option|콜옵션)[^.\d]{0,20}?(\d+(?:\.\d+)?)\s*%/i,
  ];
  for (const [index, pattern] of patterns.entries()) {
    const global = new RegExp(pattern.source, pattern.flags.includes("g") ? pattern.flags : `${pattern.flags}g`);
    for (const match of text.matchAll(global)) {
      const value = Number.parseFloat(match[1] ?? "");
      if (!Number.isFinite(value) || value <= 0 || value > 100) continue;
      // 1번은 '초과하지 않는' 한도 문장 자체라 문맥 검사를 건너뛴다 — 앞 문장에 조기상환 표가
      // 붙어 있는 서식(아이엘 20251023000367)이 많다. 그 밖의 패턴만 '상환가액 비율' 문맥을 뺀다.
      if (index > 0) {
        const at = match.index ?? 0;
        const surrounding = text.slice(Math.max(0, at - 48), at + 48);
        if (CALL_LIMIT_EXCLUDE_CONTEXT.test(surrounding)) continue;
      }
      return `${match[1]}%`;
    }
  }
  return null;
}

/** 날짜 칸에서 읽은 값이 실제 날짜 표기일 때만 남긴다 — 표 머리글(`평가액 대비 할인율(%)`)이 섞이지 않게. */
export function onlyDateLike(value: string | null | undefined): string | null {
  if (!value) return null;
  return /\d{4}\s*[-./년]\s*\d{1,2}/.test(value) ? value : null;
}

/**
 * ACODE/AUNIT 셀이 가리키는 **날짜** 값 — 정정표에서는 문서 순서상 마지막 값이 정정 후다.
 *
 * 왜 필요한가 — `AUNIT="LST_PLN_DT"`(신주 상장예정일)는 DART XML의 정본인데, 예전에는 이 코드를
 * 쓰지 않고 `신주 상장 예정일` 라벨 **뒤 첫 칸**을 읽어 기재정정 표의 `정정 전` 값을 저장했다.
 * 아이톡시 5건·MSDI·판타지오·엣지파운드리 등 지분증권 18건이 한 단계 뒤 값이었다(2026-12-03 R2).
 * 속성 `AUNITVALUE="YYYYMMDD"`가 있으면 그것을 먼저 쓰고, 없으면 셀 표시문에서 날짜를 읽는다.
 */
export function codedDateValue(xml: string, code: string): string | null {
  const pattern = new RegExp(
    `<(?:TD|TH|TE|TU)\\b(?=[^>]*\\b(?:ACODE|AUNIT)=["']${code}["'])[^>]*>([\\s\\S]*?)<\\/(?:TD|TH|TE|TU)>`,
    "gi",
  );
  let found: string | null = null;
  for (const match of xml.matchAll(pattern)) {
    const openTag = match[0].slice(0, match[0].indexOf(">") + 1);
    const coded = /AUNITVALUE\s*=\s*["'](\d{8})["']/i.exec(openTag)?.[1] ?? null;
    const fromAttribute = coded
      ? parseDateCell(`${coded.slice(0, 4)}-${coded.slice(4, 6)}-${coded.slice(6, 8)}`)
      : null;
    const value = fromAttribute ?? parseDateCell(stripMarkup(match[1]));
    if (value) found = value;
  }
  return found;
}

/**
 * 정정사항 표에 `신주의 상장 예정일` 행이 있으면 그 **정정 후** 값이 이 공시의 값이다.
 * 반환 `undefined`는 "표에 그 행이 없다", `null`은 "정정 후가 `-`·`(추후 확정)`이라 없다"는 뜻이다.
 */
export function correctionListedDate(items: ReadonlyArray<{ field?: string; after?: string }>): string | null | undefined {
  const matched = items.filter((item) =>
    /신주\s*(?:의\s*)?(?:추가\s*)?상장\s*예정일/.test(String(item.field ?? "").replace(/\s+/g, " ")),
  );
  if (matched.length === 0) return undefined;
  for (const item of [...matched].reverse()) {
    const date = parseDateCell(String(item.after ?? ""));
    if (date) return date;
  }
  return null;
}

/**
 * 본문 표·문장의 `신주(의) 상장 예정일` — 같은 행의 **다음 칸**만 본다.
 * 라벨 뒤 아무 값을 집어 오면 다른 행 값(신주권교부예정일·미상환 사채권의 과거 상장일)이 섞인다
 * (그린플러스 20261127001873·유엑스엔 20260804000354·셀비온 20260422000666).
 * 다음 칸이 `-`면 이 공시에는 신주 상장일이 없다는 뜻이므로 교부예정일로 대신하지 않는다.
 */
export function bodyListingDate(mainDoc: string, documentText: string): { date?: string | null } {
  /**
   * 문서 순서상 **처음 나오는** 일정 행이 이 공시의 표다. 뒤에 오는 같은 라벨은 과거 유상증자·
   * 미상환 사채의 이력 표라서, 마지막 값을 쓰면 몇 년 전 날짜가 들어온다
   * (비보존제약 20260106000525: 표는 `-`인데 과거 2023-03-17 이력 행을 집었다).
   */
  for (const row of mainDoc.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
    const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
      .map((cell) => stripMarkup(cell[1]))
      .filter((cell) => cell !== "");
    const labelIndex = cells.findIndex((cell) =>
      /^\s*(?:\d+\.\s*)?(?:추가\s*)?신주\s*(?:의\s*)?(?:추가\s*)?상장\s*예정일/.test(cell.replace(/\s+/g, " ")),
    );
    if (labelIndex < 0) continue;
    for (const cell of cells.slice(labelIndex + 1)) {
      const date = parseDateCell(cell);
      if (date) return { date };
      if (/^[-－–—]$/.test(cell.trim())) return { date: null };
      if (/^\d+\./.test(cell.trim())) break;
    }
  }
  const textDates = [
    ...documentText.matchAll(/신주\s*(?:의\s*)?상장\s*예정일[^0-9]{0,12}(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/g),
    ...documentText.matchAll(/추가\s*상장\s*예정일\s*\(?(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/g),
  ]
    .map((match) => parseDateCell(match[1] ?? null))
    .filter((value): value is string => value !== null);
  if (textDates.length > 0) return { date: textDates[textDates.length - 1] ?? null };
  return {};
}
