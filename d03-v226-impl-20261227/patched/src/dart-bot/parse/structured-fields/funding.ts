/**
 * 구조화 필드 **③-b 조달금액·자금사용** — `dart-client.ts`의 `extractStructuredFields` 몸통에서 분리
 * (2026-12-06 P2-4 Stage C, ROOT-PROBLEMS R2).
 *
 * 왜 —
 *   조달금액은 유상증자 목적표 합계·사채 권면총액·신고서 모집총액·차입금액 중 **문서가 어느
 *   서식인지**에 따라 정본이 달라진다. 정본 선택(우선순위)과 표 읽기를 한 곳에 모아, 금액이
 *   왜 그 값인지 추적할 수 있게 한다. 자금사용 표 자체는 `parse/funds.ts`가 소유한다.
 *
 * 계약 —
 *   · 목적표·표지·권면 라벨을 모두 시도하되, 채택은 서식별 우선순위(`resolveFundingAmounts`)가 한다.
 *   · 합계가 조달금액과 어긋나면 게이트가 보류로 남긴다 — 여기서 금액을 지어내지 않는다.
 */
import { acodeNumber as acodeNumberFrom, acodeValueEntries } from "../tables";
import { stripMarkup } from "../../format";
import type { StructuredContext } from "../structured-context";
import type { Correction } from "./correction";
import type { IssuanceNumbers, IssuancePrices } from "./issuance";
import type { Recipients } from "./recipients";
import { numericTableValue, parseBondResaleTerms, treasuryBondDealDocumentKind } from "../structured-readers";
import { closestFundsTableItems, documentMoneyMultiplier, extractUseOfFundsItems, extractUseOfFundsTranches } from "../funds";
import { guardScaledAmount } from "../amount-guard";
import { htmlRowRangeAt } from "../correction-table";
import { collectPriceEvidence, supportsCoverUnitPrice } from "../price-evidence";
import { decisionContext, decisionTrace, makeDecision, type DecisionPolicy, type FieldDecision } from "../structured-decisions";
import { deriveScopeIdentity } from "../scope-identity";
import { resolveTargetAllocation } from "../target-allocation";
import { strictNumericCell } from "../normalize";
import { PRICE_AMOUNT_ABS_TOL, PRICE_AMOUNT_TOL, STATED_TOTAL_PREF } from "../threshold-contracts";

/**
 * v2.2.2(K1/REV221-M01·EXT-V221-01·02) — 통화·환율 귀속의 **사건 절 경계**.
 *
 * `증권예탁증권(DR) 발행 결정`·`유형자산 취득결정` 같은 타 사건 표제와 번호 절 표제를 경계로 삼아,
 * 통화·환율 표기가 어느 절(업무 사건)에 속하는지 가른다.
 *
 * v2.2.1 의 번호 절 대안은 전체 `$` 앵커에 지배되어 `1. 가` 한 글자 표제만 매치했고, 로마 숫자·
 * 부·장·절 대안도 같은 이유로 한 글자 뒤 공백에서만 성립했다. v2.2.2 는 각 대안이 스스로
 * 줄 끝까지를 책임지게 하여(`.*` 없이 줄 끝 앵커가 필요한 대안만 `$` 유지) 번호 절·로마 숫자·
 * 부·장·절 표제가 모두 경계로 작동하게 한다.
 */
const CURRENCY_SECTION_BOUNDARY = /^(?:\|\s*)?(?:\d+(?:-\d+)?\.\s*[가-힣A-Za-z]|[ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ]\.\s*\S|제\s*\d+\s*[부편장절]\s*\S|\[\s*[^\]]{1,80}\s*\]$|【[^】]{1,80}】$|[가-힣A-Za-z0-9()㈜&\s·.-]{2,44}\s*(?:발행\s*결정|취득\s*결정|처분\s*결정|합병\s*결정|분할\s*결정|감자\s*결정|증자\s*결정|결정|투자\s*등)$)/;

export interface CurrencyTextSection {
  startLine: number;
  endLine: number;
  /** 원문 문자 오프셋(포함 시작·포함 끝) */
  start: number;
  end: number;
  /** 앞쪽에 경계 표제를 찾았는가(없으면 문서 머리에서 시작하는 preamble 구간) */
  hasBoundary: boolean;
  /** 절을 여는 표제 줄 원문 */
  heading: string;
  /** 표제가 **타 사건** 표제(발행·취득·합병… 결정)인가 — 호스트 문서의 조건 절이 아니다 */
  foreignEvent: boolean;
}

/**
 * v2.2.3(L1/M03·EXT-V222-04) — 한 줄이 '절 경계 표제'인가.
 *
 * 표를 펼친 텍스트에서 데이터 행(`| 1. 사채의 권면총액 (원) | 1,500,000,000`)은 셀이 둘 이상이다.
 * 이런 줄은 라벨 앞에 번호가 붙어 있을 뿐 **금액 행**이지 새 절이 아니다 — 표 데이터 행을 번호 절로
 * 오인하면 그 금액이 앞 절의 통화 선언과 끊긴다(IND222-05). 단일 셀 표제(`| 4. 자금조달의 목적`)는
 * 셀이 하나이므로 표제로 인정한다.
 */
export function isSectionBoundaryLine(line: string): boolean {
  const t = line.trim();
  if (!t) return false;
  const cells = t.split("|").map((cell) => cell.trim()).filter((cell) => cell.length > 0);
  if (cells.length > 1) return false;
  return CURRENCY_SECTION_BOUNDARY.test(t);
}

/**
 * v2.2.3(L1/M02) — 절 표제가 **다른 금융사건**의 표제인가.
 *
 * `2. 증권예탁증권(DR) 발행 결정` 처럼 사건 이름으로 끝나는 표제는 그 문서 자신의 발행 조건 절이
 * 아니라 타 사건(교환대상 사채·DR 등)의 절이다. 문서 표제(`주요사항보고서(...)`·`증권신고서(...)`)는
 * 타 사건 절이 아니다.
 */
