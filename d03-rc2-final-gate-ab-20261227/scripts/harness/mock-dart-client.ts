/**
 * D-03 RC2 FINAL-A/B 격리 하네스 — dart-client fetch 함수 대체 shim.
 *  · 실제 dart-client 모듈의 순수 파서(parseReportDocumentHtml 등)는 그대로 re-export 한다.
 *  · 네트워크·DB 를 타는 조회 함수만 fixture(globalThis.__D03_HARNESS_DOCS__)로 대체한다.
 *    외부 신규 수집·실제 viewer 요청 금지 경계 준수.
 */
export * from "../tree/artifacts/api-server/src/dart-bot/dart-client";

type HarnessDocs = {
  zip: unknown | null;
  viewer: unknown | null;
  calls: Array<{ fn: string; arg?: unknown }>;
};
const docs: HarnessDocs = ((globalThis as Record<string, unknown>).__D03_HARNESS_DOCS__ ??= { zip: null, viewer: null, calls: [] }) as HarnessDocs;
export const __harnessDocs = docs;

export function __resetHarnessDocs(zip: unknown | null, viewer: unknown | null): void {
  docs.zip = zip;
  docs.viewer = viewer;
  docs.calls = [];
}

export async function fetchReportDocument(receiptNo: string): Promise<unknown> {
  docs.calls.push({ fn: "fetchReportDocument", arg: receiptNo });
  if (docs.zip) return docs.zip;
  throw new Error(`harness: no zip fixture (${receiptNo})`);
}

export async function fetchReportDocumentFromPublicViewer(receiptNo: string): Promise<unknown> {
  docs.calls.push({ fn: "fetchReportDocumentFromPublicViewer", arg: receiptNo });
  if (docs.viewer) return docs.viewer;
  throw new Error(`harness: no viewer fixture (${receiptNo})`);
}

export async function fetchBondLifecycleDisclosures(input: unknown): Promise<unknown[]> {
  docs.calls.push({ fn: "fetchBondLifecycleDisclosures", arg: input });
  return [];
}
export async function resolveOfficialDisclosureTitles(links: unknown): Promise<void> {
  docs.calls.push({ fn: "resolveOfficialDisclosureTitles", arg: links });
}
export async function fetchCorrectionHistory(input: unknown, a?: unknown, b?: unknown): Promise<unknown[]> {
  docs.calls.push({ fn: "fetchCorrectionHistory", arg: input });
  return [];
}
export async function fetchMarketInfo(input: unknown): Promise<{ price: null; listedShares: null; listedSharesSource: null }> {
  docs.calls.push({ fn: "fetchMarketInfo", arg: input });
  return { price: null, listedShares: null, listedSharesSource: null };
}
export async function fetchDartCompanyStockCodeEntries(): Promise<unknown[]> {
  docs.calls.push({ fn: "fetchDartCompanyStockCodeEntries" });
  return [];
}
export async function fetchHistoricalClose(): Promise<unknown> {
  docs.calls.push({ fn: "fetchHistoricalClose" });
  return null;
}
export async function findReportBySource(): Promise<unknown> {
  docs.calls.push({ fn: "findReportBySource" });
  return null;
}
export async function listMatchingReports(): Promise<unknown[]> {
  docs.calls.push({ fn: "listMatchingReports" });
  return [];
}
export async function fetchDartOfficerReports(): Promise<unknown[]> {
  docs.calls.push({ fn: "fetchDartOfficerReports" });
  return [];
}
export async function fetchDartCompanyIdentity(): Promise<unknown> {
  docs.calls.push({ fn: "fetchDartCompanyIdentity" });
  return null;
}
export async function fetchDartStructuredDecision(): Promise<unknown> {
  docs.calls.push({ fn: "fetchDartStructuredDecision" });
  return null;
}
export async function resolveAdjustmentCategory(): Promise<unknown> {
  docs.calls.push({ fn: "resolveAdjustmentCategory" });
  return null;
}
export function setDartPublicFetchForTests(): void {
  docs.calls.push({ fn: "setDartPublicFetchForTests" });
}
