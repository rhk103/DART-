/**
 * 자금사용(자금조달 목적) 표 선택·항목 집계 — `dart-client.ts` 추출 함수에서 분리한 표 단계
 * (2026-12-06 P2-4 Stage C, ROOT-PROBLEMS R2 ②).
 *
 * 왜 —
 *   자금사용 표는 "조달금액과 가장 가까운 표"를 점수로 고르는 문제라, 회차·종목 해석과 섞이면
 *   어느 규칙이 값을 정했는지 사후에 알 수 없다. 표 선택·단위 환산·정정 전후 열·회차 분할만
 *   이 모듈에 모아, 추출 함수는 "이 모듈을 부른다"만 남긴다.
 *
 * 계약 —
 *   · 입력은 원문(HTML 또는 평문)과 조달금액이며, 반환은 `{purpose, amount}` 목록이다.
 *   · 원문에 없는 금액은 만들지 않는다(합이 조달금액과 다르면 게이트가 보류로 남긴다).
 *   · 표를 격자로 펼쳐 colspan/rowspan으로 밀린 열을 바로잡는다(`parse/tables.ts` 계약).
 */
import { stripMarkup } from "../format";
import { unitFactorOf } from "../capital-ledger-guards";
import { numericCellValue } from "./normalize";
import { tableGridOf } from "./tables";
import { guardScaledAmount, isPlausibleAmount } from "./amount-guard";
import { FUNDS_TABLE_MATCH_TOL, FUNDS_TOTAL_TOL, PRICE_AMOUNT_TOL } from "./threshold-contracts";

/**
 * 단위 곱셈 직후의 입구 가드(2026-12-08, 클로드 1~3권 검증 ③).
 * 100조를 넘는 값은 단위 오독이다 — 버리고 경고만 남긴다(빈 값이 틀린 값보다 낫다).
 * 조달금액 기준 비율(120%)은 호출부가 알 때만 넘긴다.
 */
function scaledFundItems(items: RawFundItem[], factor: number, reference: number | null = null): RawFundItem[] {
  const guarded: RawFundItem[] = [];
  for (const item of items) {
    const checked = guardScaledAmount(item.amount, factor, reference);
    if (checked.amount === null) {
      console.warn(`[funds] 금액 상한(100조) 초과로 버렸습니다: ${item.purpose} ${item.amount} × ${factor}`);
      continue;
    }
    guarded.push({ purpose: item.purpose, amount: checked.amount });
  }
  return guarded;
}

/**
 * 문서 머리의 `(단위: 백만원)` / `(단위: 억원)`을 읽어 금액 환산 배수를 낸다.
 *
 * 차입금 공시는 표 머리에만 단위를 적고 금액 라벨에는 단위를 붙이지 않는다.
 * 그래서 지엔코 4,150(백만원)을 4,150원으로 저장해 조달금액이 100만 배 작아졌다
 * (2026-11-20 원천차단 4번). 금액 라벨에 `(원)`을 붙인 CB·유상증자 표준 서식은
 * 이미 원 단위이므로 배수를 1로 둔다.
 */
export function documentMoneyMultiplier(text: string): number {
  const unitMatch = text.match(/\(\s*단위\s*[:：]\s*(억\s*원|천\s*만\s*원|백만\s*원|만\s*원|천\s*원|원)\s*\)/);
  if (!unitMatch) return 1;
  const multiplier = unitFactorOf(unitMatch[1]);
  if (multiplier === 1) return 1;
  // `(원)` 표기를 쓰는 서식은 표마다 원 단위이므로 본문 단위 표기를 적용하지 않는다.
  if (/(?:권면|전자등록|모집|매출|발행\s*금액|차입\s*금액|자기\s*자본|합\s*계|총\s*액)\s*\(\s*원\s*\)/.test(text)) return 1;
  return multiplier;
}

/**
 * 자금 사용 목적 — 라벨 사전·표 구조·정정 열 (2026-12-01 전면 보강).
 *
 * 192건 수동 점검에서 드러난 파서 결함 6종을
 * 원인 단위로 고친다.
 *   R1 `기타자금 (원)`처럼 단위 표기가 붙은 라벨이 완전 일치 앵커에 걸려 통째 누락 (33건)
 *   R2 `차환자금`·`연구개발비`·`발행제비용` 미지원 라벨, 회차별 표의 병합 열 (32건)
 *   R3 정정 전·후 열 이중 집계(정확히 2배) (21건)
 *   R4 `자금조달의 목적` 표와 `구체적 사용목적` 절 중복 합산 (12건)
 *   R5 발행제비용이 기타자금으로 둔갑 (23건)
 *   R6 자릿수 결합 오독 (10건)
 *
 * 구조 원칙
 *  - 표는 **격자로 펼쳐** 읽는다(colspan/rowspan). 병합 열이 있으면 열 인덱스가 밀려
 *    엉뚱한 목적에 금액이 붙는다.
 *  - 목적 라벨은 단위 표기(`(원)`)를 떼고 비교한다. 앵커(`^기타$`)만 쓰면 `기타자금 (원)`이 빠진다.
 *  - 1순위는 `자금조달의 목적`·`자금의 사용목적` 절의 표. `구체적 사용목적`·`조달자금의
 *    구체적 사용목적` 절은 1순위 표가 없을 때만 쓴다(같은 금액을 두 번 세지 않는다).
 *  - 정정 공시는 **정정 후** 값만 쓴다. 같은 회차가 두 번 나오면 뒤에 있는 표가 정정 후다.
 *  - 발행제비용은 `기타자금`이 아니라 자기 이름으로 남긴다.
 */
export const FUND_PURPOSE_COLUMNS: Array<{ purpose: string; pattern: RegExp }> = [
  { purpose: "시설자금", pattern: /시설\s*자금|시설\s*증축|설비\s*운영\s*자금/ },
  { purpose: "영업양수자금", pattern: /영업\s*양수\s*(?:자금)?/ },
  { purpose: "채무상환자금", pattern: /채무\s*상환\s*자금|차환\s*자금|차입금\s*상환|사채\s*상환/ },
  { purpose: "타법인 증권 취득자금", pattern: /타법인\s*(?:증권\s*)?취득\s*자금/ },
  { purpose: "발행제비용", pattern: /발행\s*제?\s*비용|발행\s*비용/ },
  { purpose: "운영자금", pattern: /연구\s*개발\s*(?:비|자금)|운영\s*자금/ },
  { purpose: "기타자금", pattern: /^기타(?:\s*자금)?$|기타\s*자금/ },
];

/** 라벨 비교용 정규화 — 단위·괄호 주기(`(원)`, `(단위)`, `(2)`)를 떼고 공백을 하나로. */
export function purposeLabelKey(label: string): string {
  return label
    .replace(/[（(][^）)]{0,12}[）)]/g, " ")
    .replace(/[\s\u00a0·・]+/g, " ")
    .replace(/^[\s\-–—]+|[\s\-–—]+$/g, "")
    .trim();
}

export function fundPurposeOf(label: string): string | null {
  const normalized = purposeLabelKey(label);
  if (!normalized || normalized.length > 24) return null;
  // 2026-12-01: 표 머리행을 셀로 나누면 `기 타`·`차 환 자 금`처럼 **글자 사이에 공백**이 남는다.
  // 공백을 그대로 두고 앵커(`^기타$`)와 비교하면 그 행이 통째로 빠져 사용목적 합계가 짧아지고,
  // 감사는 원문이 맞는데도 '합계 불일치'로 잡혔다(MDS스피어 2005년 14건: 계 150억인데 147.5억).
  // 공백을 지운 형태도 함께 본다.
  const compact = normalized.replace(/\s+/g, "");
  for (const column of FUND_PURPOSE_COLUMNS) {
    if (column.pattern.test(normalized) || column.pattern.test(compact)) return column.purpose;
  }
  return null;
}

