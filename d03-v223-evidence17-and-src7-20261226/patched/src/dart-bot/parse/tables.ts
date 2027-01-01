/**
 * 표 스키마 우선 2차원 추출기 (표 구조 SSOT).
 *
 * 왜 필요한가 —
 *   지금까지 파서는 `라벨이 나온 셀의 **다음** 셀`만 읽었다. 그래서
 *     · `4 | 회차`처럼 값이 라벨 **앞**에 오는 표지(APS 교환사채 4회차),
 *     · `청약예정일 > 일반공모 > 시작일/종료일`처럼 라벨이 2행 머리글인 표(디티앤씨알오),
 *     · 정정 전/후 두 열이 있는 표(최저 조정가액·권면총액)
 *   를 통째로 놓쳤다(2026-12-02 감사 P1-4·P2-1).
 *
 * 원칙 —
 *   · DART 표준 `ACODE`가 있으면 그것이 1순위 정본이다(`valueByAcode`).
 *   · ACODE가 없는 구서식은 표 **좌표**(행·열)로 읽는다(`valueByRowColumn`·`cellBeforeLabel`).
 *   · 표를 먼저 찾고(`findTable`), 그 안에서만 라벨을 찾는다 — 문서 전체 정규식이 다른 표의
 *     같은 라벨(미상환 사채표의 전환가액)을 집는 사고를 막는다.
 */
import { normalizeForMatch, normalizeText, parseAmount, stripMarkupText } from "./normalize";

export type TableGrid = {
  index: number;
  html: string;
  rows: string[][];
  /** 표 앞 400자 — 이 표가 어느 절(제목)에 속하는지 판정하는 문맥. */
  context: string;
};

const CELL = /<(TD|TH|TE|TU)\b([^>]*)>([\s\S]*?)<\/\1>/gi;

export type TableCell = { tag: string; attrs: string; text: string };

function attribute(attrs: string, name: string): string | null {
  const matched = attrs.match(new RegExp(`\\b${name}="([^"]*)"`, "i"));
  return matched ? matched[1] : null;
}

/**
 * 표를 행별 셀 그리드로 전개한다 — `rowspan`·`colspan`을 반영한다.
 *
 * 왜 필요한가 — DART 표는 한 사채가 여러 줄로 나뉘면서 회차·발행일 셀을 `rowspan`으로 묶는다.
 * 병합을 무시하고 그 줄만 읽으면 회차가 비어 행이 버려지고(2026-11-27 회차 미상 266행),
 * `colspan`을 무시하면 열 인덱스가 밀려 "라벨 옆 칸"이 다른 열의 값을 준다(ROOT-PROBLEMS R3).
 *
 * 2026-12-06 P1-2: `dart-client.tableGridOf`·`capital-ledger-bond-table.expandTableRows`가
 * 각자 구현하던 병합셀 전개를 이 한 곳으로 합쳤다. 세 벌이 서로 다른 문서를 다른 규칙으로
 * 읽던 것을 하나의 계약으로 만든다.
 */
export function expandTableRows(tableHtml: string): TableCell[][] {
  const pending = new Map<number, { cell: TableCell; remaining: number }>();
  const rows: TableCell[][] = [];
  for (const rowMatch of tableHtml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
    const cells: Array<TableCell & { rowspan: number; colspan: number }> = [];
    for (const match of rowMatch[1].matchAll(CELL)) {
      const attrs = match[2] ?? "";
      const span = (name: string, max: number) => {
        const value = Number(attribute(attrs, name) ?? 1);
        return Number.isFinite(value) && value > 0 ? Math.min(max, Math.floor(value)) : 1;
      };
      cells.push({
        tag: match[1].toUpperCase(),
        attrs,
        text: stripMarkupText(match[3] ?? ""),
        rowspan: span("ROWSPAN", 50),
        colspan: span("COLSPAN", 30),
      });
    }
    const row: TableCell[] = [];
    let column = 0;
    const takeSpanned = () => {
      while (pending.has(column)) {
        const entry = pending.get(column)!;
        row[column] = { tag: entry.cell.tag, attrs: entry.cell.attrs, text: entry.cell.text };
        entry.remaining -= 1;
        if (entry.remaining <= 0) pending.delete(column);
        column += 1;
      }
    };
    for (const cell of cells) {
      takeSpanned();
      for (let span = 0; span < cell.colspan; span += 1) {
        row[column] = { tag: cell.tag, attrs: cell.attrs, text: cell.text };
        if (cell.rowspan > 1) pending.set(column, { cell, remaining: cell.rowspan - 1 });
        column += 1;
      }
    }
    takeSpanned();
    if (row.length > 0) rows.push(row);
  }
  return rows;
}

