/**
 * v2.2.5(REV224-M03·EXT-V224-14) — 가격 **업무 역할** 근거(PriceEvidence)와 숫자 토큰 경계 도우미.
 *
 * 왜 —
 *   숫자가 문서 어딘가에 있다는 사실(부분 문자열 포함)이나 다른 역할의 같은 숫자(전환가액·주식수 등)만으로
 *   발행가·표지 단가를 채우면 오염된다. 여기서는 라벨의 업무 역할(issue-price·conversion-price 등)과
 *   사건·증권 귀속(eventId·securityId), 출처(sourceId), 적격성을 함께 보존한다.
 */
import { currencySectionAt } from "./structured-fields/funding";
import { TEXT_FALLBACK_COVER_UNIT_DISTANCE, TEXT_FALLBACK_ISSUE_PRICE_DISTANCE } from "./threshold-contracts";
import type { ScopeIdentity } from "./scope-identity";

/**
 * v2.2.6(U-R1d): 가격 근거의 귀속 스코프 — 실제 사건·증권 식별자(고정 `current-event`/`current-security`
 * 문자열을 쓰지 않는다). 값이 비어 있으면 근거를 만들지 않는다.
 */
export type PriceScope = Pick<ScopeIdentity, "eventId" | "securityId">;

/** v2.2.5(P08): 정확한 숫자 토큰 경계 — `110,000` 안의 `10,000` 부분 문자열을 맞추지 않는다. */
export const quoteForRegExp = (value: string): string => value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
export const hasNumberToken = (haystack: string, formatted: string): boolean =>
  new RegExp(`(?<![\\d,])${quoteForRegExp(formatted)}(?![\\d,])`).test(haystack);
export const hasNumberOfValue = (haystack: string, value: number): boolean =>
  hasNumberToken(haystack, value.toLocaleString("en-US")) || hasNumberToken(haystack, String(value));

/**
 * D-03 P2-A(EXT-P1-01): 정정 비교표의 열 의미·주식종류·물리 셀 경로 — 내부 근거 전용(공개 계약 아님).
 *  · revisionSide: 정정 비교표의 `정정 전`/`정정 후` 열에서 이 셀이 어느 쪽인가.
 *    정정 전(BEFORE) 값은 현재 사건의 발행가 근거가 될 수 없다(현재 값은 정정 후).
 *  · shareClass: `보통주식 (원)`·`기타주식 (원)` 처럼 어느 주식종류의 가격 칸인가.
 */
export type PriceRevisionSide = "AFTER" | "BEFORE" | "NOT_APPLICABLE" | "UNKNOWN";
export type PriceShareClass = "COMMON" | "PREFERRED" | "OTHER" | "UNKNOWN";

/**
 * v2.2.5(REV224-M03·EXT-V224-14) — 가격 **업무 역할**을 가진 원천 근거.
 * 숫자가 문서 어딘가에 있다는 사실이 아니라, 그 숫자가 어떤 역할(발행가·전환가 등)의 칸에 기재됐다는 근거다.
 * D-03 P2-A: 물리 표 셀에서 만든 근거는 revisionSide·shareClass·headerPath·tableId를 함께 보존한다.
 */
export interface PriceEvidence {
  readonly value: number;
  readonly role: "issue-price" | "conversion-price" | "share-count" | "reference" | "par-value";
  readonly eventId: string;
  readonly securityId: string;
  readonly sourceId: string;
  readonly eligibility: "eligible" | "excluded" | "undetermined";
  readonly revisionSide?: PriceRevisionSide;
  readonly shareClass?: PriceShareClass;
  readonly headerPath?: readonly string[];
  readonly tableId?: string;
  readonly cellId?: string;
}

// D-03 P2-A: `1주당 발행가액은 3,650원…` 같은 문장형 라벨도 같은 역할 어휘로 본다(`1주당` 포함).
const ISSUE_PRICE_LABEL = "(?:1차|2차|3차|최종|확정|예정)?\\s*(?:신주\\s*)?(?:발행|모집|공모)(?:\\s*\\(\\s*매출\\s*\\))?\\s*가(?:액|격)|(?:확정|최종)\\s*가액|(?:1\\s*)?주당\\s*(?:발행|모집)?\\s*가액|단가";
const CONVERSION_PRICE_LABEL = "(?:전환|행사|교환)\\s*가액";
const REFERENCE_LABEL = "유통\\s*주식수|발행\\s*주식\\s*총수|기준\\s*주가|시가\\s*총액|액면\\s*가액|주당\\s*액면\\s*가액";

