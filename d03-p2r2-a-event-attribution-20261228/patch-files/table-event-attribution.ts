/**
 * D-03 P2-R2-A(EXT-R1-04) — **물리 표 사건 귀속 계층(Date Event Attribution for Physical Tables)**.
 *
 * 왜 —
 *   미표제(과거 인용 표제가 없는) 타 사건 **정정 비교표**(`정정 전`/`정정 후`)는 기존 Z90-2 표제 규칙에
 *   걸리지 않아 현재 사건 구역으로 통과했다. 그래서 그 표의 정정 후 가격·주식 수·조달금액이 현재 사건의
 *   표(예: `6. 신주 발행가액`)와 함께 쓰이고, 세 값이 서로 산술 정합해도 사건 자체가 다른 값이 됐다
 *   (2026-12-28 R1-B L112 PX-03 관찰 · 외부 감사 v8.32 §7 EXT-R1-04 BLOCKER).
 *
 * 계약(교정 순서를 바꾸지 마라 — v8.32 §7.3) —
 *   ① 물리 표 식별: 최상위 `<TABLE>` 경계를 세어(중첩 표 안쪽 `</TABLE>` 에서 끊지 않는다) 표 하나씩
 *      `expandTableRows`(표 구조 SSOT)로 펼치고, 본문 줄(`attribution.lines`)과 순서대로 맞춰 그 표가
 *      차지하는 줄 범위(`startLine`..`endLine`)와 HTML 오프셋(`outerStart`..`outerEnd`)을 확보한다.
 *   ② 문서 구역 식별: 그 표가 이미 표제 기반 과거 인용 구역(Z90-2/U/C) 안인지, 현재 사건 구역의
 *      `정정사항` 절인지 본다.
 *   ③ 사건·증권·시점 식별: 표 자신의 머리글(`정정 전`/`정정 후`)·내용으로 정정 비교표인지, 대상 증권
 *      역할(주식/사채)이 무엇인지 정하고, 문서 자신의 서식(`declaredForm`/표제)으로 현재 사건 종류와
 *      대조한다. 시점은 정정 후(AFTER) 열이 현재 값 후보다.
 *   ④ 현재 사건 귀속 증거 확보: **과거 사건 표식이 없음 ≠ 현재 사건임이 증명됨**. 아래의 긍정 근거가
 *      있을 때만 현재 사건으로 귀속한다.
 *        (C1) 문서 자체가 정정신고(보고) 등 정정 문서이고, 그 표가 현재 문서의 정정 표다(증권 역할 충돌 없음).
 *        (C2) 그 표가 문서의 유일한 현재 사건 발행 구조이고(정정표 밖에 현재 사건의 발행 조건 구조가
 *             없다) 증권 역할이 문서의 현재 사건과 충돌하지 않는다(제목 없는 정상 현재 표 — 무조건 제외 금지).
 *      긍정 근거가 없으면 **표 전체**를 현재 사건 구역에서 제외한다(가격만이 아니라 주식 수·조달금액·
 *      다른 금융 필드가 섞이지 않게 표 단위로 막는다). 제외 사유·근거는 `TableEventAttribution` 에 보존한다.
 *        (E1) 문서가 발행이 아닌 다른 사건 표제다(예: 회사분할결정) → 그 정정표는 현재 사건 발행 증거가 아니다.
 *        (E2) 표의 증권 역할이 문서의 현재 증권과 다르다(주식 문서의 사채 정정표 등) → 증권별 분리.
 *        (E3) 정정표 밖에 현재 사건 발행 구조가 이미 있다 → 미표제 정정표는 현재 사건임이 입증되지 않았다.
 *        (E4) 표의 사건·증권 정체 근거가 불충분하다(역할 판별 불가·혼합) → 임의 확정 금지.
 *   ⑤ 가격·주식 수·금액 추출: 호출부(`document-attribution` → `buildStructuredContext`)가 제외 줄을
 *      `forbiddenSpans(Z90-2)` 에 합쳐 `buildCurrentScopeText/Html` 이 처음부터 그 표를 보지 않게 한다.
 *   ⑥ 동일 사건 내 산술 검증: 기존 가격·주식수·조달금액 정합 검증은 현재 사건 구역 값만으로 수행된다.
 *
 * 내부 전용 — 공개 `structured` 계약을 만들지 않는다. 이 모듈은 표 위치와 귀속 판정 사실만 만든다.
 */