/**
 * 한 행(`<TR>…</TR>`)의 셀 텍스트. 태그 제거·`&nbsp;` 해제·공백 정리 규칙을 한 곳에 둔다.
 * service.ts의 인라인 표 스캔 12곳이 각자 복제하던 변환이다(2026-12-06 P1-2).
 * `collapse: false`는 내부 공백을 보존해야 하는 소비자용(조정 내역 표).
 */
export function rowCells(rowHtml: string, options: { collapse?: boolean } = {}): string[] {
  const collapse = options.collapse ?? true;
  const cells: string[] = [];
  for (const match of rowHtml.matchAll(CELL)) {
    const text = match[3]
      .replace(/<[^>]+>/g, " ")
      .replace(/&nbsp;/gi, " ")
      .replace(/&cr;|&#13;/gi, " ");
    cells.push((collapse ? text.replace(/\s+/g, " ") : text).trim());
  }
  return cells;
}

/** 문서(또는 일부)의 모든 행을 셀 텍스트 그리드로. */
export function tableRowsOf(html: string, options: { collapse?: boolean } = {}): string[][] {
  return [...html.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)]
    .map((row) => rowCells(row[1], options))
    .filter((cells) => cells.length > 0);
}

/** 텍스트만 필요한 소비자용 그리드(빈 칸은 빈 문자열). */
export function tableGridOf(tableHtml: string): string[][] {
  return expandTableRows(tableHtml).map((row) => row.map((cell) => cell?.text ?? ""));
}

export function tableGrids(html: string): TableGrid[] {
  const grids: TableGrid[] = [];
  let index = 0;
  for (const table of html.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
    const body = table[1];
    const rows: string[][] = expandTableRows(body)
      .map((row) => row.map((cell) => normalizeText(cell?.text ?? "")))
      .filter((cells) => cells.length > 0);
    if (rows.length === 0) continue;
    const start = table.index ?? 0;
    grids.push({
      index: index++,
      html: table[0],
      rows,
      context: normalizeText(stripMarkupText(html.slice(Math.max(0, start - 400), start))),
    });
  }
  return grids;
}

/** 조건에 맞는 첫 표. predicate는 행렬과 문맥을 함께 받는다. */
export function findTable(
  html: string,
  predicate: (table: TableGrid) => boolean,
): TableGrid | null {
  for (const grid of tableGrids(html)) if (predicate(grid)) return grid;
  return null;
}

/** 라벨이 있는 (행, 열) 좌표 전부. */
export function labelPositions(rows: string[][], label: RegExp): Array<{ row: number; col: number }> {
  const out: Array<{ row: number; col: number }> = [];
  rows.forEach((cells, row) => {
    cells.forEach((cell, col) => {
      if (label.test(normalizeForMatch(cell)) || label.test(cell)) out.push({ row, col });
    });
  });
  return out;
}

/**
 * 라벨 셀의 **다음** 셀. 같은 행에서 오른쪽으로 먼저 보고, 없으면 아래 행 같은 열을 본다.
 * 빈 셀·머리글 반복(`라벨 | 라벨`)은 건너뛴다.
 */