export function collectPriceEvidence(text: string, scope: PriceScope): PriceEvidence[] {
  const out: PriceEvidence[] = [];
  if (!scope || !scope.eventId.trim() || !scope.securityId.trim()) return out;
  const lines = text.split("\n");
  const lineOffsets: number[] = [];
  {
    let acc = 0;
    for (const line of lines) { lineOffsets.push(acc); acc += line.length + 1; }
  }
  // 라벨과 숫자 사이 간격은 표 구분자·괄호·단위(`(원)`·`원`)·`주당`·조사(`은`·`는`·`이`·`가` 등)만 허용한다.
  // `1주당 발행가액은 3,650원…`(유상증자 발행가액 안내공시 문장형)을 잡기 위한 최소한의 연결어다.
  const VALUE_TAIL = "^(?:[^0-9가-힣]|원|주당|은|는|이|가|을|를|으로|로|의){0,16}?(?<![\\d,])([\\d,]{3,})(?![\\d,])(?!\\s*(?:년|월|일|%|％|주|회|개|명|건))";
  /** 라벨이 **칸의 시작**(표 셀 `| 라벨` 또는 줄머리)에 오는지 — 문장 속 인용(`…의 발행가액 1,167원`)은 가격 후보가 아니다. */
  const cellStartPrefix = /^\s*\|?\s*(?:주당\s*)?(?:\d+(?:-\d+)?\.|[①-⑳]|\(\d+\)|[-·•])?\s*$/;
  const scan = (labelSource: string, role: PriceEvidence["role"], tag: string): void => {
    const labelRe = new RegExp(`(?<![가-힣A-Za-z])(?:${labelSource})`, "g");
    const tailRe = new RegExp(VALUE_TAIL);
    for (let i = 0; i < lines.length; i += 1) {
      const line = lines[i]!;
      for (const match of line.matchAll(labelRe)) {
        const labelIndex = match.index ?? 0;
        if (!cellStartPrefix.test(line.slice(0, labelIndex))) continue;
        const afterLabel = line.slice(labelIndex + match[0].length);
        // 같은 줄의 라벨 뒤 또는 다음 줄(셀 안 `<P>` 줄바꿈)에서 숫자를 찾는다.
        let valueMatch = afterLabel.match(tailRe);
        if (!valueMatch && i + 1 < lines.length && !/[0-9가-힣]/.test(afterLabel)) {
          const nextLine = lines[i + 1]!;
          // 다음 줄 전체가 값 칸이어야 한다(`| 2,655 |`).
          if (/^\s*\|?\s*(?:[^0-9가-힣]|원){0,8}?(?<![\d,])([\d,]{3,})(?![\d,])\s*\|?\s*$/.test(nextLine)) {
            valueMatch = nextLine.match(tailRe);
          }
        }
        if (!valueMatch) continue;
        const value = Number((valueMatch[1] ?? "").replace(/,/g, ""));
        if (!Number.isFinite(value) || value <= 0) continue;
        const index = lineOffsets[i]! + (valueMatch ? labelIndex : 0);
        const section = currencySectionAt(text, Math.min(index, text.length));
        out.push({
          value,
          role,
          eventId: scope.eventId,
          securityId: scope.securityId,
          sourceId: `${tag}:${index}`,
          eligibility: section.foreignEvent ? "excluded" : "eligible",
          revisionSide: "NOT_APPLICABLE",
          shareClass: "UNKNOWN",
        });
      }
    }
  };
  scan(ISSUE_PRICE_LABEL, "issue-price", "issue-price");
  scan(CONVERSION_PRICE_LABEL, "conversion-price", "conversion-price");
  scan(REFERENCE_LABEL, "reference", "reference");
  return out;
}

