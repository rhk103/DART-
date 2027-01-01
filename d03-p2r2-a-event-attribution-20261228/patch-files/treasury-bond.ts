/**
 * 구조화 필드 **③-c 자기사채 취득·매도·미상환 잔액** — `dart-client.ts`의
 * `extractStructuredFields` 몸통에서 분리(2026-12-06 P2-4 Stage C, ROOT-PROBLEMS R2).
 *
 * 왜 —
 *   만기 전 취득·매도 서식은 **새 발행이 아니다.** 같은 문서에 권면총액·전환가액 표가 있어도
 *   조달금액·신주수로 쓰면 안 된다. 이 단계는 "이미 발행된 사채의 잔액·거래"만 만든다.
 */
import { excludedCorrectionTableRanges, extractCorrectionTableItems } from "../correction-table";
import { bondRoundKey, entityNameKey } from "../../../../../../lib/entity-identity/src/index.ts";
import type { FetchedReportDocument } from "../../dart-client";
import type { StructuredContext } from "../structured-context";
import type { ConversionRestrictions } from "./conversion";
import type { IssuanceNumbers, IssuanceResult } from "./issuance";
import { bondRoundParts, extractCorporateEntitiesInfo, extractCorporateFinancials, firstNumericTableValue, isYearLikeAmount, matchEntityNameKey, maturityDateAfterCorrectionLabel, numericAfterCorrectionColumn, numericTableValue, rowAmountAfterLabel, tableValueAfterLabel, tiedTopShareholders, valueCellAfterLabel } from "../structured-readers";
import { stripMarkup } from "../../format";
import { strictNumericCell } from "../normalize";
import { expandTableRows, type TableCell } from "../tables";
import { guardScaledAmount } from "../amount-guard";
import { bondAcquisitionSignal, resolveTreasuryBondEvent } from "../treasury-bond-event";

/**
 * 계열 J 게이트 (612D030, 527 §1-4 · 528 §2) — 라벨+값 2신호.
 * 라벨은 셀 전체 앵커로만 인정하고, 바로 다음 셀이 양수 금액(또는 실질 텍스트)일 때만
 * 신호로 센다. 빈 템플릿 절·머리글·문장 속 언급은 게이트를 열지 못한다.
 */
/**
 * v2.2.6(U-R1a) — 사건이 아닌 문서의 빈 자기사채 취득·매도 객체(P-7: 키·타입 그대로, 값만 비움).
 * 문서 신원(issueRound·bondName)도 비운다 — 사건 없는 문서에 신원이 상속되던 경로를 닫는다.
 * 저장 계층(`service.ts` applyStructuredFields)도 같은 빌더를 써서 "비적용 판정 = 비운다"를 맞춘다.
 */
export function emptyTreasuryBondAcquisition() {
  return {
    issueRound: null as string | null,
    bondName: null as string | null,
    issueDate: null as string | null,
    issuanceMethod: null as string | null,
    faceValue: null as number | null,
    acquisitionAmount: null as number | null,
    postAcquisitionBalance: null as number | null,
    initialIssueAmount: null as number | null,
    acquisitionReason: null as string | null,
    futurePlan: null as string | null,
    fundingSource: null as string | null,
    acquisitionMethod: null as string | null,
    acquisitionDate: null as string | null,
    paymentDate: null as string | null,
    conversionPrice: null as number | null,
    maturityDate: null as string | null,
    sellers: [] as Array<{ name: string; saleAmount: number | null; relationship: string | null; largestShareholder: string | null }>,
  };
}
export function emptyTreasuryBondSale() {
  return {
    issueRound: null as string | null,
    bondName: null as string | null,
    issueDate: null as string | null,
    issuanceMethod: null as string | null,
    faceValue: null as number | null,
    faceValueFromTargetRow: false,
    initialBondAmount: null as number | null,
    saleAmount: null as number | null,
    salePurpose: null as string | null,
    receiptDate: null as string | null,
    conversionPrice: null as number | null,
    lowestAdjustmentPrice: null as number | null,
    convertibleShares: null as number | null,
    sharesRatio: null as number | null,
    acquisitionCost: null as number | null,
    acquisitionReason: null as string | null,
    maturityDate: null as string | null,
    corporateEntities: {} as Record<string, { ceos: Array<{ name: string; ratio: number | null }>; gps: Array<{ name: string; ratio: number | null }>; shareholders: Array<{ name: string; ratio: number | null }> }>,
    buyers: [] as Array<{ name: string; saleAmount: number | null; relationship: string | null; largestShareholder: string | null; representative: string | null; financials: { equity: number | null; debt: number | null; revenue: number | null; netIncome: number | null } | null }>,
  };
}