/**
 * 표 직전(또는 표 안)의 `(단위 : …)`를 읽어 금액 배수를 낸다 — 없으면 문서 기본 배수.
 *
 * 2026-12-07 P0-1: 반환에 `explicit`을 더한다. 종전에는 `factor = factor !== 1 ? factor : fallbackFactor`
 * 라서 표가 스스로 `(단위: 원)`이라고 밝힌 경우(factor 1)에도 문서 머리의 `(단위: 백만원)`
 * 배수가 덮어썼다. 명시 단위와 추정 단위를 구분해야 보정(±1% 대조)을 추정에만 적용할 수 있다.
 */
export function unitFactorAroundWithKnown(
  document: string,
  index: number,
  fallbackFactor: number,
): { factor: number; explicit: boolean } {
  // 표마다 단위가 다르므로 표 직전의 마지막 표기를 우선한다. 정기보고서·증권신고서는
  // 표 제목과 데이터 행 사이가 길어(섹션 수십 KB) 짧은 창으로는 단위를 놓친다 —
  // 표 앞부분 전체에서 마지막 `(단위 : …)`를 본다.
  const head = stripMarkup(document.slice(0, index));
  const matches = [...head.matchAll(/\(\s*단위\s*[:：]?\s*([^)]*)\)/g)]
    .map((match) => match[1] ?? "")
    .filter((unit) => /원/.test(unit));
  if (matches.length === 0) return { factor: fallbackFactor, explicit: false };
  return { factor: unitFactorOf(matches.at(-1) ?? null), explicit: true };
}