export function isForeignEventSectionHeading(line: string): boolean {
  const t = line.trim().replace(/^\|\s*/, "").replace(/^\d+(?:-\d+)?\.\s*/, "").trim();
  if (!t || t.length > 60) return false;
  if (/^(?:\[\s*[^\]]{1,40}\s*\]|【[^】]{1,40}】)\s*$/.test(t)) return false; // 대괄호 절 표제는 호스트 내부 절
  const bare = t.replace(/^(?:\[\s*(?:기재|첨부)?\s*정정\s*\]|\(\s*정정\s*\)|['‘’"“”])\s*/, "").trim();
  if (/^(?:주요\s*사항\s*보고서|증권\s*신고서|일괄\s*신고서)\s*\(/.test(bare)) return false;
  // v2.2.4(P04/N2): `결정`이 붙지 않은 다른 사건 절 표제(증권예탁증권(DR) 발행 등)도 타 사건 절이다.
  if (/증권\s*예탁\s*증권|(?:^|[\s(])(?:DR|디알)\s*발행/.test(t)) return true;
  return /(?:(?:발행|취득|처분|합병|분할|감자|증자)\s*결정|결정|투자\s*등)$/.test(t);
}

/** 오프셋이 속한 절(경계 표제 ~ 다음 경계 표제 앞)의 줄·문자 범위. */
export function currencySectionAt(text: string, offset: number): CurrencyTextSection {
  const lines = text.split("\n");
  const starts: number[] = [];
  let pos = 0;
  for (const line of lines) { starts.push(pos); pos += line.length + 1; }
  let idx = lines.length - 1;
  for (let k = 0; k < lines.length; k += 1) {
    if (offset >= starts[k]! && offset <= starts[k]! + lines[k]!.length) { idx = k; break; }
  }
  let startIdx = 0;
  let hasBoundary = false;
  for (let k = idx; k >= 0; k -= 1) {
    if (isSectionBoundaryLine(lines[k]!)) { startIdx = k; hasBoundary = true; break; }
  }
  let endIdx = lines.length - 1;
  for (let k = idx + 1; k < lines.length; k += 1) {
    if (isSectionBoundaryLine(lines[k]!)) { endIdx = k - 1; break; }
  }
  const start = starts[startIdx] ?? 0;
  const end = Math.min(text.length, (starts[endIdx] ?? 0) + (lines[endIdx]?.length ?? 0) - 1);
  const heading = lines[startIdx]?.trim() ?? "";
  return { startLine: startIdx, endLine: endIdx, start, end: Math.max(start, end), hasBoundary, heading, foreignEvent: isForeignEventSectionHeading(heading) };
}

/**
 * 문서 머리 구간 — 첫 경계 표제 앞까지. 문서 첫 줄이 문서 표제(`주요사항보고서(...)`·`증권신고서(...)`)여서
 * 그 자체가 경계로 잡히면, 그 표지 아래·첫 번호 절 위의 표지 표(통화단위·기준환율)까지를 문서 머리로 본다.
 * 첫 줄이 타 사건 절 표제(예: `2. 증권예탁증권(DR) 발행 결정`)인 문서는 그 절이 문서 머리가 아니다(빈 구간).
 */
export function currencyPreambleRange(text: string): { start: number; end: number } {
  const lines = text.split("\n");
  let pos = 0;
  let firstBoundary = -1;
  for (let k = 0; k < lines.length; k += 1) {
    if (isSectionBoundaryLine(lines[k]!)) { firstBoundary = k; break; }
    pos += lines[k]!.length + 1;
  }
  if (firstBoundary < 0) return { start: 0, end: text.length };
  if (firstBoundary === 0) {
    const ownTitle = /^(?:\|\s*)?(?:\[\s*(?:기재|첨부)?\s*정정\s*\]\s*)?['‘’"“”]?\s*(?:주요\s*사항\s*보고서|증권\s*신고서|일괄\s*신고서)\s*\(/.test(lines[0]!.trim());
    if (ownTitle) {
      const first = currencySectionAt(text, 0);
      return { start: 0, end: first.end };
    }
    return { start: 0, end: -1 };
  }
  return { start: 0, end: pos - 1 };
}

export interface CurrencyDeclarationHit { index: number; currency: string }

/** 현재 사건 구역의 명시적 통화 선언 전부(첫 매치만 보지 않는다 — 절별·복수 선언 대조). */
export function currencyDeclarationsIn(text: string): CurrencyDeclarationHit[] {
  const out: CurrencyDeclarationHit[] = [];
  const pattern = /(?:(?:통화단위|통화)\s*[:：]\s*([A-Za-z]{3})(?![A-Za-z]))|(?:([A-Za-z]{3})\s*:\s*[A-Za-z\s-]+(?:Won|Dollar|Yen|Euro))/g;
  for (const match of text.matchAll(pattern)) {
    const code = (match[1] ?? match[2] ?? "").toUpperCase();
    if (code.length === 3) out.push({ index: match.index ?? 0, currency: code });
  }
  return out;
}

/** 평문으로 펼친 표에서 `기준환율(등)` 라벨 칸 바로 다음 칸의 숫자만 모은다(문장 속 언급 배제). */
export function exchangeRatesInText(text: string): number[] {
  const values: number[] = [];
  const take = (raw: string | undefined): void => {
    if (raw === undefined) return;
    const value = strictNumericCell(raw);
    if (value !== null && Number.isFinite(value) && value > 0) values.push(value);
  };
  for (const line of text.split("\n")) {
    const cells = line.split("|").map((cell) => cell.trim());
    for (let i = 0; i < cells.length; i += 1) {
      const cell = cells[i]!;
      if (/^-?\s*기준환율(?:등)?$/.test(cell)) {
        take(cells[i + 1]);
        continue;
      }
      // `<TE>`·`<TU>` 같은 비표준 셀 태그는 `|` 구분자로 펼쳐지지 않아 라벨과 값이 한 칸으로 붙는다.
      // 라벨로 **시작하는** 칸만 인정한다(문장 속 `… 기준환율은 1,380원` 같은 언급은 제외).
      const inline = /^-?\s*기준환율(?:등)?\s+(.+)$/.exec(cell);
      if (inline) take(inline[1]);
    }
  }
  return values;
}

/** 완전한 숫자 토큰(경계 일치)의 첫 위치 — `260,000,000,000` 이 `1,260,000,000,000` 안에서 맞지 않는다. */
export function numberTokenIndex(text: string, value: number): number {
  const formatted = value.toLocaleString("en-US");
  for (const token of [formatted, String(value)]) {
    const escaped = token.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const match = new RegExp(`(?<![\\d,])${escaped}(?![\\d,])`).exec(text);
    if (match && match.index !== undefined) return match.index;
  }
  return -1;
}

/** 회차 식별 — 상세 회차(`320-1`)를 보존한다(요약 숫자만으로 뭉치지 않는다). */
function roundIdentityOf(raw: string | null | undefined): { summary: string; detail: string | null; key: string } | null {
  if (!raw) return null;
  const match = String(raw).match(/^\s*(?:제\s*)?(\d{1,4})(?:\s*-\s*(\d{1,3}))?/);
  if (!match) return null;
  const summary = match[1]!;
  const detail = match[2] ?? null;
  return { summary, detail, key: detail ? `${summary}-${detail}` : summary };
}

export function readFundsPurpose(state: StructuredContext & IssuancePrices) {
  const {
    isRightsIssueDocument,
  } = state;
  // v2.2(V2-E02·CE-V2-02): 자금 목적·조달금액 후보는 현재 사건 구역(과거 인용 Z90-2 제외)에서만 읽는다.
  const documentText = state.currentDocumentText ?? state.documentText;
  const scopedLastTextNumberWithIndex = (pattern: RegExp, preferSecondCapture = false): { value: number; index: number } | null => {
    const match = [...documentText.matchAll(pattern)].at(-1);
    const value = preferSecondCapture && match?.[2] ? match[2] : match?.[1];
    if (!match || !value) return null;
    const parsed = Number(value.replace(/,/g, ""));
    if (!Number.isFinite(parsed)) return null;
    return { value: parsed, index: (match.index ?? 0) + match[0].lastIndexOf(value) };
  };
  const {
    rightsIssueShares,
    rightsIssuePrice,
  } = state;
  // 자금조달 목적 표의 금액 셀 합계. 셀 구분자 '|' 때문에 텍스트 정규식이 놓치던 대형
  // 유상증자(고려아연 2.85조 등)를 표에서 직접 읽는다.
  // v2.2.3(L1/M01): 금액을 고른 **함수**가 그 금액의 원문 위치를 함께 돌려준다 — 다른 함수가
  // 같은 금액을 문서에서 다시 찾지 않는다(과거 DR 절의 '자금조달의 목적' 문구를 원천으로 삼아
  // 원화 목적금액이 USD 로 환산되던 경로 제거).
  const rightsIssuePurpose = isRightsIssueDocument
    ? (() => {
      // `4. 자금조달의 목적` 절만 본다. 문서 뒤쪽 `20. 기타`의 자금 상세내역 표가 같은 금액을
      // 한 번 더 적는 서식이 있어, 전문에서 합산하면 조달금액이 정확히 2배가 된다
      // (노블엠앤비 20211130002023: 309억 → 620억).
      const sectionStart = (() => {
        const matches = [...documentText.matchAll(/4\.\s*자금\s*조달의\s*목적/g)];
        // 정정 신고서 본문이 정정 전·후로 두 번 실리면 **마지막**(정정 후) 절을 봐야 한다
        // (아이톡시 20240216000006: 정정 전 1,999,996,740 vs 정정 후 999,999,000).
        // 다만 정정사항 표의 항목 칸(`4. 자금조달의 목적 운영자금(원) 타법인…`)이 본문 절보다
        // 뒤에 잡히는 서식이 있다 — 뒤에 `5. 증자방식`이 오는 마지막 절을 본문으로 고른다
        // (청보산업 20210526900316: 정정 표 라벨에서 잘려 타법인 금액만 조달금액이 됐다).
        for (let index = matches.length - 1; index >= 0; index -= 1) {
          const tail = documentText.slice(matches[index]!.index);
          if (/5\.\s*증자\s*방식/.test(tail.slice(0, 2_000))) return matches[index]!.index;
        }
        return matches.at(-1)?.index ?? -1;
      })();
      let scope = documentText;
      if (sectionStart >= 0) {
        const tail = documentText.slice(sectionStart);
        const sectionEnd = tail.search(/5\.\s*증자\s*방식/);
        scope = sectionEnd > 0 ? tail.slice(0, sectionEnd) : tail.slice(0, 1_500);
      }
      // 2026-12-06 R3: 정정 신고서의 한 행은 `운영자금(원) | 1,999,998,939 | 1,999,999,907` 처럼
      // 정정 전·후 금액을 나란히 적는다. 첫 숫자만 읽으면 **정정 전** 금액이 조달금액이 되어
      // 단가×주식수 검산이 깨지고 발행가(issuePrice)까지 null이 됐다(20260916000351).
      // 행 안의 마지막 금액(정정 후)을 쓴다.
      const purposePattern = /(?:시설자금|영업양수자금|운영자금|채무상환자금|타법인\s*증권\s*취득자금|기타자금)\s*\(원\)\s*(?:\|\s*)?([\d,]+(?:\s*\|\s*[\d,]+)*)/g;
      // 같은 목적이 여러 번(정정 전·정정 후) 나오면 **마지막**(정정 후) 값을 쓴다
      // (제주항공 20221031000498: 306,382,983,750과 217,327,663,140을 더해 5,237억이 됐다).
      const lastByPurpose = new Map<string, { value: number; index: number }>();
      for (const match of scope.matchAll(purposePattern)) {
        const label = (match[0].match(/^(시설자금|영업양수자금|운영자금|채무상환자금|타법인\s*증권\s*취득자금|기타자금)/)?.[0] ?? "").replace(/\s+/g, "");
        const cells = (match[1] ?? "").split("|").map((cell) => cell.trim()).filter(Boolean);
        const lastCell = cells.at(-1) ?? "";
        const value = Number(lastCell.replace(/,/g, ""));
        if (!Number.isFinite(value) || value <= 0) continue;
        const cellOffset = match[0].lastIndexOf(lastCell);
        lastByPurpose.set(label, { value, index: sectionStart + (match.index ?? 0) + (cellOffset >= 0 ? cellOffset : 0) });
      }
      if (lastByPurpose.size === 0) return null;
      let total = 0;
      let originIndex = -1;
      for (const entry of lastByPurpose.values()) {
        total += entry.value;
        if (originIndex < 0 || entry.index < originIndex) originIndex = entry.index;
      }
      return total > 0 ? { value: total, index: originIndex, role: "purpose_table" as const } : null;
    })()
    : null;
  const rightsIssuePurposeAmount = rightsIssuePurpose?.value ?? null;
  // 2026-12-06 R3: 한 행에 정정 전·후 금액이 나란히 오면(`운영자금(원) | 1,999,998,939 | 1,999,999,907`)
  // 행의 마지막(정정 후) 금액을 쓴다.
  const purposeMatches = [...documentText.matchAll(/(?:시설자금|영업양수자금|운영자금|채무상환자금|타법인\s*증권취득자금|기타자금)\s*\(원\)\s*(?:\|\s*)?([\d,]+(?:\s*\|\s*[\d,]+)*)/g)];
  /**
   * 목적별 **마지막** 값을 합한다 — 정정 신고서는 정정사항 표(정정 전·후)와 본문에 같은 라벨이 여러 번
   * 나오고, 본문(마지막)이 정정 후 값이다. 모두 더하면 조달금액이 2~3배가 된다
   * (제주항공 20221031000498: 306,382,983,750 + 217,327,663,140×2 = 741,038,310,030,
   * 실제 확정 발행가액 7,980원 × 27,234,043주 = 217,327,663,140).
   */
  const sumOfPurposes = (() => {
    const lastByPurpose = new Map<string, number>();
    for (const match of purposeMatches) {
      const label = (match[0].match(/^(시설자금|영업양수자금|운영자금|채무상환자금|타법인\s*증권취득자금|기타자금)/)?.[0] ?? "").replace(/\s+/g, "");
      const cells = (match[1] ?? "").split("|").map((cell) => cell.trim()).filter(Boolean);
      const value = Number((cells.at(-1) ?? "").replace(/,/g, "")) || 0;
      if (value > 0) lastByPurpose.set(label, value);
    }
    let total = 0;
    for (const value of lastByPurpose.values()) total += value;
    return total;
  })();

  // v2.2.3(L1/M01): 각 후보도 **실제로 읽은 위치**를 함께 돌려준다 — `4. 자금조달의 목적` 문구를
  // 문서 처음부터 다시 찾던 종전 경로(purposeSectionAt)는 다른 절의 같은 문구를 원천으로 잡았다.
  const rightsIssueFunding = isRightsIssueDocument
    ? (
        rightsIssuePurpose
        ?? (() => {
          const hit = scopedLastTextNumberWithIndex(/(?:자금조달의\s*목적|자금의\s*사용목적)[\s\S]{0,500}?(?:합\s*계|총\s*액)\s*(?:\(원\))?\s*:?\s*([\d,]+)/g);
          return hit ? { ...hit, role: "purpose_total_text" as const } : null;
        })()
        ?? (() => {
          const hit = scopedLastTextNumberWithIndex(/(?:합\s*계|총\s*액)\s*\(원\)\s*([\d,]+)/g);
          return hit ? { ...hit, role: "total_label" as const } : null;
        })()
        ?? (sumOfPurposes > 0
          ? { value: sumOfPurposes, index: purposeMatches.length > 0 ? (purposeMatches.at(-1)!.index ?? -1) : -1, role: "purpose_rows_sum" as const }
          : null)
        ?? (() => {
          const hit = scopedLastTextNumberWithIndex(/(?:사채의\s*권면총액|사채의\s*전자등록총액|모집총액|매출총액)\s*\(원\)\s*([\d,]+)/g);
          return hit ? { ...hit, role: "face_label" as const } : null;
        })()
        // v2.2.5(EXT-V224-02): 발행가 칸에 총액이 오기된 서식에서 `주식수 × 오기 발행가`(666,000 × 978,000,000 =
        // 651조)를 조달금액으로 만들지 않는다 — 파생 곱셈보다 앞서 **명시 총액 문장**을 읽는다.
        ?? (() => {
          const hit = scopedLastTextNumberWithIndex(/(?:모집\s*(?:또는\s*매출\s*)?총액|매출\s*총액|모집\s*금액|조달\s*금액)\s*[:：|]?\s*([\d,]{7,})\s*원?/g);
          if (!hit) return null;
          // v2.2.5(EXT-V224-02): 발행가×주식수 파생이 이 명시 총액을 1.5배 넘게 초과할 때만(발행가 칸에 총액이
          // 잘못 들어온 서식) 명시 총액을 조달금액으로 쓴다 — 정상 유상증자 계약(발행가×주식수)은 그대로 둔다.
          const derived = rightsIssueShares && rightsIssuePrice ? rightsIssueShares * rightsIssuePrice : null;
          if (derived === null || derived <= hit.value * STATED_TOTAL_PREF) return null;
          return { ...hit, role: "funding_label_text" as const };
        })()
        ?? (rightsIssueShares && rightsIssuePrice
          ? { value: rightsIssueShares * rightsIssuePrice, index: -1, role: "derived_shares_price" as const }
          : null)
        ?? (() => {
          const hit = scopedLastTextNumberWithIndex(
            /(?:시설자금|영업양수자금|운영자금|채무상환자금|타법인\s*증권취득자금|기타자금)\s*\(원\)\s*([\d,]+)(?:\s+([\d,]+))?/g,
            true,
          );
          return hit ? { ...hit, role: "purpose_row" as const } : null;
        })()
      )
    : null;
  const rightsIssueFundingAmount = rightsIssueFunding?.value ?? null;
  const rightsIssueFundingOriginIndex: number | null = rightsIssueFunding !== null && rightsIssueFunding.index >= 0
    ? rightsIssueFunding.index
    : null;
  return { rightsIssuePurposeAmount, purposeMatches, sumOfPurposes, rightsIssueFundingAmount, rightsIssueFundingOriginIndex };
}
export type FundsPurpose = ReturnType<typeof readFundsPurpose>;

export function readFundingCandidates(state: StructuredContext & FundsPurpose) {
  const {
    mainDoc,
    document,
  } = state;
  const documentText = state.currentDocumentText ?? state.documentText;
  const {
    sumOfPurposes,
    purposeMatches,
  } = state;
  // 표준 서식은 라벨과 값이 서로 다른 셀이라 stripMarkup 뒤에 `(원) | 30,300,000,000`
  // 처럼 셀 구분자 '|'가 들어간다. 2026-11-19 전수조사: 이 구분자를 허용하지 않아
  // 최근 CB/BW/EB 발행결정 대부분의 발행금액이 null이었다.
  /**
   * 자기사채 **매도·만기 전 취득** 서식인지 (2026-11-30).
   *
   * 이 서식의 `5. 사채의 권면(전자등록) 총액`은 **발행 당시 그 사채 전체의 권면**이지
   * 이 공시가 조달한 금액이 아니다. 매도·취득은 새 발행이 아니므로 이 값을 조달금액으로
   * 쓰면 잔존 사채가 이중 합산된다(아이엘 20261130001788: 권면 90억이 조달금액으로 들어가
   * 기발행 344억 + 90억 = 434억, 시총 대비 25.4%로 표시).
   */
  const bondDealKind = treasuryBondDealDocumentKind(documentText);
  let bondFundingOriginIndex: number | null = null;
  /** v2.2.5(P07): 권면총액 후보 판정 사실 — 하류(정렬)가 제외·경합 상태를 부활시키지 않게 전달한다. */
  let bondCandidateExcluded = false;
  let bondCandidateConflict = false;
  const bondFundingAmount = bondDealKind !== null
    ? null
    : (() => {
      // v2.2.1(J2/EXT-V22-18): 텍스트상 **마지막** 매치를 자동 정본으로 쓰지 않는다 — 업무 역할(권면총액)을
      // 먼저 보고, 같은 역할의 값이 서로 다르면(정정 전후·다른 회차 등) 경합으로 미확정(null)한다.
      const matches = [...documentText.matchAll(/(?:(사채의\s*(?:권면(?:\(전자등록\))?|전자등록|권면)?\s*총액)|(모집\s*총액)|(매출\s*총액))\s*\(원\)[\s|:：]*([\d,]+)/g)];
      if (matches.length === 0) return null;
      // v2.2.3(L1/M02·EXT-V222-01): 후보마다 **업무 귀속(역할·절)**을 먼저 붙인 뒤 같은 업무 의미의 후보끼리
      // 동일값 중복을 판정한다. 숫자부터 중복 제거하고 첫 매치를 고르면, 같은 금액이 다른 사건 절
      // (DR 교환대상 사채 등)에 있을 때 그 절의 통화·환율을 결합하게 된다.
      const candidates = matches.map((match) => {
        const index = match.index ?? 0;
        const cellStart = Math.max(documentText.lastIndexOf("|", index - 1), documentText.lastIndexOf("\n", index - 1)) + 1;
        const cellPrefix = documentText.slice(cellStart, index);
        // 라벨 칸이 역할 어휘로 **시작**하는가 — `교환대상 사채의 권면총액` 같은 수식형 다른 역할을 배제한다.
        const roleHead = /^\s*(?:\d+(?:-\d+)?\.|[①-⑳]|\(\d+\)|[-·•])?\s*$/.test(cellPrefix);
        const section = currencySectionAt(documentText, index);
        return {
          value: Number((match[4] ?? "").replace(/,/g, "")),
          index,
          isFace: Boolean(match[1]),
          roleHead,
          foreignEvent: section.foreignEvent,
        };
      }).filter((c) => Number.isFinite(c.value) && c.value > 0);
      const faceCandidates = candidates.filter((c) => c.isFace);
      const roleCandidates = faceCandidates.length > 0 ? faceCandidates : candidates;
      // ① 역할 라벨이 그 칸의 라벨인 후보 ② 타 사건 절이 아닌 호스트 사건 후보를 우선한다
      //    (그런 후보가 전혀 없으면 전체로 폴백 — 표기가 달라도 금액이 하나로 모이면 그 값을 쓴다).
      const roleHeads = roleCandidates.filter((c) => c.roleHead);
      const headed = roleHeads.length > 0 ? roleHeads : roleCandidates;
      const hostOnly = headed.filter((c) => !c.foreignEvent);
      // v2.2.4(P02/P03): 권면총액 후보가 전부 타 사건 절(DR 교환대상 사채 등)에만 있으면 적격 후보가 아니다 —
      // 제외된 후보 목록으로 돌아가 그 금액·통화를 채택하지 않는다(제외 후보 부활 금지).
      const attributed = hostOnly;
      if (attributed.length === 0) {
        if (headed.length > 0) bondCandidateExcluded = true; // 타 사건 절 후보만 존재 — 제외
        return null;
      }
      const distinct = [...new Set(attributed.map((c) => c.value))];
      if (distinct.length !== 1) { bondCandidateConflict = true; return null; }
      // v2.2.2(K1): 선택된 역할(권면총액) 값의 원문 위치를 보존한다 — 같은 숫자가 타 절에 있어도 그 절 통화를 채택하지 않는다.
      bondFundingOriginIndex = attributed.find((c) => c.value === distinct[0])?.index ?? null;
      return distinct[0]!;
    })();
  // 증권신고서(채무증권·지분증권) 표지·공모개요는 `모집 또는 매출총액 | 150,000,000,000 원`처럼
  // 라벨에 '(원)'이 붙지 않고 값만 원 단위로 온다. 위 사채 규칙은 '(원)' 라벨만 보기 때문에
  // 이 서식의 조달금액이 계속 비어 있었다(2026-11-20 값 소실 복구).
  // 기재정정 신고서는 표지에 `정정 전 값`과 `정정 후 값`이 나란히 오기 때문에(대한전선 40B→4 9B,
  // 제주은행 34B→48B) 표지 구간 안의 **마지막** 값을 쓴다. 그 뒤 공모개요의 회차별 금액은 보지 않는다.
  let prospectusFundingOriginIndex: number | null = null;
  const prospectusFundingAmount = (() => {
    // 표지는 문서 머리에 있다 — `요약정보`·`공모개요` 절 표기가 정정 안내 문장에 먼저 나와도
    // 표지 행을 잃지 않도록 앞 20,000자를 본다(상지건설 20250425000485: `요약정보는 …` 문장이
    // 앞에 있어 모집총액 91,400,000,000을 놓쳤다).
    // v2.2.1(J2): 표지·자금조달금액 표의 `모집 또는 매출총액` 이 **개별 트랜치 금액**을 적는 서식이 있다
    // (`[제320-1회] 모집 또는 매출총액(1) 210,000,000,000` / 표지 `각 사채의 금액`). 그런 값은 모집 사건의
    // 총액이 아니므로 "직접 명시 총액" 후보에서 뺀다 — 사건 총액은 구성 트랜치가 완전할 때 합산값이다.
    const text = documentText;
    const trancheAmountSet = new Set(
      extractUseOfFundsTranches(document, {})
        .map((tranche) => tranche.issueAmount)
        .filter((value): value is number => typeof value === "number" && value > 0),
    );
    const lineBoundsAt = (index: number, span: number, direction: -1 | 1): string[] => {
      if (direction < 0) return text.slice(Math.max(0, index - span), index).split("\n").slice(-14);
      return text.slice(index, Math.min(text.length, index + span)).split("\n").slice(1, 9);
    };
    const isIndividualSecurityAmount = (index: number, value: number): boolean => {
      // ① 트랜치 블록(`[제320-1회]`·`회차 : 320-1`) 안의 모집총액 행은 개별 증권 금액이다.
      const before = lineBoundsAt(index, 1_200, -1);
      for (let k = before.length - 1; k >= 0; k -= 1) {
        const line = before[k]!.trim();
        if (/^\|?\s*\[?\s*제?\s*\d{1,3}(?:-\s*\d{1,3})?\s*회\s*\]?$/.test(line)) return true;
        if (/^\|?\s*회\s*차\s*[:：]?\s*\|?\s*\d/.test(line)) return true;
        if (/^\d+\.\s*\S/.test(line) && !/회차/.test(line)) break;
      }
      // ② 값 직후 `각 사채의 금액`·`각 사채 전자등록총액` 이 오는 표지는 개별 증권 금액이다.
      if (lineBoundsAt(index, 600, 1).some((line) => /^\|?\s*각\s*사채(?:의)?\s*(?:금액|전자등록\s*총액)/.test(line.trim()))) return true;
      // ③ 같은 사건 트랜치의 권면총액과 같은 금액은 개별 트랜치 금액이다.
      if (trancheAmountSet.has(value)) return true;
      return false;
    };
    const collect = (pattern: RegExp, scope: string, offset = 0): Array<{ index: number; value: number }> => {
      const out: Array<{ index: number; value: number }> = [];
      for (const match of scope.matchAll(pattern)) {
        const raw = match[1] ?? match[2] ?? "";
        const value = Number(raw.replace(/,/g, ""));
        if (!Number.isFinite(value) || value < 1_000_000) continue;
        out.push({ index: offset + (match.index ?? 0), value });
      }
      return out;
    };
    const region = text.slice(0, 20_000);
    const values = collect(/(?:모집\s*또는\s*매출\s*총액|모집\s*총액|매출\s*총액)[\s|:：]*([\d,]{9,})\s*원?/g, region);
    const raised = collect(/모집\s*(?:또는\s*매출)?\s*총액\s*\(?\s*1\s*\)?[\s|:：]*([\d,]{9,})|모집총액\s*또는\s*매출총액\s*(?:\(\s*1\s*\))?[\s|:：]*([\d,]{9,})/g, text);
    // 트랜치 블록(회차 표제 `[제320-1회]`·`| 회차 | 320-1`)이 시작되는 위치 — 그 뒤의 모집총액은
    // 트랜치별 금액이다. 사건 총액 명시 후보는 그 **앞(앞표지·개요)** 에 있어야 한다.
    // 다회차(트랜치 2개 이상) 문서에서만 트랜치 블록 경계를 찾는다 — 단일 사채 문서의 미상환 표 행
    // (`| 제3회`)을 트랜치 블록으로 오인하지 않는다.
    const firstTrancheBlockIndex = (() => {
      if (extractUseOfFundsTranches(document, {}).length < 2) return text.length;
      let pos = 0;
      for (const line of text.split("\n")) {
        const trimmed = line.trim();
        if (/^\|?\s*\[?\s*제?\s*\d{1,3}(?:\s*-\s*\d{1,3})?\s*회\s*\]?$/.test(trimmed) || /^\|?\s*회\s*차\s*\|?\s*\d{1,3}(?:-\d{1,3})?\s*$/.test(trimmed)) return pos;
        pos += line.length + 1;
      }
      return text.length;
    })();
    // 후보 중 사건 총액 자격이 있는 것만 남긴다(개별 증권·트랜치 금액, 트랜치 블록 이후 값 제외).
    const eligible = (list: Array<{ index: number; value: number }>) => list.filter((entry) =>
      entry.index < firstTrancheBlockIndex && !isIndividualSecurityAmount(entry.index, entry.value));
    const pickUnique = (list: Array<{ index: number; value: number }>): { index: number; value: number } | null => {
      const distinct = [...new Set(list.map((entry) => entry.value))];
      // 사건 총액 명시 값이 여럿으로 갈리면(표지가 트랜치별로 반복된 서식) 어느 것이 사건 총액인지
      // 입증할 수 없다 — 마지막 값으로 정하지 않고 null(계산합계·다른 후보에 맡긴다).
      return distinct.length === 1 ? list.find((entry) => entry.value === distinct[0]) ?? null : null;
    };
    const eligibleRaised = eligible(raised);
    const eligibleValues = eligible(values);
    // 다회차(트랜치 2개 이상) 신고서는 표지가 회차별 금액으로 반복되므로 값이 하나로 모일 때만 총액으로 본다.
    // 단일 증권 신고서는 같은 표에 정정 전→정정 후 값이 차례로 실리므로 **마지막**(정정 후)이 정본이다.
    const multiTranche = extractUseOfFundsTranches(document, {}).length >= 2;
    // v2.2.3(L1/EXT-V222-04·IND-09): 정정 표식 없이 같은 역할(모집·매출총액)의 값이 둘 이상 갈리면
    // **순서(마지막 값)** 로 정본을 정하지 않는다. 기재정정 문서(정정 전→후 구조)이거나, 다른 독립 근거
    // (본문 권면총액)가 하나의 값을 뒷받침할 때만 그 값을 쓰고, 아니면 경합으로 미확정(null)한다.
    const correctionDocument = /정정신고\s*\(\s*보고\s*\)|정정대상\s*공시서류|정정관련\s*공시서류/.test(documentText)
      || /\[\s*기재정정\s*\]/.test(String(document).slice(0, 4_000));
    const pick = (list: Array<{ index: number; value: number }>): { index: number; value: number } | null => {
      if (multiTranche) return pickUnique(list);
      if (list.length === 0) return null;
      const distinct = [...new Set(list.map((entry) => entry.value))];
      if (distinct.length === 1) return list[list.length - 1] ?? null;
      const corroborators = [...text.matchAll(/사채의\s*(?:권면(?:\(전자등록\))?|전자등록|권면)?\s*총액\s*\(원\)[\s|:：]*([\d,]+)/g)]
        // v2.2.4(P03/N2): 보강 근거도 호스트 사건의 것이어야 한다 — 타 사건 절(DR 교환대상 사채 등)의
        // 권면총액은 이 공시 금액의 보강 근거가 아니다.
        .filter((m) => !currencySectionAt(text, m.index ?? 0).foreignEvent)
        // v2.2.5(Q1): 타 역할 라벨(예: `교환대상 사채의 권면총액`)은 보강 근거가 아니다 — 라벨 칸이
        // 역할 어휘로 시작하는지(앞에 수식어가 붙지 않았는지) 확인한다.
        .filter((m) => {
          const index = m.index ?? 0;
          const cellStart = Math.max(text.lastIndexOf("|", index - 1), text.lastIndexOf("\n", index - 1)) + 1;
          const prefix = text.slice(cellStart, index);
          return /^\s*(?:\d+(?:-\d+)?\.|[①-⑳]|\(\d+\)|[-·•])?\s*$/.test(prefix);
        })
        .map((m) => Number((m[1] ?? "").replace(/,/g, "")))
        .filter((value) => distinct.includes(value));
      const corroborated = [...new Set(corroborators)];
      if (corroborated.length === 1) {
        return [...list].reverse().find((entry) => entry.value === corroborated[0]) ?? null;
      }
      if (correctionDocument) return list[list.length - 1] ?? null;
      return null;
    };
    // 자금조달금액 표(raised)가 있으면 그쪽을, 없으면 표지(values)를 본다.
    const picked = eligibleRaised.length > 0 ? pick(eligibleRaised) : eligibleValues.length > 0 ? pick(eligibleValues) : null;
    prospectusFundingOriginIndex = picked?.index ?? null;
    return picked?.value ?? null;
  })();
  // '정정사유' 같은 문장 안에 '차입금액'이 들어 있으면 그 셀을 라벨로 잡아
  // 바로 뒤 칸(없음)을 읽어 차입금액이 null이 됐다(2026-11-19 전수조사: 이지스밸류플러스리츠).
  // 표의 라벨 칸 전체가 '차입금액(원)'인 행만 먼저 본다.
  const borrowingFundingAmount = numericTableValue(mainDoc, /(?:^|[-–]\s*)차입\s*금액\s*(?:\(원\))?$/)
    ?? numericTableValue(mainDoc, /차입\s*금액\s*(?:\(원\))?/)
    ?? (() => {
      const match = documentText.match(/차입\s*금액[\s:="'>]*([\d,]+)\s*원?/);
      return match ? Number(match[1].replace(/,/g, "")) : null;
    })();
  // v2.2.1(J2/EXT-V22-18): 자금 목적 절의 합계 라벨만 본다. 같은 역할에 서로 다른 값이 둘 이상이면
  // 마지막 매치를 자동으로 고르지 않고 미확정(null)한다. 목적 절 밖의 일반 `합계 (원)` 표는 조달금액 정본이 아니다.
  let generalFundingOriginIndex: number | null = null;
  const generalFundingAmount = (() => {
    const purposeTotalEntries = [...documentText.matchAll(/(?:자금조달의\s*목적|자금의\s*사용목적)[\s\S]{0,500}?(?:합\s*계|총\s*액)\s*(?:\(원\))?\s*:?\s*([\d,]+)/g)]
      .map((match) => ({ index: match.index ?? 0, value: Number(match[1]!.replace(/,/g, "")) }))
      .filter((entry) => Number.isFinite(entry.value) && entry.value > 0);
    const purposeTotalValues = purposeTotalEntries.map((entry) => entry.value);
    const distinct = [...new Set(purposeTotalValues)];
    if (distinct.length === 1) {
      // v2.2.3(L1): 같은 값이 타 사건 절에도 있으면 타 사건을 빼고 호스트 사건의 위치를 원문 근거로 남긴다.
      const sameValue = purposeTotalEntries.filter((entry) => entry.value === distinct[0]);
      const hostOnly = sameValue.filter((entry) => !currencySectionAt(documentText, entry.index).foreignEvent);
      generalFundingOriginIndex = (hostOnly.length > 0 ? hostOnly : sameValue)[0]?.index ?? null;
      return distinct[0]!;
    }
    if (distinct.length > 1) return null;
    if (sumOfPurposes > 0) {
      // v2.2.3(L1/M01): 목적 문구를 처음부터 다시 찾지 않고, 합산에 쓴 목적 금액 행의 실제 위치를 쓴다.
      const lastPurpose = purposeMatches.at(-1);
      generalFundingOriginIndex = lastPurpose && lastPurpose.index !== undefined ? lastPurpose.index : null;
      return sumOfPurposes;
    }
    return null;
  })();
  return {
    bondDealKind, bondFundingAmount, bondFundingOriginIndex, prospectusFundingAmount, prospectusFundingOriginIndex,
    borrowingFundingAmount, generalFundingAmount, generalFundingOriginIndex,
    bondCandidateExcluded, bondCandidateConflict,
  };
}
export type FundingCandidates = ReturnType<typeof readFundingCandidates>;

export function resolveFundingAmounts(state: StructuredContext & IssuancePrices & FundsPurpose & FundingCandidates & IssuanceNumbers & Correction & Recipients) {
  const {
    roundNumber,
    acodeDocument,
    mainDoc,
    documentText,
    issueRound,
    hasBorrowingDocumentStructure,
    document,
  } = state;
  const {
    coverSaysProspectus,
    prospectusFundingAmount,
    prospectusFundingOriginIndex,
    bondDealKind,
    rightsIssueFundingAmount,
    rightsIssueFundingOriginIndex,
    firstIssueFundingAmount,
    bondFundingAmount,
    bondFundingOriginIndex,
    borrowingFundingAmount,
    generalFundingAmount,
    generalFundingOriginIndex,
    parsedCurrency,
    parsedExchangeRate,
    correctionTableItems,
    targetRecipients,
    sumOfPurposes,
    firstIssuePrice,
    rightsIssuePrice,
  } = state;
  // 매도·취득 서식에는 '이번 조달금액'이 없다 — 다른 라벨(합계·자금사용 목적)이 남긴 값도 쓰지 않는다.
  // 증권신고서는 표지의 `모집 또는 매출총액`이 그 문서의 조달 규모다. 본문에 인용된 다른
  // 공시(과거 CB 발행결정)의 권면총액을 먼저 읽으면 엉뚱한 금액이 남는다(유니켐 20251002000458:
  // 모집총액 300억인데 본문 인용 40회차 권면 61.2억을 조달금액으로 저장).
  // (증권신고서 여부 `coverSaysProspectus`는 위에서 문서 머리로 판단해 두었다.)
  /**
   * 다회차 신고서의 발행 총액 — 회차 표제별 권면(전자등록)총액의 합(정정 전/후 중 뒤 블록).
   * 표지의 `모집 또는 매출총액`은 정정 전 값을 그대로 싣거나 정정사항 표가 먼저 걸러져
   * 한 회차 금액만 남는다(SK리츠 20260916000474: 표지 1,000억인데 8-2회 600억만 읽혔다).
   */
  const prospectusTrancheTotal = coverSaysProspectus
    ? (() => {
      const tranches = extractUseOfFundsTranches(document, {});
      if (tranches.length < 2) return null;
      // v2.2.1(J2/M02·EXT-V3-05): 모집 사건(회차) 구성원만 합산한다.
      //  · 회차(SEQ_NO)가 확인되지 않으면 어느 트랜치가 이 모집 사건인지 판정할 수 없다 — 합산 금지(null).
      //  · 회차 미확인 트랜치·타 회차 트랜치는 제외한다(무조건 합산 금지).
      //  · 상세 회차(`320-1`)를 보존하고, 상위 축약 회차와 상세 회차를 동일시하지 않는다.
      //  · 권면총액이 비어 있는 트랜치는 0으로 치환하지 않는다 — 불완전 합계를 정본으로 승격하지 않는다(null).
      // 회차 식별은 해석된 회차(issueRound: 상세 회차 포함)를 먼저 본다 — ACODE SEQ_NO 가 없는 신고서도
      // 본문 회차(`제13-1회`)로 모집 사건을 가른다.
      const own = roundIdentityOf(issueRound ?? roundNumber);
      if (!own) return null;
      // 모집 사건(요약 회차)의 구성원 트랜치를 모은다 — 상세 회차(`320-1`·`320-2`)는 같은 회차의 개별
      // 증권이므로 요약 회차가 같으면 같은 모집 사건의 구성원이다. 상세 회차 값 자체는 보존한다(중복 판정 키).
      const sameEvent = tranches.filter((tranche) => {
        const id = roundIdentityOf(tranche.round);
        if (!id) return false;
        return id.summary === own.summary;
      });
      if (sameEvent.length < 2) return null;
      if (sameEvent.some((tranche) => typeof tranche.issueAmount !== "number" || !Number.isFinite(tranche.issueAmount) || tranche.issueAmount <= 0)) return null;
      const keys = new Set<string>();
      let total = 0;
      for (const tranche of sameEvent) {
        const id = roundIdentityOf(tranche.round)!;
        if (keys.has(id.key)) return null; // 같은 회차 블록 중복 — 정정 전후·중복 여부를 입증할 수 없다
        keys.add(id.key);
        total += tranche.issueAmount!;
      }
      return total > 0 ? total : null;
    })()
    : null;
  const resolvedProspectusFunding = (() => {
    // v2.2.1(J2/M02): 직접 명시된 정본(표지·자금조달금액 표)이 있으면 그것을 쓴다. 계산합계와 2% 넘게
    // 다르다는 이유만으로 명시 정본을 계산합계로 자동 대체하지 않는다. 명시가 없을 때만 계산합계를 쓴다.
    if (prospectusFundingAmount !== null && prospectusFundingAmount > 0) return prospectusFundingAmount;
    return prospectusTrancheTotal;
  })();
  const currencyScopeText = state.currentDocumentText ?? state.documentText;
  /**
   * v2.2.5(REV224-M02) — HTML 좌표(mainDoc)를 현재 사건 텍스트 좌표로 옮기는 어댑터.
   * 위치를 찾지 못하면 `null`(unlocated)이다 — 0(문서 처음)으로 바꾸지 않는다.
   */
  const mapHtmlOffsetToScope = (htmlIndex: number): number | null => {
    if (!Number.isSafeInteger(htmlIndex) || htmlIndex < 0 || htmlIndex > mainDoc.length) return null;
    const before = stripMarkup(mainDoc.slice(0, htmlIndex));
    const rawOffset = before.length === 0 ? 0 : before.length + 1;
    const attribution = state.attribution as StructuredContext["attribution"] | undefined;
    if (!attribution || attribution.forbiddenSpans.length === 0) return rawOffset;
    const cited = new Set<number>();
    for (const span of attribution.forbiddenSpans) {
      if (span.zone !== "Z90-2" && span.zone !== "Z90-U" && span.zone !== "Z90-C") continue;
      for (let i = span.startLine; i <= span.endLine; i += 1) cited.add(i);
    }
    let out = 0;
    for (const line of attribution.lines) {
      if (rawOffset <= line.end) return cited.has(line.index) ? null : out + Math.max(0, rawOffset - line.start);
      if (!cited.has(line.index)) out += line.text.length + 1;
    }
    return null;
  };
  type LocatedRowOffset =
    | { readonly status: "located"; readonly offset: number }
    | { readonly status: "unlocated"; readonly reason: string };
  /**
   * v2.2.5(REV224-M02) — `resolveRowOffset` 계약(정정표·ACODE 공용).
   * row·cell 범위가 유효하고 좌표 변환이 성공했을 때만 located 이다. 실패 사유를 구분해 남긴다.
   */
  const resolveRowOffset = (
    row: { readonly rowStart: number | null; readonly rowEnd: number | null; readonly cellStart: number | null; readonly cellEnd: number | null },
    sourceLength: number,
  ): LocatedRowOffset => {
    const { rowStart, rowEnd, cellStart, cellEnd } = row;
    if (rowStart === null || rowEnd === null || cellStart === null || cellEnd === null) {
      return { status: "unlocated", reason: "missing-source-range" };
    }
    if ([rowStart, rowEnd, cellStart, cellEnd].some((value) => !Number.isSafeInteger(value) || value < 0)
      || rowStart >= rowEnd || cellStart >= cellEnd || cellStart < rowStart || cellEnd > rowEnd || rowEnd > sourceLength) {
      return { status: "unlocated", reason: "invalid-source-range" };
    }
    const offset = mapHtmlOffsetToScope(rowStart);
    if (offset === null || !Number.isSafeInteger(offset) || offset < 0) {
      return { status: "unlocated", reason: "coordinate-mapping-failed" };
    }
    return { status: "located", offset };
  };
  // isolateReportBody 가 document 를 잘라낸 경우(mainDoc 이 document 의 접미) 문서 좌표 → mainDoc 좌표 이동량.
  const htmlShift = state.mainDoc !== document && document.endsWith(state.mainDoc) ? document.length - state.mainDoc.length : 0;
  const resolveDocumentRowOffset = (
    row: { readonly rowStart: number | null; readonly rowEnd: number | null; readonly cellStart: number | null; readonly cellEnd: number | null },
  ): LocatedRowOffset => {
    if (row.rowStart === null || row.rowEnd === null || row.cellStart === null || row.cellEnd === null) {
      return { status: "unlocated", reason: "missing-source-range" };
    }
    return resolveRowOffset({
      rowStart: row.rowStart - htmlShift,
      rowEnd: row.rowEnd - htmlShift,
      cellStart: row.cellStart - htmlShift,
      cellEnd: row.cellEnd - htmlShift,
    }, mainDoc.length);
  };
  /** ACODE 값 항목의 문서 오프셋을 같은 좌표 계약으로 현재 사건 텍스트 오프셋에 옮긴다. */
  const locateAcodedValueOffset = (entry: { index: number }): number => {
    const htmlIndex = entry.index - htmlShift;
    if (Number.isSafeInteger(htmlIndex) && htmlIndex >= 0 && htmlIndex <= mainDoc.length) {
      const range = htmlRowRangeAt(mainDoc, htmlIndex);
      if (range) {
        const located = resolveRowOffset({ rowStart: range.rowStart, rowEnd: range.rowEnd, cellStart: range.rowStart, cellEnd: range.rowEnd }, mainDoc.length);
        if (located.status === "located") return located.offset;
      }
    }
    // v2.2.5(REV224-M02): 옛 경로는 여기서 `<TR` 재탐색 실패를 0(문서 처음)으로 바꿨다. 이제는 -1(미확인)이다.
    return -1;
  };
  const acodeFundingAmount = acodeNumberFrom(acodeDocument, "DNM_SUM");
  /**
   * v2.2.5(REV224-M03): 증권신고서 표지 `모집 또는 매출총액`을 조달금액 정본으로 쓸 때, 표지 주식수가 있으면
   * 그 단가(총액÷주식수)가 **가격 역할의 적격 원천**(발행가액·전환가액 등)으로 지지되는지 확인한다.
   * 지지되지 않으면 표지 금액으로 본문 금액을 덮지 않는다(본문 권면총액·다른 후보에 맡긴다).
   */
  const prospectusCoverUnitSupported = (() => {
    if (prospectusFundingAmount === null || prospectusFundingAmount <= 0) return true;
    const coverSharesMatch = documentText.match(/모집\s*또는\s*매출\s*증권의\s*종류(?:\s*및\s*수)?\s*:?\s*([\s\S]{0,80}?)([\d,]{4,})\s*주/);
    if (!coverSharesMatch) return true;
    const coverShares = Number(coverSharesMatch[2]!.replace(/,/g, ""));
    if (!Number.isFinite(coverShares) || coverShares <= 0) return true;
    const unit = prospectusFundingAmount / coverShares;
    if (!Number.isInteger(unit) || unit < 100 || unit > 5_000_000) return true;
    // v2.2.6(U-R1d): 실제 사건·증권 스코프 식별자로 가격 근거를 수집·비교한다(고정 ID 폐지).
    const scope = state.scopeIdentity ?? deriveScopeIdentity({ attribution: state.attribution ?? null, issueRound: state.issueRound, detailedRoundKey: state.detailedRoundKey });
    return supportsCoverUnitPrice(unit, scope, collectPriceEvidence(documentText, scope), documentText);
  })();
  const rawFundingAmount = bondDealKind !== null
    ? null
    : (acodeFundingAmount
      ?? (coverSaysProspectus && resolvedProspectusFunding !== null && prospectusCoverUnitSupported
      ? resolvedProspectusFunding
      : rightsIssueFundingAmount ?? firstIssueFundingAmount ?? bondFundingAmount
        ?? resolvedProspectusFunding ?? borrowingFundingAmount ?? generalFundingAmount));
  // v2.2.3(L1/EXT-V222-01)·v2.2.5(REV224-M02): ACODE DNM_SUM 셀의 **실제 위치**를 원문 오프셋으로 옮긴다 —
  // 금액을 문서에서 다시 찾지(numberTokenIndex) 않는다. 위치를 못 찾으면 -1(미확인)이며 0(문서 처음)이 아니다.
  const acodeOriginIndex = (() => {
    if (acodeFundingAmount === null) return -1;
    const entries = acodeValueEntries(acodeDocument, "DNM_SUM")
      .filter((entry) => entry.value && !/^[-－–—]$/.test(entry.value));
    const last = entries.at(-1);
    if (!last) return -1;
    return locateAcodedValueOffset(last);
  })();
  // v2.2.2(K1/EXT-V221-01): 채택된 금액 후보가 실제로 선택된 **원문 위치**를 보존한다 — 역할(권면총액·표지
  // 총액·목적 합계)·문자 오프셋을 기준으로 통화 선언·환율·외화 원금의 결합 적격성을 판정한다.
  // 같은 숫자가 타 사건 절에 있다는 사실만으로 그 절의 통화·환율을 채택하지 않는다.
  let rawFundingOriginIndex = (() => {
    if (bondDealKind !== null) return -1;
    if (acodeFundingAmount !== null) return acodeOriginIndex;
    if (coverSaysProspectus && resolvedProspectusFunding !== null) return prospectusFundingOriginIndex ?? -1;
    if (rightsIssueFundingAmount !== null) return rightsIssueFundingOriginIndex ?? -1;
    if (firstIssueFundingAmount !== null) return -1; // 주식수×발행가 파생 — 원문 단일 토큰 위치 없음
    if (bondFundingAmount !== null) return bondFundingOriginIndex ?? -1;
    if (resolvedProspectusFunding !== null) return prospectusFundingOriginIndex ?? -1;
    if (borrowingFundingAmount !== null) return -1;
    if (generalFundingAmount !== null) return generalFundingOriginIndex ?? -1;
    return -1;
  })();
  // v2.2.2(K1/REV221-M01·EXT-V221-01·02) + v2.2.3(L1/EXT-V222-02·03·18): 통화·환율 귀속은 **금액 후보의
  // 실제 원문 위치**를 기준으로 한다 — 정본 후보가 바뀌면(정정표 교체) 같은 함수로 다시 배정한다.
  //  ① 명시적 통화 선언(`통화단위: USD`·`USD : US Dollar`)을 현재 사건 구역 전체에서 모은다.
  //  ② 금액 원문 위치가 속한 절(또는 번호 절 없이 문서 머리에 걸린 preamble 선언)의 선언만 결합 적격이다.
  //  ③ 결합 절의 선언 종류가 둘 이상 갈리면(단위·통화 상충) 외화 귀속을 하지 않는다(경합 미확정).
  //  ④ 환율은 결합 절 ∪ 문서 머리(preamble)의 `기준환율` 라벨 칸에서만 읽는다 — 호스트 조건 절의
  //     통화 선언에 표지 기준환율이 결합된다(M04). 타 사건 절은 preamble 환율을 쓰지 않는다.
  //  ⑤ 이미 원화로 환산된 금액 역할(`원화 환산`·`환산금액`)의 위치라면 중복 환산하지 않는다.
  //  ⑥ 명시적 통화 선언이 아예 없는 문서는 기존 계약(환율 필드 단독 유지)을 그대로 적용한다.
  const explicitDeclarations = currencyDeclarationsIn(currencyScopeText);
  const preamble = currencyPreambleRange(currencyScopeText);
  const withinRange = (index: number, range: { start: number; end: number }): boolean => index >= range.start && index <= range.end;
  const bindFundingCurrency = (originIndex: number, amount: number | null) => {
    const originSection = originIndex >= 0 ? currencySectionAt(currencyScopeText, originIndex) : null;
    // v2.2.4(P02/N2): 타 사건 절(DR 발행 결정 등) 안에 놓인 금액은 그 절의 통화 선언을 채택하지 않는다 —
    // 정정표가 타 사건 절에 물리적으로 인접해 있어도 표지·타 사건 선언으로 호스트 금액을 환산하지 않는다.
    const eligibleDeclarations = originSection && !originSection.foreignEvent
      ? explicitDeclarations.filter((hit) => withinRange(hit.index, preamble)
        || (hit.index >= originSection.start && hit.index <= originSection.end))
      : [];
    const declaredCurrencies = [...new Set(eligibleDeclarations.map((hit) => hit.currency))];
    let conflict = false;
    let note = "";
    let currency = "KRW";
    let exchangeRate: number | null = parsedExchangeRate;
    let bindingText = "";
    let foreignAmount: number | null = null;
    let fundingValue = amount;
    if (explicitDeclarations.length === 0) {
      // 명시적 통화 선언 없는 문서 — 기존 환율 필드 계약 보존(통화 KRW, 기준환율 칸 유지).
      currency = parsedCurrency === "KRW" ? "KRW" : parsedCurrency;
      exchangeRate = parsedExchangeRate;
      note = "no_declaration";
    } else if (originSection === null || originIndex < 0) {
      // 금액의 원문 위치를 입증할 수 없으면 외화 속성을 귀속하지 않는다.
      currency = "KRW";
      exchangeRate = null;
      conflict = explicitDeclarations.length > 1 && new Set(explicitDeclarations.map((hit) => hit.currency)).size > 1;
      note = "origin_unlocated";
    } else if (eligibleDeclarations.length === 0) {
      currency = "KRW";
      exchangeRate = null;
      note = "declaration_in_other_section";
    } else if (declaredCurrencies.length > 1) {
      conflict = true;
      currency = "KRW";
      exchangeRate = null;
      note = "currency_declaration_conflict";
    } else if (declaredCurrencies[0] === "KRW") {
      currency = "KRW";
      exchangeRate = null;
      note = "explicit_krw";
    } else {
      currency = declaredCurrencies[0]!;
      const originInPreamble = originSection.start >= preamble.start && originSection.end <= preamble.end;
      const bindingTexts: string[] = [];
      if (originInPreamble) {
        bindingTexts.push(currencyScopeText.slice(preamble.start, preamble.end + 1));
      } else {
        bindingTexts.push(currencyScopeText.slice(originSection.start, originSection.end + 1));
        // 표지 기준환율은 호스트 조건 절의 통화 선언에 결합된다(타 사건 절은 표지 환율을 쓰지 않는다).
        if (!originSection.foreignEvent && preamble.end >= preamble.start) {
          bindingTexts.push(currencyScopeText.slice(preamble.start, preamble.end + 1));
        }
      }
      bindingText = bindingTexts.join("\n");
      const rateCandidates = [...new Set(bindingTexts.flatMap((text) => exchangeRatesInText(text)))];
      exchangeRate = rateCandidates.length === 1 ? rateCandidates[0]! : null;
      if (rateCandidates.length > 1) note = "exchange_rate_conflict";
      else if (rateCandidates.length === 0) note = "exchange_rate_unresolved";
      else note = "bound";
    }
    const originLineText = (() => {
      if (originIndex < 0) return "";
      const lineStart = currencyScopeText.lastIndexOf("\n", originIndex) + 1;
      const lineEnd = currencyScopeText.indexOf("\n", originIndex);
      return currencyScopeText.slice(lineStart, lineEnd < 0 ? undefined : lineEnd);
    })();
    // 이미 원화로 환산된 금액 역할(원화 환산액·환산금액 칸)은 외화 원금이 아니므로 다시 환산하지 않는다.
    const alreadyConvertedKrw = /(?:원화\s*환산|환산\s*(?:금액|액))/.test(originLineText);
    if (currency !== "KRW" && exchangeRate !== null && amount !== null && !alreadyConvertedKrw) {
      foreignAmount = amount;
      fundingValue = Math.round(amount * exchangeRate);
    } else if (currency !== "KRW" && exchangeRate !== null && amount !== null && alreadyConvertedKrw) {
      // v2.2.2(K1/EXT-V221-08): 외화 원금과 원화 환산액이 함께 적힌 경우 — 환산액을 다시 환산하지 않고
      // 결합 절의 명시적 외화 원금 칸 중 `원금×환율=환산액`이 맞는 하나를 외화 원금으로 보존한다.
      const foreignCandidates = [...new Set([...bindingText.matchAll(
        /(?:외화\s*(?:금액|원금|발행\s*금액|권면\s*총액)|(?:USD|JPY|EUR|CNY|HKD)\s*(?:금액|원금))\s*[|:：]?\s*([\d,]{3,})/g,
      )].map((match) => Number(match[1]!.replace(/,/g, "")))
        .filter((value) => Number.isFinite(value) && value > 0)
        .filter((value) => Math.abs(Math.round(value * exchangeRate!) - amount) <= Math.max(1, amount * PRICE_AMOUNT_ABS_TOL)))];
      if (foreignCandidates.length === 1) foreignAmount = foreignCandidates[0]!;
    }
    return { currency, exchangeRate, conflict, note, bindingText, foreignAmount, fundingValue };
  };
  const initialBinding = bindFundingCurrency(rawFundingOriginIndex, rawFundingAmount);
  let attributedCurrency = initialBinding.currency;
  let attributedExchangeRate: number | null = initialBinding.exchangeRate;
  let currencyConflict = initialBinding.conflict;
  let attributionNote = initialBinding.note;
  let resolvedForeignAmount: number | null = initialBinding.foreignAmount;
  let resolvedFundingAmount = initialBinding.fundingValue;
  /**
   * 정정사항 표가 권면(발행)금액을 `정정 전 → 정정 후`로 직접 적었으면 정정 후 값이 이 공시의
   * 조달금액이다 — 본문 권면 칸이 정정 전 값을 그대로 둔 서식이 있다(케이바이오랩스 20211124000316:
   * 본문 20,000,000,000 vs 정정사항 표 10,100,000,000, 자금조달 목적 합도 10.1억).
   * 금액만 바꾸고 전환주식수를 정정 전 기준으로 남긴 서식도 있어, 금액을 먼저 바로잡으면
   * `전환가액 × 전환주식수 = 조달금액`으로 주식수도 함께 맞는다.
   */
  /**
   * v2.2.4(P02/N1·N3): 정정 후 셀 원문을 금액으로 읽는 단일 규칙.
   * 셀 전체가 정수 금액 하나(+ 선택적 `원`)일 때만 금액이다 — 회차(`제12회 5,000원`)·비율(`1,000원 20%`)·
   * 주석·복수 숫자가 섞인 셀의 숫자를 이어 붙여 금액을 만들지 않는다(숫자 접합 금지).
   */
  const parseCorrectionAmountText = (raw: string): number | null => {
    const text = raw.replace(/\u00a0/g, " ").replace(/\s+/g, " ").trim();
    if (!text) return null;
    const match = /^(\d{1,3}(?:,\d{3})+|\d+)\s*원?$/.exec(text);
    if (!match) return null;
    const value = Number(match[1]!.replace(/,/g, ""));
    return Number.isFinite(value) && Number.isSafeInteger(value) && value >= 100_000_000 ? value : null;
  };
  /**
   * v2.2.5(REV224-M01) — 정정금액 **라벨 판독**과 **단일 금액 토큰 판독**을 분리한다.
   *  ① 항목 칸 라벨(역할)이 정해지고 → 정정 후 셀 전체가 단일 금액이면 값(콜론 없는 기존 정상 양식 어댑터).
   *  ② 정정 후 셀 자체가 `라벨 : 금액`이면 라벨을 먼저 판독한 뒤 나머지 토큰이 단일 금액인지 본다.
   * 라벨은 **전체 라벨 앵커**로만 인정한다 — `권면` 같은 접두가 `권면총액`의 앞부분만 먹고 실패하던
   * 회귀(REV224-M01)를 없애고, `교환대상 사채의 권면총액` 같은 타 역할 라벨은 배제한다.
   */
  type CorrectionMoneyRole = "issue-principal" | "offering-total" | "funding-total";
  interface CorrectionMoneyField {
    readonly role: CorrectionMoneyRole;
    readonly value: number;
    readonly rawLabel: string;
    readonly rawValue: string;
  }
  const compactCorrectionLabel = (raw: string): string => raw.replace(/\s+/g, "").replace(/[:：|]+$/g, "");
  const correctionMoneyRoleOf = (label: string): CorrectionMoneyRole | null => {
    const n = compactCorrectionLabel(label);
    if (!n) return null;
    if (/^(?:사채의)?권면(?:총액)?(?:\(원\))?$/.test(n) && /총액/.test(n)) return "issue-principal";
    if (/^(?:사채의)?(?:권면(?:\(전자등록\))?|전자등록)총액(?:\(원\))?$/.test(n)) return "issue-principal";
    if (/^발행금액(?:\(원\))?$/.test(n)) return "issue-principal";
    if (/^모집(?:또는매출)?(?:총액|금액)(?:\(원\))?$/.test(n)) return "offering-total";
    if (/^조달금액(?:\(원\))?$/.test(n)) return "funding-total";
    return null;
  };
  /**
   * `발행금액` 라벨은 이 공시 사건이 발행(유상증자·사채 발행·증권신고서) 사건일 때만 본 사건 금액 역할이다.
   * 자기사채 매도·취득처럼 발행 사건이 아닌 공시에서는 채택하지 않는다(사건·증권 역할 일치 조건).
   */
  const issuePrincipalLabelAdmissible = (rawLabel: string): boolean => {
    const n = compactCorrectionLabel(rawLabel);
    if (n === "발행금액" || n === "발행금액(원)") {
      if (bondDealKind !== null) return false;
      return state.isRightsIssueDocument || state.isBondOrWarrantOrExchange || coverSaysProspectus;
    }
    return true;
  };
  /** 역할 라벨 어휘(정정 후 칸 안에서 라벨을 찾을 때 — 라벨 전체 앵커와 같은 역할 집합). */
  const CORRECTION_ROLE_LABEL_SOURCE = "권면(?:\(전자등록\))?\\s*총액|전자등록\\s*총액|발행\\s*금액|모집\\s*또는\\s*매출\\s*총액|모집\\s*총액|모집\\s*금액|조달\\s*금액";
  const parseLabeledMoney = (raw: string): CorrectionMoneyField | null => {
    const text = raw.replace(/\u00a0/g, " ").replace(/\s+/g, " ").trim();
    if (!text) return null;
    // ②-a 정정 후 칸 전체가 `라벨 : 금액`인 서식.
    const match = /^(.+?)(?:\s*[:：|]\s*|\s+)(\d[\d,]*\s*원?)$/u.exec(text);
    if (match) {
      const rawLabel = match[1]!.trim();
      const rawValue = match[2]!.trim();
      const role = correctionMoneyRoleOf(rawLabel);
      if (role && issuePrincipalLabelAdmissible(rawLabel)) {
        const value = parseCorrectionAmountText(rawValue);
        if (value !== null) return { role, value, rawLabel, rawValue };
      }
    }
    // ②-b 정정 후 칸이 표지 행 전체처럼 여러 문장이고 그 안에 `역할 라벨 : 금액`이 실린 서식
    //      (KB금융지주 20261106000434: `…모집 또는 매출총액 : 300,000,000,000 원`) —
    //      라벨을 걷어낸 **뒤**가 단일 금액 토큰일 때만 금액이다(앞 문장은 문맥일 뿐).
    const inText = new RegExp(`^.*?(?:${CORRECTION_ROLE_LABEL_SOURCE})\\s*[:：|]?\\s*`, "u").exec(text);
    if (!inText) return null;
    const rawLabel = (new RegExp(CORRECTION_ROLE_LABEL_SOURCE).exec(inText[0])?.[0] ?? "").trim();
    const rawValue = text.slice(inText[0].length).trim();
    const role = correctionMoneyRoleOf(rawLabel);
    if (!role || !issuePrincipalLabelAdmissible(rawLabel)) return null;
    const value = parseCorrectionAmountText(rawValue);
    if (value === null) return null;
    return { role, value, rawLabel, rawValue };
  };
  const correctedIssue = (() => {
    type CorrectionCandidate = {
      readonly evidenceId: string;
      readonly value: number;
      readonly originIndex: number;
      readonly fieldLabel: string;
      readonly role: CorrectionMoneyRole;
      readonly located: boolean;
      readonly reason: string;
    };
    type CorrectionBinding = {
      readonly currency: string;
      readonly exchangeRate: number | null;
      readonly foreignAmount: number | null;
      readonly fundingValue: number;
      readonly conflict: boolean;
      readonly note: string;
    };
    const found: CorrectionCandidate[] = [];
    /** v2.2.5(EXT-V224-07): 제외된 정정 항목의 사유 기록 — 같은 사유의 항목은 조달금액 근거로 재소비하지 않는다. */
    const excluded: Array<{ evidenceId: string; reason: string }> = [];
    const consider = (
      evidenceId: string,
      fieldLabel: string,
      afterText: string,
      afterRange: { start: number; end: number } | null,
      rowStart: number | null,
      rowEnd: number | null,
      expanded: boolean,
      eligibility: "eligible" | "excluded",
      sanitizeCode: string | null,
    ): void => {
      if (expanded) { excluded.push({ evidenceId, reason: "expanded-footnote" }); return; }
      if (eligibility === "excluded") { excluded.push({ evidenceId, reason: sanitizeCode ?? "sanitize-excluded" }); return; }
      let value: number | null = null;
      let role: CorrectionMoneyRole | null = null;
      // ① 항목 칸이 역할 라벨이면 정정 후 셀 전체가 단일 금액이어야 한다(콜론 없는 정상 양식 어댑터).
      const fieldRole = correctionMoneyRoleOf(fieldLabel);
      if (fieldRole && issuePrincipalLabelAdmissible(fieldLabel)) {
        const parsed = parseCorrectionAmountText(afterText);
        if (parsed !== null) { value = parsed; role = fieldRole; }
      }
      // ② 정정 후 칸이 `라벨 : 금액` — 라벨 판독 후 남은 토큰이 단일 금액일 때만.
      if (value === null || role === null) {
        const labeled = parseLabeledMoney(afterText);
        if (labeled) { value = labeled.value; role = labeled.role; }
      }
      if (value === null || role === null) return;
      // v2.2.5(REV224-M02): 위치는 실제 정정 셀 좌표(rowStart·rowEnd·cellStart·cellEnd)로만 옮긴다.
      const location = resolveDocumentRowOffset({
        rowStart, rowEnd, cellStart: afterRange?.start ?? null, cellEnd: afterRange?.end ?? null,
      });
      const originIndex = location.status === "located" ? location.offset : -1;
      found.push({
        evidenceId, value, originIndex, fieldLabel: compactCorrectionLabel(fieldLabel), role,
        located: location.status === "located",
        reason: location.status === "located" ? "located" : location.reason,
      });
    };
    const locatedEntries = Array.isArray(state.correctionTableParsed?.located) ? state.correctionTableParsed.located : [];
    if (locatedEntries.length > 0) {
      for (const entry of locatedEntries) {
        const item = entry.item as { field?: unknown; after?: unknown };
        consider(
          String((entry as { evidenceId?: string }).evidenceId ?? `corr:${found.length + excluded.length}`),
          String(item.field ?? ""),
          String(item.after ?? ""),
          entry.afterRange ?? null,
          entry.rowStart ?? null,
          (entry as { rowEnd?: number | null }).rowEnd ?? null,
          Boolean(entry.expanded),
          (entry as { eligibility?: "eligible" | "excluded" }).eligibility ?? "eligible",
          (entry as { sanitizeCode?: string | null }).sanitizeCode ?? null,
        );
      }
    } else {
      // located 정보가 없는 경로(정정표 표를 찾지 못한 폴백 항목) — 값은 읽되 원천 위치는 입증하지 않는다(originIndex -1).
      for (let index = 0; index < correctionTableItems.length; index += 1) {
        const it = correctionTableItems[index] as { field?: unknown; after?: unknown };
        consider(`corr-fallback:${index}`, String(it.field ?? ""), String(it.after ?? ""), null, null, null, false, "eligible", null);
      }
    }
    const noCandidate = { conflict: false as const, status: "absent" as const, value: null, originIndex: -1, fieldLabel: "", evidenceIds: [] as string[], bindings: [] as CorrectionBinding[], excluded };
    if (found.length === 0) return noCandidate;
    // v2.2.5(EXT-V224-06): 값 동일성과 근거 동일성을 분리한다. 값이 달라도 경합, 값이 같아도 모든 적격 원천을 보존한다.
    const distinctValues = [...new Set(found.map((entry) => entry.value))];
    if (distinctValues.length > 1) {
      return { conflict: true as const, status: "conflict" as const, value: null, originIndex: -1, fieldLabel: "", evidenceIds: found.map((entry) => entry.evidenceId), bindings: [] as CorrectionBinding[], excluded };
    }
    const value = distinctValues[0]!;
    const withValue = found.filter((entry) => entry.value === value);
    // 값이 같은 후보마다 그 원천 위치의 통화 결합을 판정해 **같은 업무 근거로 수렴**하는지 본다.
    // 서로 다른 통화 근거(예: DR 절 USD vs 호스트 KRW)이면 경합 — 첫 후보를 자동 선택하지 않는다.
    const evaluated = withValue.map((entry) => ({ entry, binding: bindFundingCurrency(entry.originIndex, value) }));
    const signatures = new Set(evaluated.map(({ binding }) => JSON.stringify([binding.currency, binding.exchangeRate, binding.foreignAmount, binding.fundingValue, binding.conflict])));
    const binds = evaluated.map(({ binding }) => ({ currency: binding.currency, exchangeRate: binding.exchangeRate, foreignAmount: binding.foreignAmount, fundingValue: binding.fundingValue, conflict: binding.conflict, note: binding.note }));
    if (signatures.size > 1 || binds.some((binding) => binding.conflict)) {
      return { conflict: true as const, status: "conflict" as const, value: null, originIndex: -1, fieldLabel: "", evidenceIds: withValue.map((entry) => entry.evidenceId), bindings: binds, excluded };
    }
    // 대표 원천은 입력 순서가 아니라 좌표(원천 위치)로 정한다 — 입력 순서를 뒤집어도 같은 결과다.
    const ordered = [...evaluated].sort((a, b) => (a.entry.originIndex - b.entry.originIndex) || a.entry.evidenceId.localeCompare(b.entry.evidenceId));
    const rep = ordered[0]!;
    return {
      conflict: false as const,
      status: "resolved" as const,
      value,
      originIndex: rep.entry.originIndex,
      fieldLabel: rep.entry.fieldLabel,
      evidenceIds: withValue.map((entry) => entry.evidenceId),
      bindings: binds,
      excluded,
    };
  })();
  const correctedIssueAmount = correctedIssue && !correctedIssue.conflict ? correctedIssue.value : null;
  if (correctedIssueAmount !== null) {
    // 본문 자금사용 표와 배정 대상자 금액이 정정 후 권면과 맞으면 정정 후 값이 이 공시의 규모다.
    const itemsSum = (() => {
      try {
        return extractUseOfFundsItems(mainDoc, {}).reduce((total, item) => total + (typeof item.amount === "number" ? item.amount : 0), 0);
      } catch {
        return 0;
      }
    })();
    // v2.2.4(P06/R09)·v2.2.5(REV224-m01): 복제표 판정은 문서 전역이 아니라 **대상자 표·원천 계보 단위**다 —
    // 같은 대상자 행을 담은 표 블록이 원문에 복제돼 있을 때만 그 합을 같은 원천의 반복으로 본다.
    // 무관한 표(회사의 개요 등)가 두 번 실렸다는 이유로 대상자 합 보강을 막지 않는다.
    const duplicatedRecipientTableBlock = (() => {
      const names = targetRecipients.recipientDetails
        .map((recipient) => String(recipient.name ?? "").replace(/\s+/g, ""))
        .filter((name) => name.length > 0);
      if (names.length === 0) return false;
      const counts = new Map<string, number>();
      for (const match of mainDoc.matchAll(/<TABLE\b[^>]*>[\s\S]*?<\/TABLE>/gi)) {
        const normalized = match[0].replace(/\s+/g, "");
        if (normalized.length <= 40) continue;
        if (!names.some((name) => normalized.includes(name))) continue;
        counts.set(normalized, (counts.get(normalized) ?? 0) + 1);
      }
      return [...counts.values()].some((count) => count > 1);
    })();
    // v2.2.5(P06): 조달금액에서 파생된(전체 배정 입증으로 총액을 부여받은) 대상자 금액은
    // 독립 보강 근거가 아니다 — 대상자 합 ↔ 조달금액 순환 근거를 차단한다.
    const allocationProvenIndexes = new Set<number>((targetRecipients as { allocationProvenIndexes?: number[] }).allocationProvenIndexes ?? []);
    const independentRecipientSum = duplicatedRecipientTableBlock
      ? 0
      : targetRecipients.recipientDetails.reduce((total, recipient, index) => {
        if (allocationProvenIndexes.has(index)) return total;
        return total + (typeof recipient.investmentAmount === "number" ? recipient.investmentAmount : 0);
      }, 0);
    // 정정 후 금액이 **단일 자금사용 표**의 합과 맞으면 그 표가 정정 후 본문이다 — 자금 표가
    // 정정 전·후로 두 번 실려 합산값이 어긋나는 서식도 정정 후 금액을 가려낸다(HLB 20221129000540:
    // 표지 2,935.7억→2,409.7억, 정정 후 자금사용 표 계 240,973백만원).
    const fundsTableMatch = closestFundsTableItems(mainDoc, correctedIssueAmount).length > 0;
    const corroborated = fundsTableMatch || [itemsSum, independentRecipientSum, sumOfPurposes].some((value) => value > 0
      && Math.abs(correctedIssueAmount - value) / correctedIssueAmount <= PRICE_AMOUNT_TOL);
    // v2.2.4(P02): 금액이 같더라도 **근거(원천 셀 위치)가 바뀌면** 통화·환율 종속성을 다시 판정한다 —
    // 금액 동일성만으로 재판정을 생략하지 않는다.
    const sameAsCurrent = correctedIssueAmount === resolvedFundingAmount || correctedIssueAmount === rawFundingAmount;
    if (sameAsCurrent || corroborated) {
      // 정본 후보가 바뀌면 이전 후보의 통화 결합 결과를 유지하지 않는다 — 정정표 정정 후 셀의
      // **실제 셀 위치**로 새로 배정하고(문서에서 같은 문자열을 다시 찾지 않는다), 위치를 입증할 수
      // 없으면 외화 속성(통화·환율·외화원금)을 함께 해제한다.
      const correctedOriginIndex = correctedIssue?.originIndex ?? -1;
      rawFundingOriginIndex = correctedOriginIndex;
      const rebinding = bindFundingCurrency(correctedOriginIndex, correctedIssueAmount);
      attributedCurrency = rebinding.currency;
      attributedExchangeRate = rebinding.exchangeRate;
      currencyConflict = rebinding.conflict;
      attributionNote = rebinding.note;
      resolvedForeignAmount = rebinding.foreignAmount;
      resolvedFundingAmount = rebinding.fundingValue;
    }
  }

  // P1(2026-12-04): 대상자 표의 금액 합계를 **확정된 조달금액**과 대조한다.
  // 상지건설 20260515002980(주주우선공모 187.4억)은 파서가 과거 유상증자 변경내역 표를 잡아
  // 14곳·합계 1,648원을 대상자 금액으로 저장했다. 합계가 조달금액의 1% 미만이거나 3배를 넘으면
  // 그 표는 이 공시의 배정 표가 아니다 — 빈 값이 틀린 값보다 낫다(Zero-Fallback).
  // v2.2.5(P06): 대상자 합계가 조달금액과 자릿수부터 다른 표는 이 공시의 배정 표가 아니다 — 목록을 비우되
  // "대상자 경합(금액 불일치)"과 "표 자체 거부(대상자 목록 소멸)"를 구분해 기록한다.
  // v2.2.6(U-R2a·조건③) — 대상자 배정 판정은 **단일기**(resolveTargetAllocation) 한 번만 실행한다.
  // 표 전체 삭제를 폐지하고 행별 판정(오염 행만 제외·복제표 1벌 정규화·경합 보존)으로 바꾼다.
  const allocationRowTableIds = (targetRecipients as { rowTableIds?: number[] }).rowTableIds ?? [];
  const allocationTables = (targetRecipients as { tableMeta?: Array<{ tableId: number; signature: string; blockKey: string; section: string }> }).tableMeta ?? [];
  const derivedAmountSet = new Set<number>((targetRecipients as { derivedAmountIndexes?: number[] }).derivedAmountIndexes ?? []);
  const allocationProvenSetForJudge = new Set<number>((targetRecipients as { allocationProvenIndexes?: number[] }).allocationProvenIndexes ?? []);
  const recipientAllocation = resolveTargetAllocation({
    rows: targetRecipients.recipientDetails.map((recipient, index) => ({
      index,
      name: recipient.name,
      amount: recipient.investmentAmount,
      shares: recipient.shares ?? null,
      tableId: allocationRowTableIds[index] ?? -1,
      derivedAmount: derivedAmountSet.has(index),
      allocationProven: allocationProvenSetForJudge.has(index),
    })),
    tables: allocationTables,
    fundingAmount: resolvedFundingAmount,
    documentText,
  });
  const recipientAllocationConflict = recipientAllocation.conflictKind !== null;
  if (recipientAllocation.keptIndexes.length !== targetRecipients.recipientDetails.length) {
    const kept = recipientAllocation.keptIndexes
      .map((index) => targetRecipients.recipientDetails[index])
      .filter((recipient): recipient is (typeof targetRecipients.recipientDetails)[number] => Boolean(recipient));
    targetRecipients.recipientDetails.length = 0;
    targetRecipients.recipientDetails.push(...kept);
    // subscribers 는 유지된 행의 이름으로 재구성한다(행별 판정과 같은 결과).
    const keptNames = [...new Set(kept.map((recipient) => recipient.name))];
    targetRecipients.subscribers.length = 0;
    targetRecipients.subscribers.push(...keptNames);
  }
  targetRecipients.rejected = recipientAllocation.rejected;
  const recipientTableRejected = state.recipientTableRejected || recipientAllocation.rejected;

  const bondResaleTerms = parseBondResaleTerms(documentText, issueRound);
  // 문서 단위(`(단위: 백만원)` 등) 환산 — 단위 표기가 없는 차입금 서식 전용.
  // 사채·유상증자 서식은 금액 라벨에 단위를 붙이므로(예: `보통주식 (원)`, `사채의 권면총액 (원)`)
  // 재무 표의 `(단위: 백만원)`을 본문 금액에 적용하면 1백만 배 오류가 생긴다.
  const moneyMultiplier = hasBorrowingDocumentStructure ? documentMoneyMultiplier(documentText) : 1;
  /**
   * 2026-12-08 (클로드 1~3권 검증 ③): 단위 곱셈 직후 입구 가드.
   * 곱한 값이 100조를 넘거나(단위 오독) 조달금액의 120%를 넘으면 곱하지 않는다 — 한진
   * 20240415001039이 표 머리 단위(`백만원`)를 원 단위 값에 곱해 2경 원이 됐다.
   */
  const scaleDocumentMoney = (value: number | null): number | null => {
    if (value === null || moneyMultiplier === 1) return value;
    const checked = guardScaledAmount(value, moneyMultiplier, resolvedFundingAmount);
    if (checked.amount === null) {
      console.warn(`[funds] 금액 상한(100조) 초과로 단위 환산을 취소했습니다: ${value} × ${moneyMultiplier}`);
      return null;
    }
    return checked.amount;
  };
  /**
   * 조달금액에는 문서 단위를 적용하지 않는다 — 증권신고서의 `모집 또는 매출총액`·`자금조달금액`
   * 표는 라벨 없이 **원 단위**로 적히고, 재무제표의 `(단위: 천원)`은 그 표의 단위가 아니다
   * (전진바이오팜 20201126000426: 12,149,523,750원이 12.15조로 1,000배 부풀었다).
   */
  const scaleFunding = (value: number | null): number | null => {
    if (coverSaysProspectus || value === null || moneyMultiplier === 1) return value;
    const checked = guardScaledAmount(value, moneyMultiplier, null);
    if (checked.amount === null) {
      console.warn(`[funds] 조달금액 상한(100조) 초과로 단위 환산을 취소했습니다: ${value} × ${moneyMultiplier}`);
      return null;
    }
    return checked.amount;
  };
  // D-03: `unitPrice`(P6 전자등록 수량 단위 금액)는 가격 계산 입력에서 제외한다(U4).
  const sharePriceForConsistency = numericTableValue(mainDoc, /주당\s*전환가액/)
    ?? numericTableValue(mainDoc, /보고일\s*현재\s*전환가액\s*\(원\/주\)/)
    ?? firstIssuePrice
    ?? rightsIssuePrice;
  // attributedCurrency / attributedExchangeRate 는 같은 이름의 state 필드(parsedCurrency·parsedExchangeRate)를
  // Object.assign 으로 갱신한다 — 금액만 원화로 되돌리고 통화·환율을 USD 그대로 남기지 않는다(J1).
  // v2.2.6(U-R3a): 조달금액 판정을 `FieldDecision<number>` 계약으로 통일한다(종전 plain `{status, reason}`
  // 에는 value·traces·evidenceIds·eventId·securityId 가 없어 확정 적합성 검증을 받지 않았다).
  // 업무별 귀속 범위는 '특정 사건'(유상증자·사채 발행 사건의 조달금액)이다.
  const fundingScope = state.scopeIdentity ?? deriveScopeIdentity({
    attribution: state.attribution ?? null,
    issueRound: state.issueRound,
    detailedRoundKey: state.detailedRoundKey,
  });
  const fundingCtx = decisionContext(fundingScope, "event");
  // 조달금액은 **문서 전체** 업무 범위(공모총액·이 공시의 조달 규모)다 — 특정 증권·배정에 귀속되지 않는다.
  const fundingPolicy: DecisionPolicy = { roles: ["funding-total"], requiredScope: "document" };
  const fundingDecision: FieldDecision<number> = (() => {
    const baseStatus = resolvedFundingAmount !== null
      ? "resolved" as const
      : (bondDealKind !== null ? "not-applicable" as const : (state.bondCandidateExcluded ? "excluded" as const : (state.bondCandidateConflict ? "conflict" as const : "absent" as const)));
    const baseReason = resolvedFundingAmount !== null
      ? attributionNote
      : (bondDealKind !== null ? "treasury-bond-deal" : (state.bondCandidateExcluded ? "foreign-event-candidates-only" : (state.bondCandidateConflict ? "face-candidates-disagree" : "no-funding-candidate")));
    if (baseStatus !== "resolved") {
      return makeDecision<number>(baseStatus, null, baseReason, "funding-extract", fundingCtx, [], fundingPolicy);
    }
    const converted = rawFundingAmount !== null && resolvedFundingAmount !== rawFundingAmount;
    const sourceInfo: { source: string; evidenceId: string; lineage?: string; precedence?: number } = (() => {
      if (correctedIssueAmount !== null && correctedIssue && correctedIssue.status === "resolved"
        && (resolvedFundingAmount === correctedIssueAmount || (converted && resolvedFundingAmount === Math.round(correctedIssueAmount * (attributedExchangeRate ?? 1))))) {
        return { source: "correction", evidenceId: correctedIssue.evidenceIds[0] ?? "correction:funding-total", precedence: 2 };
      }
      if (!converted) {
        if (acodeFundingAmount !== null && rawFundingAmount === acodeFundingAmount) return { source: "acode:DNM_SUM", evidenceId: "acode:DNM_SUM" };
        if (prospectusFundingAmount !== null && rawFundingAmount === prospectusFundingAmount) return { source: "prospectus:cover-total", evidenceId: "prospectus:cover-total" };
        if (rightsIssueFundingAmount !== null && rawFundingAmount === rightsIssueFundingAmount) return { source: "rights-issue-funding", evidenceId: "rights-issue:funding-total" };
        if (resolvedProspectusFunding !== null && rawFundingAmount === resolvedProspectusFunding) return { source: "prospectus:funding-total", evidenceId: "prospectus:funding-total" };
        if (firstIssueFundingAmount !== null && rawFundingAmount === firstIssueFundingAmount) return { source: "derived:first-issue", evidenceId: "derived:first-issue-funding", lineage: "arithmetic:shares×price=funding" };
        if (bondFundingAmount !== null && rawFundingAmount === bondFundingAmount) return { source: "bond:face-total", evidenceId: "bond:face-total" };
        if (borrowingFundingAmount !== null && rawFundingAmount === borrowingFundingAmount) return { source: "borrowing-funding", evidenceId: "borrowing:funding-total" };
        if (generalFundingAmount !== null && rawFundingAmount === generalFundingAmount) return { source: "general-funding", evidenceId: "general-funding:total" };
        return { source: "derived:unclassified", evidenceId: "funding:unclassified" };
      }
      // 외화 원금 × 환율 환산 — 원문 후보 위치 또는 통화 결합 계보로 남긴다.
      return {
        source: "derived:currency-conversion",
        evidenceId: rawFundingOriginIndex >= 0 ? `funding:origin:${rawFundingOriginIndex}` : `funding:binding:${attributionNote}`,
        lineage: "arithmetic:foreign×rate=funding",
      };
    })();
    const trace = decisionTrace({
      source: sourceInfo.source,
      role: "funding-total",
      value: resolvedFundingAmount,
      eligibility: "eligible",
      evidenceId: sourceInfo.evidenceId,
      ctx: fundingCtx,
      reason: attributionNote || "funding-resolved",
      ...(sourceInfo.precedence !== undefined ? { precedence: sourceInfo.precedence } : {}),
      ...(sourceInfo.lineage !== undefined ? { lineage: sourceInfo.lineage } : {}),
    });
    return makeDecision<number>("resolved", resolvedFundingAmount, baseReason, sourceInfo.source, fundingCtx, [trace], fundingPolicy);
  })();
  return { prospectusTrancheTotal, resolvedProspectusFunding, rawFundingAmount, rawFundingOriginIndex, resolvedFundingAmount, resolvedForeignAmount, correctedIssueAmount, bondResaleTerms, moneyMultiplier, scaleDocumentMoney, scaleFunding, sharePriceForConsistency, fundingDecision, correctionFundingTrace: { evidenceIds: correctedIssue?.evidenceIds ?? [], excluded: correctedIssue?.excluded ?? [], status: correctedIssue?.status ?? "absent", originIndex: correctedIssue?.originIndex ?? -1 }, recipientAllocationConflict, currencyBinding: { currency: attributedCurrency, exchangeRate: attributedExchangeRate, conflict: currencyConflict, note: attributionNote }, fundingDecisionTraces: fundingDecision.traces, recipientAllocation, recipientTableRejected, parsedCurrency: attributedCurrency, parsedExchangeRate: attributedExchangeRate };
}
export type FundingResolution = ReturnType<typeof resolveFundingAmounts>;