export function cellAfterLabel(
  grid: TableGrid,
  label: RegExp,
  options: { skipHeaderLike?: boolean } = {},
): string | null {
  const skipHeaderLike = options.skipHeaderLike ?? true;
  for (const { row, col } of labelPositions(grid.rows, label)) {
    for (let c = col + 1; c < grid.rows[row].length; c += 1) {
      const value = grid.rows[row][c]?.trim();
      if (!value) continue;
      if (skipHeaderLike && label.test(value)) continue;
      if (skipHeaderLike && /^(?:\(?단위|구분|항목|내용|비고|전|후|정정전|정정후)$/.test(normalizeForMatch(value))) continue;
      return value;
    }
    const nextRow = grid.rows[row + 1];
    if (nextRow && nextRow[col]?.trim()) return nextRow[col].trim();
  }
  return null;
}

/**
 * 라벨 셀의 **앞** 셀 — `4 | 회차`처럼 값이 먼저 오는 역순 표지.
 * 숫자(1~4자리)일 때만 돌려주고, 연도(19xx/20xx)·날짜(6자리 이상)는 회차 후보에서 배제한다.
 */
export function cellBeforeLabel(grid: TableGrid, label: RegExp): string | null {
  for (const { row, col } of labelPositions(grid.rows, label)) {
    for (let c = col - 1; c >= 0; c -= 1) {
      const value = grid.rows[row][c]?.trim();
      if (value) return value;
    }
    // 2행 머리글: 윗행 같은 열이 값일 수 있다.
    const prevRow = grid.rows[row - 1];
    if (prevRow && prevRow[col]?.trim()) return prevRow[col].trim();
  }
  return null;
}

/** 행 라벨 + 열 라벨(머리글) 교차 셀 — `최저 조정가액 | 정정 전 | 정정 후`. */
export function valueByRowColumn(
  grid: TableGrid,
  rowLabel: RegExp,
  columnLabel: RegExp,
): string | null {
  for (let r = 0; r < grid.rows.length; r += 1) {
    const labelCol = grid.rows[r].findIndex((cell) => rowLabel.test(normalizeForMatch(cell)) || rowLabel.test(cell));
    if (labelCol < 0) continue;
    // 머리글 행: 위로 올라가며 열 라벨을 찾는다.
    for (let headerRow = r; headerRow >= Math.max(0, r - 3); headerRow -= 1) {
      const col = grid.rows[headerRow].findIndex((cell) => columnLabel.test(normalizeForMatch(cell)) || columnLabel.test(cell));
      if (col < 0) continue;
      for (let rr = r; rr < Math.min(grid.rows.length, r + 3); rr += 1) {
        const value = grid.rows[rr][col]?.trim();
        if (value && !columnLabel.test(value)) return value;
      }
    }
    // 머리글에 `정정 후`가 없으면 라벨 행의 마지막 숫자 셀을 정정 후로 본다.
    for (let c = grid.rows[r].length - 1; c > labelCol; c -= 1) {
      const value = grid.rows[r][c]?.trim();
      if (value && /\d/.test(value)) return value;
    }
  }
  return null;
}

/** ACODE 셀 값 전부(문서 순서). 정정 전/후 표가 있으면 마지막 값이 정정 후다. */
export function acodeValues(html: string, code: string): string[] {
  const values: string[] = [];
  const pattern = new RegExp(
    `<(?:TD|TH|TE|TU)\\b(?=[^>]*\\b(?:ACODE|AUNIT)=["']${code}["'])[^>]*>([\\s\\S]*?)<\\/(?:TD|TH|TE|TU)>`,
    "gi",
  );
  for (const match of html.matchAll(pattern)) values.push(stripMarkupText(match[1]));
  return values;
}

/**
 * ACODE 셀의 값과 **원문 HTML 안 위치**를 함께 돌려준다(v2.2.3 L1/EXT-V222-01).
 *
 * 금액을 선택한 함수가 그 금액의 원천 위치를 함께 전달해야 한다 — 값만 돌려주고 다른 함수가
 * 문서에서 같은 숫자를 다시 찾으면, 같은 금액이 다른 절(사건)에 있을 때 엉뚱한 절의 통화·환율이
 * 결합된다. `index` 는 ACODE 셀 태그가 시작하는 오프셋이다.
 */
export function acodeValueEntries(html: string, code: string): Array<{ value: string; index: number }> {
  const entries: Array<{ value: string; index: number }> = [];
  const pattern = new RegExp(
    `<(?:TD|TH|TE|TU)\\b(?=[^>]*\\b(?:ACODE|AUNIT)=["']${code}["'])[^>]*>([\\s\\S]*?)<\\/(?:TD|TH|TE|TU)>`,
    "gi",
  );
  for (const match of html.matchAll(pattern)) {
    entries.push({ value: stripMarkupText(match[1]), index: match.index ?? 0 });
  }
  return entries;
}

/** ACODE 1순위 값(마지막 셀) → 숫자. 없으면 null. */
export function acodeNumber(html: string, code: string): number | null {
  const values = acodeValues(html, code).filter((value) => value && !/^[-－–—]$/.test(value));
  if (values.length === 0) return null;
  return parseAmount(values[values.length - 1]);
}

export function rowWithLabel(grid: TableGrid, label: RegExp): string[] | null {
  return grid.rows.find((cells) => cells.some((cell) => label.test(normalizeForMatch(cell)))) ?? null;
}