/* ── D-03 P2-A(EXT-P1-01): 물리 표 셀 가격 근거 ──────────────────────────────────────────────
 *
 * 왜 —
 *   `collectPriceEvidence`는 펼친 **텍스트 줄**에서 역할 어휘(`신주 발행가액` 등)를 찾는다. 정정 유상증자
 *   비교표는 물리 셀이 `보통주식 (원) | 1,527 | 보통주식 (원) | 1,387` 처럼 주식종류·단위만 적고
 *   상위 절 제목(`6. 신주 발행가액`)이 정정표에서는 생략되는 서식이 있다 — 텍스트 스캐너는 이 칸에서
 *   가격 근거를 하나도 만들지 못했고, v2.2.5(REV224-M03)의 supportsIssuePrice 게이트가 정상 정정 후
 *   발행가(1,387)를 통째로 거절했다(20260916000351, dart-template 58·60).
 *
 * 계약 —
 *   · 물리 표(TR/TD, ROWSPAN/COLSPAN)를 격자로 복원해 셀의 열 위치를 얻는다.
 *   · `정정 전`/`정정 후` 열 머리글은 **열 위치가 아니라 머리글 문구**로 의미를 정한다(열 순서 반전 허용).
 *   · 상위 절 제목·행 라벨에서 가격 **업무 역할**을 판정한다 — 액면가액(par-value)·전환/행사/교환가액
 *     (conversion-price)·기준주가(reference)가 먼저 걸리면 발행가로 승격하지 않는다.
 *   · 유상증자 문서의 정정 비교표에서만 상위 제목 없이 주식종류 `(원)` 행(보통주식·기타주식·우선주식)을
 *     발행가 후보로 인정한다(DART 유상증자결정 서식의 `신주 발행가액` 하위 행).
 *   · 같은 값이 다른 역할에 반복돼도 역할별로 독립된 근거를 만든다(PR-15).
 */
export interface TablePriceEvidenceOptions {
  /** 주식 발행(유상증자) 문서일 때만 주식종류 `(원)` 행을 발행가 후보로 인정한다. */
  readonly equityRightsIssue?: boolean;
}

interface PhysicalCell {
  readonly text: string;
  readonly row: number;
  readonly col: number;
  readonly rowSpan: number;
  readonly colSpan: number;
}
interface PhysicalTable {
  readonly id: string;
  readonly grid: Array<Array<PhysicalCell | null>>;
}

const squashCell = (text: string): string => text.replace(/\s+/g, "");

function cellPlainText(raw: string): string {
  return raw
    .replace(/<[^>]+>/g, " ")
    .replace(/&nbsp;|&#160;/gi, " ")
    .replace(/&cr;/gi, " ")
    .replace(/&amp;/gi, "&")
    .replace(/\s+/g, " ")
    .trim();
}

/** 중첩 표를 안쪽부터 평문화한다 — 바깥 표의 행·열만 남기고, 칸 안 표의 글자는 보존한다. */
function flattenInnerTables(html: string): string {
  let current = html;
  for (let pass = 0; pass < 5; pass += 1) {
    const next = current.replace(/<TABLE\b[^>]*>((?:(?!<TABLE\b)[\s\S])*?)<\/TABLE\s*>/gi, (_match, inner: string) => ` ${cellPlainText(inner)} `);
    if (next === current) break;
    current = next;
  }
  return current;
}

function topLevelTableHtml(html: string): string[] {
  const out: string[] = [];
  const tags = /<TABLE\b[^>]*>|<\/TABLE\s*>/gi;
  let depth = 0;
  let start = -1;
  for (const match of html.matchAll(tags)) {
    const opening = !/^<\s*\//.test(match[0]);
    if (opening) {
      if (depth === 0) start = (match.index ?? 0) + match[0].length;
      depth += 1;
    } else if (depth > 0) {
      depth -= 1;
      if (depth === 0 && start >= 0) {
        out.push(html.slice(start, match.index));
        start = -1;
      }
    }
  }
  return out;
}

function parsePhysicalTable(html: string, id: string): PhysicalTable {
  const flat = flattenInnerTables(html);
  const grid: Array<Array<PhysicalCell | null>> = [];
  const occupied = new Set<string>();
  const rows = [...flat.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR\s*>/gi)];
  rows.forEach((rowMatch, r) => {
    grid[r] = grid[r] ?? [];
    let cursor = 0;
    for (const cellMatch of rowMatch[1]!.matchAll(/<(TD|TH|TE|TU)\b([^>]*)>([\s\S]*?)<\/\1\s*>/gi)) {
      const attrs = cellMatch[2] ?? "";
      const spanOf = (name: string): number => {
        const raw = Number(attrs.match(new RegExp(`\\b${name}\\s*=\\s*["']?(\\d+)`, "i"))?.[1] ?? 1);
        return Number.isFinite(raw) ? Math.max(1, Math.min(50, raw)) : 1;
      };
      const rowSpan = spanOf("ROWSPAN");
      const colSpan = spanOf("COLSPAN");
      while (occupied.has(`${r}:${cursor}`)) cursor += 1;
      const cell: PhysicalCell = { text: cellPlainText(cellMatch[3] ?? ""), row: r, col: cursor, rowSpan, colSpan };
      for (let dr = 0; dr < rowSpan && r + dr < 500; dr += 1) {
        for (let dc = 0; dc < colSpan; dc += 1) {
          const rr = r + dr;
          const cc = cursor + dc;
          occupied.add(`${rr}:${cc}`);
          grid[rr] = grid[rr] ?? [];
          grid[rr]![cc] = cell;
        }
      }
      cursor += colSpan;
    }
  });
  return { id, grid };
}

