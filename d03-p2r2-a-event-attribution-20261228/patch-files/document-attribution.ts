/**
 * 문서 귀속(업무 사건·대상 증권·허용 근거 구역) 판정 — D-03 7축의 B·C·G 축.
 *
 * 왜 —
 *   기존 `isRightsIssueDocument`·`isEquityProspectus`·`debtProspectusForm` 은 문서 **전문**에
 *   `신주의 종류와 수`·`증권신고서(지분증권)` 같은 문구가 한 번이라도 나오면 참이 됐다.
 *   채무증권 신고서 본문에 **인용된 과거 유상증자 공시**의 표제·표·절 문구가 그대로 잡혀
 *   본건 서식·본건 사건으로 승격됐고, 그 결과 과거 기준주가·발행가·할인율이 본건 값이 됐다
 *   (D-03 위반: A 서식 단독 판정, B 현재 사건/과거 인용 미분리, C 대상 증권 미판정).
 *
 * 계약 —
 *   · 이 모듈은 **문서 판별 사실만** 만든다(값을 만들지 않는다). 순수 함수다.
 *   · 서식(A축)은 표제 판정(`report-taxonomy.classifyReportForm`)을 쓰되 **보조 신호**로만 쓴다.
 *   · 과거 인용·발행실적 구역(Z90-2)을 줄 경계로 식별해 현재 사건 근거에서 제외한다.
 *   · 현재 업무 사건(B축)·대상 증권(C축)이 \"명백히 아님\"으로 확정될 때만 `not_applicable` 이다.
 *     서식 단독으로는 확정하지 않는다.
 *   · 문구 목록으로 특정 회사·접수번호를 예외 처리하지 않는다(제도·서식 구조 어휘만).
 */
import { classifyReportForm, type ReportForm } from "../report-taxonomy";
import { documentHeaderTitle } from "./guards";
import { stripMarkup } from "../format";
import { attributeCorrectionTables, type TableEventAttribution } from "./table-event-attribution";

export interface AttributionLine {
  index: number;
  text: string;
  start: number;
  end: number;
}

export type AttributionZone =
  | "Z90-1"
  | "Z90-2"
  | "Z90-U"
  | "Z90-C"
  | "Z90-3"
  | "Z90-4"
  | "Z90-5"
  | "Z90-7"
  | "Z90-12"
  | "Z90-6";

export interface ForbiddenSpan {
  zone: AttributionZone;
  /** 사람이 읽는 사유 코드 */
  reason: string;
  startLine: number;
  /** 포함 끝 */
  endLine: number;
}

export type CurrentBusinessEvent = "share_issuance" | "debt_issuance" | "other_event" | "undetermined";
export type TargetSecurity = "share" | "bond" | "mixed" | "undetermined";

export interface DocumentAttribution {
  lines: AttributionLine[];
  headerTitle: string | null;
  /** 표제(또는 문서 머리)로 분류한 공시 서식 — A축 보조 신호 */
  declaredForm: ReportForm;
  /** 표지 `모집 또는 매출 증권의 종류 및 수` 원문(현재 문서 표지) */
  coverSecuritiesText: string | null;
  /** 현재 업무 사건(B축) */
  currentBusinessEvent: CurrentBusinessEvent;
  /** 대상 증권(C축) */
  targetSecurity: TargetSecurity;
  /** 적용 가능성 = B ∧ C */
  applicability: "applicable" | "not_applicable" | "undetermined";
  reasons: string[];
  /** 현재 문서가 지분증권 신고서인가(과거 인용 문구 제외) */
  isCurrentEquityProspectus: boolean;
  /** 현재 문서가 유상증자(신주 발행) 문서인가(과거 인용 표·절 제외) */
  isCurrentRightsIssue: boolean;
  /** 현재 사건이 채무증권 발행뿐인가(채무증권 신고서 단독) */
  isCurrentDebtOnly: boolean;
  hasCurrentBondStructure: boolean;
  /** 채무증권 발행 조건 구조(사채의 종류·이율·명칭, 권면/전자등록총액 등)가 현재 구역에 있는가 — B·C 독립 근거 */
  hasCurrentDebtStructure: boolean;
  hasCurrentRightsIssueStructure: boolean;
  /** 현재 사건의 신주 발행 조건 블록(`1. 신주의 종류와 수` + 발행가/증자방식)이 본문에 있는가 */
  currentShareIssuanceBlock: boolean;
  forbiddenSpans: ForbiddenSpan[];
  /** D-03 P2-R2-A(EXT-R1-04): 물리 정정 비교표별 사건 귀속 판정 기록(내부 전용 — 공개 structured 계약 아님). */
  tableAttributions: TableEventAttribution[];
}

export function buildAttributionLines(documentText: string): AttributionLine[] {
  const text = String(documentText ?? "");
  const lines: AttributionLine[] = [];
  let start = 0;
  let index = 0;
  for (const raw of text.split("\n")) {
    const end = start + raw.length;
    const trimmed = raw.trim();
    if (trimmed.length > 0) {
      lines.push({ index: index++, text: trimmed, start, end });
    }
    start = end + 1;
  }
  return lines;
}

/* ── 과거 공시 인용·발행실적 구역(Z90-2) 식별 ───────────────────────────── */