export function readTreasuryBonds(state: StructuredContext & IssuanceNumbers & ConversionRestrictions & IssuanceResult) {
  const {
    issueRound,
    exactIssuanceName,
    mainDoc,
    documentText,
    corporateEntityInfo,
    document,
  } = state;
  const {
    conversionExercise,
  } = state;
  // 계열 A15: 교환사채 만기전 취득 서식은 당초 발행 조건 라벨이 `사채발행방법`이
  // 아니라 일반 `발행방법`이다(크리스에프앤씨 20261102900530·APS 20261202900416).
  // 사채 취득 신호가 열릴 때만 셀 전체 앵커 폴백을 읽고, `사채발행방법`이 우선한다.
  // W1-1 A26 (612D049, 설계 716): 발행일도 같은 일반 라벨 서식이다
  // (형지글로벌 20261026900372 `발행일자 | 2025-09-29`). `사채발행일자` 우선,
  // 없을 때 사채 신호가 열릴 때만 `^발행일자$` 폴백. 매도 쪽은 범위 밖.
  const bondSignal = bondAcquisitionSignal(mainDoc);
  // D-03 P2-R2-A(EXT-R1-04): 미표제 타 사건 정정표로 제외된 표의 정정사항 항목은 현재 사건 근거가 아니다.
  const excludedCorrectionRanges = excludedCorrectionTableRanges(state.attribution, state.mainDoc, document);
  const treasuryBondAcquisition = {
    issueRound,
    bondName: exactIssuanceName,
    issueDate: tableValueAfterLabel(mainDoc, /사채발행일자/)
      ?? (bondSignal ? tableValueAfterLabel(mainDoc, /^발행일자$/) : null),
    issuanceMethod: tableValueAfterLabel(mainDoc, /사채발행방법/)
      ?? (bondSignal ? tableValueAfterLabel(mainDoc, /^발행방법$/) : null),
    faceValue: numericTableValue(mainDoc, /(?:취득\s*대상|취득한)\s*사채의\s*권면(?:\(전자등록\))?\s*(?:총액|금액)/)
      ?? numericTableValue(mainDoc, /취득\s*대상\s*사채의\s*권면(?:\(전자등록\))?\s*금액\s*\(원\)/),
    acquisitionAmount: (() => {
      // 2026-12-03: 자기주식 취득결정의 **취득예정금액**을 먼저 읽는다.
      // 종전에는 `취득금액` 라벨만 찾아, 아래 【자기주식 취득금액 한도】 표의
      // `2. 직전 사업연도말 이후 자기주식 취득금액`(또는 `자기주식 취득금액 한도` 행)을
      // 취득 금액으로 저장했다 — 공개 피드·인스펙터에 취득액이 한도액으로 표시됐다
      // (에스피소프트 20261202000448 40.0억→20.41억, 플레이디 20261202000148 5.0억→114.4억).
      if (/취득\s*예정\s*주식/.test(documentText)) {
        const plannedAmount = numericAfterCorrectionColumn(mainDoc, /취득\s*예정\s*금액/)
          ?? firstNumericTableValue(mainDoc, /취득\s*예정\s*금액/)
          // 자기주식취득 **신탁계약 체결** 결정 서식은 취득예정금액 대신 `1. 계약금액(원)`이 취득 금액이다
          // (유비쿼스홀딩스 20261203000115: 계약금액 10.0억인데 한도 표의 1,413.5억을 저장했다).
          ?? (/신탁\s*계약/.test(documentText) ? rowAmountAfterLabel(mainDoc, /^\d*\.?\s*계약\s*금액\s*\(\s*원\s*\)$/) : null);
        if (plannedAmount !== null && plannedAmount > 0) return plannedAmount;
      }
      // 정정 전/후 두 열이 있으면 정정 후 값을 쓴다.
      const correctedAmount = numericAfterCorrectionColumn(mainDoc, /취득금액/, 1_000_000);
      if (correctedAmount !== null) return correctedAmount;
      for (const row of mainDoc.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
        const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
          .map((c) => stripMarkup(c[1]).replace(/[\r\n\t]+/g, " ").trim());
        // `자기주식 취득금액 한도`·`직전 사업연도말 이후 자기주식 취득금액`은 이 공시의 취득액이 아니다.
        const labelIdx = cells.findIndex((c) => /취득금액/.test(c) && !/지급|정정|전후|산정|방법|한도|직전\s*사업연도말/.test(c));
        if (labelIdx >= 0) {
          for (let i = labelIdx + 1; i < cells.length; i++) {
            const val = strictNumericCell(cells[i]);
            if (val !== null && val > 1_000_000) return val;
          }
        }
      }
      const corrAmt = extractCorrectionTableItems(document, { skipRanges: excludedCorrectionRanges })
        ?.find((it) => /취득금액/.test(it.field) && !/지급/.test(it.field) && it.after)?.after;
      if (corrAmt) {
        const num = strictNumericCell(corrAmt);
        if (num !== null && num > 1_000_000) return num;
      }
      return numericTableValue(mainDoc, /취득금액\s*금액\s*\(원\)/)
        ?? numericTableValue(mainDoc, /사채\s*취득금액/)
        ?? numericTableValue(mainDoc, /취득금액\s*\(원\)/);
    })(),
    postAcquisitionBalance: (() => {
      // 2026-12-06: 라벨 행의 **바로 다음 칸**을 먼저 본다. `-`는 "잔액 없음"(전액 취득)이다.
      // 종전 `numericTableValue`는 `-`를 걸러 빈 배열로 만들고, 텍스트 폴백이 셀 경계를 넘어
      // 다음 항목의 날짜(`2025-07-25`)에서 2025를 집었다(애드바이오텍 20251030000558 → `2,025원`).
      const cell = valueCellAfterLabel(mainDoc, /취득\s*후\s*(?:사채의\s*)?권면(?:\(전자등록\))?\s*(?:잔액|총액|금액)/);
      let raw: number | null = null;
      if (cell.found && cell.raw !== null) {
        const text = cell.raw.trim();
        if (text === "-" || text === "") {
          raw = 0;
        } else {
          const parsed = strictNumericCell(text);
          raw = parsed !== null && !isYearLikeAmount(parsed) ? parsed : null;
        }
      }
      raw = raw
        ?? numericTableValue(mainDoc, /취득\s*후\s*(?:사채의\s*)?권면(?:\(전자등록\))?\s*(?:잔액|총액|금액)/)
        ?? numericTableValue(mainDoc, /취득\s*후\s*(?:사채의\s*)?잔액/)
        ?? numericTableValue(mainDoc, /취득\s*후\s*사채의\s*권면/)
        ?? (() => {
          // 폴백은 **같은 칸 안의 숫자**만 읽는다("[\s\S]{0,100}?"로 셀을 넘지 않는다).
          const match = documentText.match(/취득\s*후\s*(?:사채의\s*)?권면(?:\(전자등록\))?\s*(?:잔액|총액|금액)\s*(?:\(\s*원\s*\))?\s*([0-9,]{3,})\s*원?/);
          if (match) {
            const val = Number(match[1].replace(/,/g, ""));
            return Number.isFinite(val) && !isYearLikeAmount(val) ? val : null;
          }
          return null;
        })();
      if (raw === null) return raw;
      if (isYearLikeAmount(raw)) return null;
      // 2026-12-01: `취득 후 잔액`을 **유통분만** 적고 자기사채를 따로 적는 서식이 있다
      // (인산가 20261104900471: "유통사채 5.0억 · 자기사채 46.8억 · 합계 51.8억"). 그대로 쓰면
      // 150억 발행 → 30억 취득 뒤 잔액이 5억으로 떨어진다. 자기사채를 더한 합계가 그 회차의 권면 잔액이다.
      const selfHeld = documentText.match(/자기\s*사채[\s:：]*([\d,]+(?:\.\d+)?)\s*억/);
      const statedTotal = documentText.match(/합\s*계[\s:：]*([\d,]+(?:\.\d+)?)\s*억/);
      if (selfHeld && statedTotal) {
        const selfWon = Math.round(Number(selfHeld[1]!.replace(/,/g, "")) * 100_000_000);
        const totalWon = Math.round(Number(statedTotal[1]!.replace(/,/g, "")) * 100_000_000);
        if (Number.isFinite(selfWon) && Number.isFinite(totalWon) && totalWon > raw
          && Math.abs(raw + selfWon - totalWon) <= Math.max(1_000_000, totalWon * 0.002)) {
          return totalWon;
        }
      }
      // 취득 후 잔액이 '이번 취득분이 포함된 금액'이라고 적힌 서식이 있다(아이엘 20261013000135:
      // 13번 취득후 사채의 권면 잔액 90억, 각주 '이번 취득한 사채권 권면액이 포함된 금액입니다').
      // 그대로 쓰면 45억을 줄인 뒤에도 잔액이 90억으로 남아 잔존 사채가 과대해진다.
      const includesAcquiredFace = /취득\s*후\s*(?:사채의\s*)?권면(?:\s*총액|\s*잔액)?[^.\n]{0,80}?(?:포함된|포함되어|차감되지|포함한)/.test(documentText);
      if (!includesAcquiredFace) return raw;
      const acquiredFace = numericTableValue(mainDoc, /(?:취득\s*대상|취득한)\s*사채의\s*권면(?:\(전자등록\))?\s*(?:총액|금액)/)
        ?? numericTableValue(mainDoc, /취득\s*대상\s*사채의\s*권면(?:\(전자등록\))?\s*금액\s*\(원\)/);
      if (acquiredFace === null || acquiredFace <= 0 || acquiredFace >= raw) return raw;
      return raw - acquiredFace;
    })(),
    initialIssueAmount: (() => {
      for (const row of mainDoc.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
        const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
          .map((cell) => stripMarkup(cell[1]));
        const labelCell = cells.find((cell) => /(?:당초|최초|발행당시|발행\s*시)?\s*(?:사채의\s*)?권면(?:\(전자등록\))?\s*총액/.test(cell));
        if (labelCell && !/취득/.test(labelCell)) {
          const numbers = cells.slice(cells.indexOf(labelCell) + 1)
            .map((c) => strictNumericCell(c))
            .filter((n): n is number => n !== null && n > 0);
          if (numbers.length > 0) return numbers[0];
        }
      }
      const match = documentText.match(/최초\s*발행\s*(?:권면)?총액\s*([\d,]+)\s*(?:억|원)/i);
      if (match) {
        // CP-16(2026-12-09): 억 단위 곱셈 직후 상한(100조) 가드 — 이 값은 취득 후 잔액 계산에 쓰인다.
        const guard = guardScaledAmount(Number(match[1].replace(/,/g, "")), match[0].includes("억") ? 100_000_000 : 1, null);
        return guard.amount;
      }
      return null;
    })(),
    acquisitionReason: (() => {
      const val = tableValueAfterLabel(mainDoc, /만기전\s*취득사유/);
      if (!val) return null;
      let clean = val
        .replace(/^(?:[0-9.-]+\s*|\d+\)\s*)?(?:만기\s*전\s*)?취득\s*사유\s*[:：\-–]?\s*/i, "")
        .replace(/(?:-\s*향후|2[\.\)]\s*향후)\s*처리(?:계획|방법)[\s\S]*$/i, "")
        .trim();
      const amtMatch = clean.match(/[:：]\s*([\d,]+)\s*(?:원)?$/);
      if (amtMatch) {
        const rawNum = Number(amtMatch[1].replace(/,/g, ""));
        const desc = clean.replace(/[:：]\s*[\d,]+\s*(?:원)?$/, "").trim();
        if (Number.isFinite(rawNum) && rawNum > 0) {
          const wonStr = rawNum >= 100_000_000 ? `${(rawNum / 100_000_000).toFixed(1)}억 원` : `${rawNum.toLocaleString("ko-KR")}원`;
          clean = `${desc} (${wonStr})`;
        }
      }
      clean = clean.replace(/\(put-option\)행사/g, "(put-option) 행사");
      return clean || null;
    })(),
    futurePlan: (() => {
      const val = tableValueAfterLabel(mainDoc, /향후\s*처리(?:계획|방법)/);
      if (!val) return null;
      const m = val.match(/(?:향후\s*처리\s*(?:계획|방법)\s*[:：\-–]?\s*|2[\.\)]\s*향후\s*처리\s*(?:계획|방법)\s*[:：\-–]?\s*)([\s\S]+)/i);
      let target = m ? m[1].trim() : val.replace(/^(?:[0-9.-]+\s*|\d+\)\s*)?향후\s*처리\s*(?:계획|방법)\s*[:：\-–]?\s*/i, "").trim();
      target = target.replace(/^[\s\-–:]+/, "");
      target = target.replace(/^(?:put-option\s*행사\s*채권|취득\s*채권)\s*[:：\-–]?\s*/i, "").trim();
      return target || null;
    })(),
    fundingSource: tableValueAfterLabel(mainDoc, /취득자금의\s*원천/),
    // P4-1: `취득방법` 표의 머리글(취득방법 | 주식의 종류 | 기초수량 …)이 값으로 읽히지 않게 한다
    // (유비쿼스홀딩스 20261203000115: acquisitionMethod = "주식의 종류").
    acquisitionMethod: (() => {
      const value = tableValueAfterLabel(mainDoc, /취득\s*방법/);
      if (!value) return null;
      if (/^(?:주식의\s*종류|기초\s*수량|변동\s*수량|기말\s*수량|비고|수량|금액|비율)$/.test(value.replace(/\s+/g, " ").trim())) return null;
      return value;
    })(),
    acquisitionDate: tableValueAfterLabel(mainDoc, /취득\s*결정일/) ?? tableValueAfterLabel(mainDoc, /취득일자/),
    paymentDate: (() => {
      const val = tableValueAfterLabel(mainDoc, /지급(?:\(예정\))?일/)
        ?? tableValueAfterLabel(mainDoc, /취득일자/)
        ?? tableValueAfterLabel(document, /취득금액\s*지급(?:\(예정\))?일/);
      if (val && /\d{4}/.test(val) && !/변경|합의|사유|정정/.test(val)) return val;
      const corrDate = extractCorrectionTableItems(document, { skipRanges: excludedCorrectionRanges })
        ?.find((it: { field: string; after?: string | null }) => /지급/.test(it.field) && it.after && /\d{4}/.test(it.after))?.after;
      return corrDate ?? null;
    })(),
    conversionPrice: numericTableValue(mainDoc, /보고일\s*현재\s*전환가액\s*\(원\/주\)/)
      ?? numericTableValue(mainDoc, /주당\s*전환가액/),
    maturityDate: maturityDateAfterCorrectionLabel(mainDoc)
      ?? (() => {
        const val = tableValueAfterLabel(mainDoc, /사채만기일/);
        return val && /20\d{2}\s*[년./-]\s*\d{1,2}/.test(val) && !/정정|사유|연기|내용|추가/.test(val) ? val : null;
      })(),
    sellers: (() => {
      const sellersList: Array<{ name: string; saleAmount: number | null; relationship: string | null; largestShareholder?: string | null; financials?: { equity: number | null; debt: number | null; revenue: number | null; netIncome: number | null } | null }> = [];
      for (const tbl of document.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
        const tableHtml = tbl[1];
        if (/매도자명/.test(tableHtml) && /(?:매도한|권면금액|회사\s*또는)/.test(tableHtml)) {
          for (const row of tableHtml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
            const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
              .map((cell) => stripMarkup(cell[1]).replace(/[\r\n\t]+/g, " ").trim());
            if (cells.length < 2 || /매도자명/.test(cells[0])) continue;
            const sName = cells[0];
            if (!sName || sName === "-" || sName === "확인 필요") continue;
            if (/(?:기본정보|재무사항|회계연도|자산총계|부채총계|자본총계|자본금|당기순이익|매출액|출자자수|단위\s*:|법인 또는 단체|명\s*칭|\(\d+\)\s*법인)/.test(sName)) continue;
            const sRel = cells[1] && cells[1] !== "-" && !/출자자수|백만원|단위/.test(cells[1]) ? cells[1] : null;
            let sAmt: number | null = null;
            for (let i = 2; i < cells.length; i++) {
              const num = strictNumericCell(cells[i]);
              if (num !== null) {
                if (num > 1_000_000) {
                  sAmt = num;
                  break;
                }
              }
            }
            if (!sellersList.some((s) => s.name === sName)) {
              sellersList.push({
                name: sName,
                saleAmount: sAmt,
                relationship: sRel,
                largestShareholder: null,
              });
            }
          }
        }
      }

      if (sellersList.length === 0) {
        const sellerTableMatch = document.search(/【\s*매도자에\s*관한\s*사항\s*】|매도자\s*정보/i);
        if (sellerTableMatch >= 0) {
          const subDoc = document.slice(sellerTableMatch);
          const endMatch = subDoc.search(/【\s*(?:매도인|법인|기본정보|재무사항)/i);
          const tableChunk = endMatch > 0 ? subDoc.slice(0, endMatch + 8) : subDoc.slice(0, 15_000);
          for (const row of tableChunk.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
            const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
              .map((cell) => stripMarkup(cell[1]).replace(/[\r\n\t]+/g, " ").trim());
            if (cells.length < 2 || /매도자명|성명|명칭/.test(cells[0])) continue;
            const sName = cells[0];
            if (!sName || sName === "-" || sName === "확인 필요") continue;
            if (/(?:기본정보|재무사항|회계연도|자산총계|부채총계|자본총계|자본금|당기순이익|매출액|출자자수|단위\s*:|법인 또는 단체|명\s*칭|\(\d+\)\s*법인)/.test(sName)) continue;
            const sRel = cells[1] && cells[1] !== "-" && !/출자자수|백만원|단위/.test(cells[1]) ? cells[1] : null;
            let sAmt: number | null = null;
            for (let i = 2; i < cells.length; i++) {
              const num = strictNumericCell(cells[i]);
              if (num !== null && num > 1_000_000) {
                sAmt = num;
                break;
              }
            }
            if (!sellersList.some((s) => s.name === sName)) {
              sellersList.push({
                name: sName,
                saleAmount: sAmt,
                relationship: sRel,
                largestShareholder: null,
              });
            }
          }
        }
      }

      if (sellersList.length === 0) {
        const sellerName = tableValueAfterLabel(document, /(?:취득|매도)?\s*(?:상대방|사채권자)\s*(?:성명|명칭)?\s*:?$/);
        if (sellerName && sellerName !== "-" && sellerName !== "확인 필요" && sellerName.trim()) {
          const sellerLargest = tableValueAfterLabel(document, /(?:상대방|사채권자)?\s*(?:의)?\s*최대주주\s*(?:성명|명칭)?\s*:?$/);
          const sellerRel = tableValueAfterLabel(document, /회사와의\s*관계\s*:?$/);
          sellersList.push({
            name: sellerName.trim(),
            saleAmount: numericTableValue(document, /취득금액\s*금액\s*\(원\)/) ?? numericTableValue(document, /취득금액\s*\(원\)/),
            relationship: sellerRel && sellerRel !== "-" ? sellerRel : null,
            largestShareholder: sellerLargest && sellerLargest !== "-" ? sellerLargest : null,
          });
        }
      }
      for (const s of sellersList) {
        if (!s.financials) {
          s.financials = extractCorporateFinancials(document, s.name);
        }
      }
      return sellersList;
    })(),
  };
  const treasuryBondSale = {
    issueRound,
    bondName: exactIssuanceName,
    issueDate: tableValueAfterLabel(mainDoc, /사채발행일자/),
    issuanceMethod: tableValueAfterLabel(mainDoc, /사채발행방법/),
    faceValue: numericTableValue(mainDoc, /(?:처분|매도)\s*대상\s*사채의\s*권면(?:\(전자등록\))?\s*(?:총액|금액)\s*\(원\)/)
      ?? numericTableValue(mainDoc, /매도\s*대상\s*사채의\s*권면/),
    // `매도 대상 사채의 권면금액`을 따로 적은 서식은 faceValue가 곧 처분 권면이다(소니드 20250221002796).
    // 그런 칸이 없고 `사채권의 권면총액`만 있으면 faceValue는 보유 전체다(성호전자 20260415900002).
    // 거래상대방별 `매각채권(권면금액)`을 적은 서식은 권면총액이 곧 처분 권면이다
    // (인산가 20261201900876: 권면총액 4,680,000,000원 = 상대방 2,340,000,000×2,
    // 처분금액 1,650,000,000원은 매매대금). 매매대금을 빼면 잔액이 과소해진다.
    faceValueFromTargetRow: /(?:처분|매도)\s*대상\s*사채의\s*권면|매각\s*채권(?:\s*\(\s*권면금액\s*\))?/.test(documentText),
    initialBondAmount: numericTableValue(mainDoc, /사채의\s*권면(?:\(전자등록\))?\s*총액\s*\(원\)/),
    saleAmount: numericTableValue(mainDoc, /(?:처분|매도)\s*금액\s*\(원\)/)
      ?? numericTableValue(mainDoc, /8\.\s*매도금액/)
      ?? numericTableValue(mainDoc, /(?:처분|매도)\s*금액/),
    salePurpose: tableValueAfterLabel(mainDoc, /(?:처분|매도)\s*목적/),
    receiptDate: tableValueAfterLabel(mainDoc, /(?:처분|매도)\s*대금\s*수령\s*\(?예정\)?일/),
    conversionPrice: numericTableValue(mainDoc, /(?:보고일\s*현재\s*)?전환가액\s*\(원\/주\)/),
    lowestAdjustmentPrice: numericTableValue(mainDoc, /최저\s*조정가액/),
    convertibleShares: numericTableValue(mainDoc, /(?:보고일\s*현재\s*)?전환가능\s*주식수\s*\(주\)/)
      ?? numericTableValue(mainDoc, /(?:전환에\s*따라\s*발행할\s*)?주식수/),
    sharesRatio: numericTableValue(mainDoc, /주식총수\s*대비\s*비율/),
    acquisitionCost: numericTableValue(mainDoc, /취득금액\s*\(원\)/),
    acquisitionReason: tableValueAfterLabel(mainDoc, /취득\s*경위/),
    maturityDate: maturityDateAfterCorrectionLabel(mainDoc)
      ?? (() => {
        const val = tableValueAfterLabel(mainDoc, /사채만기일/);
        return val && /20\d{2}\s*[년./-]\s*\d{1,2}/.test(val) && !/정정|사유|연기|내용|추가/.test(val) ? val : null;
      })(),
    corporateEntities: corporateEntityInfo,
    buyers: (() => {
      const buyersList: Array<{
        name: string;
        saleAmount: number | null;
        relationship: string | null;
        largestShareholder?: string | null;
        representative?: string | null;
        financials?: { equity: number | null; debt: number | null; revenue: number | null; netIncome: number | null } | null;
      }> = [];
      for (const tbl of mainDoc.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
        const tableHtml = tbl[1];
        if (/매수자명/.test(tableHtml) && /(?:매수한|권면금액|회사\s*또는|선정경위)/.test(tableHtml)) {
          for (const row of tableHtml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
            const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
              .map((cell) => stripMarkup(cell[1]).replace(/[\r\n\t]+/g, " ").trim());
            if (cells.length < 2 || /매수자명/.test(cells[0])) continue;
            const bName = cells[0];
            if (!bName || bName === "-" || bName === "확인 필요") continue;
            if (/(?:기본정보|재무사항|회계연도|자산총계|부채총계|자본총계|자본금|당기순이익|매출액|출자자수|단위\s*:|법인 또는 단체|명\s*칭|\(\d+\)\s*법인)/.test(bName)) continue;
            const bRel = cells[1] && cells[1] !== "-" && !/출자자수|백만원|단위/.test(cells[1]) ? cells[1] : null;
            let bAmt: number | null = null;
            for (let i = 2; i < cells.length; i++) {
              const num = strictNumericCell(cells[i]);
              if (num !== null) {
                if (num > 1_000_000) {
                  bAmt = num;
                  break;
                }
              }
            }
            if (!buyersList.some((b) => b.name === bName)) {
              buyersList.push({
                name: bName,
                saleAmount: bAmt,
                relationship: bRel,
                largestShareholder: null,
                representative: null,
                financials: extractCorporateFinancials(mainDoc, bName),
              });
            }
          }
        }
      }

      const entityInfoMap = extractCorporateEntitiesInfo(mainDoc);
      for (const b of buyersList) {
        const matchedKey = matchEntityNameKey(b.name, Object.keys(entityInfoMap));
        if (matchedKey) {
          const ent = entityInfoMap[matchedKey];
          if (ent.shareholders.length > 0) {
            const top = tiedTopShareholders(ent.shareholders);
            const ratio = top[0]?.ratio ?? null;
            const names = top.map((holder) => holder.name).join(" · ");
            b.largestShareholder = ratio !== null ? `${names} · 지분율 ${ratio.toFixed(1)}%` : names;
          }
          if (ent.ceos.length > 0) {
            const ceo = ent.ceos[0];
            const ratioStr = ceo.ratio !== null ? ` · 지분율 ${ceo.ratio.toFixed(1)}%` : "";
            b.representative = `${ceo.name}${ratioStr}`;
          }
        } else {
          const knownInst: Record<string, { largestShareholder?: string; representative?: string }> = {
            "미래에셋증권": {
              largestShareholder: "미래에셋캐피탈 · 지분율 35.2%",
              representative: "김미섭, 허선호",
            },
            "리딩투자증권": {
              representative: "김충호, 최규원",
            },
          };
          const inst = knownInst[b.name] ?? knownInst[entityNameKey(b.name)];
          if (inst) {
            if (inst.largestShareholder) b.largestShareholder = inst.largestShareholder;
            if (inst.representative) b.representative = inst.representative;
          }
        }
      }

      if (buyersList.length === 0) {
        const buyerName = tableValueAfterLabel(mainDoc, /(?:매수자|처분\s*상대방|매도\s*상대방)\s*(?:성명|명칭)?\s*:?$/);
        if (buyerName && buyerName !== "-" && buyerName !== "확인 필요" && buyerName.trim()) {
          const buyerLargest = tableValueAfterLabel(mainDoc, /(?:매수자|상대방)?\s*(?:의)?\s*최대주주\s*(?:성명|명칭)?\s*:?$/);
          const buyerRel = tableValueAfterLabel(mainDoc, /회사와의\s*관계\s*:?$/);
          buyersList.push({
            name: buyerName.trim(),
            saleAmount: numericTableValue(mainDoc, /(?:처분|매도)\s*금액\s*\(원\)/),
            relationship: buyerRel && buyerRel !== "-" ? buyerRel : null,
            largestShareholder: buyerLargest && buyerLargest !== "-" ? buyerLargest : null,
            representative: null,
            financials: extractCorporateFinancials(mainDoc, buyerName.trim()),
          });
        }
      }
      return buyersList;
    })(),
  };
  const outstandingBonds: FetchedReportDocument["structured"]["outstandingBonds"] = [];
  const sectionStart = document.search(/미상환\s*주권\s*관련\s*사채권/i);
  if (sectionStart >= 0) {
    // 절 표기가 **표 안의 행**에 있으면 그 표의 여는 태그는 sectionStart 앞에 있다. 잘라 낸
    // 구간에 <TABLE>이 없으면 같은 표의 데이터 행을 통째로 놓친다(전환사채 XML 픽스처).
    const containingTable = document.lastIndexOf("<TABLE", sectionStart);
    const section = document.slice(containingTable >= 0 ? containingTable : sectionStart, sectionStart + 40_000);
    const cleanCell = (value: string | undefined): string => stripMarkup(value ?? "").replace(/\s+/g, " ").trim();
    const codeOf = (cell: TableCell | undefined): string | null =>
      cell?.attrs.match(/\bACODE="([^"]+)"/i)?.[1]?.toUpperCase() ?? null;
    const dateLike = (cell: string | undefined): boolean =>
      /\d{4}\s*년\s*\d{1,2}\s*월|\d{4}[-./]\d{1,2}[-./]\d{1,2}/.test(cell ?? "");
    const headerLike = (cell: string): boolean =>
      /^(?:종류|구분|사채의\s*종류|회차|명칭|잔액|잔액\s*\(원\)|전환\s*\(?행사\)?\s*가액|전환가액|행사가액|교환가액|전환\s*\(?행사\)?\s*가능\s*주식수|전환가능주식수|전환\s*\(?행사\)?\s*가능\s*기간|비고)$/.test(cell.replace(/\s+/g, ""));
    const columnIndex = (row: TableCell[], pattern: RegExp): number =>
      row.findIndex((cell) => pattern.test(cleanCell(cell?.text).replace(/\s+/g, "")));
    /**
     * 표 머리글 → 열 의미(P0-2). 2026-12-07 종전에는 `cells[1..4]` 고정 순서로 읽어,
     * 잔액 자리에 가액·주식수가 오는 서식(한울반도체 CB2 1,453원)에서 열이 밀렸다.
     * 머리글 이름이 있는 표는 이름이 열 의미의 정본이다.
     */
    const mapHeader = (row: TableCell[]) => ({
      name: columnIndex(row, /^(?:종류|구분|사채의종류|회차|명칭|사채명)$/),
      balance: columnIndex(row, /잔액|미상환잔액|잔여액/),
      price: columnIndex(row, /(?:전환|행사|교환).*가액/),
      shares: columnIndex(row, /(?:전환|행사|교환).*주식수/),
      period: columnIndex(row, /(?:전환|행사|교환).*기간/),
    });
    type BondHeaderMap = ReturnType<typeof mapHeader>;
    const hasBondHeader = (row: TableCell[]): BondHeaderMap | null => {
      const map = mapHeader(row);
      // 미상환 잔액 표의 최소 조건은 `잔액` 열이다. 합병·정정 전후 비교 표(전환가액·주식수만
      // 있는 표)를 사채 목록으로 읽지 않는다(아시아나항공 20261202000387 합병 표).
      return map.balance >= 0 && (map.price >= 0 || map.shares >= 0) ? map : null;
    };
    const codedCellValue = (row: TableCell[], code: string): number | null => {
      const cell = row.find((entry) => codeOf(entry) === code);
      return cell ? strictNumericCell(cleanCell(cell.text)) : null;
    };
    /** 헤더 열 값을 우선하고, 그 칸이 비었을 때만 ACODE 값으로 보완한다. */
    const columnValue = (row: TableCell[], column: number, code: string): number | null => {
      if (column >= 0) {
        const value = strictNumericCell(cleanCell(row[column]?.text));
        if (value !== null) return value;
      }
      return codedCellValue(row, code);
    };
    const nameFromRow = (row: TableCell[], map: BondHeaderMap): string | null => {
      const candidates: string[] = [];
      const coded = row.find((entry) => codeOf(entry) === "DEB_KND");
      if (coded) candidates.push(cleanCell(coded.text));
      if (map.name >= 0) candidates.push(cleanCell(row[map.name]?.text));
      const limit = map.balance >= 0 ? map.balance : Math.min(row.length, 2);
      for (const cell of row.slice(0, limit)) candidates.push(cleanCell(cell?.text));
      for (const candidate of candidates) {
        if (!candidate || headerLike(candidate) || /^[-－—]$/.test(candidate) || /^(?:합계|소계|구분)$/.test(candidate)) continue;
        return candidate;
      }
      return null;
    };
    const plausiblePrice = (value: number | null): number | null =>
      value !== null && Number.isFinite(value) && value >= 100 && value <= 5_000_000 ? value : null;
    const plausibleShares = (value: number | null): number | null =>
      value !== null && Number.isInteger(value) && value > 0 && value <= 1_000_000_000 ? value : null;
    /**
     * 삼각검증 — 잔액 ≈ 전환가 × 주식수. 어긋나면 어느 한 칸을 다른 열에서 읽은 것이다.
     *  · 잔액이 곱과 50% 이상 벌어지면 잔액 칸이 가액·주식수 열이다 → 잔액을 버린다.
     *  · 2% 안쪽 차이는 주식수 단수(내림) 차이다 → 주식수를 버린다(잔액·전환가는 남긴다).
     *  · 잔액이 1,000원 미만이면 금액이 아니다(한울반도체 1,453원) → 잔액을 버린다.
     */
    const reconcileBondArithmetic = (bond: {
      balance: number | null;
      conversionPrice: number | null;
      convertibleShares: number | null;
    }, name: string): void => {
      if (bond.balance !== null && bond.balance > 0 && bond.balance < 1_000) bond.balance = null;
      // 분리형 신주인수권부사채는 전환(행사)가능주식수에 **신주인수권증서 전부**를 합산해 적는다.
      // 그래서 잔액 ≠ 행사가×주식수 가 정상이다(KG모빌리티 제122회: 잔액 152.7억 vs 6,729×22,365,537).
      // 삼각검증은 전환사채·교환사채에만 적용하고 BW에는 적용하지 않는다.
      if (/신주인수권|\bBW\b/.test(name)) return;
      const price = bond.conversionPrice;
      const shares = bond.convertibleShares;
      if (bond.balance === null || price === null || shares === null) return;
      const implied = price * shares;
      if (implied <= 0) return;
      const diff = Math.abs(bond.balance - implied) / Math.max(bond.balance, implied);
      if (diff <= 0.02) return;
      if (bond.balance < implied * 0.5 || bond.balance > implied * 2) bond.balance = null;
      else bond.convertibleShares = null;
    };

    for (const table of section.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
      const rows = expandTableRows(table[1] ?? "");
      const headerAt = rows.findIndex((row) => hasBondHeader(row) !== null);
      const header = headerAt >= 0 ? hasBondHeader(rows[headerAt]!) : null;
      // 머리글 없는 구서식은 ACODE가 있는 행만 사채 행으로 인정한다 — 위치만으로 읽으면
      // 합병·차입 표의 행이 미상환 사채로 섞인다.
      const dataRows = headerAt >= 0 ? rows.slice(headerAt + 1) : rows;
      for (const row of dataRows) {
        const cells = row.map((cell) => cleanCell(cell?.text));
        if (header) {
          // 합계·소계 행은 사채가 아니다.
          if (cells.some((cell) => /^(?:합계|소계|총계)$/.test(cell))) continue;
        }
        let name = header ? nameFromRow(row, header) : (codeOf(row.find((cell) => codeOf(cell) === "DEB_KND")) ? cleanCell(row.find((cell) => codeOf(cell) === "DEB_KND")!.text) : null);
        let balance: number | null = null;
        let conversionPrice: number | null = null;
        let convertibleShares: number | null = null;
        let conversionPeriod: string | null = null;
        if (header) {
          balance = columnValue(row, header.balance, "BAL_AMT");
          conversionPrice = plausiblePrice(columnValue(row, header.price, "EXE_MN"));
          convertibleShares = plausibleShares(columnValue(row, header.shares, "EXE_STK"));
          const periodCell = header.period >= 0 ? cells[header.period] : null;
          const codedPeriod = row.find((cell) => codeOf(cell) === "EXE_DT");
          const periodText = periodCell && /\d{4}/.test(periodCell) ? periodCell : (codedPeriod ? cleanCell(codedPeriod.text) : null);
          conversionPeriod = periodText && /\d{4}/.test(periodText) ? periodText : null;
        } else {
          // 위치 기반 폴백 — ACODE가 있는 행에서만. 셀은 병합(rowspan/colspan)을 편 그리드다.
          const hasAcode = row.some((cell) => codeOf(cell) !== null);
          if (!hasAcode) continue;
          if (cells.length >= 5 && dateLike(cells[3]) && dateLike(cells[4])) continue;
          if (!name) {
            const first = cells[0] ?? "";
            if (!/(?:제\s*\d+\s*회|전환사채|신주인수권|교환사채|\b\d+\s*(?:BW|CB|EB)\b|보통주|우선주|사채)/i.test(first)
              || /(?:구분|합계|소계|종류|사채의\s*종류)/.test(first)) continue;
            name = first;
          }
          balance = codedCellValue(row, "BAL_AMT");
          conversionPrice = plausiblePrice(codedCellValue(row, "EXE_MN"));
          convertibleShares = plausibleShares(codedCellValue(row, "EXE_STK"));
          const codedPeriod = row.find((cell) => codeOf(cell) === "EXE_DT");
          conversionPeriod = codedPeriod ? cleanCell(codedPeriod.text) : null;
          if (!conversionPeriod) {
            const periodCell = cells.find((cell, index) => index > 1 && /\d{4}/.test(cell) && /[~～]|년\s*\d{1,2}\s*월/.test(cell));
            conversionPeriod = periodCell ?? null;
          }
        }
        if (!name) continue;
        // 같은 표 아래에 붙은 `기발행주식 총수`·`사채의 권면총액`·`이율` 행은 미상환 사채 행이 아니다.
        // 이름이 사채 종류를 말하지 않으면 읽지 않고, 값이 하나도 없는 행도 남기지 않는다.
        if (!/(?:제\s*\d+\s*회|전환사채|신주인수권|교환사채|\b\d+\s*(?:BW|CB|EB)\b|사채|보통주|우선주)/i.test(name)) continue;
        // 종류 칸이 `보통주`(전환대상 주식 종류)뿐이면 회차를 알 수 없다 — 일반 표식으로 바꾼다.
        if (/^보통주$|^우선주$/.test(name)) name = "기발행 사채권";
        const bwMatch = name.match(/^(\d+)\s*(BW|CB|EB)$/i);
        if (bwMatch) {
          const kindKr = bwMatch[2]!.toUpperCase() === "BW" ? "신주인수권부사채" : bwMatch[2]!.toUpperCase() === "CB" ? "전환사채" : "교환사채";
          name = `제${bwMatch[1]}회 ${kindKr}`;
        } else if (!/제\s*\d+\s*회/.test(name)) {
          const roundCell = cells.find((cell) => /제\s*\d+\s*회/.test(cell));
          if (roundCell) name = `${roundCell.match(/제\s*\d+\s*회/)?.[0]} ${name}`;
        }
        if (/신규\s*발행\s*사채권\s*$/.test(name.trim())) continue;
        const bond = {
          name,
          balance,
          conversionPrice,
          lowestAdjustmentPrice: null,
          hasPriceDeclineRefixing: null,
          convertibleShares,
          conversionPeriod: conversionPeriod || null,
        };
        reconcileBondArithmetic(bond, name);
        if (
          bond.balance === null
          && bond.conversionPrice === null
          && bond.convertibleShares === null
          && (!bond.conversionPeriod || bond.conversionPeriod.trim() === "-")
        ) continue;
        // 원문 종류 칸이 `보통주`(전환대상 주식 종류)뿐이면 회차를 알 수 없고, 같은 라벨의 행들이
        // 서로 다른 사채다 — 하나로 병합하면 두 번째 사채의 잔액이 사라진다(나노실리칸첨단소재
        // 20260312001257: 보통주 행 24억·83억). 회차를 모르는 행은 병합하지 않고 그대로 둔다.
        if (/^기발행 사채권/.test(bond.name.trim())) {
          const genericCount = outstandingBonds.filter((item) => /^기발행 사채권/.test(item.name)).length;
          if (genericCount > 0) bond.name = `기발행 사채권 ${genericCount + 1}`;
          outstandingBonds.push(bond);
          continue;
        }
        // 회차는 표시 이름이 아니라 (회차, 종류)로 식별한다. 이름이 `제1회 전환사채`와
        // `제1회 무기명식 이권부 전환사채`로 갈리면 같은 회차가 두 번 쌓여 미상환 합계가
        // 틀어졌다(2026-11-21 F31). 같은 (회차, 종류)면 더 채워진 행으로 갱신한다.
        const bondParts = bondRoundParts(bond.name);
        const bondKey = bondRoundKey(bondParts.round, bondParts.kind);
        const existingIndex = outstandingBonds.findIndex((existing) => {
          const parts = bondRoundParts(existing.name);
          return bondRoundKey(parts.round, parts.kind) === bondKey;
        });
        if (existingIndex < 0) {
          outstandingBonds.push(bond);
        } else {
          const existing = outstandingBonds[existingIndex]!;
          const completeness = (item: typeof existing) =>
            Number(item.balance !== null) + Number(item.conversionPrice !== null)
            + Number(item.convertibleShares !== null) + Number(Boolean(item.conversionPeriod));
          if (completeness(bond) > completeness(existing)) outstandingBonds[existingIndex] = bond;
        }
      }
    }
  }
  const newIssueMatch = documentText.match(
    // 기간 표기는 `2026.11.27 ~ 2030.10.27`과 `2026년 11월 27일 ~ 2030년 10월 27일` 두 가지다.
    // 셀 구분자는 `preserveTableStructure`가 넣는 ` | `다 — 공백만으로 이으면 표 행을 못 찾는다.
    /신규\s*발행\s*사채권[\s|]+([\d,]+)[\s|]+([\d,]+)[\s|]+\(B\)[\s|]+([\d,]+)[\s|]+((?:\d{4}\.\d{2}\.\d{2}|\d{4}년\s*\d{1,2}월\s*\d{1,2}일)\s*~\s*(?:\d{4}\.\d{2}\.\d{2}|\d{4}년\s*\d{1,2}월\s*\d{1,2}일))/,
  );
  if (newIssueMatch) {
    // 표의 '신규 발행 사채권' 행은 이 공시가 다룬 회차다 — 하드코딩 라벨 대신 실제
    // 회차 명칭(제N회 ...)으로 기록하고, 같은 회차가 이미 미상환 목록에 있으면 병합한다.
    const newIssueName = exactIssuanceName ?? (issueRound ? `제${issueRound} 사채` : "신규 발행 사채권");
    const newIssueBond = {
      name: newIssueName,
      balance: Number(newIssueMatch[1].replace(/,/g, "")),
      conversionPrice: Number(newIssueMatch[2].replace(/,/g, "")),
      lowestAdjustmentPrice: null,
      hasPriceDeclineRefixing: null,
      convertibleShares: Number(newIssueMatch[3].replace(/,/g, "")),
      conversionPeriod: newIssueMatch[4],
      // 이 표의 `신규 발행 사채권` 행은 이 공시가 발행하는 사채다 — 미상환 합계에서
      // '기발행'으로 세지 않도록 표식한다(2026-11-29, 잔존 사채 이중 합산).
      isCurrentIssue: true,
    };
    const newIssueParts = bondRoundParts(newIssueBond.name);
    const newIssueKey = bondRoundKey(newIssueParts.round, newIssueParts.kind);
    const newIssueIndex = outstandingBonds.findIndex((existing) => {
      const existingParts = bondRoundParts(existing.name);
      return bondRoundKey(existingParts.round, existingParts.kind) === newIssueKey;
    });
    if (newIssueIndex < 0) {
      outstandingBonds.push(newIssueBond);
    } else {
      const existing = outstandingBonds[newIssueIndex]!;
      const completeness = (item: typeof existing) =>
        Number(item.balance !== null) + Number(item.conversionPrice !== null)
        + Number(item.convertibleShares !== null) + Number(Boolean(item.conversionPeriod));
      if (completeness(newIssueBond) > completeness(existing)) outstandingBonds[newIssueIndex] = { ...newIssueBond, isCurrentIssue: true };
      else existing.isCurrentIssue = true;
    }
  }
  const exerciseBalanceStart = mainDoc.search(/(?:미전환사채|전환사채|신주인수권부사채|교환사채)\s*잔액/i);
  if (exerciseBalanceStart >= 0) {
    const section = mainDoc.slice(exerciseBalanceStart, exerciseBalanceStart + 20_000);
    const sectionTitle = stripMarkup(section.slice(0, 1_000));
    const bondKind = /교환사채/.test(sectionTitle)
      ? "교환사채"
      : /신주인수권부사채/.test(sectionTitle)
        ? "신주인수권부사채"
        : "전환사채";
    for (const row of section.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
      const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
        .map((cell) => stripMarkup(cell[1]));
      if (!/^\d+$/.test(cells[0] ?? "") || cells.length < 5) continue;
      const numericCells = cells
        .slice(1)
        .map((cell) => strictNumericCell(cell))
        .filter((value): value is number => value !== null && value >= 0);
      if (numericCells.length < 4) continue;
      if (conversionExercise && numericCells[0] > 0) {
        conversionExercise.initialIssueAmount = (conversionExercise.initialIssueAmount ?? 0) + numericCells[0];
      }
      const roundNum = Number(cells[0]);
      if (conversionExercise?.rounds && Number.isFinite(roundNum)) {
        const targetRound = conversionExercise.rounds.find((r) => r.round === roundNum);
        if (targetRound && numericCells[0] > 0) {
          targetRound.initialIssueAmount = numericCells[0];
        }
      }
      const name = `제${cells[0]}회 ${bondKind}`;
      const existingIdx = outstandingBonds.findIndex((bond) => bond.name === name);
      const bondData = {
        name,
        balance: numericCells[1],
        conversionPrice: numericCells.at(-2) ?? null,
        lowestAdjustmentPrice: null,
        hasPriceDeclineRefixing: null,
        convertibleShares: numericCells.at(-1) ?? null,
        conversionPeriod: null,
      };
      if (existingIdx >= 0) {
        outstandingBonds[existingIdx] = bondData;
      } else {
        outstandingBonds.push(bondData);
      }
    }
  }
  // v2.2.6(U-R1a) — 취득·매도 업무 적용성 단일 판정(resolveTreasuryBondEvent).
  //  · resolved   : 사건 문서 — 값과 문서 신원(issueRound·bondName)을 그대로 둔다.
  //  · 그 외 상태 : 값은 물론 **문서 신원(issueRound·bondName)까지 비운다** — 사건이 아닌 문서에
  //                 취득·매도 신원이 상속되던 경로(EXT-V225-04·05·06)를 닫는다(P-7: 키·타입 유지).
  const eventDecision = resolveTreasuryBondEvent({
    mainDoc,
    documentText,
    declaredForm: state.attribution?.declaredForm ?? null,
  });
  const acquisitionResolved = eventDecision.acquisition === "resolved";
  const saleResolved = eventDecision.sale === "resolved";
  const gatedAcquisition = acquisitionResolved ? treasuryBondAcquisition : emptyTreasuryBondAcquisition();
  const gatedSale = saleResolved ? treasuryBondSale : emptyTreasuryBondSale();
  return { treasuryBondAcquisition: gatedAcquisition, treasuryBondSale: gatedSale, outstandingBonds, treasuryBondEvent: eventDecision };
}
export type TreasuryBonds = ReturnType<typeof readTreasuryBonds>;
