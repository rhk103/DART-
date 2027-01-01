/**
 * 정정사항 표 파서 (dart-client에서 분리, 2026-12-02).
 *
 * 책임 — `정정 전/후` 표를 찾아 항목(field·before·after·reason)으로 만든다.
 * 값의 실존·각주 라벨·중복·무변경 판정은 `parse/guards.sanitizeCorrectionItems`가 맡는다.
 */
import { correctionSanitizeEligibility, sanitizeCorrectionItems, type CorrectionItem } from "./guards";
import { stripMarkupText } from "./normalize";

export function cleanCorrectionReason(reason: string): string {
  let s = reason
    .replace(/<[^>]+>/g, " ")
    .replace(/&nbsp;|&#160;/gi, " ")
    .replace(/[\r\n\t]+/g, " ")
    .replace(/\s+/g, " ")
    .trim();
  s = s.replace(/따른([가-힣])/g, "따른 $1");
  s = s.replace(/([가-힣]{2,})(추가|변경|수정|신설|삭제)/g, "$1 $2");
  s = s.replace(/최초\s*발행\s*가\s*액/g, "최초발행가액");
  s = s.replace(/발행\s*대상\s*자/g, "발행대상자");
  // DART 표 헤더가 셀 단위로 쪼개져 "정 정 전"처럼 들어오는 경우를 정상 표기로 되돌린다.
  s = s.replace(/정\s*정\s*(전|후)/g, "정정 $1");
  // 2026-12-01 지엔코 20261201000356: 표 머리행이 셀 단위로 쪼개져 사유 칸에
  // `정정 전`·`전`·`후` 같은 **머리글이 사유로** 들어왔다. 머리글은 사유가 아니므로 버린다.
  if (CORRECTION_HEADER_WORDS.test(s.replace(/\s+/g, ""))) return "";
  return s.replace(/\s+/g, " ").trim();
}

/** 사유 칸에 섞여 들어오는 표 머리글 — 사유가 아니다. */
export const CORRECTION_HEADER_WORDS = /^(?:정정)?(?:전|후)$|^(?:정정)?(?:항목|사항|구분)$/;

/**
 * 칸 안에 또 다른 표를 넣은 서식(정정사항 표의 `정정 전`·`정정 후` 칸 등)에서 안쪽 표를 평문으로 펀다.
 * 중첩 표의 `</TR>`이 바깥 행을 먼저 끝내 행·열이 밀려나는 것을 막는다(한주에이알티 20260731000458:
 * 정정 후 주식수 649,350 대신 정정 전 580,551이 정정 후 값으로 읽혔다).
 */
export function flattenNestedTables(html: string): string {
  let flattened = html;
  for (let pass = 0; pass < 3; pass += 1) {
    const next = flattened.replace(/<TABLE\b[^>]*>((?:(?!<TABLE\b)[\s\S])*?)<\/TABLE>/gi, (_match, inner: string) => {
      const text = String(inner).replace(/<[^>]+>/g, " ").replace(/&nbsp;|&#160;/gi, " ").replace(/\s+/g, " ").trim();
      return `<P>${text}</P>`;
    });
    if (next === flattened) break;
    flattened = next;
  }
  return flattened;
}

/**
 * 최상위 표의 내부 HTML 목록.
 *
 * 예전에는 `/<TABLE[^>]*>([\s\S]*?)<\/TABLE>/g`로 잘랐다. 정정사항 표가 정정 전·후 칸 안에
 * 또 다른 표를 넣는 서식(엑셀세라퓨틱스 20261124000227·판타지오 20261007000352)에서는
 * 안쪽 `</TABLE>`에서 먼저 끊겨 표가 반쪽만 잡혔다. 그래서 칸·행이 밀리고, 정정사유가
 * `정정 전` 칸 자리로 밀려 들어갔다(2026-12-03 1건 단위 대조 R5).
 * 여기서는 표 여닫는 횟수를 세어 **바깥 표의 경계**를 찾는다.
 */
function topLevelTableRanges(html: string): Array<{ start: number; end: number; inner: string }> {
  const out: Array<{ start: number; end: number; inner: string }> = [];
  const tags = /<TABLE\b[^>]*>|<\/TABLE>/gi;
  let depth = 0;
  let start = -1;
  for (let match = tags.exec(html); match; match = tags.exec(html)) {
    const opening = !/^<\s*\//.test(match[0]);
    if (opening) {
      if (depth === 0) start = match.index + match[0].length;
      depth += 1;
    } else if (depth > 0) {
      depth -= 1;
      if (depth === 0 && start >= 0) {
        out.push({ start, end: match.index, inner: html.slice(start, match.index) });
        start = -1;
      }
    }
  }
  return out;
}

/** v2.2.4(P01/N1) — 원문 HTML 에서의 셀 범위(문서 오프셋, inner HTML). */
export interface CorrectionCellRange {
  readonly start: number;
  readonly end: number;
}

/**
 * v2.2.4(P01/N1) — 정정표 항목의 **원천 셀 위치**.
 *
 * `afterText` 를 문서에서 다시 검색해 위치를 복원하지 않는다(같은 금액이 타 사건 절에도 있으면
 * 그 절의 통화·환율을 끌어온다). 값이 각주 확장으로 대체됐으면 `expanded: true` 이고 셀 범위는 null 이다.
 */
export interface LocatedCorrectionEntry {
  /** v2.2.5(EXT-V224-07): 후보별 불변 식별자 — 정제 전후를 잇는 근거 ID. */
  readonly evidenceId: string;
  readonly item: CorrectionItem;
  readonly fieldLabel: string;
  readonly fieldRange: CorrectionCellRange | null;
  readonly beforeRange: CorrectionCellRange | null;
  readonly afterRange: CorrectionCellRange | null;
  readonly rowStart: number | null;
  readonly rowEnd: number | null;
  readonly expanded: boolean;
  /** v2.2.5(EXT-V224-07): 정제 결과 — null 이면 공개 항목으로 유지, 문자열이면 제외 사유 코드. */
  readonly sanitizeCode: string | null;
  /** 업무 적격성 — 표시용 정제(unchanged·duplicate)만 eligible, 나머지 제외는 excluded. */
  readonly eligibility: "eligible" | "excluded";
}

interface RawCorrectionCell {
  readonly start: number;
  readonly end: number;
  readonly text: string;
}

interface RawCorrectionRow {
  readonly start: number;
  readonly end: number;
  readonly cells: RawCorrectionCell[];
}

/**
 * v2.2.5(REV224-M02) — HTML 오프셋이 속한 **표 행의 범위**를 찾는다(대소문자·중첩 표 무관).
 *
 * `lastIndexOf("<TR")` 로 재탐색하던 종전 방식은 소문자 `<tr>`·중첩 표에서 위치를 잃고
 * 그 실패를 offset 0(문서 처음)으로 바꿔 타 사건 절의 통화 선언을 결합했다. 여기서는 태그를
 * 문서 처음부터 훑어 열린 행 스택을 유지하므로, 위치를 못 찾으면 `null`(unlocated)을 돌려준다 —
 * 위치 없음은 문서 처음이 아니다.
 */
export function htmlRowRangeAt(html: string, htmlIndex: number): { rowStart: number; rowEnd: number } | null {
  if (!Number.isSafeInteger(htmlIndex) || htmlIndex < 0 || htmlIndex > html.length) return null;
  const tags = /<\s*(?:TR|\/TR|TABLE|\/TABLE)\b[^>]*>/gi;
  const openRows: Array<{ depth: number; start: number }> = [];
  let depth = 0;
  let cursor = 0;
  for (let match = tags.exec(html); match; match = tags.exec(html)) {
    if (match.index > htmlIndex) break;
    cursor = match.index + match[0].length;
    const tag = match[0];
    if (/^<\s*TABLE\b/i.test(tag)) { depth += 1; continue; }
    if (/^<\s*\/TABLE/i.test(tag)) {
      depth = Math.max(0, depth - 1);
      while (openRows.length > 0 && openRows.at(-1)!.depth > depth) openRows.pop();
      continue;
    }
    if (/^<\s*\/TR/i.test(tag)) {
      if (openRows.length > 0) openRows.pop();
      continue;
    }
    // 여는 <TR> — htmlIndex 가 이 태그 뒤에 있으면 이 행이 htmlIndex 를 담고 있을 수 있다.
    if (/^<\s*TR\b/i.test(tag)) openRows.push({ depth, start: match.index });
  }
  const innermost = openRows.at(-1);
  if (!innermost) return null;
  const rowStart = innermost.start;
  if (htmlIndex < rowStart) return null;
  // 같은 표 깊이의 닫는 </TR> 을 찾는다 — 중첩 표의 </TR> 은 바깥 행을 닫지 않는다.
  const forward = /<\s*(?:TR|\/TR|TABLE|\/TABLE)\b[^>]*>/gi;
  forward.lastIndex = Math.max(cursor, htmlIndex);
  let innerDepth = 0;
  for (let match = forward.exec(html); match; match = forward.exec(html)) {
    const tag = match[0];
    if (/^<\s*TABLE\b/i.test(tag)) { innerDepth += 1; continue; }
    if (/^<\s*\/TABLE/i.test(tag)) { innerDepth = Math.max(0, innerDepth - 1); continue; }
    if (innerDepth > 0) continue;
    if (/^<\s*\/TR/i.test(tag)) return { rowStart, rowEnd: match.index + tag.length };
  }
  return null;
}

/**
 * 최상위 표 하나의 행·셀을 **원본 HTML 오프셋**과 함께 읽는다.
 * 중첩 표의 `<TR>`/`<TD>` 는 바깥 행·셀에 섞지 않는다(깊이 추적).
 */
function rawRowsOfTable(document: string, innerStart: number, innerEnd: number, cellText: (raw: string) => string): RawCorrectionRow[] {
  const rows: RawCorrectionRow[] = [];
  const tags = /<TR\b[^>]*>|<\/TR>|<TABLE\b[^>]*>|<\/TABLE>|<(?:TD|TH|TE|TU)\b[^>]*>|<\/(?:TD|TH|TE|TU)>/gi;
  tags.lastIndex = innerStart;
  let tableDepth = 0;
  let inRow = false;
  let rowStart = -1;
  let cellStart = -1;
  let cells: RawCorrectionCell[] = [];
  const closeCell = (end: number): void => {
    if (cellStart < 0) return;
    cells.push({ start: cellStart, end, text: cellText(flattenNestedTables(document.slice(cellStart, end))) });
    cellStart = -1;
  };
  for (let match = tags.exec(document); match && match.index < innerEnd; match = tags.exec(document)) {
    const tag = match[0];
    const closing = /^<\s*\//.test(tag);
    if (/^<\s*TABLE\b/i.test(tag)) { tableDepth += 1; continue; }
    if (/^<\s*\/TABLE/i.test(tag)) { tableDepth = Math.max(0, tableDepth - 1); continue; }
    if (tableDepth > 0) continue;
    if (!closing && /^<\s*TR\b/i.test(tag)) { inRow = true; rowStart = match.index; cells = []; cellStart = -1; continue; }
    if (closing && /^<\s*\/TR/i.test(tag)) {
      if (inRow) { closeCell(match.index); rows.push({ start: rowStart, end: match.index + tag.length, cells }); }
      inRow = false; cellStart = -1; continue;
    }
    if (!inRow) continue;
    if (!closing && /^<\s*(?:TD|TH|TE|TU)\b/i.test(tag)) { cellStart = match.index + tag.length; continue; }
    if (closing && /^<\s*\/(?:TD|TH|TE|TU)/i.test(tag)) { closeCell(match.index); continue; }
  }
  if (inRow) { closeCell(innerEnd); rows.push({ start: rowStart, end: innerEnd, cells }); }
  return rows;
}

export interface CorrectionTableExtractOptions {
  /** D-03 P2-R2-A(EXT-R1-04): 현재 사건으로 귀속되지 않아 제외된 표의 문서 오프셋 구역 — 그 표는 정정사항 표 후보에서 건너뛴다. */
  readonly skipRanges?: ReadonlyArray<{ readonly start: number; readonly end: number }>;
}

export function extractCorrectionTableItems(document: string, options: CorrectionTableExtractOptions = {}): CorrectionItem[] {
  return extractCorrectionTable(document, options).items;
}

/**
 * D-03 P2-R2-A(EXT-R1-04): 현재 사건으로 귀속되지 않아 제외된 정정 비교표의 문서 오프셋 구역.
 * `tableAttributions` 의 오프셋은 `mainDoc` 좌표다 — `isolateReportBody` 가 전문의 접미만 남긴 경우
 * 그 이동량만큼 옮겨 전문 `document` 좌표의 표 범위와 맞춘다.
 */
export function excludedCorrectionTableRanges(
  attribution: { readonly tableAttributions?: ReadonlyArray<{ readonly excluded: boolean; readonly outerStart: number; readonly outerEnd: number }> } | null | undefined,
  mainDocHtml: string,
  documentHtml: string,
): Array<{ start: number; end: number }> {
  const shift = mainDocHtml !== documentHtml && documentHtml.endsWith(mainDocHtml)
    ? documentHtml.length - mainDocHtml.length
    : 0;
  return (attribution?.tableAttributions ?? [])
    .filter((entry) => entry.excluded && entry.outerStart >= 0 && entry.outerEnd > entry.outerStart)
    .map((entry) => ({ start: entry.outerStart + shift, end: entry.outerEnd + shift }));
}

/**
 * 정정사항 표에서 **사유만** 따로 얻는다.
 *
 * 왜 — 항목의 정정 전/후가 각주 라벨(`주1)`)뿐인 표는 `sanitizeCorrectionItems`가 항목을 버린다.
 * 그러면 그 안에 있던 정정사유까지 사라져 `correctionReason`이 비었다(에이프로젠 20260429800981:
 * `제3자배정 대상자 변경`이 사유 칸에 있다). 항목과 별개로 사유를 돌려줘 화면·감사가 근거를 갖게 한다.
 */
export function extractCorrectionTable(document: string, options: CorrectionTableExtractOptions = {}): { items: CorrectionItem[]; reason: string | null; located: LocatedCorrectionEntry[] } {
  let targetTableHtml: string | null = null;
  let targetRange: { start: number; end: number } | null = null;
  const skipRanges = options.skipRanges ?? [];
  for (const range of topLevelTableRanges(document)) {
    if (skipRanges.some((skip) => range.start < skip.end && range.end > skip.start)) continue;
    const tableHtml = range.inner;
    const cleanSample = tableHtml
      .replace(/<[^>]+>/g, " ")
      .replace(/&nbsp;|&#160;/gi, " ")
      .replace(/\s+/g, "");
    if (
      /(?:정정|변경)?(?:항목|사항|구분)/.test(cleanSample)
      && /(?:정정)?전/.test(cleanSample)
      && /(?:정정)?후/.test(cleanSample)
    ) {
      targetTableHtml = tableHtml;
      targetRange = { start: range.start, end: range.end };
      break;
    }
  }

  const defaultReasonMatch = document.match(/정정\s*사유[\s\S]{0,100}?<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/i)
    ?? document.match(/정정\s*사유\s*[:\s]*([^\n<]+)/i);
  const defaultReason = defaultReasonMatch
    ? cleanCorrectionReason(defaultReasonMatch[1])
    : undefined;

  const tableSource = flattenNestedTables(targetTableHtml ?? document);
  const cleanCellText = (raw: string) => raw
    .replace(/<br\s*\/?>/gi, " ")
    .replace(/<[^>]+>/g, " ")
    .replace(/&nbsp;|&#160;/gi, " ")
    .replace(/&amp;/gi, "&")
    .replace(/&lt;/gi, "<")
    .replace(/&gt;/gi, ">")
    .replace(/&#x27;|&#39;|&apos;/gi, "'")
    .replace(/&quot;/gi, '"')
    .replace(/\s+/g, " ")
    .trim();

  // Parse footnotes from entire document
  const footnotes = new Map<string, { before?: string; after?: string }>();
  const fnPattern = /(주\s*\d+\))\s*(?:정정\s*)?([전후])/gi;
  const fnMatches = [...document.matchAll(fnPattern)];
  for (let i = 0; i < fnMatches.length; i++) {
    const fnKey = fnMatches[i][1].replace(/\s+/g, "");
    const fnType = fnMatches[i][2].includes("전") ? "before" : "after";
    const start = (fnMatches[i].index ?? 0) + fnMatches[i][0].length;
    const end = i + 1 < fnMatches.length ? (fnMatches[i + 1].index ?? document.length) : document.length;
    const block = document.slice(start, end);
    const existing = footnotes.get(fnKey) ?? {};
    existing[fnType] = block;
    footnotes.set(fnKey, existing);
  }

  // Pattern B: Standalone footnote blocks like (주1), (주2), (주3), (주4) following the main table
  const standaloneFootnotes = new Map<number, string>();
  const tableEndPos = targetTableHtml ? document.indexOf(targetTableHtml) + targetTableHtml.length : 0;
  const afterTableDoc = document.slice(tableEndPos);
  const fnBlockPositions: Array<{ num: number; index: number }> = [];
  for (const m of afterTableDoc.matchAll(/\(주\s*(\d+)\)/gi)) {
    const num = Number(m[1]);
    const idx = m.index ?? 0;
    if (!fnBlockPositions.some((p) => p.num === num)) {
      fnBlockPositions.push({ num, index: idx });
    }
  }
  fnBlockPositions.sort((a, b) => a.index - b.index);
  for (let i = 0; i < fnBlockPositions.length; i++) {
    const cur = fnBlockPositions[i];
    const nextIdx = i + 1 < fnBlockPositions.length ? fnBlockPositions[i + 1].index : afterTableDoc.length;
    standaloneFootnotes.set(cur.num, afterTableDoc.slice(cur.index, nextIdx));
  }

  const rows = [...tableSource.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map((row) =>
    [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
      .map((cell) => cleanCellText(cell[1])),
  );
  // v2.2.4(P01/N1): 원본 HTML 에서 같은 표의 행·셀 오프셋을 얻는다 — 평탄화한 문자열의 위치를 쓰지 않는다.
  const locatedRows = targetRange ? rawRowsOfTable(document, targetRange.start, targetRange.end, cleanCellText) : null;
  /** pre-sanitize 항목과 원천 셀 위치를 1:1 로 보존한다(무변경 정정도 근거 재검증 대상이라 남긴다). */
  const located: LocatedCorrectionEntry[] = [];
  const pushItem = (
    item: CorrectionItem,
    loc: { fieldLabel: string; fieldRange: CorrectionCellRange | null; beforeRange: CorrectionCellRange | null; afterRange: CorrectionCellRange | null; rowStart: number | null; rowEnd: number | null; expanded: boolean },
  ): void => {
    const ordinal = located.length;
    const anchor = loc.afterRange?.start ?? loc.beforeRange?.start ?? loc.fieldRange?.start ?? loc.rowStart ?? -1;
    const evidenceId = `corr:${loc.rowStart ?? "x"}:${anchor}:${ordinal}`;
    items.push(item);
    located.push({ evidenceId, item, ...loc, sanitizeCode: null, eligibility: "eligible" });
  };
  const headerIndex = rows.findIndex((cells) =>
    cells.some((cell) => /^(?:(?:정정|변경))?(?:항목|사항|구분)$/.test(cell.replace(/\s+/g, "")))
    && cells.some((cell) => /^(?:정정\s*)?전$/.test(cell.replace(/\s+/g, "")))
    && cells.some((cell) => /^(?:정정\s*)?후$/.test(cell.replace(/\s+/g, ""))),
  );
  if (headerIndex < 0) return { items: [], reason: defaultReason ?? null, located };
  const header = rows[headerIndex].map((cell) => cell.replace(/\s+/g, ""));
  const fieldIndex = header.findIndex((cell) => /^(?:(?:정정|변경))?(?:항목|사항|구분)$/.test(cell));
  const reasonIndex = header.findIndex((cell) => /^(?:(?:정정)?사유|이유|내용|근거)$/.test(cell));
  const beforeIndex = header.findIndex((cell) => /^(?:정정)?전$/.test(cell));
  const afterIndex = header.findIndex((cell) => /^(?:정정)?후$/.test(cell));
  if (fieldIndex < 0 || beforeIndex < 0 || afterIndex < 0) return { items: [], reason: defaultReason ?? null, located };
  const cellRange = (row: RawCorrectionRow | undefined, index: number): CorrectionCellRange | null => {
    const cell = row?.cells?.[index];
    return cell ? { start: cell.start, end: cell.end } : null;
  };

  const items: CorrectionItem[] = [];
  /**
   * ROWSPAN으로 사유 칸이 다음 행부터 생략된 표가 있다(판타지오 20261007000352:
   * 사유 `일정 변경에 따른 정정`이 4개 행을 덮는다). 예전에는 그 행들을 앞에서부터 채워
   * `정정 전`이 사유 자리로, `정정 후`가 정정 전 자리로 밀렸다. 짧은 행은 **오른쪽(정정 후)부터**
   * 맞추고, 사유는 바로 위 행의 사유를 이어받는다.
   */
  let carriedReason = "";
  for (let rowOffset = 0; rowOffset < rows.length - (headerIndex + 1); rowOffset += 1) {
    const cells = rows[headerIndex + 1 + rowOffset]!;
    if (cells.every((cell) => !cell.trim())) continue;
    if (cells.some((cell) => /^(?:(?:정정|변경))?(?:항목|사항|구분)$/.test(cell.replace(/\s+/g, "")))) break;
    let field = "";
    let reason = "";
    let before = "";
    let after = "";
    const rawLocatedRow = locatedRows?.[headerIndex + 1 + rowOffset];
    const locatedRow = rawLocatedRow && rawLocatedRow.cells.length === cells.length ? rawLocatedRow : undefined;
    let fieldCellIndex = -1;
    let beforeCellIndex = -1;
    let afterCellIndex = -1;
    if (cells.length === header.length) {
      field = cells[fieldIndex]?.trim() ?? "";
      reason = reasonIndex >= 0 ? cleanCorrectionReason(cells[reasonIndex]?.trim() ?? "") : (defaultReason || "");
      before = cells[beforeIndex]?.trim() ?? "";
      after = cells[afterIndex]?.trim() ?? "";
      fieldCellIndex = fieldIndex; beforeCellIndex = beforeIndex; afterCellIndex = afterIndex;
    } else if (cells.length >= 3 && beforeIndex >= 0 && afterIndex > beforeIndex) {
      // 사유 칸이 빠진 행 — 값 두 칸은 표 오른쪽 끝의 `정정 후`·`정정 전` 순서 그대로다.
      field = cells[fieldIndex >= 0 ? fieldIndex : 0]?.trim() ?? "";
      after = cells[cells.length - 1]?.trim() ?? "";
      before = cells[cells.length - 2]?.trim() ?? "";
      reason = carriedReason || defaultReason || "";
      fieldCellIndex = fieldIndex >= 0 ? fieldIndex : 0; beforeCellIndex = cells.length - 2; afterCellIndex = cells.length - 1;
    } else {
      continue;
    }
    if (reason) carriedReason = reason;
    if (!field || (!before && !after && !reason)) continue;
    const directLoc = {
      fieldLabel: field,
      fieldRange: cellRange(locatedRow, fieldCellIndex),
      beforeRange: cellRange(locatedRow, beforeCellIndex),
      afterRange: cellRange(locatedRow, afterCellIndex),
      rowStart: locatedRow?.start ?? null,
      rowEnd: locatedRow?.end ?? null,
      expanded: false,
    };
    const footnoteLoc = { fieldLabel: field, fieldRange: cellRange(locatedRow, fieldCellIndex), beforeRange: null as CorrectionCellRange | null, afterRange: null as CorrectionCellRange | null, rowStart: locatedRow?.start ?? null, rowEnd: locatedRow?.end ?? null, expanded: true };

    const fnMatch = before.match(/주\s*(\d+)\)?/) || after.match(/주\s*(\d+)\)?/);
    const bNumMatch = before.match(/주\s*(\d+)/);
    const aNumMatch = after.match(/주\s*(\d+)/);

    // Pattern B footnote expansion (e.g. AdBiotech footnotes 1 vs 2, 3 vs 4)
    if (bNumMatch && aNumMatch) {
      const bNum = Number(bNumMatch[1]);
      const aNum = Number(aNumMatch[1]);
      const bChunk = standaloneFootnotes.get(bNum);
      const aChunk = standaloneFootnotes.get(aNum);

      if (bChunk && aChunk && /전환\s*에\s*관한\s*사항/.test(field)) {
        const parseConvTable = (chunk: string) => {
          const res = new Map<string, string>();
          for (const row of chunk.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
            const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
              .map((c) => cleanCellText(c[1]));
            if (cells.length >= 2) {
              res.set(cells[0].replace(/\s+/g, ""), cells[1]);
              if (cells.length >= 3 && cells[0].includes("전환청구기간")) {
                res.set("전환청구기간_시작", cells[2]);
              }
            }
            if (cells.length >= 2 && cells[0].includes("종료일")) {
              res.set("전환청구기간_종료", cells[1]);
            }
          }
          return res;
        };

        const tB = parseConvTable(bChunk);
        const tA = parseConvTable(aChunk);

        const formatWithCommas = (valStr: string, unit: string) => {
          const num = Number(valStr.replace(/,/g, "").trim());
          return Number.isFinite(num) ? `${num.toLocaleString()}${unit}` : `${valStr}${unit}`;
        };

        const bPrice = tB.get("전환가액(원/주)");
        const aPrice = tA.get("전환가액(원/주)");
        if (bPrice && aPrice) {
          pushItem({
            field: "9. 전환가액",
            before: formatWithCommas(bPrice, "원"),
            after: formatWithCommas(aPrice, "원"),
            ...(reason ? { reason } : {}),
          }, footnoteLoc);
        }

        const bShares = tB.get("주식수");
        const aShares = tA.get("주식수");
        if (bShares && aShares) {
          pushItem({
            field: "9. 전환가능 주식수",
            before: formatWithCommas(bShares, "주"),
            after: formatWithCommas(aShares, "주"),
            ...(reason ? { reason } : {}),
          }, footnoteLoc);
        }

        const bRatio = tB.get("주식총수대비비율(%)");
        const aRatio = tA.get("주식총수대비비율(%)");
        if (bRatio && aRatio) {
          pushItem({
            field: "9. 주식총수 대비 비율",
            before: `${bRatio}%`,
            after: `${aRatio}%`,
            ...(reason ? { reason } : {}),
          }, footnoteLoc);
        }

        const bStart = tB.get("전환청구기간_시작");
        const bEnd = tB.get("전환청구기간_종료");
        const aStart = tA.get("전환청구기간_시작");
        const aEnd = tA.get("전환청구기간_종료");
        if (bStart && bEnd && aStart && aEnd) {
          pushItem({
            field: "9. 전환청구기간",
            before: `${bStart} ~ ${bEnd}`,
            after: `${aStart} ~ ${aEnd}`,
            ...(reason ? { reason } : {}),
          }, footnoteLoc);
        }
        continue;
      } else if (bChunk && aChunk && /기타\s*투자판단|옵션/.test(field)) {
        // Zero-Fallback: 각주 본문에서 **값을 뽑지 못하면 항목을 만들지 않는다**.
        // 예전에는 여기서 "옵션 세부조건 변경 및 담보제공 조항 신설"·"1개월 단축" 같은
        // 예시 문구를 넣어 원문에 없는 정정 이력을 만들었다(2026-12-02 전수 감사 C_HARDCODED 67건).
        continue;
      }
    }

    if (fnMatch) {
      const fnKey = `주${fnMatch[1]})`;
      const fn = footnotes.get(fnKey);
      if (fn) {
        if (/특정인|대상자/.test(field)) {
          const extractSubs = (h?: string) => {
            if (!h) return "";
            const subs: string[] = [];
            for (const r of h.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
              const c = [...r[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
                .map((x) => cleanCellText(x[1]));
              if (c.length >= 5 && /\d/.test(c[4])) {
                const name = c[0]
                  .replace(/\s*\([^)]*(?:신탁업자|수탁자|집합투자업자|투자일임업자|일임업자|투자업자|업무집행자|업무집행사원|지위에서|지위로|본건\s*펀드|대신하여|투자자를\s*대신)[^)]*\)/gi, "")
                  .trim();
                const amt = Number(c[4].replace(/[^\d.]/g, "")) / 100_000_000;
                subs.push(`${name}(${amt.toFixed(1)}억 원)`);
              }
            }
            return subs.join(" + ");
          };
          const bSub = extractSubs(fn.before);
          const aSub = extractSubs(fn.after);
          if (bSub && aSub) {
            before = bSub;
            after = aSub;
          }
        } else if (/미상환/.test(field)) {
          const extractPriceAndShares = (h?: string) => {
            if (!h) return "";
            const m = h.match(/(\d{1,3}(?:,\d{3})+)\s*<\/(?:TD|TH|TE|TU)>\s*<(?:TD|TH|TE|TU)[^>]*>\s*\(B\)\s*<\/(?:TD|TH|TE|TU)>\s*<(?:TD|TH|TE|TU)[^>]*>\s*(\d{1,3}(?:,\d{3})+)/i);
            if (m) return `${m[1]}원 (${m[2]}주)`;
            return "";
          };
          const bPrice = extractPriceAndShares(fn.before);
          const aPrice = extractPriceAndShares(fn.after);
          if (bPrice && aPrice) {
            before = `최초 전환가액 ${bPrice}`;
            after = `${aPrice}`;
          }
        } else if (/옵션|기타\s*투자판단/.test(field)) {
          // 각주 본문을 그대로 값으로 쓰지 않는다 — 해석 문구(행사일·% 단축)를 고정 삽입하던
          // 분기를 삭제했다(인콘 20261029000541: 이자지급기일을 콜옵션 행사일로 둔갑).
          // 각주 참조만 있으면 항목을 비우고, 아래 sanitize가 원문 실존 항목만 남긴다.
          continue;
        }
      }
    }

    // DART 서식 노이즈 정리
    let cleanField = field
      .replace(/\s*\([^)]*기\s*신고된\s*주식수량[^)]*\)/gi, "")
      .replace(/\s*\(\s*주\s*\)/gi, "")
      .replace(/^[-\s]+/, "")
      .replace(/\s+/g, " ")
      .trim();
    if (cleanField.includes("-발행주식총수 대비(%)") || cleanField.includes("발행주식총수 대비(%)")) {
      cleanField = "1. 발행주식총수 대비 비율";
    }

    // 일별 전환청구 정정의 하드코딩 문구("1회차 청구분 (123,193주 · 3.75억 원)") 분기를 삭제했다.
    // 원문에 없는 수치를 정정 이력에 넣던 바로 그 지점이다(시선AI 20261002900875).

    // 사유 칸이 표 머리글(정정 전)이었거나 비면 문서의 정정사유를 쓴다(2026-12-01 지엔코).
    if (!reason.trim()) reason = defaultReason ?? "";
    const expanded = before !== (cells[beforeCellIndex >= 0 ? beforeCellIndex : 0]?.trim() ?? "")
      || after !== (cells[afterCellIndex]?.trim() ?? "");
    pushItem({ field: cleanField, before, after, ...(reason ? { reason } : {}) }, expanded ? footnoteLoc : directLoc);
  }
  // Zero-Fallback 가드 — 원문에 없는 문구·각주 라벨·중복·무변경 항목을 버린다.
  const reasonFromTable = items.find((item) => item.reason && item.reason.trim())?.reason?.trim() ?? null;
  const sanitized = sanitizeCorrectionItems(items, stripMarkupText(document));
  // v2.2.5(EXT-V224-07): 정제 전후 1:1 연결 — 정제에서 살아남은 항목과 사유별 제외 항목을
  // 위치 목록(`located`)에 그대로 표시한다. 제외된 항목은 사유 코드·업무 적격성(excluded)을 갖는다.
  const dropCodeByIndex = new Map<number, string>();
  for (const entry of sanitized.dropped) dropCodeByIndex.set(entry.index, entry.code);
  for (let i = 0; i < located.length; i += 1) {
    const code = dropCodeByIndex.get(i) ?? null;
    const eligibility = correctionSanitizeEligibility(code);
    (located[i] as { sanitizeCode: string | null; eligibility: "eligible" | "excluded" }).sanitizeCode = code;
    (located[i] as { sanitizeCode: string | null; eligibility: "eligible" | "excluded" }).eligibility = eligibility;
  }
  return {
    items: sanitized.items,
    reason: reasonFromTable ?? defaultReason ?? null,
    located,
  };
}