import { stripMarkup } from "../format";
import { classifyReportForm } from "../report-taxonomy";
import { expandTableRows } from "./tables";
import type { AttributionLine, ForbiddenSpan } from "./document-attribution";

/* ── 물리 표 식별 ───────────────────────────────────────────────────────── */

export interface TopLevelTableRange {
  /** `<TABLE …>` 시작 오프셋(포함) */
  readonly outerStart: number;
  /** `</TABLE>` 끝 오프셋(미포함) */
  readonly outerEnd: number;
  /** 안쪽 HTML(여는 태그 뒤 ~ 닫는 태그 앞) */
  readonly inner: string;
}

/**
 * 최상위 `<TABLE>` 구역을 여닫는 횟수로 찾는다 — 정정사항 표가 셀 안에 또 다른 표를 넣는 서식에서
 * 안쪽 `</TABLE>` 에서 먼저 끊기지 않게 한다(correction-table `topLevelTableRanges` 와 같은 경계 계약).
 */
export function topLevelTableRanges(html: string): TopLevelTableRange[] {
  const out: TopLevelTableRange[] = [];
  const tags = /<TABLE\b[^>]*>|<\/TABLE\s*>/gi;
  let depth = 0;
  let outerStart = -1;
  let innerStart = -1;
  for (const match of html.matchAll(tags)) {
    const opening = !/^<\s*\//.test(match[0]);
    const index = match.index ?? 0;
    if (opening) {
      if (depth === 0) {
        outerStart = index;
        innerStart = index + match[0].length;
      }
      depth += 1;
    } else if (depth > 0) {
      depth -= 1;
      if (depth === 0 && outerStart >= 0) {
        out.push({ outerStart, outerEnd: index + match[0].length, inner: html.slice(innerStart, index) });
        outerStart = -1;
        innerStart = -1;
      }
    }
  }
  return out;
}

const linesOf = (html: string): string[] =>
  stripMarkup(html)
    .split("\n")
    .map((line) => line.trim())
    .filter((line) => line.length > 0);

/**
 * 표가 차지하는 본문 줄 범위를 문서 순서(`pointer`)를 따라 찾는다.
 * 표의 `stripMarkup` 줄 목록이 `attribution.lines`(같은 `stripMarkup(mainDoc)`)의 연속 구간과 같은지 확인한다.
 * 표 경계에서 앞뒤 글자가 한 줄로 붙는 서식이 있으면 첫 줄만 부분 일치로 시작점을 찾는다.
 */
function locateTableLines(
  lines: readonly AttributionLine[],
  tableLines: readonly string[],
  pointer: number,
): { startLine: number; endLine: number } | null {
  if (tableLines.length === 0) return null;
  const first = tableLines[0]!;
  const last = tableLines[tableLines.length - 1]!;
  for (let k = pointer; k <= lines.length - tableLines.length; k += 1) {
    let exact = true;
    for (let j = 0; j < tableLines.length; j += 1) {
      if (lines[k + j]!.text !== tableLines[j]) { exact = false; break; }
    }
    if (exact) return { startLine: k, endLine: k + tableLines.length - 1 };
  }
  for (let k = pointer; k < lines.length; k += 1) {
    const text = lines[k]!.text;
    if (!(text === first || text.endsWith(first) || text.startsWith(first))) continue;
    if (tableLines.length === 1 && (text.endsWith(last) || text.startsWith(last))) return { startLine: k, endLine: k };
    // 경계 병합이 있는 첫 줄·마지막 줄만 부분 일치를 허용하고 가운데 줄은 정확히 맞춘다.
    if (k + tableLines.length - 1 < lines.length) {
      let ok = true;
      for (let j = 1; j < tableLines.length - 1; j += 1) {
        if (lines[k + j]!.text !== tableLines[j]) { ok = false; break; }
      }
      const endText = lines[k + tableLines.length - 1]!.text;
      if (ok && (endText === last || endText.endsWith(last) || endText.startsWith(last))) {
        return { startLine: k, endLine: k + tableLines.length - 1 };
      }
    }
  }
  return null;
}