function uniqueRowCells(gridRow: Array<PhysicalCell | null> | undefined): PhysicalCell[] {
  const seen = new Set<PhysicalCell>();
  const out: PhysicalCell[] = [];
  for (const cell of gridRow ?? []) {
    if (cell && !seen.has(cell)) {
      seen.add(cell);
      out.push(cell);
    }
  }
  return out;
}

function strictCellNumber(text: string): number | null {
  const match = text.trim().match(/^(-?[\d,]+(?:\.\d+)?)\s*(?:원)?$/);
  if (!match) return null;
  const value = Number(match[1]!.replace(/,/g, ""));
  return Number.isFinite(value) ? value : null;
}

const REVISION_BEFORE_HEADER = /^(?:정정)?전\)?$/;
const REVISION_AFTER_HEADER = /^(?:정정)?후\)?$/;
const PAR_VALUE_ROLE_LABEL = /액면\s*가액|액면\s*가(?:격)?/;
const CONVERSION_ROLE_LABEL = /(?:전환|행사|교환)\s*가(?:액|격)/;
const REFERENCE_ROLE_LABEL = /기준\s*주가|기준\s*가격|기준\s*가액|시가\s*총액|유통\s*주식수|발행\s*주식\s*총수|종가/;
const ISSUE_ROLE_LABEL = /(?:1차|2차|3차|최종|확정|예정)?\s*(?:신주\s*)?(?:발행|모집|공모)(?:\s*\(\s*매출\s*\))?\s*가(?:액|격)|(?:확정|최종)\s*가액|주당\s*(?:발행|모집)?\s*가액|단가/;
const SHARE_CLASS_WON_LABEL = /^(?:보통주식|보통주|우선주식|우선주|기타주식|기타주|종류주식)\(원\)$/;

function classifyTablePriceRole(pathTexts: readonly string[], options: TablePriceEvidenceOptions): PriceEvidence["role"] | null {
  for (const text of pathTexts) {
    if (PAR_VALUE_ROLE_LABEL.test(text)) return "par-value";
    if (CONVERSION_ROLE_LABEL.test(text)) return "conversion-price";
    if (REFERENCE_ROLE_LABEL.test(text)) return "reference";
    if (ISSUE_ROLE_LABEL.test(text)) return "issue-price";
  }
  if (options.equityRightsIssue === true && pathTexts.some((text) => SHARE_CLASS_WON_LABEL.test(squashCell(text)))) {
    // 유상증자 정정 비교표에서 상위 절 제목이 생략된 주식종류 `(원)` 행 — DART 서식의 `신주 발행가액` 하위 행이다.
    // 액면가액·기준주가·전환가액 등 다른 가격 역할 어휘가 경로에 있으면 위에서 이미 그 역할로 판정됐다.
    return "issue-price";
  }
  return null;
}

function tableShareClass(labelTexts: readonly string[]): PriceShareClass {
  for (const text of labelTexts) {
    const squashed = squashCell(text);
    if (!SHARE_CLASS_WON_LABEL.test(squashed)) continue;
    if (/^(?:보통주식|보통주)\(원\)$/.test(squashed)) return "COMMON";
    if (/^(?:우선주식|우선주)\(원\)$/.test(squashed)) return "PREFERRED";
    return "OTHER";
  }
  return "UNKNOWN";
}

function revisionSideOfCell(
  cell: PhysicalCell,
  beforeCols: ReadonlySet<number>,
  afterCols: ReadonlySet<number>,
  rowCells: readonly PhysicalCell[],
): PriceRevisionSide {
  let inBefore = false;
  let inAfter = false;
  for (let c = cell.col; c < cell.col + cell.colSpan; c += 1) {
    if (beforeCols.has(c)) inBefore = true;
    if (afterCols.has(c)) inAfter = true;
  }
  if (inAfter && !inBefore) return "AFTER";
  if (inBefore && !inAfter) return "BEFORE";
  if (inBefore && inAfter) return "UNKNOWN";
  // 값이 열 머리글 바로 아래가 아니라 반복된 행 라벨 뒤에 놓인 서식(`보통주식 (원) | 1,527 | 보통주식 (원) | 1,387`):
  // 왼쪽에서 가장 가까운 정정 열 머리글의 의미를 따르되, 그 사이에 다른 숫자 셀이 있으면 귀속을 확정하지 않는다.
  let nearestCol = -1;
  let nearestSide: PriceRevisionSide = "UNKNOWN";
  for (let c = cell.col - 1; c >= 0; c -= 1) {
    if (beforeCols.has(c)) { nearestCol = c; nearestSide = "BEFORE"; break; }
    if (afterCols.has(c)) { nearestCol = c; nearestSide = "AFTER"; break; }
  }
  if (nearestCol >= 0 && nearestSide !== "UNKNOWN") {
    const intervening = rowCells.some((other) => other !== cell && other.col > nearestCol && other.col < cell.col && strictCellNumber(other.text) !== null);
    if (!intervening) return nearestSide;
  }
  return "UNKNOWN";
}