const PAST_HEADING_RULES: Array<{ re: RegExp; reason: string }> = [
  // `'주요사항보고서(유상증자결정)' (2023.05.08)` · `주요사항보고서(유상증자결정) - SK리츠(주)(2025.06.16)`
  // · `(참고) [정정]주요사항보고서(유상증자 결정) (2025.06.27)` · `주요사항보고서(유상증자 결정)(2025.07.30)`
  {
    re: /^\s*\|?\s*(?:\(\s*참고\s*\))?\s*[\[(（]?\s*(?:\[\s*(?:기재|첨부)?\s*정정\s*\])?\s*['‘’"“”]?\s*(?:주요사항보고서|증권신고서)\s*\([^)]*(?:유상증자|전환사채|신주인수권|교환사채|지분증권|채무증권)[^)]*\)\s*['‘’"“”]?\s*\]?\s*(?:[-–—:]|\(|（|\[)/,
    reason: "past_cited_disclosure_title",
  },
  // `[주요사항보고서(2023.11.06)]` · `[유상증자 결정(종속회사의 주요경영사항)]`
  {
    re: /^\s*\|?\s*\[\s*(?:정정\s*)?(?:주요사항보고서|유상증자\s*결정|유상증자결정|전환사채[^\]]*발행결정|신주인수권부사채[^\]]*발행결정)[^\]]*\]/,
    reason: "bracketed_cited_disclosure_title",
  },
  // `(9) 한화에어로스페이스(주)의 유상증자 결정 (25.03.20)` · `유상증자 결정 (2019.04.30)`
  {
    re: /^\s*\|?\s*(?:\(\s*\d+\s*\)\s*)?[^\n]{0,80}?(?:유상증자|증자)\s*(?:결정|결의)\s*[^\n]{0,30}?[\(（]\s*(?:\d{2,4}\s*[.\-/]\s*\d{1,2}\s*[.\-/]\s*\d{1,2}|\d{4}\s*년\s*\d{1,2}\s*월\s*\d{1,2}\s*일)\s*[\)）]/,
    reason: "dated_cited_disclosure_title",
  },
  // `증권신고서(지분증권)(2023.08.17)` · `자료: SK이노베이션(주) 증권신고서(지분증권)(2023.08.17)`
  {
    re: /^\s*\|?\s*자료\s*[:：].*증권신고서\s*\(\s*지분증권/,
    reason: "cited_equity_prospectus_source",
  },
  {
    re: /^\s*\|?\s*[^\n]{0,80}?증권신고서\s*\(\s*지분증권\s*\)\s*[\(（]\s*(?:19|20)\d{2}/,
    reason: "cited_equity_prospectus",
  },
  // `[제3자 배정 유상증자 관련]` · `[전환사채 발행 관련]` — 채무증권 신고서 본문에 붙는 참고 절.
  {
    re: /^\s*\|?\s*\[\s*[^\]]*(?:유상증자|증자|전환사채|신주인수권|교환사채)[^\]]*관련\s*\]/,
    reason: "bracketed_related_disclosure_section",
  },
  // `5. 발행실적보고 1)제25회 유상증자 관련` · `발행실적보고` · `증자 추이`
  {
    re: /^\s*\|?\s*(?:\d+\.\s*)?발행\s*실적\s*보고|^\s*(?:\d+\.\s*)?발행\s*실적\s*(?:현황|내역)|^\s*(?:\d+\.\s*)?증자\s*(?:추이|현황)/,
    reason: "past_issuance_history",
  },
  // `2. 증자비율, 할인율 등` · `[최근 3개년 공모 유상증자 증자비율 및 할인율]` — 과거 추이 표는
  // 본건 발행 조건이 아니라 과거 실적 비교표다(Z90-2). 이 표의 `할인율` 칸을 본건 값으로 읽지 않는다.
  {
    re: /^\s*\|?\s*(?:\d+\.\s*)?증자\s*비율\s*,\s*할인율|^\s*\[?\s*최근\s*\d+\s*개?년[^\n]*증자\s*비율[^\n]*할인율/,
    reason: "past_trend_table",
  },
];

const HOST_BOUNDARY_RE = /^(?:\|?\s*(?:【\s*(?:기\s*타|주요사항보고서)\s*】\s*$|【\s*전문가의\s*확인\s*】\s*$|제\s*\d+\s*[부장절]|[ⅠⅡⅢⅣⅤ]\.\s|\d+\.\s*(?:그\s*밖에|투자\s*판단|전문가의\s*확인|위험\s*요소|인수\s*인|첨부\s*서류|관련\s*공시)|※\s*관련\s*공시))/;

/**
 * 인용된 과거 공시 서식 밖으로 돌아가는 호스트 본문 문단(예: `또한 당사는 …`, `한편, …`).
 * 문단 길이 하한을 두지 않는다 — 짧은 `한편, …` 문단 뒤의 현재 요율까지 인용 구역이 삼키면
 * 현재 값이 사라진다(독립 검수 m-3). 문장 종결 어미로 끝나는 서술 문단만 호스트 본문으로 본다.
 */
function isHostNarration(text: string): boolean {
  if (text.length < 12) return false;
  if (!/^(?:또한|한편|추가적으로|이와\s*관련|자세한\s*(?:내용|사항)|위와\s*같이|따라서|당사는\s+(?:19|20)\d{2}\s*년)/.test(text)) return false;
  return /(?:습니다|합니다|입니다|됩니다|니다|다)\.\s*$/.test(text);
}

/**
 * 공시 표제 단위(표제 + 날짜·정정·주체·회차 표기 결합) — 인용 시작·종료·현재 사건 복귀의 **공통 모델**.
 *
 * 왜 —
 *   이전 구현은 인용 표제를 정규식 목록(`PAST_HEADING_RULES`)으로만 찾았다. 그래서
 *   ① 날짜가 괄호·대시 없이 공백으로 붙거나(`주요사항보고서(유상증자결정) 2023.05.08`) 표제와 날짜가
 *      두 줄로 갈리면(R-01) 어떤 규칙에도 걸리지 않아 과거 인용이 현재 값으로 채택됐고,
 *   ② 종속회사 인용 표제(`유상증자결정(종속회사의 주요경영사항)`)처럼 표제 자체가 다른 주체·다른 사건을
 *      가리키는데도 괄호·날짜가 없다는 이유로 격리되지 않아 실문서 3건의 발행가·기준주가가 오염됐으며(R-04),
 *   ③ 날짜 인용 뒤 **무표지 동반 표제**(현재 사건 첨부)로 돌아오는 경계를 몰라 정상 현재 값을 삼켰다(R-05).
 *
 * 규칙 —
 *   · 표제 한 줄(또는 다음 줄 날짜 전용 줄)을 **하나의 의미 단위**로 묶는다.
 *   · 표제 단위의 귀속은 "과거 인용으로 잡히지 않음"이 아니라 **표제 자체의 긍정 근거**로 정한다:
 *       날짜(같은 줄·다음 줄·괄호 유무)
 *       정정·참고 표시 / 대괄호·따옴표로 감싼 인용 / 다른 발행 주체 / 다른 회차 / 종속회사 표시
 *       → 과거·타 주체 인용(Z90-2).
 *       표시가 하나도 없고, 그 표제의 사건이 **현재 문서의 사건**과 같으면(예: 지분증권 신고서 안의
 *       유상증자결정 첨부, 유상증자결정 문서 본문) 현재 사건 동반 표제로 둔다.
 *       표시가 없어도 표제 사건(신주 발행 결정)이 현재 문서의 사건(채무증권 발행 등)과 다르면 인용이다.
 *   · 문서 자신의 표제(머리 첫 표제)는 인용이 아니다.
 */
const DATE_TOKEN_SRC = "(?:(?:19|20)?\\d{2}\\s*[.\\-/]\\s*\\d{1,2}\\s*[.\\-/]\\s*\\d{1,2}|\\d{4}\\s*년\\s*\\d{1,2}\\s*월\\s*\\d{1,2}\\s*일)";
const DATE_ONLY_LINE_RE = new RegExp(`^\\s*\\|?\\s*[\\[(（]?\\s*${DATE_TOKEN_SRC}\\s*[\\])）]?\\s*$`);
const DATE_IN_LINE_RE = new RegExp(DATE_TOKEN_SRC);
const HEADING_TOKEN_RE = /^(?:주요\s*사항\s*보고서\s*\(\s*[^)\n]{1,40}\s*\)|증권\s*신고서\s*\(\s*[^)\n]{1,40}\s*\)|(?:유상|무상|유무상)\s*증자\s*결정|전환\s*사채\s*발행\s*결정|신주\s*인수권\s*부?\s*사채\s*발행\s*결정|교환\s*사채\s*발행\s*결정|합병\s*결정|(?:회사\s*)?분할\s*결정|타법인\s*주식\s*(?:취득|처분)\s*결정|영업\s*(?:양수도|양도|양수)\s*결정|주식\s*교환\s*결정|(?:유상\s*)?감자\s*결정|출자\s*결정|신주\s*발행\s*결정)(?:\s*\(\s*종속\s*회사의?\s*주요\s*경영\s*사항\s*\))?/;
/** 문서명 전체형(괄호 문서명) 표제 — 피인용 문서 내부의 짧은 결정형 소제목(`유상증자 결정`)과 구분한다(V2-M03). */
const FULL_DOCUMENT_TITLE_RE = /^(?:\[?\s*(?:기재|첨부)?\s*정정\s*\]?\s*)?(?:주요\s*사항\s*보고서|증권\s*신고서)\s*\(\s*[^)\n]{1,40}\s*\)/;
function isFullDocumentTitleForm(text: string): boolean {
  const t = text.replace(/^\s*\|?\s*/, "").replace(/\s*\|\s*$/, "").replace(/^[\[\('‘’"“”\s]+/, "").replace(/^(?:기재|첨부)?\s*정정\s*[\]\s]+/, "").trim();
  return FULL_DOCUMENT_TITLE_RE.test(t);
}
/** 표제가 가리키는 업무 사건 유형 — 호스트 declaredForm 의 사건과 비교해 타 사건 인용을 판정한다(V2-M02). */
function headingEventType(matched: string): "share" | "bond" | "other" | "unknown" {
  if (/증권\s*신고서\s*\(\s*지분증권/.test(matched)) return "share";
  if (/증권\s*신고서\s*\(\s*채무증권/.test(matched)) return "bond";
  if (/(?:유상|무상|유무상)\s*증자|신주\s*발행\s*결정/.test(matched)) return "share";
  if (/전환\s*사채|신주\s*인수권\s*부?\s*사채|교환\s*사채/.test(matched)) return "bond";
  if (/합병|분할|타법인|영업\s*(?:양수도|양도|양수)|주식\s*교환|감자|출자/.test(matched)) return "other";
  return "unknown";
}

export interface HeadingUnit {
  citation: boolean;
  reason: string;
  /** 표제 다음 줄이 날짜 전용 줄인가 */
  dateOnNextLine: boolean;
}

function parseHeadingUnit(
  lines: AttributionLine[],
  index: number,
  hostShareCurrent: boolean,
  ownTitle = false,
  hostEventType: "share" | "bond" | "mixed" | "unknown" = hostShareCurrent ? "share" : "unknown",
): HeadingUnit | null {
  const rawLine = lines[index]?.text ?? "";
  let t = rawLine.replace(/^\s*\|?\s*/, "").replace(/\s*\|\s*$/, "").trim();
  if (!t || t.length > 140) return null;
  // 표 행(`| 표제 | 날짜 |`) 은 첫 칸을 표제로 보고 나머지 칸에서 날짜·식별자를 찾는다.
  let tableRowDated = false;
  if (t.includes("|")) {
    const cells = t.split("|").map((cell) => cell.trim()).filter((cell) => cell.length > 0);
    if (cells.length >= 2 && HEADING_TOKEN_RE.test(cells[0]!)) {
      tableRowDated = cells.slice(1).some((cell) => DATE_ONLY_LINE_RE.test(`| ${cell}`) || DATE_ONLY_LINE_RE.test(cell));
      t = cells[0]!;
    } else if (cells.length === 1) {
      t = cells[0]!;
    } else {
      return null;
    }
  }
  let bracketWrapped = false;
  let quoted = false;
  let marker = false;
  for (let pass = 0; pass < 4; pass += 1) {
    const marked = /^(?:\(\s*참고\s*\)|\[\s*(?:기재|첨부)?\s*정정\s*\]|\[\s*\(\s*정정\s*\)|\(\s*정정\s*\))\s*/.exec(t);
    if (marked) { marker = true; t = t.slice(marked[0].length); continue; }
    if (/^\[\s*/.test(t)) { bracketWrapped = true; t = t.replace(/^\[\s*/, ""); continue; }
    if (/^['‘’"“”]\s*/.test(t)) { quoted = true; t = t.replace(/^['‘’"“”]\s*/, ""); continue; }
    break;
  }
  const token = HEADING_TOKEN_RE.exec(t);
  if (!token) return null;
  const matched = token[0];
  let rest = t.slice(matched.length);

  let dated = tableRowDated;
  let otherIssuer = false;
  let otherRound = /제\s*\d+\s*회/.test(matched);
  let subsidiaryMarked = /종속\s*회사의?\s*주요\s*경영\s*사항/.test(matched);

  for (let pass = 0; pass < 8 && rest.trim().length > 0; pass += 1) {
    const trimmed = rest.trimStart();
    const closer = /^[\]'‘’"“”]\s*/.exec(trimmed);
    if (closer) {
      if (closer[0].includes("]")) bracketWrapped = true; else quoted = true;
      rest = trimmed.slice(closer[0].length);
      continue;
    }
    const delim = /^[-–—/:,·]\s*/.exec(trimmed);
    if (delim) { rest = trimmed.slice(delim[0].length); continue; }
    // 꼬리말 `(정정)`·`(참고)` — IR-01: `주요사항보고서(유상증자결정) 2023.05.08 (정정)`
    const trailingMark = /^[\[(（]\s*(?:정정|참고)\s*[\])）]\s*/.exec(trimmed);
    if (trailingMark) { marker = true; rest = trimmed.slice(trailingMark[0].length); continue; }
    // 날짜 앞 짧은 라벨(`공시일`·`접수일`·`결의일` 등) 허용 — IR-04
    const dateMatch = new RegExp(`^(?:(?:공시|접수|발행|결의|결정|기준|신고)\\s*일(?:자)?\\s*)?[\\[(（]?\\s*${DATE_TOKEN_SRC}\\s*[\\])）]?`).exec(trimmed);
    if (dateMatch) { dated = true; rest = trimmed.slice(dateMatch[0].length); continue; }
    const sub = /^\(\s*종속\s*회사의?\s*주요\s*경영\s*사항\s*\)\s*/.exec(trimmed);
    if (sub) { subsidiaryMarked = true; rest = trimmed.slice(sub[0].length); continue; }
    const round = /^제\s*\d+\s*회(?:차)?\s*/.exec(trimmed);
    if (round) { otherRound = true; rest = trimmed.slice(round[0].length); continue; }
    // 타 주체 표기 — `- SK리츠(주)(2025.06.16)` · `- (주)다른회사(2025.06.16)`
    if (trimmed.length <= 48 && /(?:\(\s*주\s*\)|㈜|주식\s*회사)/.test(trimmed)) {
      otherIssuer = true;
      if (DATE_IN_LINE_RE.test(trimmed)) dated = true;
      rest = "";
      continue;
    }
    return null; // 표제 뒤에 예상 밖 꼬리말이 붙은 줄은 표제 한 줄이 아니다
  }
  if (rest.trim().length > 0) return null;

  const nextIsDateOnly = index + 1 < lines.length && DATE_ONLY_LINE_RE.test(lines[index + 1]!.text);
  const dateOnNextLine = nextIsDateOnly;
  if (nextIsDateOnly) dated = true;

  if (ownTitle) return { citation: false, reason: "own_document_title", dateOnNextLine };
  if (dated) return { citation: true, reason: "dated_cited_disclosure_title", dateOnNextLine };
  if (marker) return { citation: true, reason: "corrected_or_reference_disclosure_title", dateOnNextLine };
  if (bracketWrapped || quoted) return { citation: true, reason: "bracketed_cited_disclosure_title", dateOnNextLine };
  if (otherIssuer) return { citation: true, reason: "other_subject_disclosure_title", dateOnNextLine };
  if (otherRound) return { citation: true, reason: "other_round_disclosure_title", dateOnNextLine };
  if (subsidiaryMarked) return { citation: true, reason: "subsidiary_disclosure_title", dateOnNextLine };
  // 표제 사건 유형이 호스트의 현재 사건과 다르면 다른 사건의 공시 표제다 — 인용(IR-06·IR-24·IR-25·IR-28).
  const headingEvent = headingEventType(matched);
  if (headingEvent !== "unknown" && hostEventType !== "unknown" && hostEventType !== "mixed" && headingEvent !== hostEventType) {
    return { citation: true, reason: "other_event_disclosure_title", dateOnNextLine };
  }
  const shareDecision = /유상\s*증자\s*결정|유상\s*증자결정/.test(matched);
  if (shareDecision && !hostShareCurrent) {
    return { citation: true, reason: "other_event_disclosure_title", dateOnNextLine };
  }
  return { citation: false, reason: "current_companion_heading", dateOnNextLine };
}

function findOwnTitle(lines: AttributionLine[], hostEventType: "share" | "bond" | "mixed" | "unknown" = "share"): { index: number; shareDecision: boolean } | null {
  // 문서 자신의 표제는 **첫 표제 단위**다. 첫 표제가 날짜·대괄호·따옴표·타 주체·다른 회차·종속회사 표시가
  // 없는(또는 `[정정]` 표지의) 표제면 문서 표제이고, 첫 표제부터 인용이면 문서 표제는 앞에 없다.
  // (예: `주요사항보고서 / 거래소 신고의무 사항` 표지 뒤 26번째 줄의 `유상증자 결정` 이 문서 자신의 표제.)
  // v2.2.3(L3/M06): 이 탐색이 호스트 사건 유형을 몰라 늘 `share` 로 가정했다 — `주요사항보고서(전환사채 발행
  // 결정 철회)` 표제가 "다른 사건의 인용"으로 분류돼 ownTitle 이 사라지고, 철회 서식 전체의 hostEventType 이
  // unknown 이 되어 `3. 철회 사유` 번호 절이 인용 종료 경계로 쓰이지 못했다. 호출부가 문서 서식에서
  // 파생한 사건 유형(철회 서식은 `mixed` — 철회 대상 사건을 표제에서 파생하기 전 단계)을 넘긴다.
  // v2.2.8(V228-C·EVT-09): **맨 첫 줄**이 괄호 문서명을 갖춘 전체형 표제(`증권신고서(지분증권)`·`주요사항보고서(...)`)이고
  // 대괄호·따옴표·타 발행주체 표시가 없으면, 다음 줄에 날짜가 있어도 문서 자신의 표제다
  // ("문서 자신의 표제(머리 첫 표제)는 인용이 아니다" — 표지 제목 + 그 아래 공시일은 통상 서식).
  if (lines.length > 0) {
    const firstText = lines[0]!.text.trim();
    if (isFullDocumentTitleForm(firstText)
      && !/^[\[('‘’"“”]/.test(firstText)
      && !/(?:\(\s*주\s*\)|㈜|주식\s*회사)/.test(firstText)
      && HEADING_TOKEN_RE.test(firstText.replace(/^\s*\|?\s*/, ""))) {
      return { index: 0, shareDecision: /유상\s*증자\s*결정|유상\s*증자결정/.test(firstText) };
    }
  }
  for (let i = 0; i < lines.length; i += 1) {
    const unit = parseHeadingUnit(lines, i, hostEventType === "share" || hostEventType === "mixed", false, hostEventType);
    if (!unit) continue;
    if (unit.reason === "current_companion_heading" || unit.reason === "corrected_or_reference_disclosure_title") {
      return { index: i, shareDecision: /유상\s*증자\s*결정|유상\s*증자결정/.test(lines[i]!.text) };
    }
    return null;
  }
  return null;
}

function isSubLabelStart(text: string): boolean {
  return /^(?:\(?\d+\)|[가-힣]\.|\(\d+\)|\[|【|※|-|·|▶|■|◆|[•◦▪①-⑳⑴-⒇⓵-⓾])/.test(text);
}

/**
 * `※ 관련공시` 줄 **다음**에 붙은 공시 첨부의 하위 서식 제목(`[제3자배정 근거, 목적 등]`·
 * `【종속회사에 관한 사항】` 등)이 이어지는가. 피인용 공시(유상증자결정 첨부 서식)는 내부에
 * `※ 관련공시` 꼬리말을 여러 번 싣고 그 뒤에 하위 서식이 계속된다 — 그 꼬리말에서 인용 구역을
 * 너무 일찍 끊으면 뒤따르는 피인용 표(대상자·가격)가 현재 사건 구역으로 새어 나온다.
 */
function continuesCitedSubForm(lines: AttributionLine[], index: number): boolean {
  for (let j = index + 1; j <= Math.min(lines.length - 1, index + 6); j += 1) {
    const t = lines[j]!.text.replace(/^\|\s*/, "").trim();
    if (!t || t === "-" || t === "|") continue;
    if (/^(?:\[[^\]]{1,40}\]|【[^】]{1,40}】)/.test(t)) return true;
    if (/^(?:[ⅠⅡⅢⅣⅤ]\.|\d+\.\s*[가-힣]|※|【)/.test(t)) return false;
  }
  return false;
}

interface CitationSpanEnd {
  endLine: number;
  /** 2,000줄 상한에 걸려 닫힌 경우 true (이후는 Z90-U — 상한 도달 자체는 복귀·탈락 근거가 아니다) */
  atLimit: boolean;
  /** 인용을 끝낸 무표지 동반 표제의 줄 (없으면 null) — 이후 블록은 companion_event_unproven(Z90-C) */
  companionAt: number | null;
}

function findCitationSpanEnd(lines: AttributionLine[], headingIndex: number, reason: string, hostShareCurrent: boolean, hostEventType: "share" | "bond" | "mixed" | "unknown" = hostShareCurrent ? "share" : "unknown", withdrawalForm = false): CitationSpanEnd {
  const isHistory = reason === "past_issuance_history";
  const isTrendTable = reason === "past_trend_table";
  const limit = Math.min(lines.length - 1, headingIndex + (isTrendTable ? 120 : 2000));
  // v2.2.2(K2/REV221-M02): 철회 서식의 인용 종료·복귀.
  //  · 철회 서식의 호스트 사건 유형은 철회 **대상** 금융사건(유상증자·전환사채 등)에서 파생한다.
  //  · 피인용 표제 자체가 철회 문서이면 그 안의 `3. 철회 사유`·번호 절은 피인용 문서의 내부 절이다 —
  //    복귀 근거로 쓰지 않는다(현재 사건 복귀는 서술 문단·새 표제·경계에서만).
  //  · 피인용 표제가 일반 발행결정 문서이면 호스트 정형 번호 절(특히 `3. 철회 사유`)이 인용 종료 경계다.
  //  · hostEventType 이 unknown 인 문서는 번호 절만으로 인용을 무조건 종료하지 않는다.
  const citedTitleText = lines[headingIndex]?.text ?? "";
  const citedIsWithdrawal = /(?:철회|취소)/.test(citedTitleText);
  const seenNumberedLabels = new Set<string>();
  if (isTrendTable) {
    for (let i = headingIndex + 1; i <= limit; i += 1) {
      const text = lines[i].text;
      if (i <= headingIndex + 2) continue;
      if (/^(?:\d+\.\s*[가-힣]|【[^】]*】\s*$|[ⅠⅡⅢⅣⅤ]\.)/.test(text)) return { endLine: i - 1, atLimit: false, companionAt: null };
      if (text.length > 90 && /(?:습니다|합니다|입니다|됩니다|니다)\./.test(text) && !isSubLabelStart(text)) return { endLine: i - 1, atLimit: false, companionAt: null };
    }
    // v2.2.1(J3/EXT-V22-15): 과거 추이표가 120줄 상한에 닿으면 이하 블록은 Z90-U(복귀 근거 전까지)다.
    return { endLine: limit, atLimit: limit < lines.length - 1, companionAt: null };
  }
  for (let i = headingIndex + 1; i <= limit; i += 1) {
    const text = lines[i].text;
    if (HOST_BOUNDARY_RE.test(text)) {
      if (/^\s*\|?\s*※\s*관련\s*공시/.test(text) && continuesCitedSubForm(lines, i)) continue;
      return { endLine: i - 1, atLimit: false, companionAt: null };
    }
    if (isHistory) {
      // 발행실적 구역은 인용된 공시 서식 여러 개를 품는다 — 구역 자체가 끝날 때까지 유지한다.
      continue;
    }
    // v2.2.2(K2): 철회 서식에서 피인용 문서가 철회 문서가 아닐 때, 호스트 정형 번호 절 표제는 인용 종료
    // 경계다(같은 표제가 인용 내부에 이미 나왔으면 피인용 내부 절이므로 복귀 근거에서 제외).
    if (withdrawalForm) {
      const hostLabel = citationReturnSectionLabel(text, hostEventType, true, citedIsWithdrawal);
      if (hostLabel && !seenNumberedLabels.has(hostLabel)) {
        return { endLine: i - 1, atLimit: false, companionAt: null };
      }
    }
    // 표제 단위(인용이든 현재 사건 동반 표제든)를 만나면 앞 구역은 끝난다. 특히 무표지 동반 표제는
    // **현재 사건으로 복귀하는 긍정 경계**다(R-05: 과거 인용 뒤 정상 현재 요율을 삼키지 않는다).
    // v2.2(V2-M03): 피인용 문서 내부의 짧은 결정형 소제목(`유상증자 결정` — 괄호 문서명 없는 형식)은
    // 피인용 문서 자신의 문서명/내부 절이므로 인용을 끝내지 않는다(IR-05). 문서명 전체형
    // (`주요사항보고서(유상증자결정)` 등)만 복귀 경계로 인정한다.
    const nextUnit = parseHeadingUnit(lines, i, hostShareCurrent, false, hostEventType);
    if (nextUnit) {
      if (!nextUnit.citation && !isFullDocumentTitleForm(lines[i].text)) continue;
      return { endLine: i - 1, atLimit: false, companionAt: nextUnit.citation ? null : i };
    }
    // 다음 인용 표제가 시작되면 그 앞에서 끝난다(새 구역이 이어진다).
    if (PAST_HEADING_RULES.some((rule) => rule.re.test(text))) return { endLine: i - 1, atLimit: false, companionAt: null };
    // 호스트 본문 문단으로 돌아오면 인용 구역이 끝난다.
    if (isHostNarration(text)) return { endLine: i - 1, atLimit: false, companionAt: null };
    const numberedNow = numberedSectionLabel(text);
    if (numberedNow) seenNumberedLabels.add(numberedNow);
  }
  return { endLine: limit, atLimit: true, companionAt: null };
}

/**
 * R3(v2.2.1 J3/M03) — 호스트 declaredForm 의 **번호 절 구조 표제**(`1. 신주의 종류와 수`, `1. 사채의 종류` …).
 *
 * 인용 상한(Z90-U) 이후 현재 사건 구역으로 돌아오는 **복귀 경계 후보다**.
 *  · 호스트 사건 유형(share/bond/mixed)의 정형 조건 절 이름만 인정한다(unknown 이면 쓰지 않는다).
 *  · 표제 하나만으로 후보를 확정하지 않는다 — 경계 뒤의 값은 기존 적격성 계약(역할·구역·단계)이 판정한다.
 *  · 피인용 문서 안에서 이미 나온 같은 번호 절 표제는 복귀 근거로 쓰지 않는다(citedLabels).
 */
function numberedSectionLabel(text: string): string | null {
  const t = text.replace(/^\s*\|?\s*/, "").replace(/\s*\|\s*$/, "").trim();
  if (!t || t.length > 140) return null;
  const numbered = /^\d+(?:-\d+)?\.\s*/.exec(t);
  if (!numbered) return null;
  const rest = t.slice(numbered[0].length).trim();
  // 표 행이면 첫 칸만 라벨이고, 같은 줄에 콜론으로 본문이 이어지면(`3. 철회 사유 : 사유`) 콜론 앞이 라벨이다.
  const label = rest.split("|")[0]!.split(/[:：]/)[0]!.trim();
  return label.length > 0 && label.length <= 48 ? label.replace(/\s+/g, "") : null;
}
// 번호 절 **표제 전체**가 정형 절 이름과 같아야 한다(라벨을 품은 표 행·지표 행은 제외 — 예:
// `7-2. 기준주가에 대한 할인율 또는 할증률 (%)` 은 절 표제가 아니라 요율 행이다).
// numberedSectionLabel 이 공백을 제거한 라벨을 넘긴다.
const HOST_SHARE_SECTION_RE = /^(?:신주의종류와수|신주발행가액|기준주가|자금조달의목적|증자방식|1주당액면가액|주당발행가액|신주배정기준일|청약일|납입일)(?:\([^)]{0,20}\))?$/;
const HOST_BOND_SECTION_RE = /^(?:사채의(?:종류|권면총액|권면\(전자등록\)총액|전자등록총액|이율|이자율|만기일|명칭|발행조건)(?:\([^)]{0,20}\))?|전환사채의조건|신주인수권부?사채의조건|교환사채의조건|자금조달의목적)(?:\([^)]{0,20}\))?$/;
/** 철회 서식 고유의 정형 번호 절 표제 — 철회 상태·사유·대상·일자. */
const WITHDRAWAL_SECTION_RE = /^(?:철회|취소)(?:사유|내용|일자?|대상|목적|방법|절차|사항|에관한사항)(?:\([^)]{0,20}\))?$/;
function hostSectionLabel(text: string, hostEventType: "share" | "bond" | "mixed" | "unknown", withdrawalForm = false): string | null {
  const label = numberedSectionLabel(text);
  if (!label) return null;
  const withdrawalOk = withdrawalForm && WITHDRAWAL_SECTION_RE.test(label);
  if (hostEventType === "unknown") return withdrawalOk ? label : null;
  const shareOk = (hostEventType === "share" || hostEventType === "mixed") && HOST_SHARE_SECTION_RE.test(label);
  const bondOk = (hostEventType === "bond" || hostEventType === "mixed") && HOST_BOND_SECTION_RE.test(label);
  return shareOk || bondOk || withdrawalOk ? label : null;
}

/** 인용 구역(Z90-2) 안에서 이미 본 번호 절 표제 — 피인용 문서 내부의 같은 번호 절을 R3 복귀 근거로 쓰지 않는다. */
function citedNumberedLabels(lines: AttributionLine[], startLine: number, endLine: number): Set<string> {
  const seen = new Set<string>();
  for (let i = startLine; i <= endLine && i < lines.length; i += 1) {
    const label = numberedSectionLabel(lines[i].text);
    if (label) seen.add(label);
  }
  return seen;
}

/** Z90-U 반환 탐색 — R1 새 인용 표제 · R2 호스트 서술 문단 · R3 호스트 번호 절 구조 표제. */
/**
 * v2.2.3(L3/EXT-V222-07) — 인용 종료(findCitationSpanEnd)와 Z90-U 복귀(findZ90UReturnLine)의 **같은 복귀 계약**.
 *
 * 일반 인용 종료는 `withdrawalForm && !citedIsWithdrawal && hostEventType !== "unknown"` 일 때만 번호 절을
 * 복귀 근거로 쓰는데, Z90-U 탐색은 피인용 문서의 철회 여부를 보지 않고 `unknown` 에서도 철회 고유 라벨을
 * 복귀 근거로 삼았다 — 같은 인용의 길이만 바꾸면(1,999줄 ↔ 2,001줄) 판정이 달라질 수 있었다.
 */
function citationReturnSectionLabel(
  text: string,
  hostEventType: "share" | "bond" | "mixed" | "unknown",
  withdrawalForm: boolean,
  citedIsWithdrawal: boolean,
): string | null {
  if (withdrawalForm) {
    if (citedIsWithdrawal || hostEventType === "unknown") return null;
    return hostSectionLabel(text, hostEventType, true);
  }
  return hostSectionLabel(text, hostEventType, false);
}

function findZ90UReturnLine(
  lines: AttributionLine[],
  fromLine: number,
  hostShareCurrent: boolean,
  hostEventType: "share" | "bond" | "mixed" | "unknown",
  citedLabels: Set<string>,
  withdrawalForm = false,
  citedIsWithdrawal = false,
): number {
  for (let j = fromLine; j < lines.length; j += 1) {
    const t2 = lines[j].text;
    const u2 = parseHeadingUnit(lines, j, hostShareCurrent, false, hostEventType);
    if (u2 && u2.citation) return j;
    if (isHostNarration(t2)) return j;
    const r3 = citationReturnSectionLabel(t2, hostEventType, withdrawalForm, citedIsWithdrawal);
    if (r3 && !citedLabels.has(r3)) return j;
  }
  return lines.length;
}

/** Z90-C(미입증 동반 블록) 끝 탐색 — 연속 동반 표제는 같은 Z90-C 로 이어 둔다(두 번째 동반 블록의 자동 승격 금지). */
function findZ90CEnd(lines: AttributionLine[], cStart: number, hostShareCurrent: boolean, hostEventType: "share" | "bond" | "mixed" | "unknown"): number {
  let cEnd = lines.length - 1;
  for (let j = cStart + 1; j < lines.length; j += 1) {
    const t2 = lines[j].text;
    if (HOST_BOUNDARY_RE.test(t2) || isHostNarration(t2)) { cEnd = j - 1; break; }
    const u2 = parseHeadingUnit(lines, j, hostShareCurrent, false, hostEventType);
    if (u2 && u2.citation) { cEnd = j - 1; break; }
    if (PAST_HEADING_RULES.some((r) => r.re.test(t2))) { cEnd = j - 1; break; }
  }
  return cEnd;
}

function detectForbiddenSpans(lines: AttributionLine[], hostShareCurrent: boolean, ownTitleIndex: number, hostEventType: "share" | "bond" | "mixed" | "unknown" = hostShareCurrent ? "share" : "unknown", withdrawalForm = false): ForbiddenSpan[] {
  const spans: ForbiddenSpan[] = [];
  const seenStarts = new Set<number>();
  for (let i = 0; i < lines.length; i += 1) {
    const text = lines[i].text;
    // ① 표제 단위(표제 + 날짜·정정·주체·회차) — 귀속을 표제 자체의 긍정 근거로 판정한다.
    const unit = parseHeadingUnit(lines, i, hostShareCurrent, i === ownTitleIndex, hostEventType);
    if (unit) {
      if (!unit.citation) continue; // 문서 자신의 표제·현재 사건 동반 표제
      if (seenStarts.has(i)) continue;
      // 이미 더 큰 구역 안이면 새 구역을 열지 않는다.
      if (spans.some((span) => i >= span.startLine && i <= span.endLine)) continue;
      seenStarts.add(i);
      const endRes = findCitationSpanEnd(lines, i, unit.reason, hostShareCurrent, hostEventType, withdrawalForm);
      spans.push({ zone: "Z90-2", reason: unit.reason, startLine: i, endLine: endRes.endLine });
      // v2.2(V2-M03·V2-M02): 상한 도달 → Z90-U(복귀 근거 R1·R2·R3 확인 전까지), 동반 표제 복귀 → Z90-C(미입증).
      if (endRes.atLimit && endRes.endLine < lines.length - 1) {
        const returnLine = findZ90UReturnLine(lines, endRes.endLine + 1, hostShareCurrent, hostEventType, citedNumberedLabels(lines, i + 1, endRes.endLine), withdrawalForm, /(?:철회|취소)/.test(text));
        if (returnLine - 1 > endRes.endLine) {
          spans.push({ zone: "Z90-U", reason: "citation_boundary_unresolved", startLine: endRes.endLine + 1, endLine: returnLine - 1 });
        }
      }
      if (endRes.companionAt !== null) {
        const cStart = endRes.companionAt;
        const cEnd = findZ90CEnd(lines, cStart, hostShareCurrent, hostEventType);
        if (cEnd >= cStart) spans.push({ zone: "Z90-C", reason: "companion_event_unproven", startLine: cStart, endLine: cEnd });
      }
      continue;
    }
    let rule: { re: RegExp; reason: string } | undefined;
    for (const candidate of PAST_HEADING_RULES) {
      if (!candidate.re.test(text)) continue;
      rule = candidate;
      break;
    }
    if (!rule) continue;
    if (seenStarts.has(i)) continue;
    // 이미 더 큰 구역 안이면 새 구역을 열지 않는다.
    if (spans.some((span) => i >= span.startLine && i <= span.endLine)) continue;
    seenStarts.add(i);
    const endRes = findCitationSpanEnd(lines, i, rule.reason, hostShareCurrent, hostEventType, withdrawalForm);
    spans.push({ zone: "Z90-2", reason: rule.reason, startLine: i, endLine: endRes.endLine });
    // v2.2.1(J3/EXT-V22-15): 표제 단위 인용(경로 A)과 과거 이력·추이표 인용(경로 B)의 Z90-U·Z90-C 처리를
    // 같게 한다 — 발행이력·추이표가 2,000줄/120줄 상한에 닿으면 나머지는 Z90-U(복귀 근거 전까지)이고,
    // 무표지 동반 표제로 끝났으면 뒤 블록은 Z90-C(미입증)다.
    if (endRes.atLimit && endRes.endLine < lines.length - 1) {
      const returnLine = findZ90UReturnLine(lines, endRes.endLine + 1, hostShareCurrent, hostEventType, citedNumberedLabels(lines, i + 1, endRes.endLine), withdrawalForm, /(?:철회|취소)/.test(text));
      if (returnLine - 1 > endRes.endLine) {
        spans.push({ zone: "Z90-U", reason: "citation_boundary_unresolved", startLine: endRes.endLine + 1, endLine: returnLine - 1 });
      }
    }
    if (endRes.companionAt !== null) {
      const cStart = endRes.companionAt;
      const cEnd = findZ90CEnd(lines, cStart, hostShareCurrent, hostEventType);
      if (cEnd >= cStart) spans.push({ zone: "Z90-C", reason: "companion_event_unproven", startLine: cStart, endLine: cEnd });
    }
  }
  return spans;
}

function lineInSpan(spans: ForbiddenSpan[], index: number, zone?: AttributionZone): boolean {
  return spans.some((span) => (zone === undefined || span.zone === zone) && index >= span.startLine && index <= span.endLine);
}

/** 현재 사건 구역에서 제외되는 모든 구역 — 과거 인용(Z90-2) + 미해결 경계(Z90-U) + 미입증 동반 블록(Z90-C). */
export function isExcludedLine(spans: ForbiddenSpan[], index: number): boolean {
  return lineInSpan(spans, index, "Z90-2") || lineInSpan(spans, index, "Z90-U") || lineInSpan(spans, index, "Z90-C");
}

/* ── 문서 머리(표제) 판정 ──────────────────────────────────────────────── */

function isTitleLikeLine(text: string): boolean {
  const t = text.trim();
  if (!t || t.length > 80) return false;
  if (t.includes("|")) return false; // 표 데이터 행
  // 서술 문장(문장 종결 어미)은 표제가 아니다 — 본문 문장의 `전환사채` 같은 어휘가 서식을 뒤집지 않게 한다.
  if (/(?:습니다|합니다|입니다|됩니다|니다|다)[.。]?\s*$/.test(t)) return false;
  return true;
}

function detectDeclaredForm(headerTitle: string | null, lines: AttributionLine[]): ReportForm {
  // 문서 머리 첫 몇 줄(표지)을 먼저 본다 — `documentHeaderTitle` 은 첨부서류 파일명·각주 날짜의
  // 괄호를 표제로 오인할 수 있다(예: `대표이사확인서_증권신고서(2020.05.11)` → other_prospectus).
  // I-02: 표 데이터 행(`|` 구분 셀)과 서술 문장의 내용어(예: 정정사항 표·본문 문장의 `전환사채 할인율`)가
  // 서식을 뒤집지 않도록 **제목·표제 줄만** 본다. 제목 줄 중 먼저 서식이 분류되는 줄이 문서 서식이다.
  const titleLines = lines.slice(0, 40).map((line) => line.text).filter(isTitleLikeLine);
  let prospectusFallback: ReportForm | null = null;
  for (const title of titleLines) {
    const form = classifyReportForm(title);
    if (form === "other") continue;
    if (form === "other_prospectus") {
      prospectusFallback = prospectusFallback ?? form;
      continue;
    }
    return form;
  }
  const head = titleLines.join(" ").slice(0, 900);
  const byHead = classifyReportForm(head);
  if (byHead !== "other" && byHead !== "other_prospectus") return byHead;
  if (headerTitle) {
    const byHeader = classifyReportForm(headerTitle);
    if (byHeader !== "other" && byHeader !== "other_prospectus") return byHeader;
  }
  if (prospectusFallback) return prospectusFallback;
  if (byHead !== "other") return byHead;
  if (headerTitle) {
    const byHeader = classifyReportForm(headerTitle);
    if (byHeader !== "other") return byHeader;
  }
  return "other";
}

function detectCoverSecuritiesText(lines: AttributionLine[], spans: ForbiddenSpan[]): string | null {
  // 표지 `모집 또는 매출 증권의 종류 및 수` 는 정정신고 표지·연혁 표 뒤에 올 수 있다(실문서 3건: 3,680번째 줄).
  // 문서 첫 120줄만 보면 표지를 놓쳐 채무증권 표지 문서가 표지 없음으로 판정된다 — 문서 전체를 본다.
  for (let i = 0; i < lines.length; i += 1) {
    if (isExcludedLine(spans, i)) continue;
    const match = /모집\s*또는\s*매출\s*증권의\s*종류(?:\s*및\s*수)?\s*:?\s*(.{0,240})$/.exec(lines[i].text);
    if (!match) continue;
    let value = (match[1] ?? "").trim();
    if (value.length < 4) {
      // 표지 표는 값이 다음 1~3줄로 쪼개진 경우가 있다(회사명·회차·사채명이 각 줄).
      for (let j = i + 1; j <= Math.min(lines.length - 1, i + 3); j += 1) {
        if (isExcludedLine(spans, j)) break;
        const next = lines[j].text.replace(/^\|\s*/, "").trim();
        if (/^(?:모집\s*또는\s*매출\s*총액|증권\s*신고서\s*및\s*투자설명서|금융위원회|발행\s*가액|이자율|만기일)/.test(next)) break;
        if (next.length > 0 && next !== "|") value = `${value} ${next}`.trim();
      }
    }
    if (value.length > 0) return value.slice(0, 320);
  }
  return null;
}

/**
 * 표지 `모집 또는 매출 증권의 종류 및 수` 값을 **역할별로 분해**해 실제 증권명만 남긴다(R-02).
 *
 * 이전 구현은 `주식회사`·`㈜`·`(주)` 같은 법인격 표기만 지우고 **회사명 자체**는 남겼다. 그래서
 * 회사명 안의 `신주`·`보통주`(`주식회사 신주산업`, `㈜신주물산`)나 설명문(`주식 발행가액 기준으로 산정`)이
 * 대상 증권으로 세어져 채무증권 단독 문서가 applicable·mixed 로 승격됐다.
 *
 * 역할 분리 -
 *   · 관계회사 설명(`관계회사: ㈜신주물산`) — 발행 증권이 아니라 관계 설명이므로 뺀다.
 *   · 조건 설명 괄호(`(주식 발행가액 기준으로 산정)`) — 증권명이 아니라 설명이므로 뺀다.
 *   · 발행 주체(법인격 표기 + 회사명 전체, `주식회사 ○○`·`㈜○○`·`○○㈜`) — 증권 종류 판정에서 뺀다.
 *   · 남은 증권명·회차·발행 조건 토큰만으로 대상 증권을 판정한다.
 */
/** 표지 값에서 발행 주체·관계회사 설명·조건 설명 괄호를 걷어내고 증권명·조건 토큰만 남긴다. */
function coverSecuritiesCore(text: string): string {
  let s = text.replace(/\s+/g, " ").trim();
  // ① 관계회사 설명 절 — `(관계회사: ㈜신주물산)`·`관계회사: …`
  s = s.replace(/[(\[（]?\s*관계\s*회사\s*[:：]?[^)\]）]*[)\]）]?/g, " ");
  // ② 설명 괄호 — 괄호 안에 증권 종류 어휘 없이 설명 어휘가 있으면 조건 설명으로 보고 뺀다.
  s = s.replace(/[(\[（]([^()\[\]（）]{1,80})[)\]）]/g, (_whole, inner: string) => {
    const hasSecurity = /(?:사채|회사\s*채|채무\s*증권|보통주|우선주|종류주|신주|지분\s*증권|전환|교환|신주\s*인수권)/.test(inner);
    const hasExplanation = /(?:기준|산정|의한|의함|표시|참고|발행\s*가액|액면|할인|할증|단위|등)/.test(inner);
    if (hasSecurity && !hasExplanation) return ` ${inner} `;
    return " ";
  });
  // ③ 발행 주체 — `주식회사 신주산업` · `㈜한국주식증권` · `(주)대한전기` (표기 + 회사명 전체)
  const nameChunk = "[가-힣A-Za-z0-9&·.\\-]+(?:\\s+[가-힣A-Za-z0-9&·.\\-]+){0,2}?";
  const boundary = "(?=\\s*(?:제\\s*\\d+\\s*회|무보증|무기명식|기명식|보증|이권부|사채|회사\\s*채|신주|보통주|우선주|종류주|지분\\s*증권|채무\\s*증권|국채|공채|[,;/)|]|$))";
  s = s.replace(
    new RegExp(`(?:주\\s*식\\s*회\\s*사|유\\s*한\\s*회\\s*사|합\\s*자\\s*회\\s*사|합\\s*명\\s*회\\s*사|재\\s*단\\s*법\\s*인|사\\s*단\\s*법\\s*인|\\(\\s*주\\s*\\)|\\(\\s*유\\s*\\)|㈜|㈏|㈐)\\s*${nameChunk}${boundary}`, "g"),
    " ",
  );
  // ④ 회사명 뒤에 붙는 법인격 표기 — `SK(주)` · `에스케이씨㈜`
  s = s.replace(new RegExp(`${nameChunk}\\s*(?:㈜|\\(\\s*주\\s*\\))`, "g"), " ");
  // ⑤ 회차(`제N회`) 바로 앞의 발행 주체 이름 — 법인격 표기가 없는 `신주산업 제1회 무보증사채`(IR-09).
  //    회차 앞 한 어절은 증권 종류가 아니라 회사명 자리다.
  s = s.replace(/^\s*[가-힣A-Za-z0-9&·.\-]+(?=\s*제\s*\d+\s*회)/, " ");
  s = s.replace(/([\s,;/])\s*[가-힣A-Za-z0-9&·.\-]+(?=\s*제\s*\d+\s*회)/g, "$1");
  return s.replace(/\s+/g, " ").trim();
}

function classifyCoverSecurities(text: string | null): TargetSecurity | "none" {
  if (!text) return "none";
  const normalized = coverSecuritiesCore(text);
  // `신주인수권부사채` 의 '신주'를 주식으로 세지 않도록 사채 어휘를 먼저 판정한다.
  const withoutBondWords = normalized.replace(
    /(?:무기명식|기명식|무보증|보증|이권부|무이권부|사모|공모|분리형|[제\s\d회-]+)*(?:신주\s*인수권\s*부\s*사채|신주인수권부사채|전환\s*사채|교환\s*사채|회사\s*채|사채|채무\s*증권)/g,
    " ",
  );
  const hasBond = /사채|회사\s*채|채무\s*증권|국채|공채|(?:신종|조건부)\s*자본\s*증권/.test(normalized);
  // 대상 증권 어휘 — `주식수`·`주식매수선택권` 같은 비증권 용법의 `주식`은 세지 않는다.
  const hasShare = /(?:보통주|우선주|종류주|신주|지분\s*증권)/.test(withoutBondWords)
    || /(?:^|[^가-힣])주식(?![가-힣])(?!\s*(?:수|회사|매수|선택|연계|담보|예탁|인수|전환|교부|배정))/.test(withoutBondWords);
  if (hasBond && hasShare) return "mixed";
  if (hasBond) return "bond";
  if (hasShare) return "share";
  return "none";
}

function detectCurrentShareIssuanceBlock(lines: AttributionLine[], spans: ForbiddenSpan[]): boolean {
  for (let i = 0; i < lines.length; i += 1) {
    if (isExcludedLine(spans, i)) continue;
    const text = lines[i].text;
    // `합병신주의 종류와 수` 는 신주 발행 조건 절이 아니다 — 라벨 앞 경계를 확인한다.
    if (!/(?:^|\s|\.)\s*1\.\s*신주의\s*종류와\s*수(?:\s|$|\||\()/.test(` ${text}`) && !/^\|?\s*신주의\s*종류와\s*수\s*$/.test(text)) continue;
    for (let j = i; j <= Math.min(lines.length - 1, i + 80); j += 1) {
      if (isExcludedLine(spans, j)) continue;
      if (/신주\s*발행가액|증자\s*방식|자금조달의\s*목적/.test(lines[j].text)) return true;
    }
  }
  return false;
}

function relatedDisclosureTailStart(lines: AttributionLine[]): number {
  for (let i = lines.length - 1; i >= 0; i -= 1) {
    if (/※\s*관련\s*공시/.test(lines[i].text)) return i;
  }
  return lines.length;
}

function hasCurrentStructure(lines: AttributionLine[], spans: ForbiddenSpan[], re: RegExp): boolean {
  for (let i = 0; i < lines.length; i += 1) {
    if (isExcludedLine(spans, i)) continue;
    if (re.test(lines[i].text)) return true;
  }
  return false;
}

function hasCurrentStructureBeforeTail(lines: AttributionLine[], spans: ForbiddenSpan[], re: RegExp): boolean {
  const tailStart = relatedDisclosureTailStart(lines);
  for (let i = 0; i < tailStart; i += 1) {
    if (isExcludedLine(spans, i)) continue;
    if (re.test(lines[i].text)) return true;
  }
  return false;
}

export function buildDocumentAttribution(
  documentText: string,
  mainDocHtml?: string,
  options: { correctionDocumentSignal?: boolean } = {},
): DocumentAttribution {
  const lines = buildAttributionLines(documentText);
  const headerTitle = documentHeaderTitle(documentText);
  const declaredForm = detectDeclaredForm(headerTitle, lines);
  // 지분증권 신고서·유상증자결정 문서는 신주 발행이 현재 사건이므로, 무표지 동반 표제
  //(`주요사항보고서(유상증자결정)`·`유상증자결정`)를 현재 사건 첨부로 본다. 채무증권 등 다른 사건
  //문서 안의 같은 표제는 과거·타 주체 인용으로 격리한다(표제 자체의 긍정 근거로 판정).
  const shareForm = declaredForm === "rights_issue" || declaredForm === "equity_prospectus" || declaredForm === "rcps";
  const debtFormDeclared = declaredForm === "bond_prospectus" || declaredForm === "cb" || declaredForm === "bw" || declaredForm === "eb";
  // v2.2.2(K2/REV221-M02): 철회 서식(declaredForm=withdrawal)은 철회 **동작** 서식이지 철회 대상 금융사건이 아니다.
  // 호스트 사건 유형은 철회 대상(유상증자·전환사채 등)에서 파생한다 — 경계(R3·철회 사유 절)를 그 사건 유형의
  // 정형 절 어휘로 가를 수 있어야 하고, 철회 서식 고유 절(`3. 철회 사유` 등)도 호스트 절로 인정한다.
  const withdrawalForm = declaredForm === "withdrawal";
  const ownTitle = findOwnTitle(lines, withdrawalForm ? "mixed" : debtFormDeclared ? "bond" : "share");
  const ownTitleIndex = ownTitle?.index ?? -1;
  const withdrawalTargetEventType = (() => {
    if (!withdrawalForm) return null;
    const titleText = `${ownTitleIndex >= 0 ? lines[ownTitleIndex]?.text ?? "" : ""} ${headerTitle ?? ""}`;
    if (/(?:유상\s*증자|무상\s*증자|유무상\s*증자|신주\s*발행|지분\s*증권|유상증자결정)/.test(titleText)) return "share" as const;
    if (/(?:전환\s*사채|신주\s*인수권\s*부?\s*사채|교환\s*사채|채무\s*증권|사채)/.test(titleText)) return "bond" as const;
    return null;
  })();
  const hostEventType: "share" | "bond" | "mixed" | "unknown" = shareForm ? "share" : debtFormDeclared ? "bond" : withdrawalTargetEventType ?? "unknown";
  // 문서 자신의 표제(첫 표제 단위)가 신주 발행 결정이면 그것 자체가 현재 사건의 긍정 근거다.
  // 단, 머리에서 서식이 이미 분류된 문서(예: 증권신고서(채무증권))에서는 본문의 무표지 유상증자결정이
  // 문서 표제가 아니라 다른 사건의 공시 표제다 — 서식이 `other` 인 문서에서만 문서 표제로 본다.
  // v2.2.1(J5): 철회 서식(`주요사항보고서(유상증자 결정 철회)`)도 문서 자신의 표제를 가진다 — 표제가
  // 사건 유형 비교로 과거 인용(`other_event_disclosure_title`)이 되어 문서 전체가 Z90-2 로 덮이지 않게 한다.
  // v2.2.1(J5): `[기재정정]주요사항보고서(전환사채권발행결정)` 처럼 문서 첫 표제가 `[정정]` 표지여도
  // 문서 자신의 표제다 — 서식이 분류된 문서에서도 첫 표제 단위를 확인해 인용으로 오인하지 않는다.
  let hostShareCurrent = shareForm || Boolean(ownTitle?.shareDecision);
  let forbiddenSpans = detectForbiddenSpans(lines, hostShareCurrent, ownTitleIndex, hostEventType, withdrawalForm);
  let coverSecuritiesText = detectCoverSecuritiesText(lines, forbiddenSpans);
  let coverClass = classifyCoverSecurities(coverSecuritiesText);
  // 표지가 혼재(사채 + 주식)인 채무증권 서식 — 현재 사건에 신주 발행이 포함되므로 무표지 동반 표제를
  // 다시 현재 사건 첨부로 본다(표지 근거를 얻은 뒤의 2차 판정).
  if (!hostShareCurrent && (coverClass === "share" || coverClass === "mixed")) {
    hostShareCurrent = true;
    forbiddenSpans = detectForbiddenSpans(lines, hostShareCurrent, ownTitleIndex, "mixed", withdrawalForm);
    coverSecuritiesText = detectCoverSecuritiesText(lines, forbiddenSpans);
    coverClass = classifyCoverSecurities(coverSecuritiesText);
  }
  // D-03 P2-R2-A(EXT-R1-04): 물리 표 식별 → 문서 구역 → 사건·증권·시점 → 현재 사건 귀속 증거.
  // 표제 기반 Z90-2 로 잡히지 않은 **미표제 타 사건 정정 비교표**는 긍정 귀속 근거가 있을 때만
  // 현재 사건으로 통과시키고, 아니면 표 전체를 현재 사건 구역에서 뺀다(가격·주식수·금액 혼입 차단).
  let tableAttributions: TableEventAttribution[] = [];
  if (mainDocHtml) {
    const tableResult = attributeCorrectionTables(mainDocHtml, lines, forbiddenSpans, {
      declaredForm,
      headerTitle,
      correctionDocumentSignal: options.correctionDocumentSignal === true,
    });
    tableAttributions = tableResult.records;
    if (tableResult.spans.length > 0) {
      forbiddenSpans = [...forbiddenSpans, ...tableResult.spans];
      // 제외 표가 표지 문구를 갖고 있던 경우 표지 근거도 제외 구역 기준으로 다시 읽는다.
      coverSecuritiesText = detectCoverSecuritiesText(lines, forbiddenSpans);
      coverClass = classifyCoverSecurities(coverSecuritiesText);
    }
  }
  const reasons: string[] = [];

  // 현재 문서 머리에 지분증권 신고서 표지가 있는가(과거 인용 구역 제외, 머리 80줄).
  const headEquityProspectus = (() => {
    const limit = Math.min(lines.length, 80);
    for (let i = 0; i < limit; i += 1) {
      if (isExcludedLine(forbiddenSpans, i)) continue;
      if (/증권\s*신고서\s*\(\s*지분증권\s*\)/.test(lines[i].text)) return true;
    }
    return false;
  })();
  const headDebtProspectus = (() => {
    const limit = Math.min(lines.length, 80);
    for (let i = 0; i < limit; i += 1) {
      if (isExcludedLine(forbiddenSpans, i)) continue;
      if (/증권\s*신고서\s*\(\s*채무증권\s*\)/.test(lines[i].text)) return true;
    }
    return false;
  })();
  // 머리 표제가 지분·채무 신고서 양쪽을 함께 가리키는 혼재 문서 표시 — 사유 기록용(보조).
  if (headEquityProspectus && headDebtProspectus) reasons.push("mixed_prospectus_head_titles");
  const isCurrentEquityProspectus = declaredForm === "equity_prospectus" || headEquityProspectus;
  const currentShareIssuanceBlock = detectCurrentShareIssuanceBlock(lines, forbiddenSpans);
  // D-03 이전 `hasRightsIssueStructure` 와 같은 어휘 계약을 **현재 구역(Z90-2 제외)** 에만 적용한다.
  // (`합병신주의 종류와 수` 는 제외 — 라벨 앞 경계를 확인한다.)
  // 구조 조건 — 문장 안에 우연히 들어간 `신주의 종류와 수`(정관 문구·인용 불릿)를 현재 신주 발행 구조로
  // 세지 않도록, 표 행이나 항목 라벨로 **줄이 시작되는** 경우만 인정한다(외부 감사 X01-A 단독 오판 방지).
  const hasCurrentExactRightsStructure = hasCurrentStructure(
    lines,
    forbiddenSpans,
    /^(?:\|\s*)?(?:\d+(?:-\d+)?\.\s*)?(?:신주의\s*종류와\s*수)(?:\s*\([^)]*\))?\s*(?:\||:|$)/,
  );
  const hasCurrentRightsIssueDecision = hasCurrentStructureBeforeTail(lines, forbiddenSpans, /유상증자\s*결정/);
  const hasCurrentRightsIssueStructure = hasCurrentExactRightsStructure;
  const hasCurrentBondStructure = hasCurrentStructure(
    lines,
    forbiddenSpans,
    /사채의\s*(?:종류|이율)|사채의\s*(?:권면|전자등록)\s*총액/,
  );
  // 채무증권 발행 조건 구조를 넓게 본다 — `사채의 명칭·이자율`·`권면(전자등록) 총액`·`전환사채의 조건`
  // 처럼 서식마다 다른 라벨도 현재 사건·대상 증권(사채)의 독립 본문 근거다.
  const hasCurrentDebtStructure = hasCurrentBondStructure || hasCurrentStructure(
    lines,
    forbiddenSpans,
    /사채의\s*(?:명칭|발행\s*조건|발행\s*내역)|사채의\s*(?:권면|전자등록)\s*(?:총액|금액)|권면\s*\(?\s*전자등록\s*\)?\s*총액|(?:전환|교환|신주인수권부)사채의\s*조건|사채의\s*이자율/,
  );
  const debtForm = declaredForm === "bond_prospectus" || declaredForm === "cb" || declaredForm === "bw" || declaredForm === "eb";
  const isCurrentBondOrWarrantOrExchange = hasCurrentBondStructure && !hasCurrentRightsIssueStructure;
  // 레거시 필드 게이트(`isRightsIssueDocument`) — D-03 B·C 적용성(`shareForm`)과 구분한다.
  // 기존 계약(전문 문구 부분일치)을 현재 구역으로 좁히되, 기대값·형제 필드가 바뀌지 않도록 같은 어휘를 쓴다.
  const isCurrentRightsIssue = declaredForm === "rights_issue" || declaredForm === "rcps"
    || (!isCurrentBondOrWarrantOrExchange
      && (hasCurrentExactRightsStructure || hasCurrentRightsIssueDecision || declaredForm === "equity_prospectus"));


  // ── B축·C축: 표지·본문의 현재 사건·증권 근거 (A 서식은 보조 신호 — 단독 확정 금지) ──
  // 표지 `모집 또는 매출 증권의 종류 및 수`(현재 증권)는 B·C의 독립 근거다. 표지가 없으면 본문의
  // 현재 발행 조건 구조(신주 발행 조건 블록·사채 발행 조건 표)로만 판정하고, 둘 다 없으면 undetermined.
  const coverShare = coverClass === "share" || coverClass === "mixed";
  const coverBond = coverClass === "bond" || coverClass === "mixed";
  // 지분 발행 서식에서 `기준주가로 하여 할인율 N%` 산식·`신주 발행가액`·`기준주가` 행은 현재 신주
  // 발행의 가격 조건 구조다(예: 지분증권 신고서 표지 + 발행 산식 — D-13 A27-11 계약 유지).
  // 전환·행사·교환가액 문맥의 같은 단어는 신주 발행 조건이 아니므로 제외한다.
  const currentSharePricingEvidence = hasCurrentStructure(
    lines,
    forbiddenSpans,
    /신주\s*발행가액|(?:^|\|\s*|\s)\d+\.\s*신주의\s*종류와\s*수|(?:^|\|\s*|\s)\d+\.\s*기준\s*주가/,
  );
  const hasCurrentSharePricingSentence = (() => {
    for (let i = 0; i < lines.length; i += 1) {
      if (isExcludedLine(forbiddenSpans, i)) continue;
      const text = lines[i].text;
      if (/전환\s*가액|행사\s*가액|교환\s*가액|신주\s*인수권/.test(text)) continue;
      if (/기준\s*주가[^.\n]{0,30}?(?:할인율|할증률|할증율)|(?:할인율|할증률|할증율)[^.\n]{0,30}?기준\s*주가/.test(text)) return true;
    }
    return false;
  })();
  const bodyShareEvidence = hasCurrentExactRightsStructure || currentShareIssuanceBlock
    || (shareForm && currentSharePricingEvidence) || hasCurrentSharePricingSentence;
  const bodyDebtEvidence = hasCurrentDebtStructure;
  const otherForm = declaredForm !== "other" && !shareForm && !debtForm;
  const mixedHeadTitles = headEquityProspectus && headDebtProspectus;

  let currentBusinessEvent: CurrentBusinessEvent;
  let targetSecurity: TargetSecurity;
  if (otherForm) {
    // 기타 업무 사건 서식(가액조정·권리행사·발행결과·소각·합병 등) — 서식이 사건 유형을 정한다.
    // 대상 증권은 표지·본문 근거가 있을 때만 확정한다(A 단독 C 확정 금지).
    currentBusinessEvent = "other_event";
    reasons.push(`declared_form_other_event:${declaredForm}`);
    if (coverClass !== "none") targetSecurity = coverClass;
    else if (bodyShareEvidence && !bodyDebtEvidence) targetSecurity = "share";
    else if (bodyDebtEvidence && !bodyShareEvidence) targetSecurity = "bond";
    else targetSecurity = "undetermined";
  } else if (coverShare || coverBond) {
    if (coverShare && coverBond) {
      currentBusinessEvent = "share_issuance";
      targetSecurity = "mixed";
      reasons.push("mixed_cover_shares_and_bonds");
    } else if (coverShare) {
      currentBusinessEvent = "share_issuance";
      targetSecurity = "share";
      reasons.push("cover_securities_share");
    } else {
      // 표지는 채무증권 단독 — 본문의 **신주 발행 조건 구조**(신주의 종류와 수·신주 발행가액 등)와
      // 실질이 충돌하면 표지만으로 채무증권 발행을 확정하지 않는다(R-06: 표지-본문 충돌 → undetermined).
      // 할인율 문장만 있는 경우(`기준주가로 하여 할인율 5%`)는 신주 발행 구조가 아니므로 충돌로 보지 않는다.
      const bodyShareStructure = hasCurrentExactRightsStructure || currentShareIssuanceBlock
        || (shareForm && currentSharePricingEvidence);
      if (bodyShareStructure) {
        currentBusinessEvent = "undetermined";
        targetSecurity = "undetermined";
        reasons.push(`cover_bond_vs_current_share_structure_conflict:${declaredForm}`);
      } else {
        currentBusinessEvent = "debt_issuance";
        targetSecurity = "bond";
        reasons.push(`cover_securities_bond:${declaredForm}`);
      }
    }
  } else if (mixedHeadTitles && bodyShareEvidence && !bodyDebtEvidence) {
    // 머리 표제에 지분·채무 신고서가 함께 있고 본문에 신주 가격 조건 구조가 있다 — 신주 발행 건 포함.
    currentBusinessEvent = "share_issuance";
    targetSecurity = "share";
    reasons.push("mixed_prospectus_head_with_share_price_structure");
  } else if (debtForm && bodyShareEvidence) {
    // 서식은 채무증권인데 표지 없이 본문에 신주 발행 조건 구조가만 있다 — 서식(A)과 본문이
    // 상반되므로 어느 쪽도 현재 사건으로 확정하지 않는다(외부 감사 D03-X01 서식-본문 충돌).
    currentBusinessEvent = "undetermined";
    targetSecurity = "undetermined";
    reasons.push(`debt_title_vs_current_share_structure_conflict:${declaredForm}`);
  } else if (shareForm && bodyDebtEvidence && !bodyShareEvidence) {
    currentBusinessEvent = "undetermined";
    targetSecurity = "undetermined";
    reasons.push(`share_title_vs_current_bond_structure_conflict:${declaredForm}`);
  } else if (bodyShareEvidence && !bodyDebtEvidence) {
    currentBusinessEvent = "share_issuance";
    targetSecurity = "share";
    reasons.push("current_share_issuance_structure");
  } else if (bodyDebtEvidence && !bodyShareEvidence) {
    currentBusinessEvent = "debt_issuance";
    targetSecurity = "bond";
    reasons.push("current_bond_issuance_structure");
  } else if (bodyShareEvidence && bodyDebtEvidence) {
    // 본문에 신주 발행 조건과 사채 발행 조건이 함께 있다 — 표지 없이 어느 쪽이 현재 사건인지 확정하지 않는다.
    currentBusinessEvent = "undetermined";
    targetSecurity = "undetermined";
    reasons.push(`body_share_and_bond_structures_conflict:${declaredForm}`);
  } else {
    currentBusinessEvent = "undetermined";
    targetSecurity = "undetermined";
    reasons.push(`no_current_event_or_security_evidence:${declaredForm}`);
  }

  // 채무증권 표지 + 본문에 신주 발행가액·기준주가 조건 문구가 인용 경계 없이 있으면
  // 현재 사건인지 인용인지 확정하지 않는다(D-13 대조군 (1) — A 서식 단독 확정 금지).
  if (
    debtForm
    && coverClass === "none"
    && !currentShareIssuanceBlock
    && currentBusinessEvent === "debt_issuance"
  ) {
    const unzonedSharePricing = (() => {
      for (let i = 0; i < lines.length; i += 1) {
        if (isExcludedLine(forbiddenSpans, i)) continue;
        const text = lines[i].text;
        // `6. 신주 발행가액` 표 행이 인용 구역 밖에 홀로 남은 경우만 사건 미확정으로 둔다.
        // (`기준주가` 단독 행은 전환가액 산정 기준주가 표 등 채무증권 조건에도 흔히 있다.)
        if (/^\|?\s*(?:\d+\.\s*)?신주\s*발행가액\s*(?:\||$)/.test(text)) {
          return true;
        }
      }
      return false;
    })();
    if (unzonedSharePricing) {
      currentBusinessEvent = "undetermined";
      reasons.push("share_pricing_without_citation_boundary_or_current_event");
    }
  }

  // ── 적용 가능성 = B ∧ C ──
  let applicability: DocumentAttribution["applicability"];
  if (currentBusinessEvent === "undetermined" || targetSecurity === "undetermined") {
    applicability = "undetermined";
  } else if ((currentBusinessEvent === "debt_issuance" || currentBusinessEvent === "other_event") || targetSecurity === "bond") {
    applicability = "not_applicable";
    if (currentBusinessEvent === "debt_issuance") reasons.push("B_debt_issuance_only");
    if (currentBusinessEvent === "other_event") reasons.push("B_other_event");
    if (targetSecurity === "bond") reasons.push("C_target_bond_only");
  } else {
    applicability = "applicable";
  }

  const isCurrentDebtOnly = applicability === "not_applicable" && currentBusinessEvent === "debt_issuance" && targetSecurity === "bond";

  return {
    lines,
    headerTitle,
    declaredForm,
    coverSecuritiesText,
    currentBusinessEvent,
    targetSecurity,
    applicability,
    reasons,
    isCurrentEquityProspectus,
    isCurrentRightsIssue,
    isCurrentDebtOnly,
    hasCurrentBondStructure,
    hasCurrentDebtStructure,
    hasCurrentRightsIssueStructure,
    currentShareIssuanceBlock,
    forbiddenSpans,
    tableAttributions,
  };
}

/**
 * 현재 사건 구역 텍스트 — 과거 인용(Z90-2) 줄을 뺀 문서 텍스트. 후보를 처음 추출할 때부터
 * 과거 인용 구역을 보지 않게 한다(사후 숫자·이름 비교로 지우지 않는다 — 독립 검수 M-2).
 */
export function buildCurrentScopeText(attribution: DocumentAttribution): string {
  const citation = citationLineIndexes(attribution);
  return attribution.lines.filter((line) => !citation.has(line.index)).map((line) => line.text).join("\n");
}

function citationLineIndexes(attribution: DocumentAttribution): Set<number> {
  const set = new Set<number>();
  for (const span of attribution.forbiddenSpans) {
    if (span.zone !== "Z90-2" && span.zone !== "Z90-U" && span.zone !== "Z90-C") continue;
    for (let i = span.startLine; i <= span.endLine; i += 1) set.add(i);
  }
  return set;
}

/**
 * 임의의 평문 텍스트에서 과거 인용(Z90-2) 구역의 줄과 **같은 내용의 줄**을 빼고 돌려준다.
 * `documentText` 가 mainDoc 기준으로 잘려 있을 때(원문 전문 폴백) 같은 귀속 규칙을 적용하기 위한 보조다.
 */
export function stripCitedLines(attribution: DocumentAttribution, rawText: string): string {
  if (!rawText) return rawText;
  const citation = citationLineIndexes(attribution);
  if (citation.size === 0) return rawText;
  const citedTexts = new Set<string>();
  for (const line of attribution.lines) {
    if (citation.has(line.index)) citedTexts.add(line.text);
  }
  if (citedTexts.size === 0) return rawText;
  return rawText.split("\n").filter((line) => !citedTexts.has(line.trim())).join("\n");
}

/**
 * HTML 보고서 본문에서 과거 인용(Z90-2) 구역의 표 행(`<TR>…</TR>`)을 제거한 현재 구역 HTML.
 * 표 행 단위 리더(`extractTargetRecipients`·`rowNumberAfterLabel` 등)가 후보를 처음부터
 * 현재 사건 구역에서만 읽게 한다.
 */
export function buildCurrentScopeHtml(html: string, attribution: DocumentAttribution): string {
  if (!html || attribution.forbiddenSpans.every((span) => span.zone !== "Z90-2" && span.zone !== "Z90-U" && span.zone !== "Z90-C")) return html;
  const citation = citationLineIndexes(attribution);
  if (citation.size === 0) return html;
  // 같은 문구의 행(표 머리글 등)이 현재 구역과 인용 구역에 **둘 다** 있을 수 있다 — 문구 비교가 아니라
  // HTML 행 순서와 본문 줄 순서를 순서대로 맞춰(두고 건너가기) 그 행의 위치로 인용 여부를 정한다.
  const rows = [...html.matchAll(/<TR\b[^>]*>[\s\S]*?<\/TR>/gi)];
  if (rows.length === 0) return html;
  const lineIndexByText = new Map<string, number[]>();
  attribution.lines.forEach((line, index) => {
    const list = lineIndexByText.get(line.text);
    if (list) list.push(index);
    else lineIndexByText.set(line.text, [index]);
  });
  const cursorByText = new Map<string, number>();
  const citedRow = new Set<number>();
  let pointer = 0;
  rows.forEach((row, rowIndex) => {
    const firstLine = stripMarkup(row[0]).trim().split("\n").map((line) => line.trim()).find((line) => line.length > 0) ?? "";
    if (!firstLine) return;
    const indices = lineIndexByText.get(firstLine);
    if (!indices) return;
    // 같은 문구가 여러 번 나오면 문서 순서를 따라 다음에 오는 줄과 맞춘다(이전 줄로 되돌아가지 않는다).
    let cursor = cursorByText.get(firstLine) ?? 0;
    while (cursor < indices.length && indices[cursor]! < pointer) cursor += 1;
    if (cursor >= indices.length) { cursorByText.set(firstLine, cursor); return; }
    const matched = indices[cursor]!;
    cursorByText.set(firstLine, cursor + 1);
    pointer = matched + 1;
    if (citation.has(matched)) citedRow.add(rowIndex);
  });
  if (citedRow.size === 0) return html;
  let rowIndex = -1;
  return html.replace(/<TR\b[^>]*>[\s\S]*?<\/TR>/gi, (row) => {
    rowIndex += 1;
    return citedRow.has(rowIndex) ? "" : row;
  });
}

export { lineInSpan as isLineInSpan };
