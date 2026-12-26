/**
 * 구조화 필드 **③-a 대상자·통화** — `dart-client.ts`의 `extractStructuredFields` 몸통에서 분리
 * (2026-12-06 P2-4 Stage C, ROOT-PROBLEMS R2).
 *
 * 왜 —
 *   대상자 표는 과거 유상증자 이력 표와 생김새가 같아, 조달금액·발행가와 맞는 표만 골라야 한다.
 *   공모 서식은 대상자가 "시장"이라 표가 없다 — 그 판정(거부)을 한 곳에서 남긴다.
 */
import type { StructuredContext } from "../structured-context";
import type { FundingCandidates, FundsPurpose } from "./funding";
import type { IssuanceNumbers, IssuancePrices, IssuanceResult } from "./issuance";
import { extractTargetRecipients, valueCellAfterLabel } from "../structured-readers";
import { strictNumericCell } from "../normalize";
import { stripMarkup } from "../../format";

export function readRecipients(state: StructuredContext & IssuancePrices & FundsPurpose & FundingCandidates & IssuanceNumbers & IssuanceResult) {
  const {
    mainDoc,
    documentText,
    document,
  } = state;
  const {
    rightsIssueFundingAmount,
    bondFundingAmount,
    generalFundingAmount,
    firstIssuePrice,
    rightsIssuePrice,
    issuanceMethod,
    rightsIssueName,
  } = state;
  // 증권신고서 여부는 **본문을 자르기 전** 문서 머리로 판단한다(표지에 `증권신고서` 표제).
  const coverSaysProspectus = stripMarkup(document.slice(0, 20_000)).replace(/\s+/g, "").includes("증권신고서");
  const currentMainDoc = state.currentMainDoc ?? mainDoc;
  const targetRecipients = extractTargetRecipients(
    currentMainDoc,
    rightsIssueFundingAmount ?? bondFundingAmount ?? generalFundingAmount,
    // `주식수×발행가액`으로 대상자별 금액을 채우려면 이 문서의 1주당 발행가액이 필요하다.
    // D-03: `unitPrice`(P6)는 대상자 금액 계산의 발행가 입력 자격이 없다(U5).
    firstIssuePrice ?? rightsIssuePrice,
    // 공모 `증권신고서`의 인수인 표만 주관회사 명단이다. 유상증자결정 서식은 본문 18번 항목이
    // `증권신고서 제출대상 여부`라 머리에 그 낱말이 있어도 인수인 = 실제 배정 대상자다
    // (아이엘 20251023000367: 인수인 표의 ㈜상상인저축은행 20억·70억).
    { prospectus: /증권신고서\s*\(\s*(?:지분|채무|증권|집합투자증권|투자설명서)[^)]*\)/.test(stripMarkup(document.slice(0, 20_000)).replace(/\s+/g, "")) },
  );
  // D-03 M-2: 과거 인용(Z90-2) 대상자 표는 **처음 추출할 때부터** 보지 않는다 — 위의
  // extractTargetRecipients 에 현재 사건 구역 HTML(`currentMainDoc`)을 넘긴다. 사후에 이름·주식수를
  // 비교해 지우거나 채무증권 문서라는 이유로 대상자를 통째로 비우지 않는다(정상 현재 대상자 보존).
  let recipientTableRejected = targetRecipients.rejected;
  // P1(2026-12-04) — 주주우선공모·일반공모·소액공모는 대상자가 "기존 주주·공모 시장"이라
  // 대상자별 금액이라는 값이 없다. 과거 이력 표의 이름이 새지 않게 비운다(상지건설 20260515002980).
  if (/주주\s*우선\s*공모|일반\s*공모|소액\s*공모/.test(`${issuanceMethod ?? ""} ${rightsIssueName ?? ""}`)) {
    targetRecipients.subscribers.length = 0;
    targetRecipients.recipientDetails.length = 0;
    recipientTableRejected = true;
  }
  // v2.2.1(J1/M01): 통화 표기는 **현재 사건 구역**에서만 읽는다(과거 인용 Z90-2/U/C 제외).
  // 같은 사건 구역 안의 다른 업무 사건 절(DR 발행 결정 등)과의 결속은 funding.ts 가 조달금액 절과
  // 대조해 최종 판정한다(금액·통화·환율의 사건 귀속).
  const currencyScopeText = state.currentDocumentText ?? documentText;
  const currencyScopeMainDoc = state.currentMainDoc ?? mainDoc;
  const parsedCurrency = (() => {
    const match = currencyScopeText.match(/(?:통화단위|통화)\s*[:：]\s*([A-Z]{3})/i)
      ?? currencyScopeText.match(/([A-Z]{3})\s*:\s*[A-Za-z\s-]+(?:Won|Dollar|Yen|Euro)/i)
      ?? currencyScopeMainDoc.match(/<(?:TD|TH)[^>]*>\s*([A-Z]{3})\s*:\s*[A-Za-z\s-]+<\/(?:TD|TH)>/i);
    return match ? match[1].toUpperCase() : "KRW";
  })();
  // 계열 B (612D030, 527 §2 · 528 §1) — 기준환율은 라벨 셀 바로 다음 칸만 읽는다.
  // 종전 텍스트 정규식(`/기준환율[^\d]*([\d,]+…)/`)은 셀 경계를 몰라 칸이 `-`이면
  // 다음 항목 번호 `3.`(엠에스오토텍 20240415001235)이나 취득일자 연도 `2026`
  // (형지글로벌 20261026900372)을 환율로 저장했다. 라벨은 셀 전체 앵커로만 인정해
  // 문장 속 언급이 판정을 가져가지 않게 하고, `-`·빈칸·날짜·다중 숫자는
  // strictNumericCell이 null로 돌려준다. 값 범위 차단은 넣지 않는다(뿌리는 셀 경계).
  const parsedExchangeRate = (() => {
    // v2.2.1(J1/M01): 기준환율도 현재 사건 구역의 표에서만 읽는다(과거 인용 표 제외).
    const cell = valueCellAfterLabel(currencyScopeMainDoc, /^\s*-?\s*기준환율(?:등)?\s*$/);
    if (!cell.found) return null;
    const val = strictNumericCell(cell.raw);
    return val !== null && Number.isFinite(val) && val > 0 ? val : null;
  })();
  return { coverSaysProspectus, targetRecipients, recipientTableRejected, parsedCurrency, parsedExchangeRate };
}
export type Recipients = ReturnType<typeof readRecipients>;