/**
 * 물리 표에서 가격 근거(PriceEvidence)를 만든다 — 정정 비교표의 `정정 전/후` 열과 행·열 제목을 복원한다.
 * 호출자는 현재 사건 구역 HTML(과거 인용 Z90-2 제외)을 넘긴다.
 */
export function collectTablePriceEvidence(
  html: string,
  scope: PriceScope,
  options: TablePriceEvidenceOptions = {},
): PriceEvidence[] {
  const out: PriceEvidence[] = [];
  if (!html || !scope || !scope.eventId.trim() || !scope.securityId.trim()) return out;
  const tables = topLevelTableHtml(html).map((inner, index) => parsePhysicalTable(inner, `t${index}`));
  for (const table of tables) {
    // 1) 정정 비교표인가 — `정정 전`·`정정 후` 열 머리글이 같은 머리글 행에 있어야 한다.
    let headerRow = -1;
    const beforeCols = new Set<number>();
    const afterCols = new Set<number>();
    let tableTitle: string[] = [];
    for (let r = 0; r < table.grid.length; r += 1) {
      const rowCells = uniqueRowCells(table.grid[r]);
      if (rowCells.length === 0) continue;
      const before = new Set<number>();
      const after = new Set<number>();
      for (const cell of rowCells) {
        const text = squashCell(cell.text);
        const side = REVISION_BEFORE_HEADER.test(text) ? "BEFORE" : REVISION_AFTER_HEADER.test(text) ? "AFTER" : null;
        if (!side) continue;
        for (let c = cell.col; c < cell.col + cell.colSpan; c += 1) {
          if (side === "BEFORE") before.add(c);
          else after.add(c);
        }
      }
      if (before.size > 0 && after.size > 0) {
        headerRow = r;
        for (const c of before) beforeCols.add(c);
        for (const c of after) afterCols.add(c);
        tableTitle = rowCells
          .filter((cell) => {
            const text = squashCell(cell.text);
            if (REVISION_BEFORE_HEADER.test(text) || REVISION_AFTER_HEADER.test(text)) return false;
            // 역할 어휘가 붙은 머리글 칸(`6. 신주 발행가액` 등)은 ROWSPAN 이 덮는 행에만 적용되는 절 제목이다 —
            // 전역 표 제목으로 삼으면 아래의 주식수 행까지 발행가 역할로 오인된다(PR-11).
            if (PAR_VALUE_ROLE_LABEL.test(text) || CONVERSION_ROLE_LABEL.test(text) || REFERENCE_ROLE_LABEL.test(text) || ISSUE_ROLE_LABEL.test(text)) return false;
            return true;
          })
          .map((cell) => cell.text.trim())
          .filter((text) => text.length > 0);
        break;
      }
    }
    if (headerRow < 0) continue;
    // 머리글 행 위의 표제 행(단일 칸)도 상위 제목 경로에 넣는다.
    for (let r = 0; r < headerRow; r += 1) {
      for (const cell of uniqueRowCells(table.grid[r])) {
        if (cell.text.trim().length > 0 && strictCellNumber(cell.text) === null) tableTitle.push(cell.text.trim());
      }
    }
    let sectionHeader = "";
    // 2) 머리글 아래의 데이터 행 — 행 라벨·절 제목으로 가격 역할을 판정한다.
    for (let r = headerRow + 1; r < table.grid.length; r += 1) {
      const rowCells = uniqueRowCells(table.grid[r]);
      if (rowCells.length === 0) continue;
      const numericCells = rowCells.filter((cell) => strictCellNumber(cell.text) !== null);
      const labelCells = rowCells.filter((cell) => strictCellNumber(cell.text) === null && cell.text.trim().length > 0);
      const hasShareClassLabel = rowCells.some((cell) => SHARE_CLASS_WON_LABEL.test(squashCell(cell.text)));
      // 절 제목 행(값 칸이 없고 단일 제목 또는 번호·역할 어휘가 있는 행)
      if (numericCells.length === 0 && !hasShareClassLabel) {
        const headerText = labelCells.map((cell) => cell.text.trim()).join(" ").trim();
        if (headerText && (rowCells.length === 1 || /^\|?\s*\d+(?:-\d+)?\./.test(headerText) || PAR_VALUE_ROLE_LABEL.test(headerText) || CONVERSION_ROLE_LABEL.test(headerText) || REFERENCE_ROLE_LABEL.test(headerText) || ISSUE_ROLE_LABEL.test(headerText))) {
          sectionHeader = headerText;
        }
        continue;
      }
      if (numericCells.length === 0) continue;
      const labelTexts = labelCells.map((cell) => cell.text.trim());
      const pathTexts = [...labelTexts.slice().reverse(), sectionHeader, ...tableTitle.slice().reverse()].filter((text) => text.length > 0);
      const role = classifyTablePriceRole(pathTexts, options);
      if (!role) continue;
      const shareClass = tableShareClass(labelTexts);
      for (const cell of numericCells) {
        const value = strictCellNumber(cell.text);
        if (value === null || value <= 0) continue;
        if ((role === "issue-price" || role === "par-value" || role === "conversion-price" || role === "reference") && (value < 100 || value > 5_000_000)) continue;
        const side = revisionSideOfCell(cell, beforeCols, afterCols, rowCells);
        out.push({
          value,
          role,
          eventId: scope.eventId,
          securityId: scope.securityId,
          sourceId: `table-price:${table.id}:r${r}:c${cell.col}`,
          eligibility: "eligible",
          revisionSide: side,
          shareClass,
          headerPath: pathTexts,
          tableId: table.id,
          cellId: `r${r}c${cell.col}`,
        });
      }
    }
  }
  return out;
}

