/**
 * 구조화 추출 **형식 판정** — 이 문서가 어느 공시 서식인지 정하고, 그 서식의 추출기 목록을 고른다
 * (2026-12-06 P2-4 Stage C, ROOT-PROBLEMS R2).
 *
 * 왜 —
 *   파서는 제목을 받지 않는다(원문만 받는다). 그래서 서식은 **문서 표제**에서 유도한다.
 *   표제를 못 읽는 원문(머리에 CSS가 붙은 서식·공개 뷰어 부분 문서)은 본문 구조로 보정하고,
 *   그래도 모르면 `other`로 남겨 기본 파이프라인을 돌린 뒤 `unmapped_form` 사실을 남긴다
 *   — 빈 값이 틀린 값보다 낫고, "이 서식은 등록표에 없다"는 사실은 검증 표에 보여야 한다.
 *
 * 계약 —
 *   · 이 판정은 **값을 바꾸지 않는다.** 오늘 모든 서식이 같은 정본 파이프라인을 쓴다
 *     (추출기마다 문서 구조로 스스로 판단하기 때문이다). 형식별로 다른 파이프라인이 필요해지면
 *     `EXTRACTORS_BY_FORM`에서 갈라낸다.
 *   · 표제 판정은 `report-taxonomy`(수집 게이트와 같은 표)를 쓴다 — 두 곳이 다르게 읽지 않게.
 */
import { classifyReportForm } from "../report-taxonomy";
import type { ReportForm } from "../report-taxonomy";
import { documentHeaderTitle } from "./guards";
import type { StructuredContext } from "./structured-context";

export function resolveStructuredForm(context: StructuredContext): ReportForm {
  const declared = classifyReportForm(documentHeaderTitle(context.documentText));
  if (declared !== "other") return declared;

  // 표제를 못 읽은 원문 — 본문 구조로 보정한다. 확신이 없으면 `other`로 남긴다(지어내지 않는다).
  if (context.isRightsIssueDocument) return "rights_issue";
  if (context.hasBorrowingDocumentStructure) return "borrowing";
  if (context.isEquityProspectus) return "equity_prospectus";
  if (context.mergerCompletion) return "merger";
  return "other";
}