/* ── 사건·증권·시점 식별 ─────────────────────────────────────────────────── */

const REVISION_BEFORE_HEADER = /^(?:정정)?전\)?$/;
const REVISION_AFTER_HEADER = /^(?:정정)?후\)?$/;
const squash = (text: string): string => text.replace(/\s+/g, "");

/**
 * 표 내용의 증권 역할 — 사채 조건 어휘와 주식 발행 조건 어휘를 구분한다(둘 다면 mixed).
 * 강한 발행 구조 어휘(사채의 종류·권면총액·전환가능주식수 / 신주의 종류와 수·신주 발행가액·주식종류 `(주)/(원)` 행)를
 * 먼저 본다 — 유상증자 표에 참고로 실린 `전환가액`·`기준주가` 같은 약한 어휘가 증권 종류를 뒤집지 않게 한다(PR-15).
 */
const BOND_STRONG_ROLE = /사채의\s*(?:종류|권면|전자등록|이율|이자율|명칭|발행\s*조건)|전환사채|신주인수권부?\s*사채|교환사채|전환\s*가능\s*주식수|신주인수권\s*행사/;
const SHARE_STRONG_ROLE = /신주의?\s*종류와\s*수|신주\s*발행가액|증자\s*전\s*발행주식\s*총수|유상\s*증자|(?:보통|기타|우선|종류)주식\s*\(/;
const BOND_WEAK_ROLE = /(?:전환|행사|교환)\s*가액|만기일|이자율/;
const SHARE_WEAK_ROLE = /1\s*주당\s*액면가액|기준\s*주가|주당\s*(?:발행|모집)?\s*가액/;

export type TableSecurityRole = "share" | "bond" | "mixed" | "unknown";

function tableSecurityRole(cellsText: string): TableSecurityRole {
  const strongBond = BOND_STRONG_ROLE.test(cellsText);
  const strongShare = SHARE_STRONG_ROLE.test(cellsText);
  if (strongBond && strongShare) return "mixed";
  if (strongShare) return "share";
  if (strongBond) return "bond";
  const weakBond = BOND_WEAK_ROLE.test(cellsText);
  const weakShare = SHARE_WEAK_ROLE.test(cellsText);
  if (weakBond && weakShare) return "mixed";
  if (weakShare) return "share";
  if (weakBond) return "bond";
  return "unknown";
}

/** 문서 자신의 서식·표제가 가리키는 현재 사건 종류. */
export type DocumentDeclaredEvent = "share" | "bond" | "other" | "unknown";

const SHARE_FORMS = new Set(["rights_issue", "equity_prospectus", "rcps"]);
const BOND_FORMS = new Set(["cb", "bw", "eb", "bond_prospectus"]);

function eventOfForm(form: string): DocumentDeclaredEvent {
  if (SHARE_FORMS.has(form)) return "share";
  if (BOND_FORMS.has(form)) return "bond";
  if (form === "other" || form === "other_prospectus" || form === "") return "unknown";
  // 철회·합병·분할·감자·소각·차입·자사주·가액조정 등 — 증권 발행이 아닌 다른 서식.
  return "other";
}

/**
 * 현재 문서 **자신의** 표제(과거 인용 Z90-2 구역 밖의 제목 줄)에서 사건 종류를 읽는다.
 * `declaredForm` 을 그대로 쓰지 않는 이유 — 과거 인용 표제(`[주요사항보고서(전환사채권발행결정) (2025.03.14)]`)가
 * 문서 머리 40줄 안에 있으면 서식 분류가 그 인용 제목을 집어 온다(PR-05). 인용 구역 밖 표제만 본다.
 */
function documentDeclaredEvent(
  headerTitle: string | null,
  lines: readonly AttributionLine[],
  baseSpans: readonly ForbiddenSpan[],
): DocumentDeclaredEvent {
  const isTitleLike = (text: string): boolean => {
    const t = text.trim();
    if (!t || t.length > 80) return false;
    if (t.includes("|")) return false;
    if (/(?:습니다|합니다|입니다|됩니다|니다|다)[.。]?\s*$/.test(t)) return false;
    return true;
  };
  let sawUnclassifiedDocumentTitle = false;
  for (const line of lines.slice(0, 120)) {
    if (baseSpans.some((span) => line.index >= span.startLine && line.index <= span.endLine)) continue;
    if (!isTitleLike(line.text)) continue;
    const form = classifyReportForm(line.text);
    const event = eventOfForm(form);
    if (event !== "unknown") return event;
    if (/(?:주요\s*사항\s*보고서|증권\s*신고서)\s*\([^)]*\)/.test(line.text)
      || /(?:합병|분할|감자|소각|양수도|취득|처분|교환|철회|취소|차입)\s*(?:결정|보고)?/.test(line.text)) {
      sawUnclassifiedDocumentTitle = true;
    }
  }
  if (headerTitle) {
    const event = eventOfForm(classifyReportForm(headerTitle));
    if (event !== "unknown") return event;
    if (/(?:주요\s*사항\s*보고서|증권\s*신고서)\s*\(|(?:합병|분할|감자|소각|양수도|취득|처분|교환|철회|취소|차입)\s*(?:결정|보고)/.test(headerTitle)) {
      return "other";
    }
  }
  return sawUnclassifiedDocumentTitle ? "other" : "unknown";
}

/**
 * 정정표 밖(다른 표·본문)에 현재 사건의 **발행 조건 구조**가 있는가 — 있으면 미표제 정정표는 현재 사건임이 입증되지 않는다.
 * 문장형 가격 서술(`신주 발행가액: 1,400원`)은 독립 발행 구조가 아니다(그 문장과 표의 충돌은 기존 가격 충돌 계약이 다룬다).
 * 표 행(`| … |`) 또는 번호 절 표제로 시작하는 발행 조건 구조만 센다.
 */
const CURRENT_SHARE_STRUCTURE_RE = /^(?:\|\s*)?(?:\d+(?:-\d+)?\.\s*)?(?:신주의?\s*종류와\s*수)(?:\s*\([^)]*\))?\s*(?:\||:|$)/;
const CURRENT_SHARE_PRICE_STRUCTURE_RE = /^(?:\|\s*)?(?:\d+(?:-\d+)?\.\s*)?신주\s*발행가액\s*(?:\||$|\()|^\|.*신주\s*발행가액/;
const CURRENT_BOND_STRUCTURE_RE = /^(?:\|\s*)?(?:\d+(?:-\d+)?\.\s*)?사채의\s*(?:종류|이율|이자율|명칭|발행\s*조건|권면(?:\s*\(전자등록\))?\s*총액|전자등록\s*총액)|^\|.*(?:사채의\s*(?:종류|권면|전자등록)|(?:전환|행사|교환)\s*가액\s*\(원\))/;

function hasCurrentStructureOutsideTables(
  lines: readonly AttributionLine[],
  baseSpans: readonly ForbiddenSpan[],
  correctionTableLines: ReadonlySet<number>,
): boolean {
  for (const line of lines) {
    if (correctionTableLines.has(line.index)) continue;
    if (baseSpans.some((span) => line.index >= span.startLine && line.index <= span.endLine)) continue;
    const text = line.text;
    if (CURRENT_SHARE_STRUCTURE_RE.test(text) || CURRENT_SHARE_PRICE_STRUCTURE_RE.test(text) || CURRENT_BOND_STRUCTURE_RE.test(text)) return true;
  }
  return false;
}

/**
 * 문서 수준 정정 문서 긍정 신호 — 정정신고(보고)·정정대상 공시서류·[기재정정] 표지,
 * 또는 정정사유 + 정정사항 절. (호출부가 전문 머리에서 얻은 신호를 함께 넘긴다.)
 */
function hasCorrectionReportSignal(
  lines: readonly AttributionLine[],
  baseSpans: readonly ForbiddenSpan[],
  contextSignal: boolean,
): boolean {
  if (contextSignal) return true;
  let sawReason = false;
  let sawItems = false;
  for (const line of lines) {
    if (baseSpans.some((span) => line.index >= span.startLine && line.index <= span.endLine)) continue;
    const text = line.text;
    if (/정\s*정\s*신\s*고\s*\(\s*보\s*고\s*\)|정정\s*대상\s*공시서류|정정\s*관련\s*공시서류/.test(text)) return true;
    if (/^\[?\s*(?:기재|첨부)?\s*정정\s*\]?/.test(text) && /(?:주요\s*사항\s*보고서|증권\s*신고서|유상증자|전환사채|신주인수권|교환사채)/.test(text)) return true;
    if (/정정\s*사유/.test(text)) sawReason = true;
    if (/정정\s*사항|정정\s*내용/.test(text)) sawItems = true;
    if (sawReason && sawItems) return true;
  }
  return false;
}

/* ── 귀속 판정 결과 ──────────────────────────────────────────────────────── */

export type TableEventDecision = "CURRENT_EVENT" | "OTHER_EVENT" | "OTHER_SECURITY" | "UNATTRIBUTED" | "EXISTING_CITATION";

export interface TableEventAttribution {
  readonly tableId: string;
  /** mainDoc HTML 오프셋 — 하류 정정사항 표 추출기가 같은 표를 건너뛸 때 쓴다. */
  readonly outerStart: number;
  readonly outerEnd: number;
  readonly startLine: number;
  readonly endLine: number;
  readonly decision: TableEventDecision;
  readonly temporalRole: "CURRENT" | "AFTER" | "HISTORICAL" | "UNKNOWN";
  readonly securityRole: TableSecurityRole;
  readonly reasonCodes: readonly string[];
  readonly evidence: readonly string[];
  /** 현재 사건 구역에서 제외되는가 — forbiddenSpans(Z90-2) 에 같은 줄 범위를 넣는다. */
  readonly excluded: boolean;
}

export interface TableAttributionContext {
  readonly declaredForm: string;
  readonly headerTitle: string | null;
  /** 전문 머리의 정정 문서 신호(정정신고(보고)·정정대상 공시서류·[기재정정]). */
  readonly correctionDocumentSignal: boolean;
}

export interface TableAttributionResult {
  readonly spans: ForbiddenSpan[];
  readonly records: TableEventAttribution[];
}

interface CorrectionTableCandidate {
  readonly tableId: string;
  readonly range: TopLevelTableRange;
  readonly lineRange: { startLine: number; endLine: number } | null;
  readonly cellsText: string;
  readonly securityRole: TableSecurityRole;
}

/**
 * 문서의 최상위 물리 표 중 `정정 전`/`정정 후` 머리글을 가진 **정정 비교표**를 찾아
 * 현재 사건 귀속 여부를 판정한다. 현재 사건으로 입증되지 않은 표는 줄 범위를 Z90-2 제외 구역으로 돌려준다.
 */
export function attributeCorrectionTables(
  mainDocHtml: string,
  lines: readonly AttributionLine[],
  baseSpans: readonly ForbiddenSpan[],
  ctx: TableAttributionContext,
): TableAttributionResult {
  const records: TableEventAttribution[] = [];
  if (!mainDocHtml || lines.length === 0) return { spans: [], records };

  const ranges = topLevelTableRanges(mainDocHtml);
  const candidates: CorrectionTableCandidate[] = [];
  let pointer = 0;
  let tableCounter = 0;

  for (const range of ranges) {
    const tableId = `et${tableCounter++}`;
    let rows: string[][] = [];
    try {
      rows = expandTableRows(range.inner).map((row) => row.map((cell) => cell?.text ?? ""));
    } catch {
      rows = [];
    }
    if (rows.length === 0) continue;
    const headerRow = rows.findIndex((row) => {
      const squashed = row.map((cell) => squash(cell));
      return squashed.some((cell) => REVISION_BEFORE_HEADER.test(cell)) && squashed.some((cell) => REVISION_AFTER_HEADER.test(cell));
    });
    if (headerRow < 0) continue; // 정정 비교표가 아니면 이 계층의 대상이 아니다(일반 표는 기존 계약 유지).

    const tableLines = linesOf(mainDocHtml.slice(range.outerStart, range.outerEnd));
    const lineRange = locateTableLines(lines, tableLines, pointer);
    if (lineRange) pointer = lineRange.endLine + 1;
    const cellsText = rows.flat().join(" ");
    candidates.push({
      tableId,
      range,
      lineRange,
      cellsText,
      securityRole: tableSecurityRole(cellsText),
    });
  }

  if (candidates.length === 0) return { spans: [], records };

  const correctionTableLines = new Set<number>();
  for (const candidate of candidates) {
    if (!candidate.lineRange) continue;
    for (let i = candidate.lineRange.startLine; i <= candidate.lineRange.endLine; i += 1) correctionTableLines.add(i);
  }
  const docEvent = documentDeclaredEvent(ctx.headerTitle, lines, baseSpans);
  const correctionReport = hasCorrectionReportSignal(lines, baseSpans, ctx.correctionDocumentSignal);
  const otherStructure = hasCurrentStructureOutsideTables(lines, baseSpans, correctionTableLines);
  const spans: ForbiddenSpan[] = [];

  for (const candidate of candidates) {
    const evidence: string[] = [
      `document-form:${ctx.declaredForm}`,
      `document-event:${docEvent}`,
      `table-role:${candidate.securityRole}`,
      `correction-report:${correctionReport}`,
      `other-current-structure:${otherStructure}`,
    ];
    if (!candidate.lineRange) {
      records.push({
        tableId: candidate.tableId,
        outerStart: candidate.range.outerStart,
        outerEnd: candidate.range.outerEnd,
        startLine: -1,
        endLine: -1,
        decision: "UNATTRIBUTED",
        temporalRole: "UNKNOWN",
        securityRole: candidate.securityRole,
        reasonCodes: ["table-line-mapping-failed"],
        evidence,
        excluded: false, // 줄 위치를 입증하지 못한 표는 다른 줄을 잘라내지 않는다.
      });
      continue;
    }
    const { startLine, endLine } = candidate.lineRange;
    // 표의 모든 줄이 이미 표제 기반 인용 구역(Z90-2/U/C) 안이면 새 판정을 만들지 않는다.
    // 일부 줄만 걸친 경우는 표 전체를 현재 사건으로 쓰지 않도록 아래 귀속 판정을 그대로 적용한다.
    const alreadyCited = (() => {
      for (let i = startLine; i <= endLine; i += 1) {
        if (!baseSpans.some((span) => i >= span.startLine && i <= span.endLine)) return false;
      }
      return true;
    })();
    if (alreadyCited) {
      records.push({
        tableId: candidate.tableId,
        outerStart: candidate.range.outerStart,
        outerEnd: candidate.range.outerEnd,
        startLine,
        endLine,
        decision: "EXISTING_CITATION",
        temporalRole: "HISTORICAL",
        securityRole: candidate.securityRole,
        reasonCodes: ["already-in-cited-zone"],
        evidence,
        excluded: false,
      });
      continue;
    }

    const contradiction = (docEvent === "share" && candidate.securityRole === "bond")
      || (docEvent === "bond" && candidate.securityRole === "share");
    const inCorrectionSection = (() => {
      for (let i = Math.max(0, startLine - 1); i >= Math.max(0, startLine - 40); i -= 1) {
        if (/정정\s*사항|정정\s*내용|정정\s*대상\s*공시서류/.test(lines[i]!.text)) return true;
      }
      return false;
    })();
    evidence.push(`in-correction-section:${inCorrectionSection}`);

    let decision: TableEventDecision;
    let temporalRole: TableEventAttribution["temporalRole"] = "AFTER";
    const reasons: string[] = [];
    if (correctionReport && !contradiction) {
      // (C1) 문서 자체가 정정 문서 — 그 정정표는 현재 문서의 정정 표다.
      decision = "CURRENT_EVENT";
      reasons.push("correction-report-own-correction-table");
    } else if (docEvent === "other") {
      // (E1) 문서가 증권 발행이 아닌 다른 사건(분할·합병 등)이다.
      decision = "OTHER_EVENT";
      temporalRole = "HISTORICAL";
      reasons.push("document-event-not-securities-issuance");
    } else if (contradiction) {
      // (E2) 표의 증권 역할이 문서의 현재 증권과 다르다 — 증권별 분리.
      decision = "OTHER_SECURITY";
      temporalRole = "HISTORICAL";
      reasons.push(`security-role-mismatch:${docEvent}!=${candidate.securityRole}`);
    } else if (otherStructure) {
      // (E3) 정정표 밖에 현재 사건 발행 구조가 이미 있다 — 미표제 정정표는 현재 사건임이 입증되지 않았다.
      decision = "OTHER_EVENT";
      temporalRole = "HISTORICAL";
      reasons.push("unproven-correction-table-with-current-structure");
    } else if (candidate.securityRole === "mixed") {
      // (E4) 증권 역할 혼합 — 임의 확정 금지.
      decision = "UNATTRIBUTED";
      temporalRole = "UNKNOWN";
      reasons.push("mixed-security-correction-table");
    } else if (candidate.securityRole === "unknown") {
      // (E4) 사건·증권 정체 근거 불충분 — 임의 확정 금지.
      decision = "UNATTRIBUTED";
      temporalRole = "UNKNOWN";
      reasons.push("insufficient-event-identity-evidence");
    } else if (docEvent === "unknown" || docEvent === candidate.securityRole) {
      // (C2) 정정표가 문서의 유일한 현재 사건 발행 구조이고 증권 역할이 충돌하지 않는다.
      decision = "CURRENT_EVENT";
      reasons.push("sole-current-event-correction-table");
    } else {
      decision = "UNATTRIBUTED";
      temporalRole = "UNKNOWN";
      reasons.push("unproven-correction-table");
    }

    const excluded = decision !== "CURRENT_EVENT";
    records.push({
      tableId: candidate.tableId,
      outerStart: candidate.range.outerStart,
      outerEnd: candidate.range.outerEnd,
      startLine,
      endLine,
      decision,
      temporalRole,
      securityRole: candidate.securityRole,
      reasonCodes: reasons,
      evidence,
      excluded,
    });
    if (excluded) {
      spans.push({
        zone: "Z90-2",
        reason: `unproven_correction_table:${reasons[0] ?? decision}`,
        startLine,
        endLine,
      });
    }
  }

  return { spans, records };
}