/**
 * D-03 P2-R1-B(PX-02): 조립 단계에서 **동일 사건 가격 근거 충돌**로 발행가를 보류(issuePrice=null)한 사실을
 *   정렬 단계(`alignIssuePriceWithFunding`)에 전달하는 내부 표식(비열거 Symbol — 공개 structured 계약 불변).
 *   표식이 없으면 정렬 단계가 null 을 "발견 못함"으로 보고 조달금액÷주식수로 다시 채워 충돌 보류가 사라진다.
 */
export const ISSUE_PRICE_CONFLICT_HOLD = Symbol.for("pickle.dart-bot.issuePriceConflictHold.v1");
export function markIssuePriceConflictHold(structured: object | null | undefined): void {
  if (!structured || typeof structured !== "object") return;
  try {
    Object.defineProperty(structured, ISSUE_PRICE_CONFLICT_HOLD, { value: true, enumerable: false, configurable: true, writable: true });
  } catch {
    // 동결·비확장 객체에는 붙이지 못한다 — 호출부는 값(null)만으로도 보류를 유지한다.
  }
}
export function isIssuePriceConflictHold(structured: object | null | undefined): boolean {
  return Boolean(structured && typeof structured === "object" && (structured as Record<symbol, unknown>)[ISSUE_PRICE_CONFLICT_HOLD] === true);
}

/**
 * D-03 P2-R1-B(PX-04): 현재 사건 구역의 **비정정** 표에서 `신주 발행가액` 라벨 행이 적은 발행가 값들.
 *   · 정정 비교표(`정정 전`/`정정 후` 머리글)는 제외한다 — 그 표의 값은 `resolveTableIssuePriceEvidence` 가
 *     정정 단계(전/후) 의미와 함께 다룬다.
 *   · 목적: 상류 추출 `raw` 가 연도와 같은 숫자(예: 2,025원)라는 이유만으로 연도로 오인되지 않도록
 *     **현재 사건 자기 가격 행의 근거**를 판별한다.
 */
export function currentIssuePriceRowValues(html: string): number[] {
  const out: number[] = [];
  if (!html) return out;
  const tables = topLevelTableHtml(html).map((inner, index) => parsePhysicalTable(inner, `own${index}`));
  for (const table of tables) {
    let isCorrectionTable = false;
    for (const row of table.grid) {
      for (const cell of uniqueRowCells(row)) {
        const text = squashCell(cell.text);
        if (REVISION_BEFORE_HEADER.test(text) || REVISION_AFTER_HEADER.test(text)) isCorrectionTable = true;
      }
    }
    if (isCorrectionTable) continue;
    for (const row of table.grid) {
      const cells = uniqueRowCells(row);
      if (!cells.some((cell) => ISSUE_ROLE_LABEL.test(cell.text))) continue;
      for (const cell of cells) {
        if (ISSUE_ROLE_LABEL.test(cell.text)) continue;
        const value = strictCellNumber(cell.text);
        if (value !== null && value >= 100 && value <= 5_000_000) out.push(value);
      }
    }
  }
  return [...new Set(out)];
}

