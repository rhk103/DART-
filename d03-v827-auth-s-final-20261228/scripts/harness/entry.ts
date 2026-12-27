/**
 * D-03 RC2 FINAL-A/B 격리 하네스 진입점 — RC2 소스 트리의 실제 함수를 그대로 내보내되,
 * @workspace/db 와 dart-client 조회 함수만 mock 으로 바꿔 `refreshStoredDisclosureFromSource`
 * 실제 상위 문맥을 운영 DB·네트워크 없이 실행하기 위한 번들.
 */
export {
  refreshStoredDisclosureFromSource,
  applyParsedStructuredToExtracted,
  emptyExtracted,
  resolveFundingAmount,
} from "../tree/artifacts/api-server/src/dart-bot/service";
export { parseReportDocumentHtml } from "../tree/artifacts/api-server/src/dart-bot/dart-client";
export { attachInternalDecisions, internalDecisionsOf } from "../tree/artifacts/api-server/src/dart-bot/parse/internal-decisions";
export {
  classifySourceRelation,
  deriveProjectionAuthorityMode,
  decideRecipientProjectionDetailed,
  parseEventId,
  storedDocumentIdOf,
} from "../tree/artifacts/api-server/src/dart-bot/parse/recipient-projection-authority";
export { registerRecipientRowIdentity, recipientRowKeyOf } from "../tree/artifacts/api-server/src/dart-bot/parse/recipient-row-identity";
export { __setDbRow, __mockDbState } from "./mock-db";
export { __resetHarnessDocs, __harnessDocs, fetchReportDocument, fetchReportDocumentFromPublicViewer } from "./mock-dart-client";