export function tableCellsOf(rowHtml: string): string[] {
  return [...rowHtml.matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
    .map((cell) => stripMarkup(cell[1]).replace(/\s+/g, " ").trim());
}

/**
 * 표를 격자로 펼친다 — colspan/rowspan을 빈 칸으로 채워 열 인덱스를 맞춘다.
 *
 * 회차별 표·정정 전후 표는 머리 셀이 `colspan=2`로 묶여 있어, 병합을 무시하면
 * 데이터 행의 세 번째 값이 두 번째 목적 열에 붙는다(2026-12-01 전수 점검).
 */
export const compactCell = (value: string | undefined): string => (value ?? "").replace(/\s+/g, "");

/** 정정 전·후 열을 가진 표에서 **정정 후** 열의 위치. 없으면 null. */
export function correctionAfterColumn(header: string[]): number | null {
  const after = header.findIndex((cell) => /^정정후$/.test(compactCell(cell)));
  if (after < 0) return null;
  const before = header.findIndex((cell) => /^정정전$/.test(compactCell(cell)));
  return before >= 0 && after < before ? null : after;
}

export type RawFundItem = { purpose: string; amount: number };

/**
 * 표 하나에서 목적별 금액을 읽는다.
 * ① 목적이 **열 머리**인 표(증권신고서 가로 표) ② 목적이 **행 라벨**인 표(주요사항보고서 세로 표).
 */
export function itemsFromTableGrid(grid: string[][]): { items: RawFundItem[]; declaredWon: boolean; purposeLabels: number } {
  const items: RawFundItem[] = [];
  let declaredWon = false;
  let purposeLabels = 0;
  let headerIndex = -1;
  let columns: Array<{ purpose: string; col: number }> = [];
  let valueColumns: number[] | null = null;
  let headerHasRound = false;

  for (let r = 0; r < Math.min(grid.length, 8); r += 1) {
    const cells = grid[r]!;
    const mapped = cells.map((cell) => fundPurposeOf(cell));
    const unique = new Set(mapped.filter((value): value is string => Boolean(value)));
    const hasTotal = cells.some((cell) => /^(?:계|합계|소계)$/.test(compactCell(cell)));
    const hasCorrection = correctionAfterColumn(cells) !== null;
    if (unique.size >= 2 && (hasTotal || hasCorrection || unique.size >= 3)) {
      headerIndex = r;
      columns = mapped
        .map((purpose, col) => (purpose ? { purpose, col } : null))
        .filter((entry): entry is { purpose: string; col: number } => entry !== null);
      headerHasRound = cells.some((cell) => /^회차$/.test(compactCell(cell)));
      const after = correctionAfterColumn(cells);
      valueColumns = after === null ? null : [after, after + 1];
      break;
    }
  }

  if (headerIndex >= 0 && columns.length > 0) {
    const totals = new Map<string, number>();
    let usedRows = 0;
    for (let r = headerIndex + 1; r < grid.length; r += 1) {
      const cells = grid[r]!;
      const first = cells.find((cell) => cell.length > 0) ?? "";
      // 다음 항목(`3. …`)·주석으로 넘어가면 이 표는 끝났다.
      if (/^(?:\d+\.|※|주\s*[1-9)])/.test(first)) break;
      let rowHasValue = false;
      for (const { purpose, col } of columns) {
        const candidateColumns = valueColumns ?? [col];
        for (const valueCol of candidateColumns) {
          const value = numericCellValue(cells[valueCol]);
          if (value === null || value <= 0) continue;
          totals.set(purpose, (totals.get(purpose) ?? 0) + value);
          rowHasValue = true;
          break;
        }
      }
      if (!rowHasValue) continue;
      usedRows += 1;
      // 회차 열이 없는 표는 요약 표다 — 첫 데이터 행만 쓴다(아래 세부 표를 합산하지 않는다).
      if (!headerHasRound) break;
    }
    if (usedRows > 0) {
      declaredWon = grid
        .slice(Math.max(0, headerIndex - 1), headerIndex + 1)
        .some((row) => row.some((cell) => /\(\s*원\s*\)/.test(cell)));
      for (const [purpose, amount] of totals) items.push({ purpose, amount });
      purposeLabels = columns.length;
      return { items, declaredWon, purposeLabels };
    }
  }

  // ② 목적이 행 라벨인 표 — `시설자금 (원) | 500,000,000`
  // 세부내역 열이 있으면 같은 목적이 여러 행(세부 사업)으로 나뉜다 — 행마다 더해야 한다
  // (핑거 20260422000013: 운영자금 AI 연관 신사업 15,000 + 블록체인 15,000 = 30,000백만원).
  const hasDetailColumn = grid.slice(0, 4).some((row) => row.some((cell) => /세부\s*내역|구체적\s*사용/.test(cell)));
  let correctionAfter: number | null = null;
  for (const row of grid.slice(0, 12)) {
    const after = correctionAfterColumn(row);
    if (after !== null) { correctionAfter = after; break; }
  }
  for (const row of grid) {
    if (row.length === 0) continue;
    let labelCol = -1;
    let purpose: string | null = null;
    for (let col = 0; col < row.length; col += 1) {
      const mapped = fundPurposeOf(row[col] ?? "");
      if (mapped) { labelCol = col; purpose = mapped; break; }
    }
    if (!purpose || labelCol < 0) continue;
    purposeLabels += 1;
    if (/\(/.test(row[labelCol] ?? "") && /\(\s*원\s*\)/.test(row[labelCol] ?? "")) declaredWon = true;
    const candidates: number[] = [];
    if (correctionAfter !== null) {
      for (let col = correctionAfter; col < Math.min(row.length, correctionAfter + 3); col += 1) {
        const value = numericCellValue(row[col]);
        if (value !== null && value > 0) { candidates.push(value); break; }
      }
    } else {
      for (let col = labelCol + 1; col < row.length; col += 1) {
        const value = numericCellValue(row[col]);
        if (value !== null && value > 0) candidates.push(value);
      }
    }
    // 같은 목적이 표 안에 두 번(정정 전·후, 과거 실적) 나오면 마지막 값을 쓴다 — 서식의 관례.
    const amount = candidates.at(-1);
    if (amount === undefined) continue;
    const existing = items.findIndex((item) => item.purpose === purpose);
    if (existing >= 0 && hasDetailColumn) items[existing] = { purpose, amount: items[existing]!.amount + amount };
    else if (existing >= 0) items[existing] = { purpose, amount };
    else items.push({ purpose, amount });
  }
  return { items, declaredWon, purposeLabels };
}

export const FUNDS_PRIMARY_HEADING = /자금의\s*사용\s*목적|자금의\s*사용목적|자금\s*사용\s*목적|자금\s*사용목적|자금조달의\s*목적/;
export const FUNDS_DETAIL_HEADING = /구체적\s*사용\s*목적|조달자금의\s*구체적/;

export type FundsTableCandidate = {
  index: number;
  /** 절 표기를 찾았는가 — 찾았으면 그 절, 못 찾았으면 null(표 자체의 목적 라벨 수로 판단). */
  sectionKind: "primary" | "detail" | null;
  purposeLabels: number;
  items: RawFundItem[];
  unitFactor: number;
  unitKnown: boolean;
  /** 표/라벨이 단위를 **명시**했는가(`unitKnown`은 문서 배수 추정까지 포함한다). */
  unitExplicit: boolean;
  trancheKey: string | null;
  /** 같은 표에서 뺀 발행제비용 금액 — 조달금액 대조 시 되더한다(발행제비용은 용도가 아니지만 조달금액에 포함된다). */
  fees?: number;
};

/** 표 앞의 가장 가까운 자금 절 표기 — 1순위(자금의 사용목적/자금조달의 목적)와 세부 절을 가른다. */
export function fundsSectionKind(document: string, index: number): "primary" | "detail" | null {
  const before = stripMarkup(document.slice(Math.max(0, index - 2_500), index));
  const primaryAt = Math.max(
    before.lastIndexOf("자금의 사용목적"),
    before.lastIndexOf("자금의 사용 목적"),
    before.lastIndexOf("자금의 사용목적"),
    before.lastIndexOf("자금 사용 목적"),
    before.lastIndexOf("자금 사용목적"),
    before.lastIndexOf("자금조달의 목적"),
  );
  const detailAt = Math.max(
    before.lastIndexOf("구체적 사용목적"),
    before.lastIndexOf("구체적 사용 목적"),
    before.lastIndexOf("조달자금의 구체적"),
  );
  if (primaryAt < 0 && detailAt < 0) return null;
  if (detailAt > primaryAt) return "detail";
  return "primary";
}

/** 표 앞의 회차 표기(`회차 : 121-2`) — 같은 회차가 두 번(정정 전·후) 나오면 뒤의 표가 정정 후다. */
export function trancheKeyBefore(document: string, index: number): string | null {
  const before = stripMarkup(document.slice(Math.max(0, index - 2_500), index));
  // 표 셀이 나뉘면 `회차 : | 121-2`처럼 구분자 '|'가 끼어든다 — 회차 키를 놓치면
  // 정정 전 표까지 함께 합산해 합계가 어긋난다(LG유플러스 20261015000369).
  const matches = [...before.matchAll(/회\s*차[\s|:：]*(\d+(?:\s*-\s*\d+)?)/g)];
  const last = matches.at(-1);
  return last ? last[1]!.replace(/\s+/g, "") : null;
}

/** 회차 표제(`회차 : 2026-1-1`)의 위치 — 그 뒤에 오는 자금 표가 어느 회차의 것인지 가른다. */
export function trancheCaptionPositions(document: string): Array<{ key: string; index: number }> {
  const out: Array<{ key: string; index: number }> = [];
  for (const table of document.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
    const index = table.index ?? 0;
    const firstRow = [...(table[1] ?? "").matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)][0];
    if (!firstRow) continue;
    const cells = [...firstRow[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
      .map((cell) => stripMarkup(cell[1]).replace(/\s+/g, " ").trim());
    const labelAt = cells.findIndex((cell) => /^회\s*차\s*:?$/.test(cell));
    if (labelAt < 0) continue;
    const value = cells[labelAt + 1]?.replace(/\s+/g, "") ?? "";
    if (!/^\d[\d-]*$/.test(value)) continue;
    // 같은 표제가 회차별 안내 표(V. 자금의 사용목적)에 또 나온다 — 위치를 모두 남겨 표별로 가른다.
    if (out.some((entry) => entry.index === index)) continue;
    out.push({ key: value, index });
  }
  return out;
}

/** 그 회차 블록이 적은 권면(전자등록)총액 — 표에 없으면 null. */
export function trancheIssueAmount(document: string, start: number, end: number): number | null {
  const slice = document.slice(start, Math.min(end, start + 40_000));
  for (const table of slice.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
    const rows = [...(table[1] ?? "").matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map((row) =>
      [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)].map((cell) => stripMarkup(cell[1])),
    );
    for (const row of rows) {
      const labelAt = row.findIndex((cell) => /권면\s*(?:\(\s*전자등록\s*\)\s*)?총액/.test(cell.replace(/\s+/g, " ")));
      if (labelAt < 0) continue;
      const values = row.slice(labelAt + 1).map((cell) => numericCellValue(cell)).filter((value): value is number => value !== null && value > 0);
      if (values.length > 0) return values[0]!;
    }
  }
  return null;
}

/**
 * 다회차 문서(증권신고서·발행조건확정)의 **회차별 자금사용 내역**.
 *
 * 한 공시에 회차가 여러 개면 자금 표도 회차마다 따로 실린다(한양증권 20260915000218:
 * 제2026-1-1~1-4회, 정정 전 30억×4 → 정정 후 50·60·20·20억 = 150억). 예전에는 합계가
 * 조달총액과 맞는 **표 하나**를 골라 1회차 50억만 남기고 나머지 회차 자금을 잃었다.
 * 회차 표제로 표를 갈라 회차별로 남기고, 합계 검산은 호출부(`extractUseOfFundsItems`·
 * `extracted-reconcile`)가 한다.
 */
/**
 * 회차 블록(회차 표제 → 다음 표제) 안의 자금사용 내역만 읽는다.
 * 선언 서식(`시설자금 | … | 계`)은 표 구조로, `구 분 | 금 액` 서식은 목적 라벨 행으로 읽는다.
 */
export function fundsItemsInWindow(
  document: string,
  start: number,
  end: number,
  fallbackFactor: number,
): RawFundItem[] {
  const windowEnd = Math.min(end, start + 25_000);
  const slice = document.slice(start, windowEnd);
  for (const table of slice.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
    const parsed = itemsFromTableGrid(tableGridOf(table[1] ?? ""));
    if (parsed.items.length === 0) continue;
    if (parsed.items.every((item) => item.purpose === "발행제비용")) continue;
    const unit = parsed.declaredWon
      ? { factor: 1, explicit: true }
      : unitFactorAroundWithKnown(slice, table.index ?? 0, fallbackFactor);
    return scaledFundItems(parsed.items, unit.factor);
  }
  return extractUseOfFundsByLabels(slice, fallbackFactor, false).items;
}

export function extractUseOfFundsTranches(
  document: string,
  options: { documentMultiplier?: number } = {},
): Array<{ round: string | null; label: string | null; items: Array<{ purpose: string; amount: number }>; total: number | null; issueAmount: number | null }> {
  const fallbackFactor = options.documentMultiplier && options.documentMultiplier > 1 ? options.documentMultiplier : 1;
  const captions = trancheCaptionPositions(document);
  if (captions.length === 0) return [];
  const byRound = new Map<string, { captionIndex: number; items: RawFundItem[] }>();
  for (let index = 0; index < captions.length; index += 1) {
    const caption = captions[index]!;
    const next = captions[index + 1];
    // 같은 회차가 정정 전·후 두 번 실리면 뒤 블록이 정정 후다 — 나중 표제가 덮어쓴다.
    const items = fundsItemsInWindow(document, caption.index, next?.index ?? caption.index + 40_000, fallbackFactor);
    if (items.length === 0) continue;
    byRound.set(caption.key, { captionIndex: caption.index, items });
  }
  if (byRound.size < 2) return [];
  return [...byRound.entries()].map(([round, entry]) => {
    // 권면총액은 회차 본문 블록에만 있다 — 같은 회차 표제 중 값이 있는 가장 뒤(정정 후) 블록을 쓴다.
    const sameRound = captions.filter((candidate) => candidate.key === round);
    let issueAmount: number | null = null;
    for (const caption of sameRound) {
      const next = captions.find((candidate) => candidate.index > caption.index);
      const found = trancheIssueAmount(document, caption.index, next?.index ?? document.length);
      if (found !== null) issueAmount = found;
    }
    return {
      round,
      label: round,
      items: entry.items.map((item) => ({ purpose: item.purpose, amount: item.amount })),
      total: entry.items.reduce((sum, item) => sum + item.amount, 0),
      issueAmount,
    };
  });
}

export function debugFundsCandidates(document: string, fallbackFactor: number): Array<{ index: number; kind: string | null; labels: number; items: Array<{ purpose: string; amount: number }>; unit: number }> {
  return fundsTableCandidates(document, fallbackFactor).map((candidate) => ({
    index: candidate.index,
    kind: candidate.sectionKind,
    labels: candidate.purposeLabels,
    items: candidate.items,
    unit: candidate.unitFactor,
  }));
}

export function fundsTableCandidates(document: string, fallbackFactor: number): FundsTableCandidate[] {
  const out: FundsTableCandidate[] = [];
  for (const table of document.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
    const index = table.index ?? 0;
    const kind = fundsSectionKind(document, index);
    const grid = tableGridOf(table[1] ?? "");
    // 차입 현황 표(`차입처 | 이자율 | 차입금액`)의 `운영자금`은 자금 용도가 아니라 차입 내역이다
    // (아톤 20251120000549: 차입 5,200,000천원을 조달 자금사용으로 읽었다).
    const head = grid.slice(0, 3).map((row) => row.join(" ")).join(" ");
    if (/차입처|대출기관|이자율|차입금액/.test(head) && !/자금의\s*사용목적|조달자금의\s*구체적|자금용도/.test(head)) continue;
    const parsed = itemsFromTableGrid(grid);
    if (parsed.items.length === 0) continue;
    // 발행제비용 내역 표(`나. 발행제비용의 내역`)와 `자금조달금액` 표(`모집총액 / 발행제비용 /
    // 순 수 입 금`)은 자금 사용목적 표가 아니다 — 합계·비용 행이 용도로 잡히면 같은 돈을 두 번
    // 세거나(유니켐 20251002000458) 조달총액 대신 비용을 용도로 센다(삼성제약 20240207000284:
    // 조달 405.8억인데 자금사용 항목 합계가 발행제비용 8.3억 하나).
    // 발행제비용은 **용도**다 — 자기 이름으로 남긴다(R5). `자금조달금액` 표(모집총액/발행제비용/
    // 순수입금)처럼 발행제비용 행만 있는 표는 위 `전부 발행제비용` 규칙으로 걸러진다.
    const proceedItems = parsed.items.filter((item) => !/순\s*수\s*입\s*금|모집\s*또는\s*매출\s*총액/.test(item.purpose));
    if (proceedItems.length === 0) continue;
    if (proceedItems.every((item) => /발행\s*제\s*비용/.test(item.purpose))) continue;
    const feeAmount = 0;
    // 절 표기가 없어도 목적 열이 3개 이상인 머리 행이 있으면 자금 표로 본다(정기보고서).
    if (kind === null && parsed.purposeLabels < 3) continue;
    if (parsed.declaredWon) {
      out.push({ index, sectionKind: kind, purposeLabels: parsed.purposeLabels, items: proceedItems, unitFactor: 1, unitKnown: true, unitExplicit: true, trancheKey: trancheKeyBefore(document, index), fees: Math.round(feeAmount) });
      continue;
    }
    const unit = unitFactorAroundWithKnown(document, index, fallbackFactor);
    out.push({
      index,
      sectionKind: kind,
      purposeLabels: parsed.purposeLabels,
      items: scaledFundItems(proceedItems, unit.factor),
      unitFactor: unit.factor,
      unitKnown: unit.explicit || fallbackFactor > 1,
      unitExplicit: unit.explicit,
      trancheKey: trancheKeyBefore(document, index),
      fees: Math.round(feeAmount * unit.factor),
    });
  }
  return out;
}

/** 같은 금액 구성인가 — 표지·본문에 같은 표가 두 번 실린 경우를 한 번만 센다. */
export function fundsSignature(items: RawFundItem[]): string {
  return [...items]
    .map((item) => `${item.purpose}:${item.amount}`)
    .sort()
    .join("|");
}

/**
 * 후보 표들을 하나의 목적 목록으로 합친다.
 *  - 1순위 절이 있으면 세부 절은 쓰지 않는다(R4).
 *  - 마지막 블록(정정 후 본문)만 쓴다. 표 사이가 3만 자 넘게 벌어지면 다른 블록이다.
 *  - 같은 회차 키가 또 나오면 뒤의 표로 갈아 끼운다(R3). 키 없는 표는 같은 구성이면 한 번만.
 */
/**
 * 조달금액과 1% 안에서 맞는 **단일 표**의 목적 목록 — 정정 전·후 표를 모두 더해 조달금액을 넘는
 * 서식(HLB 20221129000540: 합계 3,121억 vs 모집총액 2,935억)에서 정답 표를 되찾는 최후 수단.
 */
export function closestFundsTableItems(document: string, funding: number | null): Array<{ purpose: string; amount: number }> {
  if (funding === null || funding <= 0) return [];
  let best: FundsTableCandidate | null = null;
  let bestDiff = Number.POSITIVE_INFINITY;
  for (const candidate of fundsTableCandidates(document, 1)) {
    const total = candidate.items.reduce((sum, item) => sum + item.amount, 0);
    if (total <= 0) continue;
    const diff = Math.abs(total - funding);
    if (diff < bestDiff) { best = candidate; bestDiff = diff; }
  }
  if (!best || bestDiff / funding > PRICE_AMOUNT_TOL) return [];
  return best.items.map((item) => ({ purpose: item.purpose, amount: item.amount }));
}

/**
 * 추정 단위 보정 — **명시 단위가 아닌 표에만**, 조달금액과 1% 이내로 맞는 배수를 채택한다(P0-1).
 *
 * 2026-12-07: 문서 머리의 `(단위: 천원)`을 표에 적용했는데 표 자체가 원 단위 값이거나(한진
 * 20240415001039), 반대로 표 단위를 놓여 1,000배 작은 값이 남는 서식이 있다. 종전에는 배수를
 * 그대로 채택하고 상식 검증이 없어 2경 원이 저장됐다. 이 함수는
 *   ① 명시 단위(`(단위: 원)`·라벨 `(원)`)는 절대 건드리지 않고,
 *   ② 추정 배수만 `{1, 10³, 10⁴, 10⁶, 10⁸}` 중 조달금액과 **1% 이내**로 맞는 값을 채택하며,
 *   ③ 어느 배수도 맞지 않으면 추정 배수가 조달금액의 120%를 넘기는 표만 1배(원문 기재값)로
 *      되돌리고, 나머지는 그대로 둔다 — 합계 검증(`funds_sum_mismatch`)이 보류로 잡는다.
 * "그럴듯한 배수를 임의로 골라 넣는" 일은 하지 않는다.
 */
export function rescaleInferredUnits(candidates: FundsTableCandidate[], funding: number | null): FundsTableCandidate[] {
  if (funding === null || funding <= 0) return candidates;
  const inferred = candidates.filter((candidate) => !candidate.unitExplicit);
  if (inferred.length === 0) return candidates;
  // 추정 단위가 표마다 다르면(예: 한 표는 원, 한 표는 천원) 하나의 배수로 다시 맞추지 않는다.
  if (new Set(inferred.map((candidate) => candidate.unitFactor)).size > 1) return candidates;
  const totalOf = (list: FundsTableCandidate[]): number => list.reduce(
    (sum, candidate) => sum + candidate.items.reduce((itemSum, item) => itemSum + item.amount, 0),
    0,
  );
  const current = totalOf(candidates);
  if (current <= 0) return candidates;
  if (Math.abs(current - funding) / funding <= PRICE_AMOUNT_TOL) return candidates;
  const explicitTotal = totalOf(candidates.filter((candidate) => candidate.unitExplicit));
  const rawInferred = inferred.reduce((sum, candidate) => sum + candidate.items.reduce(
    (itemSum, item) => itemSum + (candidate.unitFactor > 0 ? item.amount / candidate.unitFactor : item.amount),
    0,
  ), 0);
  for (const factor of [1, 1_000, 10_000, 1_000_000, 100_000_000]) {
    if (inferred.every((candidate) => candidate.unitFactor === factor)) continue;
    const candidateTotal = explicitTotal + rawInferred * factor;
    if (candidateTotal > 0 && Math.abs(candidateTotal - funding) / funding <= PRICE_AMOUNT_TOL) {
      return candidates.map((candidate) => {
        if (candidate.unitExplicit || candidate.unitFactor === factor) return candidate;
        const ratio = candidate.unitFactor > 0 ? factor / candidate.unitFactor : 1;
        return {
          ...candidate,
          unitFactor: factor,
          items: candidate.items.map((item) => ({ ...item, amount: Math.round(item.amount * ratio) })),
          fees: candidate.fees === undefined ? undefined : Math.round(candidate.fees * ratio),
        };
      });
    }
  }
  // 어느 배수도 맞지 않는다 — 추정 배수 때문에 표 하나가 조달금액의 120%를 넘으면 1배로 되돌린다.
  return candidates.map((candidate) => {
    if (candidate.unitExplicit || candidate.unitFactor <= 1) return candidate;
    const sum = candidate.items.reduce((itemSum, item) => itemSum + item.amount, 0);
    if (sum <= funding * 1.2) return candidate;
    const ratio = 1 / candidate.unitFactor;
    return {
      ...candidate,
      unitFactor: 1,
      items: candidate.items.map((item) => ({ ...item, amount: Math.round(item.amount * ratio) })),
      fees: candidate.fees === undefined ? undefined : Math.round(candidate.fees * ratio),
    };
  });
}

export function aggregateFundsCandidates(candidates: FundsTableCandidate[], funding: number | null): { items: RawFundItem[]; unitKnown: boolean } {
  candidates = rescaleInferredUnits(candidates, funding);
  const totalOf = (items: RawFundItem[]): number => items.reduce((total, item) => total + item.amount, 0);
  const sumOf = (list: FundsTableCandidate[]): { items: RawFundItem[]; unitKnown: boolean } => {
    const totals = new Map<string, number>();
    // 같은 목적·같은 금액 항목은 **복사본**이다(정정 신고서가 같은 표를 정정사항·본문에 두 번 싣는다).
    // 두 번 더하면 조달금액이 두 배가 된다(미래산업 20241128000532: 시설자금 17,254,477,253 × 2
    // = 34,508,954,506 — 실제 172.5억). 다만 회차(키)가 다르면 같은 금액도 **다른 발행**이다 —
    // 127-1·127-2 각 200억처럼 회차별 표가 같은 금액인 서식을 한 번만 세면 조달금액의 절반이 된다
    // (한진 20260716000533).
    const seenPairsByTranche = new Map<string, Set<string>>();
    let unitKnown = false;
    for (const candidate of list) {
      unitKnown = unitKnown || candidate.unitKnown;
      const scope = candidate.trancheKey ?? "";
      const seenPairs = seenPairsByTranche.get(scope) ?? new Set<string>();
      seenPairsByTranche.set(scope, seenPairs);
      for (const item of candidate.items) {
        const pairKey = `${item.purpose}|${item.amount}`;
        if (seenPairs.has(pairKey)) continue;
        seenPairs.add(pairKey);
        totals.set(item.purpose, (totals.get(item.purpose) ?? 0) + item.amount);
      }
    }
    return {
      items: [...totals.entries()].map(([purpose, amount]) => ({ purpose, amount })),
      unitKnown,
    };
  };
  // 마지막 블록(정정 후 본문)만 — 표 사이가 3만 자 넘게 벌어지면 다른 블록(정정 전/표지)이다.
  const lastBlock = (list: FundsTableCandidate[]): FundsTableCandidate[] => {
    if (list.length === 0) return [];
    let start = list.length - 1;
    for (let i = list.length - 1; i > 0; i -= 1) {
      if (list[i]!.index - list[i - 1]!.index > 30_000) break;
      start = i - 1;
    }
    return list.slice(start);
  };
  // 같은 회차 키가 또 나오면 뒤의 표로 갈아 끼우고(정정 전 → 정정 후), 키 없는 표는
  // 같은 금액 구성이면 한 번만 센다(표지·본문 중복, 여러 회차 합산은 그대로).
  const mergeBlock = (block: FundsTableCandidate[]): FundsTableCandidate[] => {
    const byTranche = new Map<string, FundsTableCandidate>();
    const keyless: FundsTableCandidate[] = [];
    for (const candidate of block) {
      if (candidate.trancheKey) byTranche.set(candidate.trancheKey, candidate);
      else keyless.push(candidate);
    }
    const chosen = [...byTranche.values()];
    const seen = new Set(chosen.map((candidate) => fundsSignature(candidate.items)));
    for (const candidate of keyless) {
      const signature = fundsSignature(candidate.items);
      if (seen.has(signature)) continue;
      seen.add(signature);
      chosen.push(candidate);
    }
    return chosen;
  };
  /**
   * 한 묶음의 표들을 합치되, 조달금액과 맞지 않으면 **단일 표**로 좁힌다.
   *
   * 같은 돈을 원 단위 표와 백만원 단위 표로 두 번 싣는 서식(드래곤플라이 증권신고서)은
   * 두 표를 더하면 정확히 2배가 된다. 조달금액과 일치하는 표 하나가 있으면 그것이 정답이다.
   */
  const resolve = (pool: FundsTableCandidate[]): { items: RawFundItem[]; unitKnown: boolean } => {
    const tables = mergeBlock(lastBlock(pool));
    const merged = sumOf(tables);
    if (funding === null || funding <= 0) return merged;
    if (closeTo(totalOf(merged.items), funding)) {
      /**
       * 합친 값이 10% 안에 들어도 **단일 표가 1% 안에서 맞으면** 그 표가 정답이다 — 정정 전·후
       * 표처럼 같은 목적의 다른 금액 표가 둘 다 남아 합치면 4% 넘게 부푸는 서식이 있다
       * (비보존제약 20260106000525: 25,815,000,000 + 901,000,000과 1,182,000,000 + 1,182,132,390).
       */
      let closest: FundsTableCandidate | null = null;
      let closestDiff = Number.POSITIVE_INFINITY;
      for (const table of tables) {
        // 발행제비용은 용도가 아니지만 조달금액에는 포함된다 — 같은 표의 발행제비용을 되더해 대조한다.
        const diff = Math.abs(totalOf(table.items) + (table.fees ?? 0) - funding);
        if (diff < closestDiff) { closest = table; closestDiff = diff; }
      }
      if (closest && closestDiff / funding <= PRICE_AMOUNT_TOL && Math.abs(totalOf(merged.items) - funding) / funding > PRICE_AMOUNT_TOL) {
        return sumOf([closest]);
      }
      /**
       * 1% 안에서 맞는 표가 없어도, **단일 표가 합친 값보다 조달금액에 가깝다면** 두 표는 같은
       * 자금계획을 다른 깊이로 적은 것이다 — 합치면 같은 돈을 두 번 센다(지니너스 20210923000278:
       * 표준 `자금의 사용목적` 표 471.2억 + 서술형 `자금의 사용계획` 표 87.7억 = 525.7억 vs 조달 494억).
       */
      if (closest && Math.abs(totalOf(merged.items) - funding) / funding > PRICE_AMOUNT_TOL
        && closestDiff < Math.abs(totalOf(merged.items) - funding)) {
        return sumOf([closest]);
      }
      return merged;
    }
    let best: FundsTableCandidate | null = null;
    let bestDiff = Number.POSITIVE_INFINITY;
    for (const table of tables) {
      const diff = Math.abs(totalOf(table.items) - funding);
      if (diff < bestDiff) { best = table; bestDiff = diff; }
    }
    // 단일 표가 더 가까우면 그 표만(같은 돈을 단위만 바꿔 두 번 적은 서식),
    // 여러 표를 더한 값이 더 가까우면 합계(발행제비용 표가 따로 떨어진 서식).
    if (best && bestDiff < Math.abs(totalOf(merged.items) - funding)) return sumOf([best]);
    // 회차 표 여러 개에서 한 회차만 빠진 경우(표 사이 3만 자 규칙에 걸린 표)도 합쳐 본다.
    const all = mergeBlock(pool);
    const mergedAll = sumOf(all);
    // 회차 키가 같아 하나만 남겼는데 그 표가 정정본이 아니라 **다른 표**(자금조달 내역·사용내역)일 수 있다.
    // 그때는 키 무시 합계가 조달금액에 더 가깝다 — 조달금액을 기준으로 더 가까운 쪽을 쓴다.
    const noDedupe = sumOf(lastBlock(pool));
    let best2 = merged;
    for (const option of [mergedAll, noDedupe]) {
      if (Math.abs(totalOf(option.items) - funding) < Math.abs(totalOf(best2.items) - funding)) best2 = option;
    }
    return best2;
  };

  const strictPrimary = candidates.filter((candidate) => candidate.sectionKind === "primary");
  if (strictPrimary.length > 0) {
    const base = resolve(strictPrimary);
    if (funding === null || funding <= 0 || closeTo(totalOf(base.items), funding)) return base;
    // 같은 블록 안에서 절 표기를 놓친 표(제목이 멀리 있는 회차 표)까지 넣어 본다 —
    // 회차 표 하나만 남아 합계가 모자라는 서식(20261015000362 제121-2회)이 있다.
    const nearby = candidates.filter((candidate) => candidate.sectionKind === null
      && strictPrimary.some((primary) => Math.abs(primary.index - candidate.index) <= 30_000));
    const pool = [...strictPrimary, ...nearby].sort((left, right) => left.index - right.index);
    const widened = resolve(pool);
    const bestOf = (list: FundsTableCandidate[]): FundsTableCandidate | null => {
      let best: FundsTableCandidate | null = null;
      let bestDiff = Number.POSITIVE_INFINITY;
      for (const candidate of list) {
        const diff = Math.abs(totalOf(candidate.items) - funding);
        if (diff < bestDiff) { best = candidate; bestDiff = diff; }
      }
      return best;
    };
    const candidatesForPick = Math.abs(totalOf(widened.items) - funding) < Math.abs(totalOf(base.items) - funding) ? widened : base;
    // 구간 표기가 `1순위`로 잘못 붙은 다른 절의 표보다, 합계가 조달금액과 맞는 표(절 표기 없음)가
    // 정답인 경우가 있다(파인메딕스 20251215000243: 조달목적 1,183,377,000 vs 구체적사용목적 3억).
    if (Math.abs(totalOf(candidatesForPick.items) - funding) / funding > FUNDS_TABLE_MATCH_TOL) {
      const outsider = bestOf(candidates.filter((candidate) => candidate.sectionKind !== "primary"));
      if (outsider && Math.abs(totalOf(outsider.items) - funding) / funding <= FUNDS_TABLE_MATCH_TOL) return sumOf([outsider]);
    }
    return candidatesForPick;
  }
  // 절 표기가 없는 서식(주요사항보고서 정형 표는 제목이 `<BR/>`로 쪼개져 있다)은
  // 목적 라벨을 가장 많이 담은 표 하나를 그 문서의 자금 표로 본다.
  const weak = candidates.filter((candidate) => candidate.sectionKind === null);
  if (weak.length > 0) {
    // 본문 목적 표가 여러 개면 합계가 조달금액과 맞는 표를 먼저 본다 — 구체적 사용목적
    // 연도별 표(300,000천원)를 조달목적 표(1,183,377,000원)보다 먼저 집지 않도록.
    if (funding !== null && funding > 0) {
      let closest: FundsTableCandidate | null = null;
      let closestDiff = Number.POSITIVE_INFINITY;
      for (const candidate of weak) {
        const diff = Math.abs(totalOf(candidate.items) - funding);
        if (diff < closestDiff) { closest = candidate; closestDiff = diff; }
      }
      if (closest && closestDiff / funding <= FUNDS_TABLE_MATCH_TOL) return sumOf([closest]);
    }
    let best = weak[0]!;
    for (const candidate of weak) {
      if (candidate.purposeLabels > best.purposeLabels) best = candidate;
    }
    return sumOf([best]);
  }
  const detail = candidates.filter((candidate) => candidate.sectionKind === "detail");
  return resolve(detail);
}

export type UseOfFundsResult = { items: RawFundItem[]; unitKnown: boolean };

/** 목적 라벨 행 폴백(표 제목이 멀거나 표 밖 문단인 서식) — 표 단위를 함께 적용한다. */
export function extractUseOfFundsByLabels(
  document: string,
  fallbackFactor: number,
  requirePurposeHeading = false,
): UseOfFundsResult {
  const items: RawFundItem[] = [];
  let unitKnown = fallbackFactor > 1;
  /**
   * `자금의 사용목적`·`자금조달의 목적` 절의 표를 먼저 본다 — 표제 없이 행만 보고 읽으면
   * 다른 절(차입 현황·과거 실적)의 같은 이름 행을 먼저 집는다(파인메딕스 20251215000243:
   * 조달목적 1,183,377,000 대신 다른 표의 300,000,000). 표제 표에 없을 때만 전문을 다시 훑는다.
   */
  const tables = [...document.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)];
  const primaryTables = tableHeadingPass(document, tables);
  // 증권신고서는 과거 `자금조달 실적` 표를 현재 용도로 오인하지 않도록 표제 표만 쓴다.
  for (const pass of (requirePurposeHeading ? [primaryTables] : [primaryTables, tables])) {
  for (const { purpose, pattern } of FUND_PURPOSE_COLUMNS) {
    if (items.some((item) => item.purpose === purpose)) continue;
    let found: { purpose: string; amount: number } | null = null;
    for (const table of pass) {
      const tableIndex = table.index ?? 0;
      const grid = tableGridOf(table[1] ?? "");
      // 차입 현황 표(`차입처 | 이자율 | 차입금액`)의 `운영자금`은 자금 **용도가 아니라 차입 내역**이다
      // (아톤 20251120000549: 단기차입 5,200백만원을 조달 자금사용으로 읽었다).
      const headText = grid.slice(0, 3).map((row) => row.join(" ")).join(" ");
      if (/차입처|대출기관|이자율|차입금액/.test(headText) && !/자금의\s*사용목적|조달자금의\s*구체적|자금용도/.test(headText)) continue;
      // `자금조달금액` 표(`모집(매출)총액 / 발행제비용 / 순 수 입 금`)는 자금조달 **내역**이지 용도가 아니다 —
      // 발행제비용 행을 용도로 읽으면 조달총액 대신 비용이 자금사용 항목이 된다(삼성제약 20240207000284:
      // 조달 405.8억 신고서의 자금사용 합계가 발행제비용 8.3억). `순 수 입 금` 행은 표 아래쪽에 있다.
      const headWide = grid.slice(0, 8).map((row) => row.join(" ")).join(" ");
      if (/순\s*수\s*입\s*금/.test(headWide) && /발행\s*제?\s*비용/.test(headWide)) continue;
      let correctionAfter: number | null = null;
      for (const row of grid.slice(0, 12)) {
        const after = correctionAfterColumn(row);
        if (after !== null) { correctionAfter = after; break; }
      }
      /** 같은 표에서 같은 용도가 여러 행(연도별)에 나뉘면 합계 칸으로 더한다. */
      let tableTotal: number | null = null;
      let tableUnit: { factor: number; explicit: boolean } | null = null;
      for (const row of grid) {
        const firstNonEmpty = row.findIndex((cell) => cell.trim().length > 0);
        const labelIndex = row.findIndex((cell) => pattern.test(purposeLabelKey(cell)) && purposeLabelKey(cell).length <= 16);
        if (labelIndex < 0) continue;
        // 용도 라벨은 원칙적으로 행 첫 칸이다 — 내역·거래처 칸의 `운영자금(*1)`은 용도가 아니다.
        // 다만 셀 전체가 용도 이름뿐이면(과거 실적 표의 `… | 시설자금 | 20,700 | 시설자금 | 2,571`)
        // 그 열도 용도다(HLB 합병 신고서 자금조달 실적).
        const rawCell = (row[labelIndex] ?? "").trim().replace(/\s+/g, "");
        const compactPurpose = purpose.replace(/\s+/g, "");
        const exactPurposeCell = rawCell === compactPurpose || rawCell === `${compactPurpose}(원)`;
        if (firstNonEmpty >= 0 && labelIndex !== firstNonEmpty && !exactPurposeCell) continue;
        const candidates: number[] = [];
        if (correctionAfter !== null) {
          const value = numericCellValue(row[correctionAfter]);
          if (value !== null && value > 0) candidates.push(value);
        } else {
          for (let col = labelIndex + 1; col < row.length; col += 1) {
            const value = numericCellValue(row[col]);
            if (value !== null && value > 0) candidates.push(value);
          }
        }
        const raw = candidates.at(-1);
        if (raw === undefined) continue;
        const labelDeclaresWon = /\(\s*원\s*\)/.test(row[labelIndex] ?? "");
        const unit = labelDeclaresWon
          ? { factor: 1, explicit: true }
          : unitFactorAroundWithKnown(document, tableIndex, fallbackFactor);
        unitKnown = unitKnown || unit.explicit;
        tableUnit = unit;
        tableTotal = (tableTotal ?? 0) + raw;
      }
      if (tableTotal !== null && tableUnit) {
        found = { purpose, amount: Math.round(tableTotal * tableUnit.factor) };
      }
      if (found) break;
    }
    if (found) items.push(found);
  }
  }
  return { items, unitKnown };
}

/** `자금의 사용목적`·`자금조달의 목적` 표제가 바로 앞에 있는 표만 고른다. */
export function tableHeadingPass(document: string, tables: IterableIterator<RegExpMatchArray> | RegExpMatchArray[]): RegExpMatchArray[] {
  const out: RegExpMatchArray[] = [];
  for (const table of tables) {
    const tableIndex = table.index ?? 0;
    if (FUNDS_PRIMARY_HEADING.test(stripMarkup(document.slice(Math.max(0, tableIndex - 6_000), tableIndex)))) out.push(table);
  }
  return out;
}

export function closeTo(value: number, target: number): boolean {
  return target > 0 && Math.abs(value - target) / target <= 0.1;
}

/**
 * 표기·추정 배수가 조달금액과 어긋나면 합계를 대조해 배수를 바로잡는다(원장 단위 검증과 같은 규칙).
 * 항목 하나가 조달금액보다 터무니없이 크면(자릿수 결합 오독) 그 항목은 버린다.
 */
export function reconcileUseOfFunds(
  items: RawFundItem[],
  fundingAmount: number | null,
): RawFundItem[] {
  if (items.length === 0 || !fundingAmount || fundingAmount <= 0) return items;
  const sum = items.reduce((total, item) => total + item.amount, 0);
  if (sum <= 0) return items;
  for (const factor of [1_000_000, 10_000_000, 100_000_000, 10_000, 1_000]) {
    if (closeTo(sum * factor, fundingAmount)) {
      return items.map((item) => ({ ...item, amount: Math.round(item.amount * factor) }));
    }
    if (closeTo(sum / factor, fundingAmount)) {
      return items.map((item) => ({ ...item, amount: Math.round(item.amount / factor) }));
    }
  }
  // 합계가 조달금액의 2배 안팎이면 같은 표를 두 번 센 것이다 — 목적별로 큰 값만 남긴다.
  if (items.length > 1 && closeTo(sum / 2, fundingAmount)) {
    const kept: RawFundItem[] = [];
    for (const item of items) {
      if (kept.some((other) => other.purpose === item.purpose)) continue;
      kept.push(item);
    }
    const keptSum = kept.reduce((total, item) => total + item.amount, 0);
    if (closeTo(keptSum, fundingAmount)) return kept;
  }
  return items;
}

/**
 * 자금 사용 목적별 금액의 단일 진입점.
 * ① 절 표기로 1순위/세부 절을 가른 표를 구조로 읽고 ② 없으면 목적 라벨 행을 읽는다.
 * 조달금액이 있으면 합계를 대조해 배수를 검증하고, 1억 이상 조달 공시에서 100만원 미만으로
 * 남는 항목은 단위를 잘못 읽은 것이므로 버린다(화면에 `2,571원` 같은 값이 남지 않게).
 * 항목 하나가 조달금액의 1.5배를 넘으면 자릿수 결합 오독이다 — 그 항목만 버린다.
 */
export function extractUseOfFundsItems(
  document: string,
  options: { fundingAmount?: number | null; documentMultiplier?: number } = {},
): Array<{ purpose: string; amount: number }> {
  /**
   * `4. 자금조달의 목적` 칸이 모두 `-`인 서식(회생채권 출자전환 등)은 자금 사용 목적이 없다.
   * 그런데 문서 다른 표의 숫자를 자금 항목으로 읽어 `기타자금 85,555,418원` 같은 유령 항목이 남았다
   * (EDGC 20260323000010). 이때는 항목을 만들지 않는다.
   */
  const fundsSectionEmpty = (() => {
    const plain = stripMarkup(document);
    const start = plain.search(/4\.\s*자금\s*조달의\s*목적/);
    if (start < 0) return false;
    const tail = plain.slice(start);
    const end = tail.search(/5\.\s*증자\s*방식|5\.\s*사채의\s*이율/);
    const section = end > 0 ? tail.slice(0, end) : tail.slice(0, 600);
    const values = [...section.matchAll(/(?:시설자금|영업양수자금|운영자금|채무상환자금|타법인\s*증권\s*취득자금|기타자금)\s*\(원\)\s*\|?\s*([^|\n]*)/g)]
      .map((match) => (match[1] ?? "").trim());
    return values.length > 0 && values.every((value) => value === "" || value === "-" || value === "－");
  })();
  if (fundsSectionEmpty) return [];
  // 정기보고서(사업·반기·분기보고서)는 자금조달 공시가 아니다 — 재무제표의 현금흐름 항목을
  // 자금사용으로 읽으면 `기타자금 280억` 같은 유령 항목이 생긴다(다보링크 20260814001763 반기보고서).
  if (/사업보고서|반기보고서|분기보고서/.test(stripMarkup(document.slice(0, 4_000)).replace(/\s+/g, ""))) return [];
  const fallbackFactor = options.documentMultiplier && options.documentMultiplier > 1
    ? options.documentMultiplier
    : 1;
  const funding = options.fundingAmount ?? null;
  /**
   * 문서 전체 단위 표기(`(단위: 천원)`)는 **추정**이다 — 자금사용 표가 스스로 `(단위: 원)`을 밝힌
   * 서식에 그 추정을 적용하면 정답 표가 1,000배로 부풀어 후보 비교에서 밀리고, 재무 주석의
   * 엉뚱한 표가 조달금액에 맞아 떨어진다(메디콕스 20210223003411: 정답 표 33,862,500,000원 vs
   * 문서 단위 적용 21,096,000,000원). 원 단위로 읽은 표의 합계가 조달금액과 맞으면 그쪽이 정답이다.
   */
  const structured = (() => {
    const withDocumentUnit = aggregateFundsCandidates(fundsTableCandidates(document, fallbackFactor), funding);
    if (fallbackFactor <= 1 || funding === null || funding <= 0) return withDocumentUnit;
    const totalOf = (items: RawFundItem[]): number => items.reduce((total, item) => total + item.amount, 0);
    if (Math.abs(totalOf(withDocumentUnit.items) - funding) / funding <= FUNDS_TABLE_MATCH_TOL) return withDocumentUnit;
    const plain = aggregateFundsCandidates(fundsTableCandidates(document, 1), funding);
    return Math.abs(totalOf(plain.items) - funding) / funding <= FUNDS_TABLE_MATCH_TOL ? plain : withDocumentUnit;
  })();
  /**
   * 다회차 문서는 합계가 조달총액과 맞는 **표 하나**를 고르면 다른 회차의 자금을 잃는다
   * (한양증권 20260915000218: 5개 표 중 1회차 50억만 채택). 회차별로 묶은 자금의 합이
   * 조달총액에 더 가까우면 회차별 합을 쓴다 — 회차 구분은 `useOfFundsTranches`에 남는다.
   */
  const trancheRollup = (() => {
    if (funding === null || funding <= 0) return null;
    const tranches = extractUseOfFundsTranches(document, { documentMultiplier: fallbackFactor });
    if (tranches.length < 2) return null;
    const totals = new Map<string, number>();
    for (const tranche of tranches) {
      for (const item of tranche.items) totals.set(item.purpose, (totals.get(item.purpose) ?? 0) + item.amount);
    }
    const items = [...totals.entries()].map(([purpose, amount]) => ({ purpose, amount }));
    const sum = items.reduce((total, item) => total + item.amount, 0);
    const currentSum = structured.items.reduce((total, item) => total + item.amount, 0);
    if (sum <= 0) return null;
    if (Math.abs(sum - funding) >= Math.abs(currentSum - funding)) return null;
    return { items, tranches };
  })();
  // 문서 머리의 표제로 판단한다 — 본문에 `증권신고서`가 언급되는 유상증자결정까지 잡지 않게.
  const isProspectus = stripMarkup(document.slice(0, 4_000)).replace(/\s+/g, "").includes("증권신고서");
  const result = trancheRollup
    ? { items: trancheRollup.items, unitKnown: true }
    : structured.items.length > 0
      ? structured
      : extractUseOfFundsByLabels(document, fallbackFactor, isProspectus);
  // 자릿수 결합 오독(테라젠이텍스 기타자금 3.6조)은 **다른 항목 합계가 조달금액과 맞을 때만** 버린다 —
  // 조달금액 자체가 잘못 읽힌 문서(유니켐 6.1억)에서 멀쩡한 항목을 잃지 않게.
  const magnitudeChecked = (() => {
    if (funding === null || funding <= 0 || result.items.length < 2) return result.items;
    const outlier = result.items.find((item) => item.amount > funding * 10);
    if (!outlier) return result.items;
    const rest = result.items.filter((item) => item !== outlier);
    const restSum = rest.reduce((total, item) => total + item.amount, 0);
    return closeTo(restSum, funding) ? rest : result.items;
  })();
  const reconciled = reconcileUseOfFunds(magnitudeChecked, funding);
  // 입구 상한(100조) — 단위 오독으로 생긴 비상식 금액은 저장하지 않는다(2026-12-08 ③).
  const plausible = reconciled.filter((item) => {
    if (isPlausibleAmount(item.amount)) return true;
    console.warn(`[funds] 금액 상한(100조) 초과 항목을 버렸습니다: ${item.purpose} ${item.amount}`);
    return false;
  });
  // 같은 목록 안에서 자릿수가 튀는 값은 단위 오독이다 — 큰 값이 있으면 작은 값을 버리고,
  // 단위 표기를 본 적이 없는데 전부 100만원 미만이면 목록 전체를 버린다.
  const hasCredibleAmount = plausible.some((item) => item.amount >= 100_000_000);
  if (hasCredibleAmount) {
    // 목적 라벨이 원문에 없는 항목은 다른 표에서 잘못 읽은 것이다(다우기술 20261127001813:
    // 운영자금 1,000억 증권신고서에 `기타자금 983만원` 유령 항목).
    const plain = stripMarkup(document).replace(/\s+/g, "");
    // 조달금액의 1% 이상인 항목은 라벨 표기가 조금 달라도 살린다(증권신고서의 `기타`·`임상/연구개발자금` 등).
    // 작은 항목만 원문 라벨 존재를 요구한다 — `기타자금 983만원` 같은 유령을 거르는 용도다
    // (다우기술 20261127001813: 운영자금 1,000억 증권신고서에 기타자금 983만원).
    const labelPresent = (purpose: string): boolean => plain.includes(purpose.replace(/\s+/g, ""));
    const labelVerified = plausible.filter((item) => (funding !== null && funding > 0 && item.amount >= funding * FUNDS_TOTAL_TOL)
      || labelPresent(item.purpose));
    const kept = labelVerified.length > 0 ? labelVerified : plausible;
    return kept.filter((item) => item.amount >= 1_000_000);
  }
  if (plausible.length > 0 && plausible.every((item) => item.amount < 1_000_000) && !result.unitKnown) return [];
  return plausible;
}