/**
 * D-03 P2-A: `supportsIssuePrice`가 지지 근거로 쓸 수 있는 발행가 근거만 고른다.
 *  · 정정 전(BEFORE)·귀속 미확정(UNKNOWN) 열은 현재 사건의 발행가 근거가 아니다.
 *  · 다른 역할(전환가액·액면가액·기준주가)은 역할이 달라 제외한다.
 *  · 주식종류 분리: 보통주 가격 근거가 있으면 보통주만, 없을 때만 기타·우선주 근거를 본다.
 */
export function issuePriceSupportCandidates(candidates: readonly PriceEvidence[], scope: PriceScope): PriceEvidence[] {
  const eventId = scope?.eventId ?? "";
  const securityId = scope?.securityId ?? "";
  if (!eventId.trim() || !securityId.trim()) return [];
  const sameScope = candidates.filter((candidate) => candidate.eventId === eventId
    && candidate.securityId === securityId
    && candidate.sourceId.trim().length > 0);
  const usable = sameScope.filter((candidate) => candidate.role === "issue-price"
    && candidate.eligibility === "eligible"
    && candidate.revisionSide !== "BEFORE"
    && candidate.revisionSide !== "UNKNOWN");
  const common = usable.filter((candidate) => (candidate.shareClass ?? "UNKNOWN") === "COMMON" || (candidate.shareClass ?? "UNKNOWN") === "UNKNOWN");
  if (common.length > 0) return common;
  return usable.filter((candidate) => candidate.shareClass === "PREFERRED" || candidate.shareClass === "OTHER");
}

export interface IssuePriceEvidenceResolution {
  readonly status: "resolved" | "conflict" | "none";
  readonly value: number | null;
  readonly values: readonly number[];
  /** 같은 표에서 `정정 전` 열에 있던 발행가 후보 값 — 상류 추출이 정정 전 값을 집었는지 판별에 쓴다(PR-11). */
  readonly beforeValues: readonly number[];
}

/**
 * 물리 표에서 나온 발행가 근거 후보의 충돌 검사 — 정정 후 적격 후보가 하나의 값이면 확정, 서로 다르면 경합(보류).
 * 산술 정합성(조달금액÷주식수)과 무관하게 **원문 셀 값 자체**를 후보로 본다(원문 보존 — PR-14).
 */
export function resolveTableIssuePriceEvidence(candidates: readonly PriceEvidence[], scope: PriceScope): IssuePriceEvidenceResolution {
  const tableEligible = issuePriceSupportCandidates(candidates, scope).filter((candidate) => candidate.tableId !== undefined);
  const values = [...new Set(tableEligible.map((candidate) => candidate.value))].sort((a, b) => a - b);
  const eventId = scope?.eventId ?? "";
  const securityId = scope?.securityId ?? "";
  const sameScope = candidates.filter((candidate) => candidate.eventId === eventId
    && candidate.securityId === securityId
    && candidate.sourceId.trim().length > 0);
  const beforeAll = sameScope.filter((candidate) => candidate.role === "issue-price"
    && candidate.eligibility === "eligible"
    && candidate.revisionSide === "BEFORE"
    && candidate.tableId !== undefined);
  const beforeCommon = beforeAll.filter((candidate) => (candidate.shareClass ?? "UNKNOWN") === "COMMON" || (candidate.shareClass ?? "UNKNOWN") === "UNKNOWN");
  const beforeValues = [...new Set((beforeCommon.length > 0 ? beforeCommon : beforeAll).map((candidate) => candidate.value))].sort((a, b) => a - b);
  if (values.length === 1) return { status: "resolved", value: values[0]!, values, beforeValues };
  if (values.length > 1) return { status: "conflict", value: null, values, beforeValues };
  return { status: "none", value: null, values: [], beforeValues };
}

/**
 * v2.2.5(REV224-M03) — `supportsIssuePrice` 계약. 업무 역할·사건/증권 귀속·출처·적격성을 함께 확인한다.
 * 자격 있는 근거가 하나 이상 있고, 미확정(material undetermined) 근거가 없으며, 자격 근거가 모두 기대값일 때만 참이다.
 */
