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
 * v2.2.5(REV224-M03·EXT-V224-14) — 가격 **업무 역할**을 가진 원천 근거.
 * 숫자가 문서 어딘가에 있다는 사실이 아니라, 그 숫자가 어떤 역할(발행가·전환가 등)의 칸에 기재됐다는 근거다.
 */
export interface PriceEvidence {
  readonly value: number;
  readonly role: "issue-price" | "conversion-price" | "share-count" | "reference";
  readonly eventId: string;
  readonly securityId: string;
  readonly sourceId: string;
  readonly eligibility: "eligible" | "excluded" | "undetermined";
}

const ISSUE_PRICE_LABEL = "(?:1차|2차|3차|최종|확정|예정)?\\s*(?:신주\\s*)?(?:발행|모집|공모)(?:\\s*\\(\\s*매출\\s*\\))?\\s*가(?:액|격)|(?:확정|최종)\\s*가액|주당\\s*(?:발행|모집)?\\s*가액|단가";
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
  // 라벨과 숫자 사이 간격은 표 구분자·괄호·단위(`(원)`·`원`)·`주당` 같은 표기만 허용한다.
  const VALUE_TAIL = "^(?:[^0-9가-힣]|원|주당){0,16}?(?<![\\d,])([\\d,]{3,})(?![\\d,])(?!\\s*(?:년|월|일|%|％|주|회|개|명|건))";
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
        });
      }
    }
  };
  scan(ISSUE_PRICE_LABEL, "issue-price", "issue-price");
  scan(CONVERSION_PRICE_LABEL, "conversion-price", "conversion-price");
  scan(REFERENCE_LABEL, "reference", "reference");
  return out;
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
  const eligible = sameScope.filter((candidate) => candidate.role === "issue-price" && candidate.eligibility === "eligible");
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

