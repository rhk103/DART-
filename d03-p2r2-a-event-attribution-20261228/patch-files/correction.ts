/**
 * 구조화 필드 **③-d 정정·철회** — `dart-client.ts`의 `extractStructuredFields` 몸통에서 분리
 * (2026-12-06 P2-4 Stage C, ROOT-PROBLEMS R2).
 *
 * 왜 —
 *   정정 공시는 표지(정정대상·최초제출일)와 정정사항 표가 본문 밖·안에 흩어져 있고, 표가 아닌
 *   문단형 서식도 있다. "이 문서가 정정인가"와 "정정사유·원공시일"을 한 단계로 모아야
 *   다른 필드가 정정 전 값을 정본으로 쓰는 일을 막을 수 있다.
 */
import type { StructuredContext } from "../structured-context";
import { tableValueAfterLabel } from "../structured-readers";
import { stripMarkup } from "../../format";
import { parseDateCell } from "../normalize";
import { excludedCorrectionTableRanges, extractCorrectionTable } from "../correction-table";

export function readCorrection(state: StructuredContext) {
  const {
    documentText,
    document,
  } = state;
  // 2026-12-01 인트로메딕 20241205000458: 정정 신고서의 `1. 정정대상 공시서류` · `2. 최초제출일`
  // 표는 **본문 밖 표지**에 있어 `isolateReportBody`가 잘라 낸 뒤였다. 문단형 정정 32건이
  // 일괄로 "정정 근거 없음"이 됐다. 본문 앞부분(표지·정정 신고 머리)도 함께 본다.
  const noticeText = stripMarkup(document.slice(0, 200_000));
  const correctionNoticeText = documentText.includes("정정대상") ? documentText : `${noticeText}\n${documentText}`;
  const correctionTargetTitle = tableValueAfterLabel(document, /정정대상\s*공시서류\s*:?$/);
  // 이 문서 자체가 정정 공시인가. 정정이 아니면 본문의 【관련 공시】 표에 있는 `정정사유` 열
  // (다른 회사의 정정 이력)을 집어 온다 — 금호에이치티 20230914000303은 그 열의 옆 칸인
  // 보고서명 "주요사항보고서(전환사채권 발행결정)"이 정정사유로 저장됐다.
  // 본문 절단(`isolateReportBody`) 뒤에는 정정신고 공문(보고) 표지가 documentText에 없다 — 원문 앞부분도 본다
  // (성호전자 20260813001531: 정정사유가 있어도 정정 공시로 인식하지 못했다).
  const isCorrectionDocument = /정정신고\s*\(\s*보고\s*\)|정정대상\s*공시서류|정정관련\s*공시서류/.test(documentText)
    || /정정신고\s*\(\s*보고\s*\)|정정대상\s*공시서류|정정관련\s*공시서류/.test(document.slice(0, 200_000))
    || /\[\s*기재정정\s*\]/.test(document.slice(0, 4_000));
  let rawReason = isCorrectionDocument ? tableValueAfterLabel(document, /정정사유\s*:?$/) : null;
  if (rawReason && (/^정\s*정\s*[전후]$/.test(rawReason.trim()) || /^\s*\|/.test(rawReason))) {
    rawReason = null;
  }
  // D-03 P2-R2-A(EXT-R1-04): 미표제 타 사건 정정표로 제외된 표의 정정사항 항목은 현재 사건 근거가 아니다
  // (표 단위 제외 — 가격뿐 아니라 주식 수·금액·발행가 보정에 쓰이지 않게 후보에서 건너뛴다).
  const excludedCorrectionRanges = excludedCorrectionTableRanges(state.attribution, state.mainDoc, document);
  const correctionTableParsed = extractCorrectionTable(document, { skipRanges: excludedCorrectionRanges });
  const correctionTableItems = correctionTableParsed.items;
  /**
   * 항목이 정화(각주·원문 미존재)로 모두 버려져도 표의 **사유 칸**은 남긴다.
   * (에이프로젠 20260429800981: 정정 전/후가 `주1)`·`주2)`뿐이라 항목은 버려지지만
   *  사유 `제3자배정 대상자 변경`은 원문에 있다.)
   */
  const correctionTableReason = correctionTableParsed.reason;
  // 정정사항 표가 셀 안에 또 다른 표를 넣은 서식(엑셀세라퓨틱스 20261124000227)은
  // `parse/correction-table`이 표 경계·ROWSPAN을 직접 처리한다(2026-12-03 R5).
  // 예전 여기 있던 `flattenNestedTables(document)` 폴백은 문서 전체의 표를 평문으로 펴 버려
  // 행·열이 무너졌고, `정정 전`이 사유 자리로 밀린 가짜 항목을 만들었다(판타지오 20261007000352).
  // 원문에서 읽지 못하면 비워 둔다(Zero-Fallback).
  // 표 형식이 아닌 **문단형 정정서**((정정전)/(정정후) 절만 있음)는 항목을 만들지 못했다.
  // 최소한 정정 대상 서류명을 남겨 화면·감사가 근거를 갖게 한다(2026-12-01 인트로메딕).
  if (correctionTableItems.length === 0 && /정\s*정\s*전/.test(correctionNoticeText) && /정\s*정\s*후/.test(correctionNoticeText)) {
    const target = correctionNoticeText.match(/정정\s*대상\s*공시서류\s*:?\s*([^\n]{2,60}?)\s*\d\s*\./)?.[1]?.trim();
    if (target) {
      correctionTableItems.push({
        field: `정정대상 공시서류: ${target}`,
        before: "(정정전)",
        after: "(정정후)",
        reason: undefined,
      });
    }
  }
  const correctionReason = !isCorrectionDocument
    ? null
    : (() => {
      const candidate = rawReason
        ?? correctionTableItems?.find((it) => it.reason && !/^정\s*정\s*[전후]$/.test(it.reason))?.reason
        ?? correctionTableReason
        // `정정사유`가 문장 중간에 붙은 서술(`…공시심사과정에서 정정사유 발생 시 변경될 수 있습니다`)은
        // 사유가 아니다 — 줄·셀 경계에서 시작하고 라벨 뒤에 구분자(:·|)가 있는 경우만 사유로 읽는다
        // (지니너스 20210923000278: 정정사유 "발생 시 변경될 수 있습니다"는 위험문구 꼬리였다).
        ?? (documentText.match(/(?:^|[\n|])\s*정정\s*사유\s*[:：|]\s*([^\n.|]+)/m)?.[1]?.trim() ?? null)
        // 머리 행이 병합돼 열을 못 맞춘 서식 — 본문의 `…에 따른 정정` 문구가 사유다
        // (성호전자 20260813001531: `발행금액 변경에 따른 정정`).
        ?? (correctionNoticeText.match(/([가-힣0-9A-Za-z\s·()]{3,40}?에\s*따른\s*정정)/)?.[1]?.trim() ?? null);
      if (!candidate) return null;
      // 표 머리글 조각(`| 정 정 전`)이나 너무 긴 표 행은 사유가 아니다(셀루메드 20231221000584).
      if (/^\s*\|/.test(candidate) || /^정\s*정\s*[전후]$/.test(candidate.trim())) return null;
      // P2-7(2026-12-03): 투자위험 문구의 꼬리를 정정사유로 집어 오지 않는다.
      // 다우기술 20261127001813은 `발생시 공모일정이 변경될 수 있습니다`가 사유로 나갔다.
      if (/^(?:발생\s*시|발생\s*할\s*경우)|될\s*수\s*있(?:습니다|\.)|변경될\s*수\s*있|수\s*있습니다\.?$/.test(candidate.trim())) return null;
      if (candidate.length > 80) return null;
      return candidate;
    })();
  let originalDisclosureDate = tableValueAfterLabel(
    document,
    /(?:정정(?:대상|관련)\s*공시서류(?:의)?\s*(?:제출일|최초\s*(?:제출|공시)\s*일(?:자)?)|최초\s*(?:제출|공시)\s*일(?:자)?)\s*:?$/,
  );
  // 셀 구분자만 남은 값(`|`)은 원공시일이 아니다 — 날짜로 읽히지 않으면 아래 문장 경로로 넘긴다(R4).
  if (originalDisclosureDate && !parseDateCell(originalDisclosureDate)) originalDisclosureDate = null;
  if (!originalDisclosureDate) {
    // R4: 평문으로 편 표는 라벨과 값 사이에 셀 구분자 `|`가 남는다(`2. 정정대상 공시서류의 최초제출일 : | 2026년 07월 06일`).
    // 구분자를 넘지 못해 원공시일이 비던 행(에이프로젠 20260120000270 등)을 살린다.
    const textMatch = correctionNoticeText.match(
      /(?:정정(?:대상|관련)\s*공시서류(?:의)?\s*(?:제출일|최초\s*(?:제출|공시)\s*일(?:자)?)|최초\s*(?:제출|공시)\s*일(?:자)?)[\s:：|]{1,12}(20\d{2}[-./년]\s*\d{1,2}[-./월]\s*\d{1,2})/,
    );
    if (textMatch) {
      originalDisclosureDate = textMatch[1].replace(/[년월]/g, "-").replace(/일/g, "").replace(/\s+/g, "");
    }
  }
  if (!originalDisclosureDate) {
    const altMatch = correctionNoticeText.match(
      /(?:당초\s*제출일|원공시\s*(?:제출)?일|최초\s*보고서\s*제출일)[\s:：|]{1,12}(20\d{2}[-./년]\s*\d{1,2}[-./월]\s*\d{1,2})/,
    );
    if (altMatch) {
      originalDisclosureDate = altMatch[1].replace(/[년월]/g, "-").replace(/일/g, "").replace(/\s+/g, "");
    }
  }
  return { noticeText, correctionNoticeText, correctionTargetTitle, isCorrectionDocument, rawReason, correctionTableParsed, correctionTableItems, correctionTableReason, correctionReason, originalDisclosureDate };
}
export type Correction = ReturnType<typeof readCorrection>;