export function supportsIssuePrice(
  expected: number,
  scope: PriceScope,
  candidates: readonly PriceEvidence[],
  text = "",
): boolean {
  const eventId = scope?.eventId ?? "";
  const securityId = scope?.securityId ?? "";
  if (!eventId.trim() || !securityId.trim()) return false;
  const sameScope = candidates.filter((candidate) => candidate.eventId === eventId
    && candidate.securityId === securityId
    && candidate.sourceId.trim().length > 0);
  // D-03 P2-A: 정정 전 열(BEFORE)·귀속 미확정 열(UNKNOWN)·다른 주식종류 근거는 발행가 지지로 쓰지 않는다.
  const eligible = issuePriceSupportCandidates(candidates, scope);
  if (eligible.length > 0) {
    if (sameScope.some((candidate) => candidate.role === "issue-price" && candidate.eligibility === "undetermined")) return false;
    // 라벨 역할 기반 텍스트 원천에는 정정 전·후·예정·확정 값이 함께 실릴 수 있다 — 그중 **기대값을 지지하는
    // 적격 원천이 하나 이상** 있으면 지지로 본다(값 경합의 판정은 상류 구조화 추출의 결정이 맡는다).
    if (eligible.some((candidate) => candidate.value === expected)) return true;
  }
  // 폴백(문장형 서식): 발행가 역할 어휘 뒤 40자 안의 정확한 숫자 토큰만 지지로 본다 —
  // 전환가액 등 다른 역할 숫자(EXT-V224-14)와 부분 문자열은 여전히 배제한다.
  if (text.length > 0) {
    for (const token of [expected.toLocaleString("en-US"), String(expected)]) {
      // P-6: 40자는 업무 귀속 입증이 아니라 **탐색 한계**다(역할·사건 경계는 supports* 계약이 따로 강제한다).
      const pattern = new RegExp(`(?:발행\\s*가액|모집\\s*가액|공모\\s*가(?:액|격)|주당\\s*(?:발행|모집)?\\s*가액)[\\s\\S]{0,${TEXT_FALLBACK_ISSUE_PRICE_DISTANCE}}?(?<![\\d,])${quoteForRegExp(token)}(?![\\d,])`);
      if (pattern.test(text)) return true;
    }
  }
  return false;
}

/**
 * v2.2.5(REV224-M03) — 표지 단가 지지. 발행가(issue-price) 역할 원천을 우선 확인하고, 전환사채 신고서처럼
 * 표지 `종류 및 수`가 전환주식수인 서식에서는 전환가(conversion-price) 역할 원천까지 같은 가격 근거로 본다.
 * 주식수·기준주가·액면가액 등 다른 역할의 같은 숫자는 근거로 쓰지 않는다.
 */
export function supportsCoverUnitPrice(
  expected: number,
  scope: PriceScope,
  candidates: readonly PriceEvidence[],
  text = "",
): boolean {
  const eventId = scope?.eventId ?? "";
  const securityId = scope?.securityId ?? "";
  if (!eventId.trim() || !securityId.trim()) return false;
  const sameScope = candidates.filter((candidate) => candidate.eventId === eventId
    && candidate.securityId === securityId
    && candidate.sourceId.trim().length > 0
    && (candidate.role === "issue-price" || candidate.role === "conversion-price"));
  const eligible = sameScope.filter((candidate) => candidate.eligibility === "eligible");
  if (sameScope.some((candidate) => candidate.eligibility === "undetermined")) return false;
  // 표지 단가 지지도 같은 원칙 — 기대 단가를 지지하는 적격 가격 역할 원천이 하나 이상.
  if (eligible.some((candidate) => candidate.value === expected)) return true;
  // 폴백(표지 문장형 서식): 정확한 숫자 토큰이 **가격 역할 어휘**(가액·가격·단가·주당·공모가) 바로 뒤에
  // 있을 때만 지지로 본다 — 다른 역할 숫자(`유통주식수 110,000주`)나 부분 문자열은 여전히 배제한다.
  if (text.length > 0) {
    const tokens = [expected.toLocaleString("en-US"), String(expected)];
    for (const token of tokens) {
      // P-6: 80자는 업무 귀속 입증이 아니라 **탐색 한계**다.
      const pattern = new RegExp(`(?:가액|가격|단가|주당|공모가|발행가)[\\s\\S]{0,${TEXT_FALLBACK_COVER_UNIT_DISTANCE}}?(?<![\\d,])${quoteForRegExp(token)}(?![\\d,])`);
      if (pattern.test(text)) return true;
    }
  }
  return false;
}

