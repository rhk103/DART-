import { request as httpRequest } from "node:http";
import { createHash } from "node:crypto";
import { PARSER_VERSION } from "./parser-version";
import type { ExtractedDisclosure } from "./types";
import { request as httpsRequest } from "node:https";
import { brotliDecompressSync, createInflateRaw, gunzipSync, inflateSync } from "node:zlib";
import {
  DART_BASE_URL,
  DART_PUBLIC_BASE_URL,
  DART_VIEW_URL,
  EXCLUDED_TITLE_PATTERNS,
} from "./constants";
import { normalizeText, parseKoreanMarketValue, stripMarkup } from "./format";
import { issuanceSectionPlainText, parseDateCell } from "./parse/normalize";
import { categoryLabelOf, classifyReportForm } from "../../../../lib/disclosure-domain/src/report-taxonomy.ts";
export { issuanceSectionPlainText };

// P2-4 Stage C(2026-12-06): 자금사용 표 단계를 `parse/funds.ts`로 분리했다. 기존 테스트·호출처가
// `dist/dart-bot/dart-client.mjs`에서 직접 부르던 공개 함수는 여기서 그대로 재노출한다.
export { debugFundsCandidates, extractUseOfFundsItems, extractUseOfFundsTranches, rescaleInferredUnits, unitFactorAroundWithKnown } from "./parse/funds";
export { strictNumericCell } from "./parse/normalize";
import {
  compactDateValue,
} from "./parse/structured-readers";
// P2-4 Stage C(2026-12-06): 원문 독자를 `parse/structured-readers.ts`로 분리했다. 기존 호출처·테스트가
// `dist/dart-bot/dart-client.mjs`에서 직접 부르던 공개 함수는 여기서 그대로 재노출한다.
export {
  buildCorporateOwnerLinks,
  discountRateFromReferencePrice,
  extractConvertibleBondRights,
  extractCorporateEntitiesInfo,
  extractMergerCompletion,
  extractPreferredStockTerms,
  extractPriceAdjustmentAppliedAt,
  extractPriceAdjustmentNotice,
  extractShareCancellation,
  extractTargetRecipients,
  extractTreasuryShare,
  matchCallOptionLimitRate,
  parseDisclosedDiscountRate,
  tiedTopShareholders,
  treasuryBondDealDocumentKind,
  withdrawalReasonFromText,
} from "./parse/structured-readers";
import { alignStructuredFields } from "./parse/structured-align";
import { blocksRefinement, type FieldDecision } from "./parse/structured-decisions";
import { attachInternalDecisions } from "./parse/internal-decisions";
import { buildStructuredContext } from "./parse/structured-context";
import { assembleStructuredFields } from "./parse/structured-assemble";
import { resolveDisclosedDiscountRate, resolveDerivedDiscountRate, boundaryClauseAt, type DisclosedDiscountResolution } from "./parse/pricing-discount";
export { boundaryClauseAt };
import { buildCurrentScopeText, type DocumentAttribution } from "./parse/document-attribution";
// P2-4 Stage C(2026-12-06): 형식별 추출기 등록표 — 회귀 테스트가 "모든 서식이 파이프라인을
// 갖는가"를 기계로 확인한다(누락은 컴파일과 이 테스트 두 곳에서 막힌다).
export { EXTRACTORS_BY_FORM, STRUCTURED_PIPELINE } from "./parse/structured-extractors";
export { resolveStructuredForm } from "./parse/structured-form";
import { runStructuredExtractors } from "./parse/structured-extractors";
import type { CorporateOwnerLink, DartReport, MarketInfo } from "./types";
import { matchingExclusionRule } from "./rules";
import {
  checkStructuredInvariants,
  documentHeaderTitle,
  isCanonicalIssueRound,
  resolveListingDates,
} from "./parse/guards";
import { parseMergerAdjustmentRows, resolveMergerAdjustment } from "./capital-actions";
import { cleanCorrectionReason } from "./parse/correction-table";
export { cleanCorrectionReason };
import { acquireDartSlot, noteRateLimited } from "./dart-rate-limit";
import { shouldCollectTitle } from "./report-taxonomy";
import type { ReportForm } from "./report-taxonomy";
import { isSystemExcludedTitle } from "../../../../lib/entity-identity/src/index.ts";
import type { DartEventSourceIdentifiers, DartExclusionRule } from "@workspace/db/schema";
import {
  dartCompanyLookupKey,
  normalizeDartStockCode,
  parseDartCorpCodeDirectoryXml,
  resolveDartOfficerCompany,
  type DartCorpCodeEntry,
} from "./officer-company-resolver";
import {
  parseDartReportViewerSections,
  readZipSelection,
  readZipText,
} from "./dart-document-zip";

type DartListResponse = {
  status?: string;
  message?: string;
  page_no?: number;
  page_count?: number;
  total_count?: number;
  total_page?: number;
  list?: Array<{
    corp_name?: string;
    corp_code?: string;
    stock_code?: string;
    report_nm?: string;
    rcept_no?: string;
    flr_nm?: string;
    rcept_dt?: string;
    corp_cls?: string;
  }>;
};

type DartListItem = NonNullable<DartListResponse["list"]>[number];

export type DartCollectionErrorKind = "auth_error" | "rate_limited" | "api_error";

export class DartApiError extends Error {
  constructor(
    message: string,
    public readonly kind: DartCollectionErrorKind,
    public readonly code: string | null = null,
    public readonly page: number | null = null,
  ) {
    super(message);
    this.name = "DartApiError";
  }
}

export type DartDocumentErrorKind =
  | "zip_directory_missing"
  | "temporary_api_error"
  | "rate_limited"
  | "api_error"
  | "network_error"
  | "invalid_zip"
  /** DART OpenAPI가 접수번호 자체를 모른다(`013` 접수번호 오류) — 원문이 내려간 공시다. */
  | "document_not_found"
  | "viewer_unavailable";

export class DartDocumentError extends Error {
  constructor(
    public readonly receiptNo: string,
    public readonly kind: DartDocumentErrorKind,
    message: string,
    public readonly retryable: boolean,
  ) {
    super(message);
    this.name = "DartDocumentError";
  }
}

const stockExchangeCache = new Map<string, boolean>();
const DART_REQUEST_TIMEOUT_MS = 30_000;
const DEFAULT_DART_CORP_CODE_DIRECTORY_TIMEOUT_MS = 30_000;
const DART_DOCUMENT_ATTEMPTS = 3;
/** 서버가 연결을 끊는 문서(UND_ERR_SOCKET)는 잠시 뒤 같은 요청을 받아 주는 경우가 있어 네트워크 실패만 1회 더 시도한다. */
const DART_DOCUMENT_NETWORK_ATTEMPTS = 4;
const DART_DOCUMENT_BACKOFF_MS = 1_000;
const PRIMARY_MARKET_STOCK_LIST_PAGE_SIZE = 100;
const PRIMARY_MARKET_STOCK_LIST_CONCURRENCY = 6;
const PRIMARY_MARKET_STOCK_LIST_CACHE_MS = 6 * 60 * 60 * 1_000;
type DartCompanyStockCodeEntry = { corpName: string; stockCode: string };
type NaverPrimaryMarket = "KOSPI" | "KOSDAQ";
type NaverMarketStockListResponse = {
  page: number;
  pageSize: number;
  totalCount: number;
  stocks: Array<{ itemCode: string }>;
};
type DartCompanyIdentity = {
  representative: string | null;
  largestShareholder: string | null;
  corporateRegistrationNumber: string | null;
};
let corpCodeDirectoryCache: { expiresAt: number; entries: DartCorpCodeEntry[] } | null = null;
let corpCodeDirectoryRequest: {
  timeoutMs: number;
  promise: Promise<DartCorpCodeEntry[]>;
} | null = null;
let primaryMarketStockCodesCache: { expiresAt: number; codes: Set<string> } | null = null;
let primaryMarketStockCodesRequest: Promise<Set<string>> | null = null;
const companyIdentityCache = new Map<string, Promise<DartCompanyIdentity | null>>();
let corpCodeDirectoryIndex: Map<string, DartCorpCodeEntry> | null = null;

function requireKey(): string {
  const key = process.env.DART_API_KEY;
  if (!key) throw new DartApiError("DART_API_KEY is not configured", "auth_error", "missing_key");
  return key;
}

/**
 * fetch 실패는 `fetch failed` 한 마디만 남기고 끝난다. 실제 원인(ECONNRESET·ENOTFOUND·UND_ERR_SOCKET)은
 * error.cause 안에 있어서 그대로 버리면 나중에 이벤트 사유만 보고는 진단할 수 없다.
 */
function describeNetworkCause(error: unknown): string {
  const cause = error instanceof Error ? (error as { cause?: unknown }).cause : null;
  if (!cause) return "";
  const code = typeof cause === "object" && cause ? (cause as { code?: unknown }).code : null;
  const detail = code ? String(code) : cause instanceof Error ? cause.message : "";
  return detail ? ` (${detail})` : "";
}

type DartPublicRequestInit = {
  method?: string;
  headers?: Record<string, string>;
  body?: string;
  timeoutMs?: number;
};

const DART_PUBLIC_REQUEST_TIMEOUT_MS = 30_000;
/** 응답 본문을 갖지 않는 상태코드. Response 생성자가 이 상태에 본문을 주면 예외를 던진다. */
const NULL_BODY_STATUS = new Set([101, 204, 205, 304]);

/** 중간 프록시가 압축해 보낸 본문을 풀어 준다(기본 fetch는 알아서 풀지만 직접 소켓 요청은 아니기 때문). */
function decodeContentEncoding(body: Buffer, encoding: string): Buffer {
  if (!encoding) return body;
  try {
    if (encoding.includes("gzip")) return gunzipSync(body);
    if (encoding.includes("deflate")) return inflateSync(body);
    if (encoding.includes("br")) return brotliDecompressSync(body);
  } catch {
    return body;
  }
  return body;
}

/**
 * DART 공개 뷰어(dart.fss.or.kr) 요청은 Keep-Alive 연결을 재사용하지 않고 매번 새 소켓으로 보낸다.
 *
 * 2026-11-20 재파싱 실패 32건은 전부 `fetch failed (UND_ERR_SOCKET)`였다. Node 기본 fetch(undici)는
 * 직전 응답의 연결을 풀에 담아 두고 다음 요청에 재사용하는데, 금감원 서버가 먼저 끊은 소켓에
 * 쓰다가 죽은 것이다. `agent: false`는 Node http/https에서 요청마다 임시 Agent를 만들어
 * 소켓 풀을 거치지 않게 하는 공식 수단이다(종료 시 연결도 닫힌다).
 */
export async function requestDartPublic(
  input: URL | string,
  init: DartPublicRequestInit = {},
  redirectsLeft = 3,
): Promise<Response> {
  const url = typeof input === "string" ? new URL(input) : input;
  const timeoutMs = init.timeoutMs ?? DART_PUBLIC_REQUEST_TIMEOUT_MS;
  const send = url.protocol === "http:" ? httpRequest : httpsRequest;
  const response = await new Promise<{ status: number; headers: Record<string, string>; body: Buffer }>((resolve, reject) => {
    const request = send(url, { method: init.method ?? "GET", headers: init.headers, agent: false }, (incoming) => {
      const chunks: Buffer[] = [];
      incoming.on("data", (chunk) => chunks.push(Buffer.from(chunk)));
      incoming.on("end", () => resolve({
        status: incoming.statusCode ?? 0,
        headers: {
          "content-type": String(incoming.headers["content-type"] ?? ""),
          location: String(incoming.headers.location ?? ""),
        },
        body: decodeContentEncoding(Buffer.concat(chunks), String(incoming.headers["content-encoding"] ?? "").toLowerCase()),
      }));
      incoming.on("error", reject);
    });
    request.setTimeout(timeoutMs, () => {
      request.destroy(new Error(`DART public request timed out after ${timeoutMs}ms`));
    });
    request.on("error", reject);
    if (init.body !== undefined) request.write(init.body);
    request.end();
  });
  if (response.status >= 300 && response.status < 400 && response.headers.location && redirectsLeft > 0) {
    return requestDartPublic(new URL(response.headers.location, url), init, redirectsLeft - 1);
  }
  return new Response(NULL_BODY_STATUS.has(response.status) ? null : response.body, {
    status: response.status,
    headers: { "content-type": response.headers["content-type"] },
  });
}

function isDartPublicHost(url: URL): boolean {
  return url.hostname === "dart.fss.or.kr" || url.hostname.endsWith(".dart.fss.or.kr");
}

/**
 * 테스트 전용 주입구 (2026-12-06).
 *
 * 공개 뷰어 요청은 소켓 재사용 문제 때문에 `node:http(s)`로 직접 보낸다(위 주석). 그래서
 * `globalThis.fetch` 목킹으로는 공개 뷰어 fallback 경로를 테스트할 수 없어, ZIP 실패 → viewer
 * 복구 테스트가 실제 네트워크로 나가 늘 실패했다. 이 심(seam)이 있을 때만 기본 fetch를 쓴다.
 * 운영 코드는 심을 설정하지 않으므로 동작이 바뀌지 않는다.
 */
let dartPublicFetchOverride: typeof fetch | null = null;

export function setDartPublicFetchForTests(override: typeof fetch | null): void {
  dartPublicFetchOverride = override;
}

/** 공개 뷰어 호스트만 새 소켓 경로로 보내고 나머지는 기본 fetch를 그대로 쓴다. */
export async function fetchDartPublic(
  input: URL | string,
  init: DartPublicRequestInit = {},
): Promise<Response> {
  // 병렬 재파싱에서도 DART 전체 호출 속도는 한 곳에서 제한한다.
  await acquireDartSlot();
  const url = typeof input === "string" ? new URL(input) : input;
  if (dartPublicFetchOverride) {
    return dartPublicFetchOverride(url, {
      method: init.method ?? "GET",
      headers: init.headers,
      body: init.body,
      signal: AbortSignal.timeout(init.timeoutMs ?? DART_PUBLIC_REQUEST_TIMEOUT_MS),
    });
  }
  if (!isDartPublicHost(url)) {
    return fetch(url, {
      method: init.method ?? "GET",
      headers: init.headers,
      body: init.body,
      signal: AbortSignal.timeout(init.timeoutMs ?? DART_PUBLIC_REQUEST_TIMEOUT_MS),
    });
  }
  return requestDartPublic(url, init);
}

async function fetchJsonOnce<T>(url: URL): Promise<T> {
  await acquireDartSlot();
  let response: Response;
  try {
    response = await fetch(url, {
      signal: AbortSignal.timeout(DART_REQUEST_TIMEOUT_MS),
    });
  } catch (error) {
    const timedOut = error instanceof DOMException
      ? error.name === "TimeoutError" || error.name === "AbortError"
      : error instanceof Error && error.name === "TimeoutError";
    throw new DartApiError(
      timedOut
        ? `DART request timed out after ${DART_REQUEST_TIMEOUT_MS}ms`
        : error instanceof Error
          ? `${error.message}${describeNetworkCause(error)}`
          : "DART request failed",
      "api_error",
      timedOut ? "timeout" : "network_error",
    );
  }
  if (!response.ok) {
    const kind = response.status === 401 || response.status === 403
      ? "auth_error"
      : response.status === 429
        ? "rate_limited"
        : "api_error";
    if (kind === "rate_limited") noteRateLimited();
    throw new DartApiError(`DART request failed: ${response.status}`, kind, String(response.status));
  }
  return (await response.json()) as T;
}

/**
 * 네트워크 단계 실패(순간 끊김)는 같은 요청을 한 번 더 보낸다.
 * 11-16 08:05 삼성바이오로직스 공시가 `fetch failed` 한 번으로 통째로 실패 처리된 뒤
 * 아무도 다시 시도하지 않아 '미해결 오류'로 남았다.
 */
async function fetchJson<T>(url: URL): Promise<T> {
  try {
    return await fetchJsonOnce<T>(url);
  } catch (error) {
    const retryable = error instanceof DartApiError && error.code === "network_error";
    if (!retryable) throw error;
    await new Promise((resolve) => setTimeout(resolve, 400));
    return fetchJsonOnce<T>(url);
  }
}

export function classifyReport(title: string): string {
  /**
   * 2026-12-07 P1-3 승격 — 자금조달이 아닌 서식과 "발행 실적"은 `report-taxonomy`의 서식 정본이
   * 라벨을 정한다. 종전에는 아래 `증자` 부분일치가 무상증자·권리락·거래정지를 "유상증자"로,
   * 주식분할·소각·감자를 "기타 공시"로 만들었다.
   */
  const canonicalLabel = categoryLabelOf(classifyReportForm(title));
  if (canonicalLabel) return canonicalLabel;
  if (/주주총회|임시주총|정기주총/.test(title)) return "주주총회";
  if (/소송|가처분/.test(title)) return "소송/분쟁";
  if (/단일판매|공급계약/.test(title)) return "공급계약";
  if (/합병/.test(title)) return "합병";
  if (/추가상장/.test(title)) return "추가상장";
  if (/전환청구/.test(title)) return "전환청구";
  // 가액조정 공시는 사채 종류가 제목에 그대로 나오지 않는다("교환가액의조정", "전환가액의조정").
  // 예전에는 이들이 모두 '기타 공시'로 빠져 유형별 필터에서 사라졌다(2026-11-22).
  // 상환전환우선주는 유상증자와 다른 유형이라 그 이름을 먼저 살린다.
  if (/상환전환우선주|전환우선주/.test(title)) return "상환전환우선주";
  // 전환주식의 전환가액 조정은 사채가 아니라 유상증자에서 나온 주식이다.
  if (/전환주식/.test(title)) return "유상증자";
  if (/신주인수권\s*(?:행사)?가액|신주인수권.*조정/.test(title)) return "신주인수권부사채";
  if (/교환\s*가액|교환\s*가격/.test(title)) return "교환사채";
  if (/전환\s*가액|전환\s*가격/.test(title)) return "전환사채";
  if (/신주인수권부사채|BW|신주인수권/.test(title)) return "신주인수권부사채";
  if (/전환사채|CB/.test(title)) return "전환사채";
  if (/교환사채|EB/.test(title)) return "교환사채";
  if (/유상증자|제3자배정|주주배정|일반공모|증자/.test(title)) return "유상증자";
  if (/상환전환우선주/.test(title)) return "상환전환우선주";
  if (/차입/.test(title)) return "차입금";
  if (/자금조달|채무증권|자산유동화|사채/.test(title)) return "기타 자금조달";
  return "기타 공시";
}

/**
 * D-014(E3-2) 추출 후 재분류 술어 — 세 가액 나열 제목
 * ("전환가액ㆍ신주인수권행사가액ㆍ교환가액의조정")은 `classifyReport` 키워드
 * 폴백에서 신주인수권행사가액이 먼저 걸려 BW로 확정되지만, 본문 추출
 * `exactIssuanceName`이 전환사채인 행이 83.8%였다(2026-12-13 실측 62/74).
 * 제목만으로는 종류를 알 수 없으므로 추출 근거가 한 종류로 명시될 때만
 * CB/EB로 되돌리고, 그 외(진짜 BW·종류불명·혼합·RCPS·derive 자기확인)는
 * null을 돌려 base(제목 분류)를 유지한다. 종류불명에 새 라벨은 만들지 않는다.
 */
export function reclassifyAdjustmentCategory(
  title: string,
  base: string,
  exactIssuanceName: string | null | undefined,
): string | null {
  if (!/(?:전환|행사|교환)가액\s*의?\s*조정/.test(title)) return null;
  if (base !== "신주인수권부사채") return null;
  const name = exactIssuanceName?.trim();
  // deriveIssuanceName이 category를 이름으로 복사한 자기확인은 근거가 아니다.
  if (!name || name === base) return null;
  if (/상환전환우선주|전환우선주|전환주식/.test(name)) return null;
  const compact = name.replace(/\s+/g, "");
  const kinds = new Set<string>();
  if (/전환사채/.test(compact)) kinds.add("전환사채");
  if (/신주인수권/.test(compact)) kinds.add("신주인수권");
  if (/교환사채/.test(compact)) kinds.add("교환사채");
  if (kinds.size === 1 && kinds.has("전환사채")) return "전환사채";
  if (kinds.size === 1 && kinds.has("교환사채")) return "교환사채";
  return null;
}

/**
 * 네 경로(수집 `processReport`·관리자 재분류 라우트·`regenerateStoredDisclosure`·
 * 백필) 공통 헬퍼. base는 저장 category가 아니라 제목 분류 결과여야 한다 —
 * CB로 저장된 행에 저장값을 넣으면 술어가 null을 주고 BW로 되돌아간다.
 */
export function resolveAdjustmentCategory(
  title: string,
  exactIssuanceName: string | null | undefined,
): string {
  const base = classifyReport(title);
  return reclassifyAdjustmentCategory(title, base, exactIssuanceName) ?? base;
}

function normalizedDartDate(value: string | null | undefined): string | null {
  const compact = compactDateValue(value);
  return compact ? `${compact.slice(0, 4)}-${compact.slice(4, 6)}-${compact.slice(6, 8)}` : null;
}

function normalizedDartTitle(value: string | null | undefined): string {
  return normalizeText(value ?? "").normalize("NFKC").replace(/\s+/g, "");
}

function sourceIdentifiersFromItem(
  item: DartListItem,
  reportDate: string,
  title: string,
  corpName: string,
): DartEventSourceIdentifiers {
  return {
    corpCode: item.corp_code?.trim() || null,
    stockCode: normalizeDartStockCode(item.stock_code),
    reportDate,
    receiptDate: normalizedDartDate(item.rcept_dt),
    filerName: normalizeText(item.flr_nm ?? "") || null,
    corpName,
    title,
  };
}

export function sourceIdentifiersFromReport(report: DartReport): DartEventSourceIdentifiers {
  return {
    corpCode: report.corpCode,
    stockCode: report.stockCode,
    reportDate: report.reportDate,
    receiptDate: report.receiptDate ?? null,
    filerName: report.filerName || null,
    corpName: report.corpName,
    title: report.title,
  };
}

export async function listMatchingReports(
  reportDate: string,
  keywords: string[],
  exclusions: Array<string | DartExclusionRule> = [],
  onFilter?: (event: {
    receiptNo: string | null;
    corpName: string;
    title: string;
    reason: string;
    status: "excluded" | "failed";
    sourceIdentifiers: DartEventSourceIdentifiers;
  }) => void,
  onPage?: (page: number, responseCount: number) => void | Promise<void>,
  options: {
    skipMarketFilter?: boolean;
    dateTo?: string;
    /**
     * 40개 개선안 1-2 — DB에 원공시가 이미 있는 `[기재정정]`·`[첨부정정]`·`철회`는
     * 제외 규칙에 걸려도 수집한다(원공시 수치를 상속·갱신해야 원장과 인스펙터가 맞는다).
     * 호출부가 DB를 아는 곳(service.ts)이라 판정 함수를 주입받는다.
     */
    includeExcludedCorrection?: (event: {
      title: string;
      corpName: string;
      reportDate: string;
      receiptNo: string | null;
    }) => Promise<boolean> | boolean;
  } = {},
): Promise<DartReport[]> {
  const all: DartReport[] = [];
  const seenReceiptNos = new Set<string>();
  const normalizedKeywords = keywords.map((keyword) => keyword.trim().toLowerCase()).filter(Boolean);
  // (2026-11-18) 공시 수집은 유가증권(Y)·코스닥(K)만 조회한다.
  // 예전에는 전 시장(코넥스·기타법인 포함)을 페이지마다 받아 온 뒤, 키워드에 걸린 건마다
  // 네이버 시세 API로 상장 여부를 물었다(건당 1회 외부 호출). 그 검증이 실패하면 마지막
  // 폴백이 `return true`라 코넥스·기타법인이 그대로 통과해 상세·ZIP·발송까지 처리됐다.
  // corp_cls 는 DART 가 시장 구분을 직접 내려 주는 값이라 추측이 필요 없다.
  const marketScopes: Array<"Y" | "K" | null> = options.skipMarketFilter ? [null] : ["Y", "K"];
  let maxPageScanned = 0;
  let usedUnfilteredFallback = false;
  const scanScope = async (corpCls: "Y" | "K" | null): Promise<void> => {
    for (let page = 1; page <= 100; page += 1) {
      const url = new URL(`${DART_BASE_URL}/list.json`);
      url.searchParams.set("crtfc_key", requireKey());
      url.searchParams.set("bgn_de", reportDate.replaceAll("-", ""));
      url.searchParams.set("end_de", (options.dateTo ?? reportDate).replaceAll("-", ""));
      url.searchParams.set("page_no", String(page));
      url.searchParams.set("page_count", "100");
      if (corpCls) url.searchParams.set("corp_cls", corpCls);
      let result: DartListResponse | null = null;
      let fetchError: unknown = null;
      // 1페이지 실패는 그날 수집 자체를 멈춘다(11-13 타임아웃·11-16 네트워크 오류).
      // 1페이지에만 재시도를 한 번 더 주고 대기 간격도 늘린다.
      const maxAttempts = page === 1 ? 4 : 3;
      for (let attempt = 1; attempt <= maxAttempts; attempt += 1) {
        try {
          result = await fetchJson<DartListResponse>(url);
          fetchError = null;
          break;
        } catch (error) {
          fetchError = error;
          if (attempt < maxAttempts) {
            const backoff = Math.min(4_000, attempt * 800);
            await new Promise((resolve) => setTimeout(resolve, backoff));
            continue;
          }
        }
      }
      if (!result) {
        if (fetchError instanceof DartApiError) {
          throw new DartApiError(fetchError.message, fetchError.kind, fetchError.code, page);
        }
        throw fetchError;
      }
      if (result.status !== "000") {
        // 013 = 해당 날짜에 공시 없음. 이 시장 조회만 끝내고 다음 시장을 계속 본다.
        if (result.status === "013") return;
        // 901 = 인증키 사용 불가(개인정보 보유기간 만료 등). 010·011·012와 같은 인증 오류로 묶어
        // 재시도 폴링을 멈출 수 있게 한다(2026-11-09 1,440회 반복 실패의 원인).
        const kind = result.status === "010" || result.status === "011" || result.status === "012" || result.status === "901"
          ? "auth_error"
          : result.status === "020"
            ? "rate_limited"
            : "api_error";
        throw new DartApiError(
          `DART list error ${result.status}: ${result.message ?? "unknown"}`,
          kind,
          result.status ?? null,
          page,
        );
      }
      // 상한(25페이지) 경고는 시장별 조회 페이지 기준이어야 하므로 두 시장 중 큰 쪽을 알린다.
      maxPageScanned = Math.max(maxPageScanned, page);
      await onPage?.(maxPageScanned, (result.list ?? []).length);
      for (const item of result.list ?? []) {
        // corp_cls 파라미터를 무시하는 응답이어도 코넥스·기타법인이 통과하지 않도록 한 번 더 막는다.
        // (필터 없이 받아 오는 폴백 모드에서는 기존처럼 맨 아래 시장 필터가 판단한다.)
        if (!options.skipMarketFilter && !usedUnfilteredFallback) {
          const itemCorpClass = (item.corp_cls ?? "").trim().toUpperCase();
          if (itemCorpClass && itemCorpClass !== "Y" && itemCorpClass !== "K") continue;
        }
        const title = normalizeText(item.report_nm ?? "");
        const corpName = normalizeText(item.corp_name ?? "확인 필요");
        const itemReportDate = normalizedDartDate(item.rcept_dt) ?? reportDate;
        const sourceIdentifiers = sourceIdentifiersFromItem(item, itemReportDate, title, corpName);
        // 접두어([첨부정정]·[기재정정])·전각 공백을 떼어 낸 제목으로도 판정한다.
        const isExcluded = isSystemExcludedTitle(title)
          || EXCLUDED_TITLE_PATTERNS.some((pattern) => pattern.test(title));
        const normalizedExclusions: DartExclusionRule[] = exclusions.map((value, index) =>
          typeof value === "string"
            ? { id: index + 1, value, enabled: true, reason: "사용자 제외 규칙", field: "title", matchMode: "contains" }
            : value,
        );
        const dynamicExclusion = matchingExclusionRule({
          title,
          corpName,
          stockCode: normalizeDartStockCode(item.stock_code),
          category: classifyReport(title),
          reportDate: itemReportDate,
        }, normalizedExclusions);
        if (isExcluded || dynamicExclusion) {
          // 원공시가 이미 DB에 있는 정정·철회는 제외 규칙을 우회해 수집한다(2026-12-01 1-2).
          const correctionLike = /\[?\s*(?:기재정정|첨부정정|정정)\s*\]?|철회|취소/.test(title ?? "");
          let bypass = false;
          if (correctionLike && options.includeExcludedCorrection) {
            try {
              bypass = await options.includeExcludedCorrection({
                title,
                corpName,
                reportDate: itemReportDate,
                receiptNo: item.rcept_no?.trim() || null,
              });
            } catch {
              bypass = false;
            }
          }
          if (!bypass && title && normalizedKeywords.some((keyword) => title.toLowerCase().includes(keyword))) {
            onFilter?.({
              receiptNo: item.rcept_no?.trim() || null,
              corpName,
              title,
              reason: `제외 규칙: ${dynamicExclusion?.reason ?? "고정 제목 제외"}`,
              status: "excluded",
              sourceIdentifiers,
            });
          }
          if (!bypass) continue;
        }
        if (!title) continue;
        // 수집 게이트: 서식(공시명) 분류 우선 — 키워드 부분 문자열은 미분류 제목의 보조 수단이다.
        // 자본 변동(합병·병합·소각·감자)은 자금조달 서식은 아니지만 원장 리플레이 입력이라 수집한다.
        const formGate = shouldCollectTitle(title, normalizedKeywords);
        if (!formGate.collect) continue;
        if (formGate.source === "keyword") {
          const matchedKeywords = normalizedKeywords.filter((keyword) => title.toLowerCase().includes(keyword));
          const onlyGenericWithdrawal = matchedKeywords.length > 0 && matchedKeywords.every((kw) => kw === "철회" || kw === "취소");
          if (onlyGenericWithdrawal) {
            const isFinancingRelated = /증자|사채|전환|신주|교환|차입|출자|유동화|감자|자금조달|채무증권|상환전환우선주/.test(title);
            if (!isFinancingRelated) {
              onFilter?.({
                receiptNo: item.rcept_no?.trim() || null,
                corpName,
                title,
                reason: "자금조달·사채·증자와 무관한 일반 공시 철회 건 (주주총회/소송 등)",
                status: "excluded",
                sourceIdentifiers,
              });
              continue;
            }
          }
        }
        if (!item.rcept_no?.trim()) {
          onFilter?.({
            receiptNo: null,
            corpName,
            title,
            reason: "DART 목록 응답에 접수번호가 없어 처리할 수 없습니다.",
            status: "failed",
            sourceIdentifiers,
          });
          continue;
        }
        const receiptNo = item.rcept_no.trim();
        if (seenReceiptNos.has(receiptNo)) continue;
        seenReceiptNos.add(receiptNo);
        all.push({
          receiptNo,
          corpCode: item.corp_code?.trim() || null,
          receiptDate: normalizedDartDate(item.rcept_dt),
          reportDate: itemReportDate,
          title,
          corpName,
          stockCode: normalizeDartStockCode(item.stock_code),
          filerName: normalizeText(item.flr_nm ?? ""),
          reportUrl: `${DART_VIEW_URL}${item.rcept_no}`,
          category: classifyReport(title),
        });
      }
      if ((result.total_page ?? page) <= page || (result.list ?? []).length < 100) break;
    }
  };
  const scan = async (scopes: Array<"Y" | "K" | null>): Promise<void> => {
    for (const corpCls of scopes) await scanScope(corpCls);
  };

  await scan(marketScopes);

  // 안전장치: 시장 필터를 켠 수집이 0건이면 corp_cls 값이 먹지 않는 상황(API 변경 등)일 수 있다.
  // 필터 없이 1건만 조회해 실제로 공시가 있으면 필터를 포기하고 전체를 수집한다.
  // (조용히 0건을 수집 완료로 기록하면 그날 공시가 통째로 사라진다.)
  if (!options.skipMarketFilter && all.length === 0) {
    const probeUrl = new URL(`${DART_BASE_URL}/list.json`);
    probeUrl.searchParams.set("crtfc_key", requireKey());
    probeUrl.searchParams.set("bgn_de", reportDate.replaceAll("-", ""));
    probeUrl.searchParams.set("end_de", (options.dateTo ?? reportDate).replaceAll("-", ""));
    probeUrl.searchParams.set("page_no", "1");
    probeUrl.searchParams.set("page_count", "1");
    const probe = await fetchJson<DartListResponse>(probeUrl).catch(() => null);
    if (probe && probe.status === "000" && Number(probe.total_count ?? 0) > 0) {
      console.warn(
        `[DART] 시장 필터(corp_cls=Y,K) 결과가 0건인데 같은 날짜에 공시 ${probe.total_count}건이 있습니다. `
        + "필터를 무시하고 전체 시장을 수집합니다.",
      );
      usedUnfilteredFallback = true;
      await scan([null]);
    }
  }

  if (options.skipMarketFilter) {
    return all.filter((report) => Boolean(report.stockCode));
  }
  if (!usedUnfilteredFallback) {
    /**
     * corp_cls 로 이미 유가증권·코스닥만 받았다. 종목코드가 비어 있는 응답(정정·특수 채널 접수 건)을
     * **조용히 버리지 않는다** — 2026-12-03 D9: 농심홀딩스 20261203800152(주요사항보고서·자기주식
     * 처분결정)가 DART 웹에는 있는데 DB·이벤트 0건이었다. 시장 필터를 통과한 공시를 종목코드
     * 하나로 떨어뜨리면 어디에서 빠졌는지 로그조차 남지 않는다.
     */
    const missingStockCode = all.filter((report) => !report.stockCode);
    if (missingStockCode.length > 0) {
      console.warn(
        `[DART] 시장 필터를 통과했지만 목록 응답에 종목코드가 없는 공시 ${missingStockCode.length}건을 수집합니다: `
        + missingStockCode.map((report) => `${report.receiptNo}(${report.corpName})`).join(", "),
      );
    }
    return all;
  }
  const listedReports: DartReport[] = [];
  for (const report of all) {
    if (report.stockCode && await isKospiOrKosdaq(report.stockCode)) {
      listedReports.push(report);
    } else {
      onFilter?.({
        receiptNo: report.receiptNo,
        corpName: report.corpName,
        title: report.title,
        reason: "market filter: KOSPI/KOSDAQ only",
        status: "excluded",
        sourceIdentifiers: sourceIdentifiersFromReport(report),
      });
    }
  }
  return listedReports;
}

/**
 * 한 날짜의 DART 공시 접수번호 전수(시장 필터 없음).
 *
 * 야간 '원문 소멸' 대조에만 쓴다 — 키워드 필터·상세 호출·발송이 없어 API 호출은 날짜당 1~2회다.
 * 결과는 접수번호 집합이며, `013`(그날 공시 없음)이면 빈 집합을 돌려준다.
 */
/**
 * R7b — 한 회사의 공시 목록을 기간으로 읽는다(발행 공시 백필용).
 *
 * 키워드 수집은 날짜 전수 페이지를 훑지만, 원장에 빠진 발행 공시를 찾을 때는 회사·기간으로
 * 좁히면 몇 페이지면 끝난다(DART 호출을 최소로 유지).
 */
export async function fetchDartFilingsForCorp(
  corpCode: string,
  bgnDe: string,
  endDe: string,
): Promise<Array<{
  receiptNo: string;
  reportDate: string;
  title: string;
  corpName: string;
  stockCode: string | null;
  corpCode: string;
}>> {
  const found: Array<{
    receiptNo: string;
    reportDate: string;
    title: string;
    corpName: string;
    stockCode: string | null;
    corpCode: string;
  }> = [];
  const seen = new Set<string>();
  for (let page = 1; page <= 30; page += 1) {
    const url = new URL(`${DART_BASE_URL}/list.json`);
    url.searchParams.set("crtfc_key", requireKey());
    url.searchParams.set("corp_code", corpCode);
    url.searchParams.set("bgn_de", bgnDe.replaceAll("-", ""));
    url.searchParams.set("end_de", endDe.replaceAll("-", ""));
    url.searchParams.set("page_no", String(page));
    url.searchParams.set("page_count", "100");
    const result = await fetchJson<DartListResponse>(url);
    if (result.status === "013") break;
    if (result.status !== "000") {
      throw new DartApiError(
        `DART list error ${result.status}: ${result.message ?? "unknown"}`,
        result.status === "020" ? "rate_limited" : "api_error",
        result.status ?? null,
        page,
      );
    }
    const items = result.list ?? [];
    for (const item of items) {
      const receiptNo = item.rcept_no?.trim();
      const reportDate = normalizedDartDate(item.rcept_dt);
      if (!receiptNo || !reportDate || seen.has(receiptNo)) continue;
      seen.add(receiptNo);
      found.push({
        receiptNo,
        reportDate,
        title: normalizeText(item.report_nm ?? "").replace(/\s+/g, " ").trim(),
        corpName: normalizeText(item.corp_name ?? "").trim(),
        stockCode: normalizeDartStockCode(item.stock_code),
        corpCode,
      });
    }
    const total = Number(result.total_count ?? 0);
    if (items.length === 0 || found.length >= total) break;
  }
  return found;
}

export async function fetchDartReceiptNumbersForDate(date: string): Promise<Set<string>> {
  const compact = date.replaceAll("-", "");
  const receipts = new Set<string>();
  for (let page = 1; page <= 25; page += 1) {
    const url = new URL(`${DART_BASE_URL}/list.json`);
    url.searchParams.set("crtfc_key", requireKey());
    url.searchParams.set("bgn_de", compact);
    url.searchParams.set("end_de", compact);
    url.searchParams.set("page_no", String(page));
    url.searchParams.set("page_count", "100");
    const result = await fetchJson<DartListResponse>(url);
    if (result.status === "013") return receipts;
    if (result.status !== "000") {
      throw new DartApiError(
        `DART list error ${result.status}: ${result.message ?? "unknown"}`,
        "api_error",
        result.status ?? null,
        page,
      );
    }
    const items = result.list ?? [];
    for (const item of items) {
      if (item.rcept_no) receipts.add(item.rcept_no);
    }
    const total = Number(result.total_count ?? 0);
    if (items.length === 0 || receipts.size >= total) break;
  }
  return receipts;
}

/**
 * 한 날짜의 DART 목록 **원응답** — 시장 필터 없이 전 페이지를 모은다 (2026-12-03 D9).
 *
 * 왜 필요한가 —
 *   수집은 `corp_cls=Y,K`로 두 번 훑고 마지막에 `stock_code`가 빈 행을 **조용히** 버린다.
 *   그래서 "DART 웹에는 있는데 우리 DB에는 없는" 공시가 생겨도 어디에서 빠졌는지 알 수 없었다
 *   (농심홀딩스 20261203800152: DART 문서는 실재, 폴러 게이트 0건).
 *   이 함수는 필터·게이트를 적용하지 않은 목록과 페이지별 응답 상태를 그대로 돌려주어,
 *   운영 화면이 접수번호 단위로 DB와 대조할 수 있게 한다. 발송·수집 부수효과는 없다.
 */
export type DartListSnapshotScope = "all" | "Y" | "K";
export type DartListSnapshot = {
  date: string;
  scopes: Array<{
    scope: DartListSnapshotScope;
    status: string;
    message: string | null;
    totalCount: number;
    totalPage: number;
    pagesFetched: number;
    items: DartListItem[];
  }>;
};

export async function fetchDartListSnapshot(
  date: string,
  scopes: DartListSnapshotScope[] = ["all", "Y", "K"],
): Promise<DartListSnapshot> {
  const compact = date.replaceAll("-", "");
  const result: DartListSnapshot = { date: compact, scopes: [] };
  for (const scope of scopes) {
    const items: DartListItem[] = [];
    let status = "000";
    let message: string | null = null;
    let totalCount = 0;
    let totalPage = 1;
    let pagesFetched = 0;
    const seen = new Set<string>();
    for (let page = 1; page <= 30; page += 1) {
      const url = new URL(`${DART_BASE_URL}/list.json`);
      url.searchParams.set("crtfc_key", requireKey());
      url.searchParams.set("bgn_de", compact);
      url.searchParams.set("end_de", compact);
      url.searchParams.set("page_no", String(page));
      url.searchParams.set("page_count", "100");
      if (scope !== "all") url.searchParams.set("corp_cls", scope);
      const pageResult = await fetchJson<DartListResponse>(url);
      pagesFetched += 1;
      status = pageResult.status ?? status;
      message = pageResult.message ?? message;
      totalCount = Number(pageResult.total_count ?? totalCount);
      totalPage = Number(pageResult.total_page ?? totalPage);
      if (pageResult.status === "013") break;
      if (pageResult.status !== "000") break;
      const list = pageResult.list ?? [];
      for (const item of list) {
        const receiptNo = item.rcept_no?.trim();
        if (!receiptNo || seen.has(receiptNo)) continue;
        seen.add(receiptNo);
        items.push(item);
      }
      if (list.length === 0 || page >= totalPage) break;
    }
    result.scopes.push({ scope, status, message, totalCount, totalPage, pagesFetched, items });
  }
  return result;
}

export function dartOfficerReportDetailType(title: string): "D001" | "D002" | null {
  const compactTitle = normalizedDartTitle(title);
  if (/거래계획/.test(compactTitle)) return null;
  if (/주식등의대량보유상황보고서/.test(compactTitle)) return "D001";
  if (/임원.*주요주주.*특정증권등소유상황보고서/.test(compactTitle)) return "D002";
  return null;
}

export function isDartOfficerReportCandidate(title: string, requestedDetailType: string | null = null): boolean {
  const compactTitle = normalizedDartTitle(title);
  if (/거래계획/.test(compactTitle)) return false;
  const actualOwnership = dartOfficerReportDetailType(title) !== null;
  if (requestedDetailType === "D001" || requestedDetailType === "D002") return actualOwnership;
  return actualOwnership
    || /(사업보고서|반기보고서|분기보고서|임원선임|임원변경|이사선임|이사변경|사외이사|감사선임|감사변경)/.test(compactTitle);
}

export async function fetchDartOfficerReports(
  stockCode: string,
  dateFrom: string,
  dateTo: string,
  corpName?: string,
  knownCorpCode?: string | null,
  options: { ownershipOnly?: boolean } = {},
): Promise<{ reports: DartReport[]; truncated: boolean }> {
  const resolvedKnownCorpCode = knownCorpCode?.trim() || null;
  if (resolvedKnownCorpCode && !/^\d{8}$/.test(resolvedKnownCorpCode)) {
    throw new Error("저장된 DART 회사코드 형식이 올바르지 않습니다.");
  }
  const company = resolvedKnownCorpCode
    ? { corpCode: resolvedKnownCorpCode, corpName: corpName?.trim() || stockCode, stockCode }
    : resolveDartOfficerCompany(stockCode, corpName, await fetchDartCorpCodeDirectory());
  const startDate = compactDateValue(dateFrom);
  const endDate = compactDateValue(dateTo);
  if (!startDate || !endDate || startDate > endDate) {
    throw new Error("임원 공시 조회 기간이 올바르지 않습니다.");
  }

  const reports: DartReport[] = [];
  const seenReceiptNos = new Set<string>();
  let truncated = false;
  const reportQueries: Array<{ pblntfTy: string | null; detailType: string | null }> = [
    { pblntfTy: "D", detailType: "D001" },
    { pblntfTy: "D", detailType: "D002" },
    // 리더보드 실현손익 확인은 지분공시(D)만 필요하다 — 전체 공시를 훑으면 OpenDART 한도만 쓴다.
    ...(options.ownershipOnly ? [] : [{ pblntfTy: null, detailType: null }]),
  ];
  for (const reportQuery of reportQueries) {
    for (let page = 1; page <= 100; page += 1) {
      const url = new URL(`${DART_BASE_URL}/list.json`);
      url.searchParams.set("crtfc_key", requireKey());
      url.searchParams.set("corp_code", company.corpCode);
      url.searchParams.set("bgn_de", startDate);
      url.searchParams.set("end_de", endDate);
      if (reportQuery.pblntfTy) url.searchParams.set("pblntf_ty", reportQuery.pblntfTy);
      if (reportQuery.detailType) url.searchParams.set("pblntf_detail_ty", reportQuery.detailType);
      url.searchParams.set("page_no", String(page));
      url.searchParams.set("page_count", "100");
      const result = await fetchJson<DartListResponse>(url);
      if (result.status === "013") break;
      if (result.status !== "000") {
        // 901 = 인증키 사용 불가(개인정보 보유기간 만료 등). 010·011·012와 같은 인증 오류로 묶어
        // 재시도 폴링을 멈출 수 있게 한다(2026-11-09 1,440회 반복 실패의 원인).
        const kind = result.status === "010" || result.status === "011" || result.status === "012" || result.status === "901"
          ? "auth_error"
          : result.status === "020"
            ? "rate_limited"
            : "api_error";
        throw new DartApiError(
          `DART 임원 공시 목록 조회 실패 ${result.status}: ${result.message ?? "unknown"}`,
          kind,
          result.status ?? null,
          page,
        );
      }
      for (const item of result.list ?? []) {
        const title = normalizeText(item.report_nm ?? "");
        // DART can return D003/D005 filings even with pblntf_detail_ty=D001.
        // Never treat a query filter as proof of an actual ownership report.
        if (!isDartOfficerReportCandidate(title, reportQuery.detailType)) continue;
        const receiptNo = item.rcept_no?.trim();
        if (!receiptNo || seenReceiptNos.has(receiptNo)) continue;
        seenReceiptNos.add(receiptNo);
        reports.push({
          receiptNo,
          corpCode: item.corp_code?.trim() || company.corpCode,
          receiptDate: normalizedDartDate(item.rcept_dt),
          reportDate: normalizedDartDate(item.rcept_dt) ?? dateTo,
          title,
          corpName: normalizeText(item.corp_name ?? company.corpName),
          stockCode: normalizeDartStockCode(item.stock_code) ?? normalizeDartStockCode(stockCode),
          filerName: normalizeText(item.flr_nm ?? ""),
          reportUrl: `${DART_VIEW_URL}${receiptNo}`,
          category: classifyReport(title),
          detailType: dartOfficerReportDetailType(title),
        });
      }
      if ((result.total_page ?? page) <= page || (result.list ?? []).length < 100) break;
      if (page === 100) truncated = true;
    }
  }
  return {
    reports: reports
      .sort((left, right) => right.reportDate.localeCompare(left.reportDate) || left.receiptNo.localeCompare(right.receiptNo)),
    truncated,
  };
}

export type DartCompanyFilingSummary = { receiptNo: string; reportDate: string; title: string };

/**
 * 한 법인의 공시 목록을 **오래된 순**으로 돌려준다 (2026-11-28).
 *
 * 사명 이력 수집은 `list.json`의 `corp_name`을 쓰지 않는다 — DART가 과거 공시에도 현재 사명을
 * 내려 주기 때문이다(2005·2015년 HLB 실측). 대신 이 목록에서 가장 이른 공시 1건의 **원문 제목**을
 * 읽어 그 시점 사명을 얻는다. 그래서 첫 페이지(가장 이른 100건)만 필요하다.
 *
 * @throws DartApiError 인증·한도(020)·기간 오류 — 호출한 쪽이 한도면 중단한다.
 */
export async function listDartCompanyFilingsAscending(
  corpCode: string,
  dateFrom: string,
  dateTo: string,
  pageCount = 100,
): Promise<DartCompanyFilingSummary[]> {
  if (!/^\d{8}$/.test(corpCode)) throw new Error("DART 회사코드 형식이 올바르지 않습니다.");
  const startDate = compactDateValue(dateFrom);
  const endDate = compactDateValue(dateTo);
  if (!startDate || !endDate || startDate > endDate) {
    throw new Error("사명 이력 조회 기간이 올바르지 않습니다.");
  }
  const url = new URL(`${DART_BASE_URL}/list.json`);
  url.searchParams.set("crtfc_key", requireKey());
  url.searchParams.set("corp_code", corpCode);
  url.searchParams.set("bgn_de", startDate);
  url.searchParams.set("end_de", endDate);
  url.searchParams.set("page_no", "1");
  url.searchParams.set("page_count", String(Math.max(1, Math.min(100, pageCount))));
  url.searchParams.set("sort", "date");
  url.searchParams.set("sort_mth", "asc");
  const result = await fetchJson<DartListResponse>(url);
  if (result.status === "013") return []; // 조회 결과 없음
  if (result.status !== "000") {
    const kind = result.status === "010" || result.status === "011" || result.status === "012" || result.status === "901"
      ? "auth_error"
      : result.status === "020"
        ? "rate_limited"
        : "api_error";
    throw new DartApiError(
      `DART 공시 목록 조회 실패 ${result.status}: ${result.message ?? "unknown"}`,
      kind,
      result.status ?? null,
      1,
    );
  }
  const filings: DartCompanyFilingSummary[] = [];
  for (const item of result.list ?? []) {
    const receiptNo = item.rcept_no?.trim();
    const reportDate = normalizedDartDate(item.rcept_dt);
    if (!receiptNo || !reportDate) continue;
    filings.push({ receiptNo, reportDate, title: normalizeText(item.report_nm ?? "") });
  }
  return filings.sort((left, right) => left.reportDate.localeCompare(right.reportDate) || left.receiptNo.localeCompare(right.receiptNo));
}

export async function fetchDartPeriodicReports(
  corpCode: string,
  dateFrom: string,
  dateTo: string,
): Promise<DartReport[]> {  if (!/^\d{8}$/.test(corpCode)) throw new Error("DART 회사코드 형식이 올바르지 않습니다.");
  const startDate = compactDateValue(dateFrom);
  const endDate = compactDateValue(dateTo);
  if (!startDate || !endDate || startDate > endDate) {
    throw new Error("정기보고서 조회 기간이 올바르지 않습니다.");
  }
  const reports: DartReport[] = [];
  const seenReceiptNos = new Set<string>();
  for (let page = 1; page <= 100; page += 1) {
    const url = new URL(`${DART_BASE_URL}/list.json`);
    url.searchParams.set("crtfc_key", requireKey());
    url.searchParams.set("corp_code", corpCode);
    url.searchParams.set("pblntf_ty", "A");
    url.searchParams.set("bgn_de", startDate);
    url.searchParams.set("end_de", endDate);
    url.searchParams.set("page_no", String(page));
    url.searchParams.set("page_count", "100");
    const result = await fetchJson<DartListResponse>(url);
    if (result.status === "013") break;
    if (result.status !== "000") {
      const kind = result.status === "010" || result.status === "011" || result.status === "012" || result.status === "901"
        ? "auth_error"
        : result.status === "020"
          ? "rate_limited"
          : "api_error";
      throw new DartApiError(
        `DART 정기보고서 목록 조회 실패 ${result.status}: ${result.message ?? "unknown"}`,
        kind,
        result.status ?? null,
        page,
      );
    }
    for (const item of result.list ?? []) {
      const title = normalizeText(item.report_nm ?? "");
      const receiptNo = item.rcept_no?.trim();
      const reportDate = normalizedDartDate(item.rcept_dt);
      if (!receiptNo || !reportDate || seenReceiptNos.has(receiptNo)) continue;
      if (!/(?:사업|반기|분기)보고서/u.test(title) || /제출기한연장|연장신고서/u.test(title)) continue;
      seenReceiptNos.add(receiptNo);
      reports.push({
        receiptNo,
        corpCode,
        receiptDate: normalizedDartDate(item.rcept_dt),
        reportDate,
        title,
        corpName: normalizeText(item.corp_name ?? ""),
         stockCode: normalizeDartStockCode(item.stock_code),
        filerName: normalizeText(item.flr_nm ?? ""),
        reportUrl: `${DART_VIEW_URL}${receiptNo}`,
        category: "정기보고서",
      });
    }
    if ((result.total_page ?? page) <= page || (result.list ?? []).length < 100) break;
  }
  return reports.sort((left, right) =>
    right.reportDate.localeCompare(left.reportDate) || right.receiptNo.localeCompare(left.receiptNo));
}

export async function findReportBySource(
  source: DartEventSourceIdentifiers,
): Promise<DartReport | null> {
  const compactDate = compactDateValue(source.reportDate);
  const title = normalizeText(source.title ?? "");
  const normalizedTitle = normalizedDartTitle(source.title);
  const receiptDate = normalizedDartDate(source.receiptDate);
  if (!compactDate || !title || !normalizedTitle) return null;
  const matches: DartReport[] = [];
  for (let page = 1; page <= 100; page += 1) {
    const url = new URL(`${DART_BASE_URL}/list.json`);
    url.searchParams.set("crtfc_key", requireKey());
    if (source.corpCode) url.searchParams.set("corp_code", source.corpCode);
    url.searchParams.set("bgn_de", compactDate);
    url.searchParams.set("end_de", compactDate);
    url.searchParams.set("page_no", String(page));
    url.searchParams.set("page_count", "100");
    const result = await fetchJson<DartListResponse>(url);
    if (result.status !== "000") {
      if (result.status === "013") break;
      throw new Error(`DART list error ${result.status}: ${result.message ?? "unknown"}`);
    }
    for (const item of result.list ?? []) {
      const receiptNo = item.rcept_no?.trim();
      if (!receiptNo || normalizedDartTitle(item.report_nm) !== normalizedTitle) continue;
      if (
        source.corpName
        && source.corpName !== "확인 필요"
        && normalizeText(item.corp_name ?? "") !== normalizeText(source.corpName)
      ) continue;
      const sourceStockCode = normalizeDartStockCode(source.stockCode);
      if (sourceStockCode && normalizeDartStockCode(item.stock_code) !== sourceStockCode) continue;
      if (source.corpCode && item.corp_code?.trim() !== source.corpCode) continue;
      if (receiptDate && normalizedDartDate(item.rcept_dt) !== receiptDate) continue;
      const corpName = normalizeText(item.corp_name ?? source.corpName ?? "확인 필요");
      matches.push({
        receiptNo,
        corpCode: item.corp_code?.trim() || source.corpCode || null,
        receiptDate: normalizedDartDate(item.rcept_dt) ?? source.receiptDate,
        reportDate: source.reportDate ?? normalizedDartDate(item.rcept_dt) ?? "",
        title,
        corpName,
        stockCode: normalizeDartStockCode(item.stock_code) ?? normalizeDartStockCode(source.stockCode),
        filerName: normalizeText(item.flr_nm ?? source.filerName ?? ""),
        reportUrl: `${DART_VIEW_URL}${receiptNo}`,
        category: classifyReport(title),
      });
    }
    if ((result.total_page ?? page) <= page || (result.list ?? []).length < 100) break;
  }
  if (matches.length > 1) {
    throw new Error("DART 목록에서 원천 식별정보와 일치하는 공시가 여러 건이라 재처리할 수 없습니다.");
  }
  return matches.length === 1 ? matches[0] : null;
}

/**
 * Returns DART companies that currently have a stock code. This is used only
 * for entity classification; the issuer rows alone cannot identify a listed
 * company that appears as an investor in another issuer's disclosure.
 */
async function fetchDartCorpCodeDirectory(
  timeoutMs = DEFAULT_DART_CORP_CODE_DIRECTORY_TIMEOUT_MS,
): Promise<DartCorpCodeEntry[]> {
  const now = Date.now();
  if (corpCodeDirectoryCache && corpCodeDirectoryCache.expiresAt > now) {
    return corpCodeDirectoryCache.entries;
  }
  if (process.env.NODE_ENV === "test") return [];
  if (!process.env.DART_API_KEY) {
    throw new Error("DART_API_KEY가 설정되지 않아 DART 회사코드 목록을 조회할 수 없습니다.");
  }
  if (corpCodeDirectoryRequest && corpCodeDirectoryRequest.timeoutMs >= timeoutMs) {
    return corpCodeDirectoryRequest.promise;
  }

  let request: Promise<DartCorpCodeEntry[]> = Promise.resolve([]);
  request = (async () => {
    try {
      const url = new URL(`${DART_BASE_URL}/corpCode.xml`);
      url.searchParams.set("crtfc_key", requireKey());
      const response = await fetch(url, { signal: AbortSignal.timeout(timeoutMs) });
      if (!response.ok) {
        throw new Error(`DART 회사코드 목록 요청이 HTTP ${response.status} 응답으로 실패했습니다.`);
      }
      const xml = readZipText(Buffer.from(await response.arrayBuffer()));
      const unique = parseDartCorpCodeDirectoryXml(xml);
      if (unique.length === 0) {
        throw new Error("DART 회사코드 목록에서 유효한 회사 항목을 찾지 못했습니다.");
      }
      corpCodeDirectoryIndex = new Map(
        unique.map((entry) => [dartCompanyLookupKey(entry.corpName), entry]),
      );
      corpCodeDirectoryCache = { expiresAt: Date.now() + 6 * 60 * 60 * 1_000, entries: unique };
      return unique;
    } catch (error) {
      corpCodeDirectoryCache = null;
      corpCodeDirectoryIndex = null;
      if (
        error instanceof Error
        && (error.name === "TimeoutError" || error.name === "AbortError" || /timed out|timeout/i.test(error.message))
      ) {
        throw new Error(`DART 회사코드 목록 조회가 ${timeoutMs / 1_000}초 안에 완료되지 않았습니다.`);
      }
      if (error instanceof Error) throw error;
      throw new Error("DART 회사코드 목록을 가져오거나 해석하지 못했습니다.");
    } finally {
      if (corpCodeDirectoryRequest?.promise === request) corpCodeDirectoryRequest = null;
    }
  })();
  corpCodeDirectoryRequest = { timeoutMs, promise: request };
  return request;
}

export async function fetchDartCorpCodeDirectoryEntries(
  options: { timeoutMs?: number } = {},
): Promise<DartCorpCodeEntry[]> {
  return fetchDartCorpCodeDirectory(options.timeoutMs);
}

async function fetchNaverPrimaryMarketStockPage(
  market: NaverPrimaryMarket,
  page: number,
): Promise<NaverMarketStockListResponse> {
  const url = new URL(`https://m.stock.naver.com/api/stocks/marketValue/${market}`);
  url.searchParams.set("page", String(page));
  url.searchParams.set("pageSize", String(PRIMARY_MARKET_STOCK_LIST_PAGE_SIZE));
  const response = await fetch(url, {
    signal: AbortSignal.timeout(DART_REQUEST_TIMEOUT_MS),
  });
  if (!response.ok) {
    throw new Error(`Naver ${market} stock list request failed: ${response.status}`);
  }
  const data = await response.json() as {
    page?: unknown;
    pageSize?: unknown;
    totalCount?: unknown;
    stocks?: Array<{ itemCode?: unknown }>;
  };
  if (
    data.page !== page
    || data.pageSize !== PRIMARY_MARKET_STOCK_LIST_PAGE_SIZE
    || typeof data.totalCount !== "number"
    || !Number.isInteger(data.totalCount)
    || data.totalCount < 1
    || !Array.isArray(data.stocks)
  ) {
    throw new Error(`Naver ${market} stock list response was invalid (page ${page})`);
  }
  const stocks = data.stocks.map((stock) => {
    const itemCode = typeof stock?.itemCode === "string" ? stock.itemCode.trim() : "";
    if (!itemCode) {
      throw new Error(`Naver ${market} stock list contained an invalid code (page ${page})`);
    }
    return { itemCode };
  });
  return {
    page,
    pageSize: PRIMARY_MARKET_STOCK_LIST_PAGE_SIZE,
    totalCount: data.totalCount,
    stocks,
  };
}

async function mapWithConcurrency<T, R>(
  values: T[],
  concurrency: number,
  callback: (value: T) => Promise<R>,
): Promise<R[]> {
  const results = new Array<R>(values.length);
  let nextIndex = 0;
  await Promise.all(Array.from({ length: Math.min(concurrency, values.length) }, async () => {
    while (nextIndex < values.length) {
      const index = nextIndex;
      nextIndex += 1;
      results[index] = await callback(values[index]);
    }
  }));
  return results;
}

async function fetchPrimaryMarketStockCodes(market: NaverPrimaryMarket): Promise<Set<string>> {
  const firstPage = await fetchNaverPrimaryMarketStockPage(market, 1);
  const pageCount = Math.ceil(firstPage.totalCount / PRIMARY_MARKET_STOCK_LIST_PAGE_SIZE);
  const remainingPages = Array.from({ length: pageCount - 1 }, (_, index) => index + 2);
  const pages = [
    firstPage,
    ...await mapWithConcurrency(
      remainingPages,
      PRIMARY_MARKET_STOCK_LIST_CONCURRENCY,
      (page) => fetchNaverPrimaryMarketStockPage(market, page),
    ),
  ];
  const itemCodes = new Set<string>();
  let receivedCount = 0;
  for (const page of pages) {
    const expectedCount = Math.min(
      PRIMARY_MARKET_STOCK_LIST_PAGE_SIZE,
      firstPage.totalCount - ((page.page - 1) * PRIMARY_MARKET_STOCK_LIST_PAGE_SIZE),
    );
    if (
      page.totalCount !== firstPage.totalCount
      || page.pageSize !== PRIMARY_MARKET_STOCK_LIST_PAGE_SIZE
      || page.stocks.length !== expectedCount
    ) {
      throw new Error(`Naver ${market} stock list changed while loading page ${page.page}`);
    }
    receivedCount += page.stocks.length;
    for (const stock of page.stocks) itemCodes.add(stock.itemCode);
  }
  if (receivedCount !== firstPage.totalCount || itemCodes.size !== firstPage.totalCount) {
    throw new Error(`Naver ${market} stock list was incomplete`);
  }
  return itemCodes;
}

export async function fetchKospiKosdaqStockCodes(): Promise<Set<string>> {
  if (primaryMarketStockCodesCache && primaryMarketStockCodesCache.expiresAt > Date.now()) {
    return primaryMarketStockCodesCache.codes;
  }
  if (!primaryMarketStockCodesRequest) {
    primaryMarketStockCodesRequest = (async () => {
      try {
        const [kospiCodes, kosdaqCodes] = await Promise.all([
          fetchPrimaryMarketStockCodes("KOSPI"),
          fetchPrimaryMarketStockCodes("KOSDAQ"),
        ]);
        const codes = new Set([...kospiCodes, ...kosdaqCodes]);
        if (codes.size === 0 && primaryMarketStockCodesCache?.codes?.size) {
          return primaryMarketStockCodesCache.codes;
        }
        if (codes.size > 0) {
          primaryMarketStockCodesCache = {
            expiresAt: Date.now() + PRIMARY_MARKET_STOCK_LIST_CACHE_MS,
            codes,
          };
        }
        return codes;
      } catch (error) {
        // P0-1: DART 목록 API 가 한도를 넘거나 잠시 끊기면 예전에는 그 예외가 세력지도
        // 후보 스냅샷 계산 전체를 500으로 만들었다(2026-11-24 6/6 실패). 만료된 캐시라도
        // 있으면 그것으로 계속 계산하고, 한 번도 받은 적이 없을 때만 올린다.
        if (primaryMarketStockCodesCache?.codes?.size) {
          console.warn("[DART] KOSPI/KOSDAQ 종목 목록 갱신 실패 — 이전 목록으로 계속합니다.", error);
          return primaryMarketStockCodesCache.codes;
        }
        throw error;
      }
    })();
  }
  const request = primaryMarketStockCodesRequest;
  try {
    return await request;
  } finally {
    if (primaryMarketStockCodesRequest === request) primaryMarketStockCodesRequest = null;
  }
}

export async function fetchDartCompanyStockCodeEntries(): Promise<DartCompanyStockCodeEntry[]> {
  const entries = await fetchDartCorpCodeDirectory();
  return entries
    .filter((entry): entry is DartCorpCodeEntry & { stockCode: string } => Boolean(entry.stockCode))
    .map(({ corpName, stockCode }) => ({ corpName, stockCode }));
}

export async function fetchDartListedCompanyNames(): Promise<string[]> {
  return (await fetchDartListedCompanies()).map((company) => company.corpName);
}

export async function fetchDartListedCompanies(): Promise<DartCompanyStockCodeEntry[]> {
  const [entries, primaryMarketStockCodes] = await Promise.all([
    fetchDartCompanyStockCodeEntries(),
    fetchKospiKosdaqStockCodes(),
  ]);
  return entries.filter((entry) => primaryMarketStockCodes.has(entry.stockCode));
}

function dartNumber(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (typeof value !== "string") return null;
  const parsed = Number(value.replace(/[^\d.-]/g, ""));
  return Number.isFinite(parsed) ? parsed : null;
}

/**
 * Resolve identity fields for a legal entity from DART's company and largest
 * shareholder APIs. This supplements fields that funding-decision documents
 * often omit, while the original disclosure remains the primary evidence.
 */
const LATIN_COMPANY_NAME_READINGS: Record<string, string> = {
  NH: "엔에이치",
  IBK: "아이비케이",
  KTB: "케이티비",
  BNK: "비엔케이",
  SBI: "에스비아이",
  KB: "케이비",
  GS: "지에스",
  SK: "에스케이",
  CJ: "씨제이",
  LS: "엘에스",
  KG: "케이지",
  JB: "제이비",
  DB: "디비",
  DS: "디에스",
  OK: "오케이",
  HI: "에이치아이",
};

function dartCompanyNameVariants(key: string): string[] {
  const variants = [key];
  const leading = key.match(/^[A-Za-z]+/)?.[0];
  if (!leading) return variants;
  const reading = LATIN_COMPANY_NAME_READINGS[leading.toUpperCase()];
  if (reading) variants.push(`${reading}${key.slice(leading.length)}`);
  return variants;
}

export async function fetchDartCompanyIdentity(name: string): Promise<DartCompanyIdentity | null> {
  const key = dartCompanyLookupKey(name);
  if (!key) return null;
  const cached = companyIdentityCache.get(key);
  if (cached) return cached;
  const request = (async (): Promise<DartCompanyIdentity | null> => {
    try {
      const directory = await fetchDartCorpCodeDirectory();
      const index = corpCodeDirectoryIndex
        ?? new Map(directory.map((candidate) => [dartCompanyLookupKey(candidate.corpName), candidate]));
      let entry = index.get(key);
      if (!entry) {
        for (const variant of dartCompanyNameVariants(key)) {
          entry = index.get(variant);
          if (entry) break;
        }
      }
      if (!entry) return null;
      const companyUrl = new URL(`${DART_BASE_URL}/company.json`);
      companyUrl.searchParams.set("crtfc_key", requireKey());
      companyUrl.searchParams.set("corp_code", entry.corpCode);
      const majorStockUrl = new URL(`${DART_BASE_URL}/majorstock.json`);
      majorStockUrl.searchParams.set("crtfc_key", requireKey());
      majorStockUrl.searchParams.set("corp_code", entry.corpCode);
      const [company, majorStock] = await Promise.all([
        fetchJson<{
          status?: string;
          ceo_nm?: string;
          jurir_no?: string;
        }>(companyUrl),
        fetchJson<{
          status?: string;
          list?: Array<Record<string, unknown>>;
        }>(majorStockUrl),
      ]);
      const major = (majorStock.list ?? [])
        .map((item) => ({
          name: typeof item.repror === "string" ? item.repror.trim() : "",
          ratio: dartNumber(item.stkq_ratio ?? item.stkrt),
        }))
        .filter((item) => item.name && item.ratio !== null)
        .sort((a, b) => (b.ratio ?? 0) - (a.ratio ?? 0))[0];
      return {
        representative: company.ceo_nm?.trim() || null,
        largestShareholder: major
          ? `${major.name} · 지분율 ${major.ratio}%`
          : null,
        corporateRegistrationNumber: company.jurir_no?.trim() || null,
      };
    } catch {
      return null;
    }
  })();
  const resolved = await request;
  if (resolved) {
    companyIdentityCache.set(key, Promise.resolve(resolved));
  }
  return resolved;
}

/** 문서를 어느 경로로 받았는가 — ZIP(정본) / 공개 뷰어 / 첨부 목록뿐. */
export type DocumentSource = "zip" | "viewer" | "attachment";

export type FetchedReportDocument = {
  text: string;
  html?: string;
  /**
   * 2026-12-06 P1-4(ROOT-PROBLEMS R6): 원문 3원 폴백(ZIP → 공개 뷰어 → 첨부)이 서로 다른
   * 포함 범위를 돌려주는데 예전에는 `{text, html, related, structured}`만 남겨 **어느 출처였는지·
   * 부분 문서인지**를 알 수 없었다. 파서는 전체 문서로 가정하고 부분 문서를 읽었다.
   */
  documentSource: DocumentSource;
  /** 부분 문서(뷰어 첫 섹션·첨부 목록)인가 — true면 structured.invariants에 사유를 남긴다. */
  partial: boolean;
  /**
   * D-03 계약 메타 — 값 키(`structured`)와 분리해 8상태·근거·탈락 후보를 보존한다.
   * 접근 경로: `contractMeta.version === "v1"`, `contractMeta.fields.disclosedDiscountRate`.
   * `extracted._contract.v1` DB 영속화 배관(612D070)은 **미구현**이며, 이 객체는 파서 메모리 안에서만
   * 존재한다(저장·재조회 복원 없음).
   */
  contractMeta?: {
    version: "v1";
    parserVersion: string;
    sourceReceiptNo: string | null;
    fields: {
      disclosedDiscountRate: DisclosedDiscountResolution & {
        /** 계약 02 §3-3 후보 목록 — 탈락·채택 후보를 EvidenceRef(위치·quoteHash)와 함께 보존 */
        candidates: Array<{
          kind: string;
          meaning: string;
          rawValueText: string;
          value: number | null;
          ruleId: string;
          evidence: { zone: string; line: number | null; offset: number | null; quote: string; quoteHash: string };
        }>;
      };
    };
  };
  relatedDisclosures: Array<{ title: string; date: string | null; url: string; fromDocument?: boolean }>;
  structured: {
    /** 대상자 표 선택을 거부했는가 — replace 재파싱 복원 차단(P1, 2026-12-04). */
    recipientTableRejected?: boolean;
    issueRound: string | null;
    exactIssuanceName: string | null;
    issuePrice: number | null;
    /** 원문 `7. 기준주가` — 할인율 칸이 빈 유상증자에서 요율 계산 근거 */
    referencePrice?: number | null;
    /** 원문 할인율(음수)·할증률(양수) — 없으면 null. */
    disclosedDiscountRate?: number | null;
    fundingAmount: number | null;
    /** `주식소각 결정` 서식의 소각 주식수·소각예정금액·소각예정일. 소각이 아니면 null. */
    shareCancellation?: ExtractedDisclosure["shareCancellation"];
    /** 자기주식(자사주) 취득·처분 — 결정·결과보고서·신탁계약의 핵심 수치(D2·D6). */
    treasuryShare?: ExtractedDisclosure["treasuryShare"];
    /**
     * 2026-12-03 P1·P2 — 재파싱 경로(`refreshStoredDisclosureFromSource`)가 구조화 결과에서
     * 그대로 옮겨야 저장값에 남는다. 여기 빠지면 `replace` 재파싱이 새 필드를 버린다.
     */
    subsidiaryContext?: string | null;
    mergerCompletion?: ExtractedDisclosure["mergerCompletion"];
    preferredStockTerms?: ExtractedDisclosure["preferredStockTerms"];
    mergerAdjustment?: ExtractedDisclosure["mergerAdjustment"];
    withdrawalTarget?: ExtractedDisclosure["withdrawalTarget"];
    exchangeTargetPrice?: number | null;
    exchangeTargetName?: string | null;
    newShares: number | null;
    existingShares: number | null;
    paymentDate: string | null;
    /** E3 D-013 타법인 처분 3필드 — 게이트 밖 서식은 undefined(저장값 유지). */
    disposalDate?: string | null;
    disposalEndDate?: string | null;
    disposalPeriodText?: string | null;
    /**
     * R7: 전환가액·행사가액·교환가액 조정 안내공시의 `4. 전환·행사·교환가능 주식수 변동` 표.
     * 회차별 미행사증권 권면(전자등록)총액과 조정 전·후 주식수 — 원장의 잔액 기준이 된다.
     */
    priceAdjustmentNotice?: Array<{
      round: number;
      unexercisedFaceAmount: number;
      sharesBefore: number | null;
      sharesAfter: number | null;
      priceBefore: number | null;
      priceAfter: number | null;
    }>;
    /** `7. 조정가액 적용일` — 위 표 금액이 어느 날 기준인지(없으면 null). */
    priceAdjustmentAppliedAt?: string | null;
    /**
     * 2026-11-29 (RCPS 9): 유상증자결정이 발행한 **신주 종류가 상환전환우선주(전환우선주 포함)**인가.
     * 이 서식으로 발행된 RCPS는 권면금액·발행일이 본문 표에 그대로 있어 원장의 발행 근거가 되는데,
     * 유상증자로 분류되면 사채 회차가 만들어지지 않아 안내공시만 있는 RCPS 회차가 잔액 미확인이 된다.
     */
    equityStockKind?: "RCPS" | null;
    /**
     * 안내공시(전환가액 조정·전환청구권 행사)가 밝힌 **대상 증권의 발행일과 종류** —
     * 회차에 발행일이 없을 때 원 발행공시를 발행일로 연결하는 유일한 근거다.
     */
    underlyingIssue?: {
      issueDate: string | null;
      stockKind: "RCPS" | "CB" | "BW" | "EB" | null;
      /** 전환청구권 행사 공시의 `전환주식 잔액` 표 — 발행당시 전환주식총수(원 발행공시 신주수와 대조). */
      issuedShares?: number | null;
      remainingShares?: number | null;
      conversionPrice?: number | null;
      potentialShares?: number | null;
    } | null;
    priceAdjustment: {
      issueRound: string | null;
      before: number | null;
      after: number | null;
      convertibleShares: number | null;
      convertibleSharesBefore?: number | null;
      adjustments?: Array<{
        issueRound: string | null;
        before: number | null;
        after: number | null;
        convertibleShares: number | null;
        convertibleSharesBefore?: number | null;
        faceAmount?: number | null;
      }>;
    };
    correctionTableItems: Array<{ field: string; before: string; after: string; reason?: string }>;
    lowestAdjustmentPrice: number | null;
    hasPriceDeclineRefixing: boolean | null;
    exchangeTarget?: string | null;
    correctionTargetTitle: string | null;
    originalDisclosureDate: string | null;
    correctionReason?: string | null;
    bondRestriction: string | null;
    conversionExercise: {
      amount: number | null;
      price: number | null;
      shares: number | null;
      totalShares: number | null;
      ratio: string | null;
      exerciseDate: string | null;
      claimant?: string | null;
      paymentMethod?: string | null;
      initialIssueAmount?: number | null;
      listingDate?: string | null;
      rounds?: Array<{
        round: number | null;
        bondKind?: string | null;
        amount: number | null;
        price: number | null;
        shares: number | null;
        listingDate?: string | null;
        exerciseDate?: string | null;
        initialIssueAmount?: number | null;
      }>;
    };
    issuanceResult: {
      plannedAmount: number | null;
      issuedAmount: number | null;
      plannedShares: number | null;
      issuedShares: number | null;
      subscriptionShares: number | null;
      subscriptionRate: string | null;
      subscriptionAmount: number | null;
      paidAmount: number | null;
      resultDate: string | null;
      status: string | null;
      unissuedTreatment: string | null;
    };
    outstandingBonds: Array<{
      name: string;
      balance: number | null;
      conversionPrice: number | null;
      lowestAdjustmentPrice: number | null;
      hasPriceDeclineRefixing: boolean | null;
      convertibleShares: number | null;
      conversionPeriod: string | null;
      /** 이번 공시가 발행하는 신규 발행분 — 미상환 합계에서 '기발행'으로 세지 않는다. */
      isCurrentIssue?: boolean;
    }>;
    treasuryBondAcquisition: {
      issueRound: string | null;
      bondName: string | null;
      issueDate: string | null;
      issuanceMethod: string | null;
      faceValue: number | null;
      acquisitionAmount: number | null;
      acquisitionReason: string | null;
      futurePlan: string | null;
      fundingSource: string | null;
      acquisitionMethod: string | null;
      acquisitionDate: string | null;
      conversionPrice: number | null;
      maturityDate: string | null;
      postAcquisitionBalance?: number | null;
      initialIssueAmount?: number | null;
      sellers?: Array<{
        name: string;
        saleAmount: number | null;
        relationship: string | null;
        largestShareholder?: string | null;
        financials?: { equity: number | null; debt: number | null; revenue: number | null; netIncome: number | null } | null;
      }>;
    };
    treasuryBondSale?: {
      issueRound: string | null;
      bondName: string | null;
      issueDate: string | null;
      issuanceMethod: string | null;
      faceValue: number | null;
      /** 원문이 `매도 대상 사채의 권면금액`을 따로 적었는가 — faceValue가 처분 권면이라는 뜻. */
      faceValueFromTargetRow?: boolean | null;
      initialBondAmount?: number | null;
      saleAmount: number | null;
      salePurpose: string | null;
      receiptDate: string | null;
      conversionPrice: number | null;
      lowestAdjustmentPrice?: number | null;
      convertibleShares: number | null;
      sharesRatio?: number | null;
      maturityDate: string | null;
      acquisitionCost?: number | null;
      acquisitionReason?: string | null;
      delayHistory?: {
        count: number | null;
        months: number | null;
        originalDate: string | null;
      } | null;
      buyers: Array<{
        name: string;
        saleAmount: number | null;
        relationship: string | null;
        largestShareholder?: string | null;
        representative?: string | null;
        financials?: { equity: number | null; debt: number | null; revenue: number | null; netIncome: number | null } | null;
      }>;
      corporateEntities?: Record<string, {
        ceos: Array<{ name: string; ratio: number | null }>;
        gps: Array<{ name: string; ratio: number | null }>;
        shareholders: Array<{ name: string; ratio: number | null }>;
      }>;
    };
    corporateEntities?: Record<string, {
      ceos: Array<{ name: string; ratio: number | null }>;
      gps: Array<{ name: string; ratio: number | null }>;
      shareholders: Array<{ name: string; ratio: number | null }>;
    }>;
    corporateOwners?: CorporateOwnerLink[];
    shareholderSubscriptionPeriod?: string | null;
    publicSubscriptionPeriod?: string | null;
    subscribers?: string[];
    recipientDetails?: Array<{
      name: string;
      investmentAmount: number | null;
      investmentRatio: number | null;
      largestShareholder: string | null;
      representative: string | null;
      relationship?: string | null;
      /** 자격 괄호의 펀드 구분(본건 펀드1 등) — 같은 법인 여러 행의 구분 근거. */
      fundLabel?: string | null;
      /** 배정주식수(주) — 금액 열이 없는 표에서 금액을 유도한 근거 */
      shares?: number | null;
      financials?: { equity: number | null; debt: number | null; revenue: number | null; netIncome: number | null } | null;
    }>;
    newShareListingDate?: string | null;
    /** 채무증권 신고서의 `본 사채 상장예정일` — 신주 상장일과 분리 저장(권리공매도 D-day 제외). */
    bondListingDate?: string | null;
    /** 구조화 후처리에서 발견한 불변식 위반 — `hold: true`면 저장·발송을 보류로 격리한다. */
    invariants?: Array<{ code: string; message: string; hold: boolean }>;
    /** `[첨부정정]` — 본문 XML 없이 첨부 PDF만 있는 공시. */
    attachmentOnly?: boolean;
    attachmentNames?: string[];
    /** 합병비율 적용 후 조정된 전환 조건 — 합병 전 값을 덮어쓴 근거를 함께 남긴다. */
    postMergerAdjustment?: {
      ratio: number | null;
      priceBefore: number | null;
      priceAfter: number | null;
      sharesBefore: number | null;
      sharesAfter: number | null;
      conversionTarget: string | null;
      effectiveDate?: string | null;
    } | null;
    newShareAllotmentDate?: string | null;
    pricingDate?: string | null;
    issuanceMethod?: string | null;
    stockPledgeRisk?: string | null;
    conversionPrice?: number | null;
    couponRate?: string | null;
    maturityRate?: string | null;
    maturityDate?: string | null;
    conversionPeriod?: string | null;
    currency?: string | null;
    exchangeRate?: number | null;
    foreignAmount?: number | null;
    useOfFundsItems?: Array<{ purpose: string; amount: number | null }>;
    /** 증권신고서의 `전환사채 또는 신주인수권부사채 여부` — false면 무보증사채다. */
    convertibleBondRights?: boolean | null;
    /** 다회차 문서의 자금사용 내역 — 회차별(`round`)로 쪼갠 목록과 합계 검산 근거. */
    useOfFundsTranches?: Array<{
      round: string | null;
      label: string | null;
      items: Array<{ purpose: string; amount: number }>;
      total: number | null;
      issueAmount: number | null;
    }>;
    borrowingTerms?: {
      borrowingPurpose?: string | null;
      borrowingType?: string | null;
      equity?: number | null;
      equityRatio?: number | null;
      assetRatio?: number | null;
      isExtension?: boolean | null;
      lender?: string | null;
      decisionDate?: string | null;
      totalBorrowingBefore?: number | null;
      totalBorrowingAfter?: number | null;
    } | null;
    callOption?: {
      hasCallOption: boolean | null;
      limitRate: string | null;
      maxAmount: number | null;
      terms: string | null;
      designatedParty?: string | null;
    } | null;
    putOption?: {
      hasPutOption: boolean | null;
      date: string | null;
      rate: string | null;
      terms: string | null;
    } | null;
    refixing?: {
      floorRate: string | null;
      hasUpwardAdjustment: boolean | null;
      terms: string | null;
    } | null;
    isWithdrawal?: boolean;
    withdrawalReason?: string | null;
    delayHistory?: {
      count: number | null;
      months: number | null;
      originalDate: string | null;
    } | null;
  };
};


function extractStructuredFields(document: string): {
  structured: FetchedReportDocument["structured"];
  form: ReportForm;
  producedValues: boolean;
  attribution: DocumentAttribution;
  /** 할인율 계약 판정(파생 제외) — 파생은 후처리 **뒤**의 최종 가격으로 documentResult 에서 계산한다(X04). */
  disclosed: DisclosedDiscountResolution | null;
  /** v2.2.1(J7/EXT-V22-10): 상류 전환 조건 미확정 사실(확정될 예정·후보 경합) — 후처리 승격 차단 근거. */
  conversionBasis: { termsUndetermined: boolean; conflict: boolean; priceDecision?: string | null; sharesDecision?: string | null };
  /** v2.2.1(J7): 상세 회차 식별자(`317-1` 등) — 합병보정 행 매칭의 동일 식별 계약. */
  detailedRoundKey: string | null;
  /** v2.2.6(조건①): 내부 판정(공개 계약 아님) — WeakMap 으로 최종 structured 에 붙인다. */
  internalDecisions: {
    conversionPrice: FieldDecision<number> | null;
    conversionShares: FieldDecision<number> | null;
    funding: FieldDecision<number> | null;
    treasuryBondEvent: import("./parse/treasury-bond-event").TreasuryBondEventDecision | null;
    recipientAllocation: import("./parse/target-allocation").RecipientAllocationDecision | null;
  };
} {
  // P2-4 Stage C(2026-12-06): 2,555줄 몸통을 ① 컨텍스트 → ③ 형식별 추출기(등록표) → ③ 조립 →
  // ④ 정렬로 나눴다. 아래 네 줄이 파이프라인 전체이며, 각 단계는 `parse/` 모듈이 소유한다.
  const { state, form } = runStructuredExtractors(buildStructuredContext(document));
  const structured = assembleStructuredFields(state);
  const aligned = alignStructuredFields({
    structured,
    documentText: state.documentText,
    rawDocument: document,
    mainDoc: state.mainDoc,
    plainStockProspectus: state.plainStockProspectus,
    coverSaysProspectus: state.coverSaysProspectus,
    isEquityProspectus: state.isEquityProspectus,
    attribution: state.attribution,
    scope: state.scopeIdentity ?? null,
    currencyBinding: state.currencyBinding ?? null,
    // v2.2.5(P07·P09): 상류 판정(Decision)을 하류 정렬에 그대로 전달한다 — 미확정·경합·제외를 부활 금지.
    decisions: {
      conversionPrice: state.conversionPriceDecision ?? null,
      conversionShares: state.conversionSharesDecision ?? null,
      funding: state.fundingDecision ?? null,
    },
    debug: {
      form,
      isRightsIssueDocument: state.isRightsIssueDocument,
      right: state.rightsIssuePrice,
      first: state.firstIssuePrice,
      electronicRegistrationUnit: state.electronicRegistrationUnit,
      funding: structured.fundingAmount,
      shares: structured.newShares,
      issuePrice: structured.issuePrice,
    },
  });
  const disclosed = state.disclosedDiscountResolution ?? null;
  // v2.2.1(J7/EXT-V22-10): 상류 전환가격 미확정 사유(확정될 예정·복수 후보 경합)를 후처리(합병보정)에 넘긴다 —
  // 미확정 사유가 남아 있는 필드를 합병보정 숫자 직접 대입으로 사후 확정 승격하지 않는다.
  const conversionBasis = {
    termsUndetermined: state.conversionTermsUndetermined === true,
    conflict: (state as { conversionUndeterminedConflict?: boolean }).conversionUndeterminedConflict === true,
    // v2.2.6(U-R3a): 판정 자체가 경합·미확정·제외면 합병보정이 사후 확정으로 승격하지 않는다.
    priceDecision: state.conversionPriceDecision?.status ?? null,
    sharesDecision: state.conversionSharesDecision?.status ?? null,
  };
  return {
    structured: aligned,
    form,
    producedValues: structuredHasAnyValue(aligned),
    attribution: state.attribution,
    disclosed,
    conversionBasis,
    detailedRoundKey: state.detailedRoundKey ?? null,
    // v2.2.6(조건①): 내부 판정(공개 계약 아님) — 저장 계층이 상태별 복원 정책을 쓰도록 넘긴다.
    internalDecisions: {
      conversionPrice: state.conversionPriceDecision ?? null,
      conversionShares: state.conversionSharesDecision ?? null,
      funding: state.fundingDecision ?? null,
      treasuryBondEvent: state.treasuryBondEvent ?? null,
      recipientAllocation: state.recipientAllocation ?? null,
    },
  };
}

/**
 * 구조화 결과가 **사용자에게 보일 값**을 하나라도 담았는가(P2-4 Stage E-1).
 * 돌려받은 객체는 빈 껍데기(모든 칸 null·빈 배열)를 항상 갖고 있으므로 칸의 존재가 아니라
 * **값**을 본다. 두 가지만 "값"에서 뺄다:
 *  · `invariants`·`attachmentNames` — 추출 결과가 아니라 검증·첨부 기록
 *  · `currency: "KRW"` — 원문에 통화 표기가 없을 때의 기본값(recipients.ts의 `parsedCurrency`)
 * `false`는 서식 기본값과 구별되지 않으므로 값으로 세지 않는다.
 */
function structuredHasAnyValue(value: unknown, key?: string): boolean {
  if (key === "invariants" || key === "attachmentNames") return false;
  if (value === null || value === undefined) return false;
  if (typeof value === "string") {
    const trimmed = value.trim();
    if (!trimmed) return false;
    if (key === "currency" && trimmed === "KRW") return false;
    return true;
  }
  if (typeof value === "number") return Number.isFinite(value);
  if (typeof value === "boolean") return value;
  if (Array.isArray(value)) return value.some((entry) => structuredHasAnyValue(entry));
  if (typeof value === "object") {
    return Object.entries(value as Record<string, unknown>).some(([childKey, child]) => structuredHasAnyValue(child, childKey));
  }
  return false;
}

function compactDisclosureDate(value: string): string | null {
  const match = value.match(/(20\d{2})\D+(\d{1,2})\D+(\d{1,2})/);
  return match
    ? `${match[1]}${String(Number(match[2])).padStart(2, "0")}${String(Number(match[3])).padStart(2, "0")}`
    : null;
}

function baseReportTitle(value: string): string {
  return normalizeText(value)
    .replace(/^\s*(?:\[(?:기재|첨부)?정정\]|\(정정\)|정정)\s*/g, "")
    .replace(/_\d{4}년.*$/g, "")
    .replace(/\s+/g, "");
}

function coreReportKeyword(value: string): string {
  const norm = normalizeText(value).replace(/\s+/g, "");
  if (/유상증자.*결정/.test(norm)) return "유상증자결정";
  if (/전환사채.*발행결정/.test(norm)) return "전환사채권발행결정";
  if (/신주인수권부사채.*발행결정/.test(norm)) return "신주인수권부사채권발행결정";
  if (/교환사채.*발행결정/.test(norm)) return "교환사채권발행결정";
  if (/자기전환사채.*매도결정/.test(norm)) return "자기전환사채매도결정";
  if (/자기.*취득결정/.test(norm)) return "자기전환사채만기전취득결정";
  if (/차입/.test(norm)) return "자금차입";
  return baseReportTitle(value);
}

export const revisionFamilyCache = new Map<string, FetchedReportDocument["relatedDisclosures"]>();

export async function fetchCorrectionHistory(
  report: DartReport,
  targetTitle: string | null,
  originalDate: string | null,
): Promise<FetchedReportDocument["relatedDisclosures"]> {
  if (report.receiptNo && revisionFamilyCache.has(report.receiptNo)) {
    const cached = revisionFamilyCache.get(report.receiptNo);
    if (cached && cached.length > 0) return cached;
  }
  const results: FetchedReportDocument["relatedDisclosures"] = [];
  const seenRcpNos = new Set<string>();

  // 1. Direct revision family extraction from DART public viewer main.do (fast, deterministic, no 3-month restriction)
  if (report.receiptNo) {
    try {
      const mainUrl = `${DART_PUBLIC_BASE_URL}/dsaf001/main.do?rcpNo=${report.receiptNo}`;
      const response = await fetchDartPublic(mainUrl, {
        headers: { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)" },
        timeoutMs: 15_000,
      });
      if (response.ok) {
        const html = await response.text();
        const optionPattern = /<option\b[^>]*value=[\"']rcpNo=(\d{14})[\"'][^>]*>([\s\S]*?)<\/option>/gi;
        for (const match of html.matchAll(optionPattern)) {
          const rcpNo = match[1];
          if (seenRcpNos.has(rcpNo) || rcpNo === report.receiptNo) continue;
          seenRcpNos.add(rcpNo);
          const raw = stripMarkup(match[2]).replace(/&nbsp;/g, " ").replace(/\s+/g, " ").trim();
          const dateMatch = raw.match(/(20\d{2})[.\-/년]\s*(\d{1,2})[.\-/월]\s*(\d{1,2})/);
          const date = dateMatch ? `${dateMatch[1]}-${String(Number(dateMatch[2])).padStart(2, "0")}-${String(Number(dateMatch[3])).padStart(2, "0")}` : null;
          let cleanTitle = raw.replace(/^(?:20\d{2}[.\-/년]\s*\d{1,2}[.\-/월]\s*\d{1,2}\s*)/, "").trim();
          // Normalize [정정] to [기재정정]
          cleanTitle = cleanTitle.replace(/^\[정정\]/i, "[기재정정]");
          results.push({
            title: cleanTitle,
            date,
            url: `${DART_VIEW_URL}${rcpNo}`,
          });
        }
        if (results.length > 0) {
          revisionFamilyCache.set(report.receiptNo, results);
        }
      }
    } catch {
      // fallback
    }
  }

  if (results.length > 0) {
    return results.sort((a, b) => String(a.date ?? "").localeCompare(String(b.date ?? "")));
  }

  let corpCode = report.corpCode;
  if (!corpCode && report.stockCode) {
    const KNOWN_CORP_CODES: Record<string, string> = {
      "179530": "00908849", // 애드바이오텍
      "083640": "00475976", // 인콘
      "083660": "00406037", // CSA 코스믹
      "068940": "00308896", // 셀피글로벌
      "439230": "01559637", // 블루엠텍
      "214150": "00781202", // 파이온엑스
      "066900": "00188094", // 디에이피
      "299030": "01362723", // 하나기술
      "000490": "00113416", // 대동
      "172670": "00493325", // 에이엘티
      "340810": "01315042", // 시선AI
      "355690": "01444380", // 에이텀
    };
    if (KNOWN_CORP_CODES[report.stockCode]) {
      corpCode = KNOWN_CORP_CODES[report.stockCode];
    } else {
      try {
        const entries = await fetchDartCorpCodeDirectoryEntries({ timeoutMs: 5_000 });
        const match = entries.find((e) => e.stockCode === report.stockCode);
        if (match) corpCode = match.corpCode;
      } catch {
        // ignore
      }
    }
  }
  const effectiveTargetTitle = targetTitle || report.title;
  const startDate = originalDate ? compactDisclosureDate(originalDate) : null;
  const endDate = compactDisclosureDate(report.reportDate);
  if (!corpCode || !effectiveTargetTitle || !startDate || !endDate) return [];
  const target = baseReportTitle(effectiveTargetTitle);
  const coreKey = coreReportKeyword(effectiveTargetTitle);
  const fallbackResults: FetchedReportDocument["relatedDisclosures"] = [];
  for (let page = 1; page <= 3; page += 1) {
    const url = new URL(`${DART_BASE_URL}/list.json`);
    url.searchParams.set("crtfc_key", requireKey());
    url.searchParams.set("corp_code", corpCode);
    url.searchParams.set("bgn_de", startDate);
    url.searchParams.set("end_de", endDate);
    url.searchParams.set("page_no", String(page));
    url.searchParams.set("page_count", "100");
    const response = await fetchJson<DartListResponse>(url);
    if (response.status !== "000") break;
    for (const item of response.list ?? []) {
      if (!item.rcept_no || item.rcept_no === report.receiptNo) continue;
      const title = normalizeText(item.report_nm ?? "");
      const itemBase = baseReportTitle(title);
      const itemCore = coreReportKeyword(title);
      const isMatch = itemBase === target || itemBase.includes(target) || target.includes(itemBase) || itemCore === coreKey;
      if (!isMatch) continue;
      fallbackResults.push({
        title,
        date: item.rcept_dt ? `${item.rcept_dt.slice(0, 4)}-${item.rcept_dt.slice(4, 6)}-${item.rcept_dt.slice(6, 8)}` : null,
        url: `${DART_VIEW_URL}${item.rcept_no}`,
      });
    }
    if ((response.total_page ?? page) <= page || (response.list ?? []).length < 100) break;
  }
  return fallbackResults
    .sort((a, b) => String(a.date ?? "").localeCompare(String(b.date ?? "")))
    .slice(-20);
}

function extractRelatedDisclosures(document: string): FetchedReportDocument["relatedDisclosures"] {
  const results: FetchedReportDocument["relatedDisclosures"] = [];
  const seenRcpNos = new Set<string>();

  // 1. Direct related disclosure anchors from DART document body "※ 관련공시" section
  const relIdx = document.indexOf("관련공시");
  if (relIdx >= 0) {
    const relSnippet = document.slice(relIdx, relIdx + 5000);
    const anchorPat = /<a\b[^>]*href=[^>]*rcpNo=(\d{14})[^>]*>([\s\S]*?)<\/a>/gi;
    for (const match of relSnippet.matchAll(anchorPat)) {
      const rcpNo = match[1];
      if (seenRcpNos.has(rcpNo)) continue;
      seenRcpNos.add(rcpNo);
      const raw = stripMarkup(match[2]).replace(/\s+/g, " ").trim();
      const dateMatch = raw.match(/(20\d{2})[.\-/년]\s*(\d{1,2})[.\-/월]\s*(\d{1,2})/);
      const date = dateMatch ? `${dateMatch[1]}-${String(Number(dateMatch[2])).padStart(2, "0")}-${String(Number(dateMatch[3])).padStart(2, "0")}` : null;
      let cleanTitle = raw.replace(/^(?:20\d{2}[.\-/년]\s*\d{1,2}[.\-/월]\s*\d{1,2}\s*)/, "").trim();
      cleanTitle = cleanTitle.replace(/^\[정정\]/i, "[기재정정]");
      results.push({
        title: cleanTitle,
        date,
        url: `${DART_VIEW_URL}${rcpNo}`,
        // 원문 `※ 관련공시` 절이 직접 적은 링크 — 화면 주제 필터가 이 링크를 지우지 않게 표시한다.
        // (파인디앤씨 조정 공시의 `유상증자결정(제3자배정)`은 조정 원인이라 반드시 보여야 한다.)
        fromDocument: true,
      });
    }
  }

  // 2. Revision family options embedded in public viewer main.do
  const optionPattern = /<option\b[^>]*value=[\"']rcpNo=(\d{14})[\"'][^>]*>([\s\S]*?)<\/option>/gi;
  for (const match of document.matchAll(optionPattern)) {
    const rcpNo = match[1];
    if (seenRcpNos.has(rcpNo)) continue;
    seenRcpNos.add(rcpNo);
    const raw = stripMarkup(match[2]);
    const dateMatch = raw.match(/(20\d{2})[.\-/년]\s*(\d{1,2})[.\-/월]\s*(\d{1,2})/);
    const date = dateMatch ? `${dateMatch[1]}-${String(Number(dateMatch[2])).padStart(2, "0")}-${String(Number(dateMatch[3])).padStart(2, "0")}` : null;
    const cleanTitle = raw.replace(/^(?:20\d{2}[.\-/년]\s*\d{1,2}[.\-/월]\s*\d{1,2}\s*)/, "").trim();
    results.push({
      title: cleanTitle,
      date,
      url: `${DART_VIEW_URL}${rcpNo}`,
    });
  }

  // 2. Existing table anchor patterns
  const markerIndex = document.search(/관련(?:\s|<[^>]+>)*공시/i);
  if (markerIndex >= 0) {
    const section = document.slice(markerIndex, markerIndex + 30_000);
    const anchorPattern = /<a\b[^>]*href=["']([^"']+)["'][^>]*>([\s\S]*?)<\/a>/gi;
    for (const match of section.matchAll(anchorPattern)) {
      const href = normalizeText(match[1]);
      const title = stripMarkup(match[2]);
      if (!title || !/공시|증자|사채|전환|추가상장|정정/.test(title)) continue;
      const rcpNo = href.match(/(?:rcpNo|rcept_no)[=/'"]?(\d{14})/i)?.[1] ?? href.match(/(\d{14})/)?.[1];
      if (!rcpNo || seenRcpNos.has(rcpNo)) continue;
      seenRcpNos.add(rcpNo);
      const url = href.startsWith("http") ? href : `${DART_VIEW_URL}${rcpNo}`;
      const dateMatch = title.match(/(20\d{2})[.\-/년]\s*(\d{1,2})[.\-/월]\s*(\d{1,2})/);
      results.push({
        title: title.replace(/\s*20\d{2}[.\-/년]\s*\d{1,2}[.\-/월]\s*\d{1,2}\s*$/, "").trim(),
        date: dateMatch ? `${dateMatch[1]}-${String(Number(dateMatch[2])).padStart(2, "0")}-${String(Number(dateMatch[3])).padStart(2, "0")}` : null,
        url,
      });
    }
  }
  return results.slice(0, 20);
}

function receiptNoFromDisclosureUrl(url: string): string | null {
  return url.match(/(?:rcpNo|rcept_no)=?(\d{14})/i)?.[1]
    ?? url.match(/(?:rcpno|acptno)=?(\d{14})/i)?.[1]
    ?? url.match(/(\d{14})/)?.[1]
    ?? null;
}

function isOtherRoundTitle(title: string, cleanRound: string): boolean {
  if (!cleanRound) return false;
  const m = title.match(/제\s*(\d+)\s*회/);
  return Boolean(m && m[1] !== cleanRound);
}

export function normalizeCorrectionTitle(title: string): string {
  let res = title.replace(/\[정정\]/gi, "[기재정정]").replace(/\(정정\)/gi, "[기재정정]");
  res = res.replace(/\[기재정정\]\s*/g, "[기재정정] ");
  return res.trim();
}

export async function resolveOfficialDisclosureTitles(
  disclosures: Array<{ title: string; date: string | null; url: string }>,
): Promise<void> {
  if (!Array.isArray(disclosures) || disclosures.length === 0) return;
  for (const item of disclosures) {
    const rcpNo = receiptNoFromDisclosureUrl(item.url);
    if (!rcpNo) continue;
    try {
      const mainUrl = `${DART_PUBLIC_BASE_URL}/dsaf001/main.do?rcpNo=${rcpNo}`;
      const resp = await fetchDartPublic(mainUrl, {
        headers: { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)" },
        timeoutMs: 4_000,
      });
      if (!resp.ok) continue;
      const html = await resp.text();
      const optMatch = html.match(new RegExp(`<option\\b[^>]*value=[\\\"']rcpNo=${rcpNo}[\\\"'][^>]*>([\\s\\S]*?)<\\/option>`, "i"));
      if (optMatch) {
        let clean = stripMarkup(optMatch[1]).replace(/&nbsp;/g, " ").replace(/\s+/g, " ").trim();
        clean = clean.replace(/^(?:20\d{2}[.\-/년]\s*\d{1,2}[.\-/월]\s*\d{1,2}\s*)/, "").trim();
        clean = normalizeCorrectionTitle(clean);
        if (clean) {
          item.title = clean;
        }
      } else {
        const titleMatch = html.match(/<title>([^<]+)<\/title>/i);
        if (titleMatch) {
          const parts = titleMatch[1].split("/");
          if (parts.length >= 2) {
            let docTitle = parts[1].trim();
            docTitle = normalizeCorrectionTitle(docTitle);
            if (docTitle) item.title = docTitle;
          }
        }
      }
    } catch {
      // ignore
    }
  }
}

async function verifyDisclosureRound(rcp: string, cleanRound: string): Promise<boolean> {
  if (!cleanRound) return true;
  try {
    const mainUrl = `${DART_PUBLIC_BASE_URL}/dsaf001/main.do?rcpNo=${rcp}`;
    const resp = await fetchDartPublic(mainUrl, {
      headers: { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)" },
      timeoutMs: 4_000,
    });
    if (!resp.ok) return false;
    const h = await resp.text();
    const vm = h.match(new RegExp(
      `viewDoc\\(\\s*["']${rcp}["']\\s*,\\s*["']([^"']+)["']\\s*,\\s*["']([^"']*)["']\\s*,\\s*["']([^"']*)["']\\s*,\\s*["']([^"']*)["']\\s*,\\s*["']([^"']+)["']`,
    ));
    if (!vm) return false;
    const [, dcmNo, eleId, offset, length, dtd] = vm;
    const vUrl = new URL(`${DART_PUBLIC_BASE_URL}/report/viewer.do`);
    vUrl.searchParams.set("rcpNo", rcp);
    vUrl.searchParams.set("dcmNo", dcmNo);
    vUrl.searchParams.set("eleId", eleId);
    vUrl.searchParams.set("offset", offset);
    vUrl.searchParams.set("length", length);
    vUrl.searchParams.set("dtd", dtd);
    const vResp = await fetchDartPublic(vUrl, {
      headers: { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)" },
      timeoutMs: 4_000,
    });
    if (!vResp.ok) return false;
    const doc = await readPublicViewerHtml(vResp, rcp);

    // 1. Check table '회차'
    const mTbl = doc.match(/사채의\s*종류[\s\S]*?회차\s*<\/(?:td|th)>\s*<(?:td|th)[^>]*>([\s\S]*?)<\/(?:td|th)>/i);
    if (mTbl) {
      const val = stripMarkup(mTbl[1]).trim();
      const num = val.match(/\d+/);
      if (num) {
        return num[0] === cleanRound;
      }
    }

    // 2. Check title / related disclosure in body
    const mRel = doc.match(/(?:제\s*(\d+)\s*회|전환사채권발행결정\(제(\d+)회차\)|제(\d+)회차\s*(?:CB|전환사채))/i);
    if (mRel) {
      const found = mRel[1] || mRel[2] || mRel[3];
      if (found) {
        return found === cleanRound;
      }
    }

    // 3. Fallback regex
    const mAny = new RegExp(`제\\s*${cleanRound}\\s*회`);
    return mAny.test(doc);
  } catch {
    return false;
  }
}

export async function fetchBondLifecycleDisclosures(params: {
  corpName: string;
  stockCode?: string | null;
  issueRound?: string | null;
  issueDate?: string | null;
  currentReceiptNo: string;
}): Promise<FetchedReportDocument["relatedDisclosures"]> {
  const { corpName, stockCode, issueRound, issueDate, currentReceiptNo } = params;
  if (!corpName && !stockCode) return [];

  const results: FetchedReportDocument["relatedDisclosures"] = [];
  const seenAdded = new Set<string>([currentReceiptNo]);
  const cleanRound = (issueRound ?? "").replace(/[^\d]/g, "");
  const startDateStr = (issueDate ?? "").replace(/[^\d]/g, "");

  const searchTerms: string[] = [];
  const cleanCorp = (corpName ?? "").replace(/\(주\)|주식회사|\s+/g, "");
  if (cleanCorp) searchTerms.push(cleanCorp);
  if (corpName && !searchTerms.includes(corpName)) searchTerms.push(corpName);

  try {
    const candidateSeen = new Set<string>();
    const candidates: Array<{ rcp: string; title: string }> = [];

    // Define search windows: issuance window (around issueDate) and recent window (around currentReceiptNo)
    const windows: Array<{ start: string; end: string }> = [];
    if (startDateStr.length >= 8) {
      const startYear = parseInt(startDateStr.slice(0, 4), 10);
      const startMonth = parseInt(startDateStr.slice(4, 6), 10);
      const w1Start = `${startYear}${String(Math.max(1, startMonth - 1)).padStart(2, "0")}01`;
      const w1End = `${startYear}${String(Math.min(12, startMonth + 2)).padStart(2, "0")}28`;
      windows.push({ start: w1Start, end: w1End });
    }
    const curYear = parseInt(currentReceiptNo.slice(0, 4), 10);
    const curMonth = parseInt(currentReceiptNo.slice(4, 6), 10);
    const w2Start = `${curYear - 1}${String(curMonth).padStart(2, "0")}01`;
    windows.push({ start: w2Start, end: "20261101" });

    for (const term of searchTerms) {
      let termSuccess = false;
      for (const win of windows) {
        const searchUrl = `${DART_PUBLIC_BASE_URL}/dsab001/search.ax`;
        const body = new URLSearchParams({
          textCrpNm: term,
          corporationType: "all",
          startDate: win.start,
          endDate: win.end,
          finalReport: "btn",
          maxResults: "100",
        });

        const response = await fetchDartPublic(searchUrl, {
          method: "POST",
          headers: {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "Content-Type": "application/x-www-form-urlencoded",
            Referer: `${DART_PUBLIC_BASE_URL}/dsab001/main.do`,
          },
          body: body.toString(),
          timeoutMs: 10_000,
        });

        if (response.ok) {
          const text = await response.text();
          const pattern = /rcpNo=(\d{14})[\'\"][^>]*>([\s\S]*?)<\/a>/gi;
          let count = 0;
          for (const match of text.matchAll(pattern)) {
            const rcp = match[1];
            count++;
            if (candidateSeen.has(rcp)) continue;
            candidateSeen.add(rcp);
            const title = stripMarkup(match[2]).replace(/\s+/g, " ").trim();
            candidates.push({ rcp, title });
          }
          if (count > 0) termSuccess = true;
        }
      }
      if (termSuccess && candidates.length > 0) break;
    }
    if (candidates.length === 0) return [];

    for (const { rcp, title: rawTitle } of candidates) {
      if (seenAdded.has(rcp)) continue;
      // Exclude if title explicitly mentions another round number
      if (cleanRound && isOtherRoundTitle(rawTitle, cleanRound)) {
        continue;
      }

      const title = normalizeCorrectionTitle(rawTitle);
      const isIssuance = /사채권?\s*발행결정/.test(title);
      const isAcquisition = /만기\s*전\s*사채\s*취득|자기.*만기전취득/.test(title);
      const isAdjustment = /전환가액.*조정|행사가액.*조정/.test(title);
      const isResult = /증권\s*발행결과/.test(title);

      const rcpDate = `${rcp.slice(0, 4)}-${rcp.slice(4, 6)}-${rcp.slice(6, 8)}`;
      const rcpDateNum = parseInt(rcp.slice(0, 8), 10);
      const startNum = startDateStr.length >= 8 ? parseInt(startDateStr.slice(0, 8), 10) : 0;
      let matched = false;

      if (isIssuance) {
        if (title.includes(`${cleanRound}회`)) {
          matched = true;
        } else if (startNum > 0 && Math.abs(rcpDateNum - startNum) <= 60) {
          matched = await verifyDisclosureRound(rcp, cleanRound);
        }
      } else if (isAcquisition) {
        // Acquisition must happen after bond issuance
        if (startNum > 0 && rcpDateNum < startNum - 7) {
          continue;
        }
        if (title.includes(`${cleanRound}회`)) {
          matched = true;
        } else {
          matched = await verifyDisclosureRound(rcp, cleanRound);
        }
      } else if (isResult) {
        if (title.includes(`${cleanRound}회`)) {
          matched = true;
        } else if (startNum > 0 && Math.abs(rcpDateNum - startNum) <= 30) {
          matched = await verifyDisclosureRound(rcp, cleanRound);
        }
      } else if (isAdjustment && cleanRound && title.includes(`${cleanRound}회`)) {
        matched = true;
      }

      if (matched) {
        seenAdded.add(rcp);
        results.push({
          title,
          date: rcpDate,
          url: `${DART_VIEW_URL}${rcp}`,
        });
      }
    }

    // 2-hop recursive chain expansion: explore linked disclosures within each primary disclosure
    const primaryItems = [...results].slice(0, 3);
    for (const pItem of primaryItems) {
      const pRcp = receiptNoFromDisclosureUrl(pItem.url);
      if (!pRcp) continue;
      try {
        const pMainUrl = `${DART_PUBLIC_BASE_URL}/dsaf001/main.do?rcpNo=${pRcp}`;
        const pResp = await fetchDartPublic(pMainUrl, {
          headers: { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)" },
          timeoutMs: 5_000,
        });
        if (!pResp.ok) continue;
        const pHtml = await pResp.text();

        // 1) option family
        const optPat = /<option\b[^>]*value=[\"']rcpNo=(\d{14})[\"'][^>]*>([\s\S]*?)<\/option>/gi;
        for (const m of pHtml.matchAll(optPat)) {
          const r = m[1];
          if (seenAdded.has(r)) continue;
          let rawT = stripMarkup(m[2]).replace(/\s+/g, " ").trim();
          if (cleanRound && isOtherRoundTitle(rawT, cleanRound)) continue;
          rawT = normalizeCorrectionTitle(rawT);
          rawT = rawT.replace(/^20\d{2}[.\-/년]\s*\d{1,2}[.\-/월]\s*\d{1,2}\s*/, "").trim();
          const dm = m[2].match(/(20\d{2})[.\-/년]\s*(\d{1,2})[.\-/월]\s*(\d{1,2})/);
          const dt = dm ? `${dm[1]}-${String(Number(dm[2])).padStart(2, "0")}-${String(Number(dm[3])).padStart(2, "0")}` : `${r.slice(0, 4)}-${r.slice(4, 6)}-${r.slice(6, 8)}`;
          const dtNum = dm ? parseInt(`${dm[1]}${String(Number(dm[2])).padStart(2, "0")}${String(Number(dm[3])).padStart(2, "0")}`, 10) : parseInt(r.slice(0, 8), 10);
          const startNum = startDateStr.length >= 8 ? parseInt(startDateStr.slice(0, 8), 10) : 0;
          if (/발행결정|발행결과/.test(rawT) && startNum > 0 && Math.abs(dtNum - startNum) > 60 && !rawT.includes(`${cleanRound}회`)) {
            continue;
          }
          if (cleanRound && !rawT.includes(`${cleanRound}회`)) {
            const isRoundOk = await verifyDisclosureRound(r, cleanRound);
            if (!isRoundOk) continue;
          }
          seenAdded.add(r);
          results.push({
            title: rawT,
            date: dt,
            url: `${DART_VIEW_URL}${r}`,
          });
        }

        // 2) viewer body anchors (exclude past bonds section)
        const vm = pHtml.match(new RegExp(
          `viewDoc\\(\\s*["']${pRcp}["']\\s*,\\s*["']([^"']+)["']\\s*,\\s*["']([^"']*)["']\\s*,\\s*["']([^"']*)["']\\s*,\\s*["']([^"']*)["']\\s*,\\s*["']([^"']+)["']`,
        ));
        if (vm) {
          const [, dcmNo, eleId, offset, length, dtd] = vm;
          const viewerUrl = new URL(`${DART_PUBLIC_BASE_URL}/report/viewer.do`);
          viewerUrl.searchParams.set("rcpNo", pRcp);
          viewerUrl.searchParams.set("dcmNo", dcmNo);
          viewerUrl.searchParams.set("eleId", eleId);
          viewerUrl.searchParams.set("offset", offset);
          viewerUrl.searchParams.set("length", length);
          viewerUrl.searchParams.set("dtd", dtd);
          const vResp = await fetchDartPublic(viewerUrl, {
            headers: { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)" },
            timeoutMs: 5_000,
          });
          if (vResp.ok) {
            const vHtml = await readPublicViewerHtml(vResp, pRcp);
            const cleanHtmlForAnchors = vHtml.split(/미상환\s*주권\s*관련\s*사채권|기발행\s*미상환\s*사채권/)[0];
            const anchorPat = /rcpNo=(\d{14})[\'\"][^>]*>([\s\S]*?)<\/a>/gi;
            for (const am of cleanHtmlForAnchors.matchAll(anchorPat)) {
              const r = am[1];
              if (seenAdded.has(r)) continue;
              let rawT = stripMarkup(am[2]).replace(/\s+/g, " ").trim();
              if (cleanRound && isOtherRoundTitle(rawT, cleanRound)) continue;
              if (/사채|발행|취득|조정|결과|공시/.test(rawT)) {
                rawT = normalizeCorrectionTitle(rawT);
                rawT = rawT.replace(/^20\d{2}[.\-/년]\s*\d{1,2}[.\-/월]\s*\d{1,2}\s*/, "").trim();
                const dm = am[2].match(/(20\d{2})[.\-/년]\s*(\d{1,2})[.\-/월]\s*(\d{1,2})/);
                const dt = dm ? `${dm[1]}-${String(Number(dm[2])).padStart(2, "0")}-${String(Number(dm[3])).padStart(2, "0")}` : `${r.slice(0, 4)}-${r.slice(4, 6)}-${r.slice(6, 8)}`;
                const dtNum = dm ? parseInt(`${dm[1]}${String(Number(dm[2])).padStart(2, "0")}${String(Number(dm[3])).padStart(2, "0")}`, 10) : parseInt(r.slice(0, 8), 10);
                const startNum = startDateStr.length >= 8 ? parseInt(startDateStr.slice(0, 8), 10) : 0;
                if (/발행결정|발행결과/.test(rawT) && startNum > 0 && Math.abs(dtNum - startNum) > 60 && !rawT.includes(`${cleanRound}회`)) {
                  continue;
                }
                if (cleanRound && !rawT.includes(`${cleanRound}회`)) {
                  const isRoundOk = await verifyDisclosureRound(r, cleanRound);
                  if (!isRoundOk) continue;
                }
                seenAdded.add(r);
                results.push({
                  title: rawT,
                  date: dt,
                  url: `${DART_VIEW_URL}${r}`,
                });
              }
            }
          }
        }
      } catch {
        // ignore
      }
    }
  } catch {
    // fallback ignore
  }

  return results.sort((a, b) => String(a.date ?? "").localeCompare(String(b.date ?? "")));
}

function classifyDocumentHttpError(
  receiptNo: string,
  resource: string,
  status: number,
): DartDocumentError {
  if (status === 429) {
    return new DartDocumentError(receiptNo, "rate_limited", `DART ${resource} request failed: ${status}`, true);
  }
  if (status === 408 || status === 425 || status >= 500) {
    return new DartDocumentError(receiptNo, "temporary_api_error", `DART ${resource} request failed: ${status}`, true);
  }
  return new DartDocumentError(receiptNo, "api_error", `DART ${resource} request failed: ${status}`, false);
}

async function fetchDocumentResponse(
  url: URL,
  receiptNo: string,
  resource: string,
  extraHeaders?: Record<string, string>,
): Promise<Response> {
  let response: Response;
  const isDartPublic = isDartPublicHost(url);
  const headers: Record<string, string> = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    ...(isDartPublic ? { Referer: `${DART_PUBLIC_BASE_URL}/`, Connection: "close" } : {}),
    ...extraHeaders,
  };
  try {
    response = await fetchDartPublic(url, {
      headers,
      timeoutMs: DART_REQUEST_TIMEOUT_MS,
    });
  } catch (error) {
    const message = error instanceof Error ? error.message : "network request failed";
    throw new DartDocumentError(
      receiptNo,
      "network_error",
      `DART ${resource} network error: ${message}${describeNetworkCause(error)}`,
      true,
    );
  }
  if (!response.ok) throw classifyDocumentHttpError(receiptNo, resource, response.status);
  return response;
}

/** 오프라인 대조 러너가 저장된 원문 ZIP을 같은 경로로 파싱할 수 있게 내보낸다(2026-12-01). */
export function parseDocumentZip(buffer: Buffer, receiptNo: string): string {
  return parseDocumentZipWithMeta(buffer, receiptNo).text;
}

/**
 * 계열 L 계약 (가): 접수번호 파일이 없고 ZIP 항목이 2개 이상이면 선택은 유지하되
 * partial 표시를 남긴다. 표제(검토보고서·감사보고서)가 첨부 신호면 사유에 적는다.
 */
export function parseDocumentZipWithMeta(
  buffer: Buffer,
  receiptNo: string,
): { text: string; partial: boolean; partialReason: string | null } {
  let primaryError: unknown = null;
  try {
    const selection = readZipSelection(buffer, `${receiptNo}.xml`);
    const partial = !selection.preferredFound && selection.entryCount >= 2;
    return {
      text: selection.text,
      partial,
      partialReason: partial
        ? selection.attachmentTitle
          ? "ZIP 본문 파일 미특정 — 검토보고서·감사보고서 표제 첨부 채택"
          : "ZIP 본문 파일 미특정 — 다항목 중 첫 문서 채택"
        : null,
    };
  } catch (error) {
    primaryError = error;
  }
  try {
    // 정기보고서처럼 ZIP 안에 문서가 여러 개로 쪼개진 공시는 전체 XML을 결합해 사용합니다.
    return { text: readZipText(buffer, null, "all"), partial: false, partialReason: null };
  } catch {
    // fall through to the structured error below
  }
  {
    const error = primaryError;
    const message = error instanceof Error ? error.message : "DART document ZIP could not be parsed";
    const apiError = message.match(/^DART document API error ([^:]+):/);
    if (apiError) {
      const status = apiError[1];
      if (status === "020") {
        throw new DartDocumentError(receiptNo, "rate_limited", message, true);
      }
      // 013 = 접수번호 오류(존재하지 않는 접수번호). 재시도해도 원문이 생기지 않으므로
      // 재시도 불가로 분류하고, 호출부가 '원문 소멸'로 마킹할 수 있게 종류를 구분한다(2026-11-27).
      if (status === "013") {
        throw new DartDocumentError(receiptNo, "document_not_found", message, false);
      }
      throw new DartDocumentError(receiptNo, "api_error", message, false);
    }
    if (/ZIP directory was not found/.test(message)) {
      throw new DartDocumentError(receiptNo, "zip_directory_missing", message, true);
    }
    throw new DartDocumentError(receiptNo, "invalid_zip", message, true);
  }
}

/** 증권신고서 — 뒤쪽 사업내용·재무제표·첨부가 본문 대부분을 차지해 통째로 읽으면 메모리 한도를 넘는다. */
export function isProspectusTitle(title: string | null | undefined): boolean {
  return Boolean(title && /증권신고서/.test(title));
}

/**
 * 증권신고서에서 파서가 실제로 읽는 앞부분 섹션.
 * (공개 뷰어 목차 제목에서 공백을 지운 형태로 비교한다)
 */
const PROSPECTUS_FRONT_SECTION_PATTERN =
  /^(?:증권신고서|요약정보|증권발행조건확정)$|모집또는매출에관한일반사항|공모개요|자금의사용목적|핵심투자위험/;

/**
 * 증권신고서 본문에서 앞부분만 남긴다.
 *
 * 자금의 사용목적·공모개요 같은 앞쪽 센션의 마지막 위치보다 뒤에서 처음 나오는
 * '제2부 발행인에 관한 사항' / 'VI. 그 밖에...' 지점에서 잘라, 파서가 읽는 구간은
 * 그대로 두고 뒤쪽 90%(사업내용·재무제표·상세표)를 메모리에서 덜어낸다.
 */
export function selectProspectusFrontSections(document: string): string {
  // 앞부분 섹션 제목이 처음 나오는 위치를 기준점으로 삼는다. 본문 곳곳에 같은 단어가
  // 반복돼 "마지막" 위치를 쓰면 자를 지점이 문서 끝으로 밀려 절단이 무의미해진다.
  let anchorEnd = -1;
  for (const pattern of [/자금의\s*사용목적/g, /공모개요/g, /모집\s*또는\s*매출에\s*관한\s*일반사항/g]) {
    const first = pattern.exec(document);
    if (first && (anchorEnd < 0 || first.index < anchorEnd)) anchorEnd = first.index;
  }
  if (anchorEnd < 0) return document;
  const cutPattern = /제\s*2\s*부\s*발행인에\s*관한\s*사항|VI\.\s*그\s*밖에[\s\S]{0,40}?필요한\s*사항/g;
  let cutAt = -1;
  for (const match of document.matchAll(cutPattern)) {
    const index = match.index ?? 0;
    if (index > anchorEnd) {
      cutAt = index;
      break;
    }
  }
  if (cutAt < 0) return document;
  const tagStart = document.lastIndexOf("<", cutAt);
  const sliceEnd = tagStart > 0 ? tagStart : cutAt;
  // 잘린 끝은 닫는 태그가 없어도 되지만, 표·문서 닫힘을 붙여 이후 정규화가 덜 깨지게 한다.
  return `${document.slice(0, sliceEnd)}\n</TABLE></SECTION></DOCUMENT>`;
}

/** ZIP 압축을 풀 때 메모리에 올리는 최대 본문 크기(증권신고서 전용). */
const PROSPECTUS_ZIP_BYTE_LIMIT = 24 * 1024 * 1024;

function zipBaseName(value: string): string {
  return value.replaceAll("\\", "/").split("/").at(-1)?.toLocaleLowerCase("en-US") ?? "";
}

type DartZipEntry = { fileName: string; method: number; compressedSize: number; dataStart: number };

/** ZIP 중앙 디렉터리만 읽어 항목 목록을 만든다(압축 해제 없음). */
function readZipEntryDirectory(buffer: Buffer): DartZipEntry[] | null {
  const endOfCentralDirectory = buffer.lastIndexOf(Buffer.from([0x50, 0x4b, 0x05, 0x06]));
  if (endOfCentralDirectory < 0) return null;
  const totalEntries = buffer.readUInt16LE(endOfCentralDirectory + 10);
  let offset = buffer.readUInt32LE(endOfCentralDirectory + 16);
  const entries: DartZipEntry[] = [];
  for (let entry = 0; entry < totalEntries && offset + 46 <= buffer.length; entry += 1) {
    if (buffer.readUInt32LE(offset) !== 0x02014b50) return null;
    const method = buffer.readUInt16LE(offset + 10);
    const compressedSize = buffer.readUInt32LE(offset + 20);
    const fileNameLength = buffer.readUInt16LE(offset + 28);
    const extraLength = buffer.readUInt16LE(offset + 30);
    const commentLength = buffer.readUInt16LE(offset + 32);
    const localHeaderOffset = buffer.readUInt32LE(offset + 42);
    const nameEnd = offset + 46 + fileNameLength;
    if (nameEnd > buffer.length || localHeaderOffset + 30 > buffer.length) return null;
    if (buffer.readUInt32LE(localHeaderOffset) !== 0x04034b50) return null;
    const localFileNameLength = buffer.readUInt16LE(localHeaderOffset + 26);
    const localExtraLength = buffer.readUInt16LE(localHeaderOffset + 28);
    entries.push({
      fileName: buffer.subarray(offset + 46, nameEnd).toString("utf8"),
      method,
      compressedSize,
      dataStart: localHeaderOffset + 30 + localFileNameLength + localExtraLength,
    });
    offset += 46 + fileNameLength + extraLength + commentLength;
  }
  return entries;
}

/** ZIP 항목을 앞에서부터 maxBytes까지만 풀어 준다. 초대형 문서에서도 메모리가 늘지 않는다. */
async function inflateZipEntryPrefix(buffer: Buffer, entry: DartZipEntry, maxBytes: number): Promise<Buffer> {
  const compressed = buffer.subarray(entry.dataStart, entry.dataStart + entry.compressedSize);
  if (entry.method === 0) return Buffer.from(compressed.subarray(0, maxBytes));
  return await new Promise<Buffer>((resolve, reject) => {
    const inflater = createInflateRaw();
    const chunks: Buffer[] = [];
    let total = 0;
    let settled = false;
    const finish = (): void => {
      if (settled) return;
      settled = true;
      inflater.destroy();
      resolve(Buffer.concat(chunks));
    };
    inflater.on("data", (chunk: Buffer) => {
      const remaining = maxBytes - total;
      if (remaining <= 0) {
        finish();
        return;
      }
      const slice = chunk.length > remaining ? chunk.subarray(0, remaining) : chunk;
      chunks.push(Buffer.from(slice));
      total += slice.length;
      if (total >= maxBytes) finish();
    });
    inflater.on("end", finish);
    inflater.on("error", (error) => {
      if (settled) return;
      settled = true;
      reject(error);
    });
    inflater.end(compressed);
  });
}

/**
 * 증권신고서 ZIP은 본문 XML 한 개만 앞부분을 풀어 읽는다.
 * 기존 경로처럼 모든 항목을 통째로 풀어 문자열로 들고 있으면 한 문서가 수백 MB로 늘어나
 * Render 512MB 한도를 넘는다(LG유플러스 증권신고서 재파싱 중 재시작, 2026-11-20).
 */
async function readProspectusZipText(buffer: Buffer, receiptNo: string): Promise<string | null> {
  const entries = readZipEntryDirectory(buffer);
  if (!entries) return null;
  const preferred = `${receiptNo}.xml`.toLocaleLowerCase("en-US");
  const entry = entries.find((item) => zipBaseName(item.fileName) === preferred);
  if (!entry) return null;
  const raw = await inflateZipEntryPrefix(buffer, entry, PROSPECTUS_ZIP_BYTE_LIMIT);
  let document: string;
  try {
    document = new TextDecoder("utf-8", { fatal: true }).decode(raw);
  } catch {
    document = new TextDecoder("euc-kr").decode(raw);
  }
  if (!/<DOCUMENT\b/i.test(document)) return null;
  return selectProspectusFrontSections(document);
}

/** 증권신고서 ZIP 전용 읽기 — 앞부분만 풀고 나머지는 메모리에 올리지 않는다(테스트 시임). */
export async function parseProspectusDocumentZip(buffer: Buffer, receiptNo: string): Promise<string> {
  try {
    const limited = await readProspectusZipText(buffer, receiptNo);
    if (limited && limited.trim()) return limited;
  } catch {
    // 제한 읽기 실패는 기존 경로로 되돌린다(선호 파일 이름이 없는 ZIP 등).
  }
  return parseDocumentZip(buffer, receiptNo);
}

async function retryDocumentRequest<T>(
  receiptNo: string,
  operation: () => Promise<T>,
): Promise<T> {
  let lastError: DartDocumentError | null = null;
  for (let attempt = 0; ; attempt += 1) {
    try {
      return await operation();
    } catch (error) {
      lastError = error instanceof DartDocumentError
        ? error
        : new DartDocumentError(
          receiptNo,
          "network_error",
          error instanceof Error ? error.message : "DART document request failed",
          true,
        );
      const attemptLimit = lastError.kind === "network_error"
        ? DART_DOCUMENT_NETWORK_ATTEMPTS
        : DART_DOCUMENT_ATTEMPTS;
      if (!lastError.retryable || attempt >= attemptLimit - 1) break;
      // 1초 → 2초 → 4초. 연결이 끊긴 직후 바로 다시 붙으면 같은 소켓 오류가 반복된다.
      await new Promise((resolve) => setTimeout(resolve, Math.min(4_000, DART_DOCUMENT_BACKOFF_MS * 2 ** attempt)));
    }
  }
  throw lastError ?? new DartDocumentError(receiptNo, "network_error", "DART document request failed", true);
}

const documentCache = new Map<string, { doc: FetchedReportDocument; timestamp: number }>();
const DOCUMENT_CACHE_TTL = 3600 * 1000; // 1 hour
const MAX_DOCUMENT_CACHE_SIZE = 10;

function setDocumentCache(receiptNo: string, doc: FetchedReportDocument): void {
  documentCache.set(receiptNo, { doc, timestamp: Date.now() });
  while (documentCache.size > MAX_DOCUMENT_CACHE_SIZE) {
    const oldestKey = documentCache.keys().next().value;
    if (!oldestKey) break;
    documentCache.delete(oldestKey);
  }
}

export function clearDocumentCache(): void {
  documentCache.clear();
}

/** 저장된 원문 HTML만으로 추출 결과를 다시 만든다 — 파서 회귀 검증용 테스트 시임. */
export function parseReportDocumentHtml(document: string, receiptNo: string | null = null): FetchedReportDocument {
  return documentResult(document, { source: "zip", partial: false, receiptNo });
}

interface DocumentResultMeta {
  source: DocumentSource;
  partial: boolean;
  partialReason?: string | null;
  receiptNo?: string | null;
}

function sha256Hex(value: string): string {
  return createHash("sha256").update(value, "utf8").digest("hex");
}

/**
 * D-03 계약 메타를 **후처리 완료된 최종 structured 값**으로 만든다(외부 감사 D03-X04).
 * `extractStructuredFields` 안에서 후처리 전 가격으로 파생을 계산하던 경로를 제거해
 * `최종 structured = 실제 contractMeta = 분석 진입점 결과` 불변식을 보장한다.
 * 물리 구조는 `contractMeta.version === "v1"`, `contractMeta.fields.disclosedDiscountRate`
 * (계약 02 §3-3: candidates·parserVersion·sourceReceiptNo·EvidenceRef quoteHash 포함).
 * DB `extracted._contract.v1` 영속화는 아직 미구현이다(파서 메모리 안에만 존재).
 */
function buildContractMeta(
  disclosed: DisclosedDiscountResolution,
  attribution: DocumentAttribution,
  structured: FetchedReportDocument["structured"],
  receiptNo: string | null,
): FetchedReportDocument["contractMeta"] {
  const derived = resolveDerivedDiscountRate({
    attribution,
    disclosed,
    issuePrice: typeof structured.issuePrice === "number" ? structured.issuePrice : null,
    referencePrice: typeof structured.referencePrice === "number" ? structured.referencePrice : null,
  });
  const withHash = disclosed.evidence.map((entry) => ({ ...entry, quoteHash: sha256Hex(entry.quote ?? "") }));
  const candidates = withHash.map((entry) => ({
    kind: entry.kind,
    meaning: entry.meaning,
    rawValueText: entry.rawValueText,
    value: entry.value,
    ruleId: entry.ruleId,
    evidence: { zone: entry.zone, line: entry.line, offset: entry.offset, quote: entry.quote, quoteHash: entry.quoteHash },
  }));
  return {
    version: "v1",
    parserVersion: PARSER_VERSION,
    sourceReceiptNo: receiptNo ?? null,
    fields: {
      disclosedDiscountRate: {
        ...disclosed,
        evidence: withHash.map(({ quoteHash: _quoteHash, ...rest }) => rest),
        derived,
        candidates,
      },
    },
  };
}

function documentResult(document: string, meta: DocumentResultMeta): FetchedReportDocument {
  return documentResultInternal(document, meta).doc;
}

function documentResultInternal(
  document: string,
  meta: DocumentResultMeta,
): { doc: FetchedReportDocument; attribution: DocumentAttribution } {
  const text = stripMarkup(document);
  const { structured, form, producedValues, attribution, disclosed, conversionBasis, detailedRoundKey, internalDecisions } = extractStructuredFields(document);
  applyStructuredPostGuards(structured, text, { form, producedValues, attribution, conversionBasis, detailedRoundKey });
  // v2.2.6(조건①): 내부 판정을 최종 structured 객체에(WeakMap, 공개 필드 아님) 붙인다.
  // 원문 불완전(부분 수신·첨부만) 여부를 함께 남겨 저장 계층이 "복원 허용"과 "복원 금지"를 가른다.
  attachInternalDecisions(structured, {
    ...internalDecisions,
    sourceReadComplete: !meta.partial && !/<!--\s*ATTACHMENT_ONLY\s*-->/.test(document),
    parseFailure: null,
  });
  if (/<!--\s*ATTACHMENT_ONLY\s*-->/.test(document)) {
    structured.attachmentOnly = true;
    structured.attachmentNames = [...text.matchAll(/([^\s·<>]+\.(?:pdf|hwp|hwpx|docx?|xlsx?))/gi)]
      .map((match) => match[1])
      .filter((name, index, list) => list.indexOf(name) === index)
      .slice(0, 20);
  }
  if (meta.partial) {
    // P1-4: 부분 문서는 "원문 전체를 읽었다"는 가정을 깨야 한다. 게이트(P0-2)가 이 불변식을
    // gateIssues(`invariant:partial_document`, severity info)로 승격해 화면·검증에서 보인다.
    const violations = Array.isArray(structured.invariants) ? structured.invariants : [];
    if (!violations.some((entry) => entry.code === "partial_document")) {
      violations.push({
        code: "partial_document",
        message: `원문 일부만 받았습니다 (${meta.partialReason ?? (meta.source === "attachment" ? "첨부 목록" : "공개 뷰어 첫 섹션")}) — 표 밖 값은 확인 필요로 남깁니다`,
        hold: false,
      });
    }
    structured.invariants = violations;
  }
  const contractMeta = disclosed ? buildContractMeta(disclosed, attribution, structured, meta.receiptNo ?? null) : undefined;
  const doc: FetchedReportDocument = {
    text,
    html: document,
    documentSource: meta.source,
    partial: meta.partial,
    relatedDisclosures: extractRelatedDisclosures(document),
    structured,
    ...(contractMeta ? { contractMeta } : {}),
  };
  return { doc, attribution };
}

/**
 * D-03 문서 귀속·할인율 계약 분석 — 테스트·검증용 공개 진입점.
 * 실제 `documentResult` 한 경로만 사용한다(후처리 후 최종 structured → contractMeta → 이 결과).
 * `final structured 값 = contractMeta = analyzeDocumentSemantics 결과` 불변식.
 */
export function analyzeDocumentSemantics(document: string): {
  attribution: DocumentAttribution;
  resolution: DisclosedDiscountResolution;
} {
  const { doc, attribution } = documentResultInternal(document, { source: "zip", partial: false });
  const resolution = doc.contractMeta?.fields.disclosedDiscountRate;
  if (resolution) {
    return { attribution, resolution };
  }
  // 계약 메타가 없는 경우(할인율 판정 자체가 만들어지지 않은 경로)에도 같은 판정 함수로 계산한다.
  const context = buildStructuredContext(document);
  const fallback = resolveDisclosedDiscountRate({ documentText: context.documentText, attribution: context.attribution });
  return { attribution, resolution: fallback };
}

/**
 * 저장 직전 구조화 값 후처리 — 여러 추출 경로를 거친 뒤에도 남는 모순을 한 곳에서 막는다.
 *  · 채무증권(전환권 없음)의 `본 사채 상장예정일` → `bondListingDate`로 분리
 *  · 회차가 정본 규칙(제목>ACODE>표지)을 벗어나 연도·날짜로 남은 경우 제거
 *  · 불변식(최저가>전환가·청약률↔상태 등) 위반을 `invariants`에 남겨 저장·발송 단계가 보류하게 한다
 */
function applyStructuredPostGuards(
  structured: FetchedReportDocument["structured"],
  documentText: string,
  extraction: {
    form: ReportForm;
    producedValues: boolean;
    attribution?: DocumentAttribution;
    conversionBasis?: { termsUndetermined: boolean; conflict: boolean; priceDecision?: string | null; sharesDecision?: string | null };
    detailedRoundKey?: string | null;
  },
): void {
  // 채무증권 판정은 제목 머리글이 아니라 본문 서식으로 한다 — 공개 뷰어 원문에는 제목 줄이 없을 수 있다.
  // D-03: 앞 5,000자 정규식(이중 판정)을 문서 귀속 판정의 단일 권위로 교체한다.
  // 채무증권 신고서이면서 현재 사건·대상 증권이 채무증권뿐일 때만(debt prospectus current) 참이다.
  const debtSecurityDocument = (extraction.attribution?.declaredForm === "bond_prospectus" && extraction.attribution?.isCurrentDebtOnly === true)
    || structured.convertibleBondRights === false;
  /**
   * 채무증권의 `본 사채 상장예정일`은 본문 문장에서 직접 읽는다 — 신주 상장일 읽기를 좁히면서
   * 신주 상장일 자리에서만 얻던 경로가 끊겼다(한진 20260112000452). 표기가
   * `본 사채의 상장신청예정일은 …이고, 상장예정일은 …`로 둘을 나란히 적는 서식이 있어
   * **신청일이 아니라 상장일**을 집되, `본 사채` 문맥 60자 안만 본다 — 신고서 뒤쪽에는 과거
   * 발행 사채의 상장일이 수십 행 있다(SK가스·케이씨씨·한화오션 20260130000664).
   */
  if (debtSecurityDocument && !structured.bondListingDate) {
    for (const match of documentText.matchAll(
      /상장\s*예정일[^0-9]{0,12}(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/g,
    )) {
      const context = documentText.slice(Math.max(0, (match.index ?? 0) - 60), match.index ?? 0);
      if (!/본\s*사채/.test(context)) continue;
      const bondDate = parseDateCell(match[1] ?? null);
      if (bondDate) {
        structured.bondListingDate = bondDate;
        break;
      }
    }
  }
  const listing = resolveListingDates({
    title: debtSecurityDocument ? "증권신고서(채무증권)" : documentHeaderTitle(documentText),
    newShareListingDate: structured.newShareListingDate ?? null,
    bondListingDate: structured.bondListingDate ?? null,
    hasConversionTerms: Boolean(structured.conversionPrice) || structured.convertibleBondRights === true,
  });
  if (listing.moved) {
    structured.newShareListingDate = null;
    structured.bondListingDate = listing.bondListingDate;
  } else {
    structured.newShareListingDate = listing.newShareListingDate;
  }
  if (structured.issueRound && !isCanonicalIssueRound(structured.issueRound)) {
    structured.issueRound = null;
    structured.exactIssuanceName = structured.exactIssuanceName?.startsWith("제") ? null : structured.exactIssuanceName;
  }
  const violations = checkStructuredInvariants({
    title: debtSecurityDocument ? "증권신고서(채무증권)" : documentHeaderTitle(documentText),
    conversionPrice: structured.conversionPrice,
    lowestAdjustmentPrice: structured.lowestAdjustmentPrice,
    issuanceResult: structured.issuanceResult,
    newShareListingDate: structured.newShareListingDate,
    converted: Boolean(structured.conversionPrice),
    correctionItems: structured.correctionTableItems,
  });
  structured.invariants = violations;

  // ── 합병비율 적용 표 ─────────────────────────────────────────────────
  // `[합병에 따른 전환조건 등의 변경내역]`이 있으면 합병 후 값이 현행 조건이다.
  // 예전에는 앞쪽 `미상환 주권 관련 사채권`(합병 전) 표만 읽어 10,720원·16,324,626주가 남았고,
  // 정정 후 값도 합병 전과 같아 화면·AI 요약이 서로 다른 가격을 보였다(아시아나 20261202000387/394).
  // v2.2(EXT-V3-01·EXT-V3-02·10-A-1~2): 합병보정은 발행회사 자신의 `[합병에 따른 전환조건 등의 변경내역]`
  // 절이 있고, 상세 회차가 현재 사건 회차와 입증돼 일치하는 행이 있을 때만 적용한다.
  // v2.2.1(J7): 상세 회차(`317-1`) 보존·전체 후보 보존 후 상충 판정·현재 사건 구역만 읽기·미확정 사후 승격 차단.
  {
    const mergerScopeText = extraction.attribution ? buildCurrentScopeText(extraction.attribution) : documentText;
    const rows = parseMergerAdjustmentRows(mergerScopeText);
    if (rows.length > 0) {
      const roundIdentity = (() => {
        const raw = structured.issueRound ? String(structured.issueRound) : null;
        const summary = raw?.match(/(\d+)/)?.[1] ?? null;
        const detailed = extraction.detailedRoundKey ?? null;
        if (detailed) return { key: detailed, summary: detailed.split("-")[0]!, detail: detailed.split("-")[1] ?? null };
        if (!summary) return null;
        return { key: summary, summary, detail: null };
      })();
      // v2.2.3(L4/REV222-m01): 판정을 `resolveMergerAdjustment` 한 곳으로 모은다(같은 후보 집합 → 같은 판정).
      //  · 후보가 여럿으로 갈리면(상충) 적용하지 않는다 — 입력 순서와 무관하게 같은 판정.
      //  · 자료형 범위 가드(경험 임계값)는 경합 판정이 끝난 단일 후보에만 건다(우회 차단, v2.2.2 K4).
      const mergerDecision = resolveMergerAdjustment(rows, roundIdentity?.key ?? null);
      if (mergerDecision.status === "candidate") {
        const row = mergerDecision.row;
        const basis = extraction.conversionBasis ?? { termsUndetermined: false, conflict: false };
        const preConditionConfirmed = structured.conversionPrice !== null && structured.conversionPrice !== undefined;
        // v2.2.6(U-R3a): conversionPrice·conversionShares 판정이 경합·미확정·제외면 합병보정으로 확정 승격 금지.
        const decisionBlocked = blocksRefinement(basis.priceDecision ? { status: basis.priceDecision } : null)
          || blocksRefinement(basis.sharesDecision ? { status: basis.sharesDecision } : null);
        const upstreamUndetermined = (basis.termsUndetermined || basis.conflict || decisionBlocked) && !preConditionConfirmed;
        // v2.2.2(K4/EXT-V221-05): 자료형 범위 가드는 충돌 판정이 끝난 단일 후보에만 적용한다 —
        // 범위 밖 후보는 버리지 않고 경합 판정에 포함시킨 뒤, 채택할 후보가 임계값 밖이면 확정하지 않는다.
        if (mergerDecision.plausible && !upstreamUndetermined && (row.priceAfter !== null || row.sharesAfter !== null)) {
          const effectiveMatch = mergerScopeText.match(/합병\s*기일[^0-9]{0,20}(20\d{2}\s*[.\-/년]\s*\d{1,2}\s*[.\-/월]\s*\d{1,2})/);
          structured.postMergerAdjustment = {
            ratio: row.ratio,
            priceBefore: row.priceBefore ?? structured.conversionPrice ?? null,
            priceAfter: row.priceAfter ?? null,
            sharesBefore: row.sharesBefore ?? structured.newShares ?? null,
            sharesAfter: row.sharesAfter ?? null,
            conversionTarget: row.conversionTarget ?? null,
            effectiveDate: (() => {
              const m = effectiveMatch;
              return m ? m[1].replace(/[년월]/g, "-").replace(/일/g, "").replace(/\s+/g, "").replace(/\./g, "-") : null;
            })(),
          };
          if (row.priceAfter !== null) structured.conversionPrice = row.priceAfter;
          if (row.sharesAfter !== null) structured.newShares = row.sharesAfter;
        }
      }
    }
  }

  /**
   * P2-4 Stage E-1(2026-12-06): 등록표에 없는 서식(`other`) 사실을 저장 게이트까지 올린다.
   *
   * 조건을 반드시 둘 다 만족할 때만 넣는다 — `form === "other"` **그리고** 추출 단계가 값을
   * 하나도 만들지 못한 문서(`structuredHasAnyValue`). 코퍼스 63건 중 표제를 못 읽는 27건은 그래도
   * 값을 만들어 내므로 불변식 해시가 바뀌지 않고, 사용자에게 의미가 있는 "아무것도 못 읽은 문서"만
   * 표시된다.
   * `hold: false` — 저장·발송을 막는 것이 아니라 확인 대상으로 남기는 정보다.
   */
  if (extraction.form === "other" && !extraction.producedValues) {
    const unmapped = Array.isArray(structured.invariants) ? structured.invariants : [];
    if (!unmapped.some((entry) => entry.code === "unmapped_form")) {
      unmapped.push({
        code: "unmapped_form",
        message: "표제 서식을 인식하지 못했고 원문에서 읽은 값도 없습니다 — 새 서식일 수 있어 확인이 필요합니다",
        hold: false,
      });
    }
    structured.invariants = unmapped;
  }
}

type DocumentFetchOptions = { prospectus?: boolean };

/**
 * 증권신고서는 공개 뷰어 목차에서 앞부분 섹션만 하나씩 읽는다.
 * 전체 문서를 한 번에 받아 정규화하지 않으므로 표지·공모개요·자금 사용목적을 읽으면서도
 * 메모리 사용량이 수백 KB에 머문다.
 */
async function fetchProspectusFrontSectionsHtml(
  receiptNo: string,
  zipError: DartDocumentError,
): Promise<string> {
  const mainUrl = new URL(`${DART_PUBLIC_BASE_URL}/dsaf001/main.do`);
  mainUrl.searchParams.set("rcpNo", receiptNo);
  const mainHtml = await retryDocumentRequest(receiptNo, async () => {
    const mainResponse = await fetchDocumentResponse(mainUrl, receiptNo, "public report");
    return await mainResponse.text();
  });
  const sections = parseDartReportViewerSections(mainHtml).filter((section) =>
    PROSPECTUS_FRONT_SECTION_PATTERN.test(section.title.replace(/\s+/gu, ""))
  );
  if (sections.length === 0) {
    throw new DartDocumentError(
      receiptNo,
      "viewer_unavailable",
      `${zipError.message}; DART public report did not contain front sections`,
      false,
    );
  }
  const parts: string[] = [];
  for (const section of sections) {
    parts.push(await fetchPublicViewerSectionHtml(receiptNo, section));
  }
  return `${parts.join("\n")}\n<!-- DART_MAIN_HTML -->\n${mainHtml}`;
}

async function fetchPublicViewerDocumentHtml(
  receiptNo: string,
  zipError: DartDocumentError,
  options: DocumentFetchOptions = {},
): Promise<string> {
  if (options.prospectus) return fetchProspectusFrontSectionsHtml(receiptNo, zipError);
  const mainUrl = new URL(`${DART_PUBLIC_BASE_URL}/dsaf001/main.do`);
  mainUrl.searchParams.set("rcpNo", receiptNo);
  const viewerHtml = await retryDocumentRequest(receiptNo, async () => {
    const mainResponse = await fetchDocumentResponse(mainUrl, receiptNo, "public report");
    let mainHtml: string;
    try {
      mainHtml = await mainResponse.text();
    } catch (error) {
      throw new DartDocumentError(
        receiptNo,
        "network_error",
        `DART public report response could not be read: ${error instanceof Error ? error.message : "unknown error"}`,
        true,
      );
    }
    const viewMatch = mainHtml.match(new RegExp(
      `viewDoc\\(\\s*["']${receiptNo}["']\\s*,\\s*["']([^"']+)["']\\s*,\\s*["']([^"']*)["']\\s*,\\s*["']([^"']*)["']\\s*,\\s*["']([^"']*)["']\\s*,\\s*["']([^"']+)["']`,
    ));
    if (!viewMatch) {
      // 원문이 내려간 공시는 공개 뷰어도 `거부`·`존재하지 않습니다`만 보여 준다(2026-11-27 실측).
      // ZIP 오류가 013이거나 공개 뷰어가 거부를 명시하면 '원문 소멸'로 분류한다.
      const rejected = /접수번호가\s*존재하지\s*않|거부된\s*공시|<title>[^<]*거부/i.test(mainHtml)
        || /DART document API error 013/.test(zipError.message);
      if (rejected) {
        throw new DartDocumentError(
          receiptNo,
          "document_not_found",
          `${zipError.message}; DART public report was rejected or removed`,
          false,
        );
      }
      // `[첨부정정]` 41건처럼 본문 XML 없이 **첨부 PDF만** 있는 공시.
      // document.xml은 014(파일 없음)이지만 첨부 목록은 받을 수 있다 — 파일명을 기록해
      // "수치 없는 첨부 원문 + 원공시 값 상속"으로 처리하고 다시 014로 실패하지 않게 한다.
      const attachmentHtml = await fetchAttachmentCorrectionHtml(receiptNo, mainHtml, mainUrl).catch(() => null);
      if (attachmentHtml) {
        return `${attachmentHtml}\n<!-- DART_MAIN_HTML -->\n${mainHtml}`;
      }
      throw new DartDocumentError(
        receiptNo,
        "viewer_unavailable",
        `${zipError.message}; DART public report did not contain a viewer document`,
        false,
      );
    }
    const [, dcmNo, eleId, offset, length, dtd] = viewMatch;
    const viewerUrl = new URL(`${DART_PUBLIC_BASE_URL}/report/viewer.do`);
    viewerUrl.searchParams.set("rcpNo", receiptNo);
    viewerUrl.searchParams.set("dcmNo", dcmNo);
    viewerUrl.searchParams.set("eleId", eleId);
    viewerUrl.searchParams.set("offset", offset);
    viewerUrl.searchParams.set("length", length);
    viewerUrl.searchParams.set("dtd", dtd);
    const viewerResponse = await fetchDocumentResponse(viewerUrl, receiptNo, "public viewer", {
      Referer: mainUrl.toString(),
    });
    const viewerBody = await readPublicViewerHtml(viewerResponse, receiptNo);
    return `${viewerBody}\n<!-- DART_MAIN_HTML -->\n${mainHtml}`;
  });
  return viewerHtml;
}

async function readPublicViewerHtml(response: Response, receiptNo: string): Promise<string> {
  try {
    const bytes = new Uint8Array(await response.arrayBuffer());
    const rawContentType = response.headers.get("content-type") ?? "";
    const charset = rawContentType
      .match(/charset\s*=\s*["']?([^;\s"']+)/i)?.[1]
      ?.toLowerCase();
    console.log(`[VIEWER-HTML] receiptNo=${receiptNo}, contentType=${rawContentType}, parsedCharset=${charset}`);
    if (charset === "utf-8" || charset === "utf8") {
      try {
        return new TextDecoder("utf-8", { fatal: true }).decode(bytes);
      } catch {
        return new TextDecoder("euc-kr").decode(bytes);
      }
    }
    if (["euc-kr", "cp949", "windows-949", "ks_c_5601-1987", "ms949", "ms_949"].includes(charset ?? "")) {
      return new TextDecoder("euc-kr").decode(bytes);
    }
    try {
      return new TextDecoder("utf-8", { fatal: true }).decode(bytes);
    } catch {
      return new TextDecoder("euc-kr").decode(bytes);
    }
  } catch (error) {
    console.error(`[VIEWER-HTML-ERROR] receiptNo=${receiptNo}:`, error);
    throw new DartDocumentError(
      receiptNo,
      "network_error",
      `DART public viewer response could not be read: ${error instanceof Error ? error.message : "unknown error"}`,
      true,
    );
  }
}

/**
 * `[첨부정정]` — document.xml이 014인 공시의 **첨부 PDF 목록**을 읽는다.
 *
 * DART 공개 뷰어의 `pdf/download/main.do?rcp_no=&dcm_no=` 페이지가 첨부 파일명을 나열한다.
 * 본문 수치는 없지만(첨부 PDF 안에만 있음) 파일명·존재를 기록해 두면, 재파싱이 같은 014로
 * 영원히 실패하지 않고 "원공시 값 상속 + 첨부 원문"으로 정확히 표시할 수 있다.
 */
async function fetchAttachmentCorrectionHtml(
  receiptNo: string,
  mainHtml: string,
  mainUrl: URL,
): Promise<string | null> {
  const dcmMatch = mainHtml.match(/viewDoc\(\s*["']\d{14}["']\s*,\s*["'](\d+)["']/);
  if (!dcmMatch) return null;
  const url = new URL(`${DART_PUBLIC_BASE_URL}/pdf/download/main.do`);
  url.searchParams.set("rcp_no", receiptNo);
  url.searchParams.set("dcm_no", dcmMatch[1]);
  const response = await fetchDartPublic(url, { headers: { Referer: mainUrl.toString() }, timeoutMs: 15_000 });
  if (!response.ok) return null;
  const html = await response.text();
  const names = [...html.matchAll(/([^<>"']+\.(?:pdf|hwp|hwpx|docx?|xlsx?))/gi)]
    .map((match) => match[1].trim())
    .filter((name) => name.length >= 5 && !/\/|download/i.test(name));
  const unique = [...new Set(names)];
  if (unique.length === 0) return null;
  const escaped = unique.map((name) => name.replace(/[<>&]/g, " ")).join(" · ");
  return `<!-- ATTACHMENT_ONLY --><P>【 첨부 문서 】 ${escaped}</P>`;
}

async function fetchPublicViewerSectionHtml(
  receiptNo: string,
  section: ReturnType<typeof parseDartReportViewerSections>[number],
): Promise<string> {
  const viewerUrl = new URL(`${DART_PUBLIC_BASE_URL}/report/viewer.do`);
  viewerUrl.searchParams.set("rcpNo", section.receiptNo);
  viewerUrl.searchParams.set("dcmNo", section.documentNo);
  viewerUrl.searchParams.set("eleId", section.elementId);
  viewerUrl.searchParams.set("offset", section.offset);
  viewerUrl.searchParams.set("length", section.length);
  viewerUrl.searchParams.set("dtd", section.documentType);
  return retryDocumentRequest(receiptNo, async () => {
    const viewerResponse = await fetchDocumentResponse(viewerUrl, receiptNo, "public shareholder section", {
      Referer: `${DART_PUBLIC_BASE_URL}/dsaf001/main.do?rcpNo=${section.receiptNo}`,
    });
    return readPublicViewerHtml(viewerResponse, receiptNo);
  });
}

export async function fetchPeriodicReportShareholderSectionHtml(receiptNo: string): Promise<string> {
  const mainUrl = new URL(`${DART_PUBLIC_BASE_URL}/dsaf001/main.do`);
  mainUrl.searchParams.set("rcpNo", receiptNo);

  let mainHtml: string;
  try {
    mainHtml = await retryDocumentRequest(receiptNo, async () => {
      const mainResponse = await fetchDocumentResponse(mainUrl, receiptNo, "public report");
      try {
        return await mainResponse.text();
      } catch (error) {
        throw new DartDocumentError(
          receiptNo,
          "network_error",
          `DART public report response could not be read: ${error instanceof Error ? error.message : "unknown error"}`,
          true,
        );
      }
    });
  } catch {
    return fetchReportDocumentHtml(receiptNo);
  }

  const reportSections = parseDartReportViewerSections(mainHtml);
  let shareholderSections = reportSections.filter((section) => {
    const title = section.title.replace(/\s+/gu, "");
    return /주주에관한사항|최대주주.{0,20}(?:보유|현황|주식소유)/u.test(title);
  });
  if (shareholderSections.length === 0) {
    shareholderSections = reportSections.filter((section) => {
      const title = section.title.replace(/\s+/gu, "");
      return /(?:주식의분포|주주분포|주주현황|주식소유현황|대주주현황)/u.test(title);
    });
  }
  if (shareholderSections.length === 0) {
    shareholderSections = reportSections.filter((section) =>
      /주식에관한사항/u.test(section.title.replace(/\s+/gu, "")));
  }
  if (shareholderSections.length === 0) {
    const firstSection = reportSections[0];
    if (firstSection) return fetchPublicViewerSectionHtml(receiptNo, firstSection);
    return fetchReportDocumentHtml(receiptNo);
  }

  const sectionHtml: string[] = [];
  for (const section of shareholderSections) {
    sectionHtml.push(await fetchPublicViewerSectionHtml(receiptNo, section));
  }
  return sectionHtml.join("\n");
}

async function fetchPublicViewerDocument(
  receiptNo: string,
  zipError: DartDocumentError,
  options: DocumentFetchOptions = {},
): Promise<FetchedReportDocument> {
  const html = await fetchPublicViewerDocumentHtml(receiptNo, zipError, options);
  // 첨부-only 복구는 `<!-- ATTACHMENT_ONLY -->` 표지가 남는다 — 출처를 구분해 기록한다.
  const source: DocumentSource = /<!--\s*ATTACHMENT_ONLY\s*-->/.test(html) ? "attachment" : "viewer";
  return documentResult(html, { source, partial: true, receiptNo });
}

function shouldUsePublicViewerFallback(error: unknown): error is DartDocumentError {
  return error instanceof DartDocumentError
    && (error.kind === "zip_directory_missing" || error.kind === "network_error" || error.kind === "api_error" || error.kind === "invalid_zip");
}

/**
 * 공개 뷰어 HTML로 강제 재파싱한다(ZIP 경로를 건너뛴다).
 *
 * 서버는 OpenDART `document.xml`(ZIP)을 1순위로 쓰는데, 일부 서식은 ZIP에서
 * 권면총액·전환가액·주식수 같은 표 값이 비고 HTML에만 있다(두산퓨얼셀 BW 기재정정 등).
 * 덮어쓰기 재파싱에서 ZIP 결과가 비면 이 경로로 한 번 더 읽는다(2026-11-20).
 */
export async function fetchReportDocumentFromPublicViewer(
  receiptNo: string,
  options: DocumentFetchOptions = {},
): Promise<FetchedReportDocument> {
  return fetchPublicViewerDocument(
    receiptNo,
    new DartDocumentError(receiptNo, "zip_directory_missing", "ZIP 결과가 비어 공개 뷰어로 다시 읽습니다.", true),
    options,
  );
}

export async function fetchReportDocumentRaw(
  receiptNo: string,
  options: DocumentFetchOptions = {},
): Promise<string> {
  return (await fetchReportDocumentRawWithMeta(receiptNo, options)).text;
}

async function fetchReportDocumentRawWithMeta(
  receiptNo: string,
  options: DocumentFetchOptions = {},
): Promise<{ text: string; partial: boolean; partialReason: string | null }> {
  const url = new URL(`${DART_BASE_URL}/document.xml`);
  url.searchParams.set("crtfc_key", requireKey());
  url.searchParams.set("rcept_no", receiptNo);
  return retryDocumentRequest(receiptNo, async () => {
    const response = await fetchDocumentResponse(url, receiptNo, "document");
    let buffer: Buffer;
    try {
      buffer = Buffer.from(await response.arrayBuffer());
    } catch (error) {
      throw new DartDocumentError(
        receiptNo,
        "network_error",
        `DART document response could not be read: ${error instanceof Error ? error.message : "unknown error"}`,
        true,
      );
    }
    return options.prospectus
      ? { text: await parseProspectusDocumentZip(buffer, receiptNo), partial: false, partialReason: null }
      : parseDocumentZipWithMeta(buffer, receiptNo);
  });
}

export async function fetchReportDocumentHtml(
  receiptNo: string,
  options: DocumentFetchOptions = {},
): Promise<string> {
  try {
    return await fetchReportDocumentRaw(receiptNo, options);
  } catch (error) {
    if (!shouldUsePublicViewerFallback(error)) throw error;
    return fetchPublicViewerDocumentHtml(receiptNo, error, options);
  }
}

export async function fetchReportDocument(
  receiptNo: string,
  options: DocumentFetchOptions = {},
): Promise<FetchedReportDocument> {
  const cached = documentCache.get(receiptNo);
  if (cached && (Date.now() - cached.timestamp < DOCUMENT_CACHE_TTL)) {
    return cached.doc;
  }
  try {
    const raw = await fetchReportDocumentRawWithMeta(receiptNo, options);
    const doc = documentResult(raw.text, { source: "zip", partial: raw.partial, partialReason: raw.partialReason, receiptNo });
    setDocumentCache(receiptNo, doc);
    return doc;
  } catch (error) {
    if (!shouldUsePublicViewerFallback(error)) throw error;
    const doc = await fetchPublicViewerDocument(receiptNo, error, options);
    setDocumentCache(receiptNo, doc);
    return doc;
  }
}

export async function fetchMarketInfo(stockCode: string | null): Promise<MarketInfo> {
  if (!stockCode) return { marketCap: null, price: null, listedShares: null, listedSharesSource: null };
  const cleanCode = stockCode.trim().padStart(6, "0");

  let marketCap: number | null = null;
  let price: number | null = null;
  let listedShares: number | null = null;
  // 계열 I: 정확값(exact)과 시총÷가격 역산값(derived-marketcap)을 구분한다.
  let listedSharesSource: "exact" | "derived-marketcap" | null = null;
  // E1 D-030: 종가를 실제로 준 소스를 기록한다(뒤 소스가 덮으면 그 소스가 출처다).
  let priceSource: string | null = null;

  // 0. KRX / Public Data Portal API if key configured
  const krxKey = process.env.KRX_API_KEY || process.env.KRX_AUTH_KEY || process.env.DATA_GO_KR_KEY;
  if (krxKey) {
    try {
      const dataGoUrl = new URL("https://apis.data.go.kr/1160100/service/GetStockSecuritiesInfoService/getStockPriceInfo");
      dataGoUrl.searchParams.set("serviceKey", krxKey);
      dataGoUrl.searchParams.set("resultType", "json");
      dataGoUrl.searchParams.set("likeSrtnCd", cleanCode);
      const dataGoRes = await fetch(dataGoUrl, { signal: AbortSignal.timeout(3_000) });
      if (dataGoRes.ok) {
        const json = await dataGoRes.json() as { response?: { body?: { items?: { item?: Array<{ clpr?: string; mrktTotAmt?: string; lstgStCnt?: string }> } } } };
        const item = json.response?.body?.items?.item?.[0];
        if (item) {
          const p = Number(item.clpr?.replace(/,/g, ""));
          const m = Number(item.mrktTotAmt?.replace(/,/g, ""));
          const s = Number(item.lstgStCnt?.replace(/,/g, ""));
          if (Number.isFinite(p) && p > 0) { price = p; priceSource = "krx"; }
          if (Number.isFinite(m) && m > 0) marketCap = m;
          if (Number.isFinite(s) && s > 0) { listedShares = s; listedSharesSource = "exact"; }
        }
      }
    } catch {
      // fallback
    }
  }

  // 1. Primary: Daum / Kakao Finance API (provides tradePrice, exact raw marketCap, and exact listedShareCount)
  try {
    const response = await fetch(`https://finance.daum.net/api/quotes/A${encodeURIComponent(cleanCode)}?summary=false`, {
      headers: { "Referer": "https://finance.daum.net", "User-Agent": "Mozilla/5.0" },
      signal: AbortSignal.timeout(4_000),
    });
    if (response.ok) {
      const data = await response.json() as { tradePrice?: number; marketCap?: number; listedShareCount?: number };
      if (typeof data?.tradePrice === "number" && data.tradePrice > 0) { price = data.tradePrice; priceSource = "daum"; }
      if (typeof data?.marketCap === "number" && data.marketCap > 0) {
        marketCap = data.marketCap;
      }
      if (typeof data?.listedShareCount === "number" && data.listedShareCount > 0) {
        listedShares = data.listedShareCount;
        listedSharesSource = "exact";
      }
    }
  } catch {
    // continue to fallbacks
  }

  // 1.5. Naver mobile basic API for accurate latest closePrice
  if (price === null) {
    try {
      const response = await fetch(`https://m.stock.naver.com/api/stock/${encodeURIComponent(cleanCode)}/basic`, {
        headers: { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)" },
        signal: AbortSignal.timeout(4_000),
      });
      if (response.ok) {
        const data = (await response.json()) as { closePrice?: string; nowPrice?: string };
        const priceStr = data.nowPrice || data.closePrice;
        if (priceStr) {
          const parsed = Number(String(priceStr).replace(/[^\d.-]/g, ""));
          if (Number.isFinite(parsed) && parsed > 0) { price = parsed; priceSource = "naver"; }
        }
      }
    } catch {
      // continue
    }
  }

  // 2. Secondary: Naver mobile integration API for price & marketCap
  if (price === null || marketCap === null) {
    try {
      const response = await fetch(`https://m.stock.naver.com/api/stock/${encodeURIComponent(cleanCode)}/integration`, {
        headers: { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)" },
        signal: AbortSignal.timeout(4_000),
      });
      if (response.ok) {
        const data = (await response.json()) as {
          totalInfos?: Array<{ code?: string; value?: string }>;
        };
        const marketValueStr = data.totalInfos?.find((item) => item.code === "marketValue")?.value;
        if (marketCap === null) marketCap = parseKoreanMarketValue(marketValueStr);
      }
    } catch {
      // continue
    }
  }

  // 3. Secondary for listedShares: Naver WiseReport Company Summary
  if (listedShares === null) {
    try {
      const response = await fetch(`https://navercomp.wisereport.co.kr/v2/company/c1010001.aspx?cmp_cd=${encodeURIComponent(cleanCode)}`, {
        headers: { "User-Agent": "Mozilla/5.0" },
        signal: AbortSignal.timeout(4_000),
      });
      if (response.ok) {
        const html = await response.text();
        const m = html.match(/발행주식수[\s\S]{0,100}?([0-9,]+)\s*주/);
        if (m) {
          const count = Number(m[1].replace(/,/g, ""));
          if (Number.isFinite(count) && count > 0) { listedShares = count; listedSharesSource = "exact"; }
        }
      }
    } catch {
      // continue
    }
  }

  // 4. Tertiary fallback for listedShares: calculate from marketCap / price.
  // 계열 I: 역산값은 출처를 분리해 돌려준다 — 소비처가 existingShares·희석률
  // 분모에 넣지 않게 하고, 역산값으로 시총을 재계산해 굳히지도 않는다.
  if (listedShares === null && marketCap !== null && price !== null && price > 0) {
    const calculated = Math.round(marketCap / price);
    if (calculated > 0) { listedShares = calculated; listedSharesSource = "derived-marketcap"; }
  }

  // Recalculate accurate marketCap only when price and listedShares are both exact
  if (listedSharesSource === "exact" && price !== null && listedShares !== null && price > 0 && listedShares > 0) {
    marketCap = price * listedShares;
  }

  return {
    marketCap,
    price,
    listedShares,
    listedSharesSource,
    priceSource: price !== null ? priceSource : null,
    priceAsOf: price !== null ? new Date().toISOString() : null,
  };
}

function compactDate(value: Date): string {
  return value.toISOString().slice(0, 10).replaceAll("-", "");
}

export async function fetchHistoricalClose(stockCode: string | null, reportDate: string | null): Promise<number | null> {
  if (!stockCode || !reportDate) return null;
  const cleanCode = stockCode.trim().padStart(6, "0");
  const dateMatch = reportDate.match(/(20\d{2})\D+(\d{1,2})\D+(\d{1,2})/)
    ?? reportDate.match(/^\s*(20\d{2})(\d{2})(\d{2})\s*$/);
  if (!dateMatch) return null;
  const target = `${dateMatch[1]}${String(Number(dateMatch[2])).padStart(2, "0")}${String(Number(dateMatch[3])).padStart(2, "0")}`;

  // 1. Primary: Naver FChart API (Fast, split-adjusted for last ~1,200 trading days)
  try {
    const res = await fetch(`https://fchart.stock.naver.com/sise.nhn?symbol=${encodeURIComponent(cleanCode)}&timeframe=day&count=1200&requestType=0`, {
      headers: { "User-Agent": "Mozilla/5.0" },
      signal: AbortSignal.timeout(4_000),
    });
    if (res.ok) {
      const xml = await res.text();
      const items = [...xml.matchAll(/<item\s+data="([^"]+)"/g)].map((m) => m[1]);
      for (let i = items.length - 1; i >= 0; i--) {
        const parts = items[i].split("|");
        const itemDate = parts[0];
        if (itemDate <= target) {
          const close = Number(parts[4]);
          if (Number.isFinite(close) && close > 0) {
            return close;
          }
        }
      }
    }
  } catch {
    // fallback
  }

  // 2. Secondary: Naver mobile stock chart API (Adjusted closing price - 수정주가 완벽 반영)
  const targetDate = new Date(`${target.slice(0, 4)}-${target.slice(4, 6)}-${target.slice(6, 8)}T00:00:00Z`);
  if (!Number.isNaN(targetDate.getTime())) {
    const start = new Date(targetDate);
    start.setUTCDate(start.getUTCDate() - 60);
    const end = new Date(targetDate);
    end.setUTCDate(end.getUTCDate() + 3);
    try {
      const url = new URL(`https://api.stock.naver.com/chart/domestic/item/${encodeURIComponent(cleanCode)}/day`);
      url.searchParams.set("startDateTime", `${compactDate(start)}0000`);
      url.searchParams.set("endDateTime", `${compactDate(end)}2359`);
      const response = await fetch(url, {
        headers: {
          "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
          "Referer": "https://m.stock.naver.com/",
        },
        signal: AbortSignal.timeout(4_000),
      });
      if (response.ok) {
        const rows = (await response.json()) as Array<{ localDate?: string; closePrice?: number }>;
        const eligible = rows
          .filter((row) => row.localDate && row.localDate <= target && Number.isFinite(row.closePrice))
          .sort((a, b) => String(b.localDate).localeCompare(String(a.localDate)));
        if (eligible[0]?.closePrice) {
          return eligible[0].closePrice;
        }
      }
    } catch {
      // fallback to KRX / Daum
    }
  }

  // 2. Secondary: KRX Open API (if KRX_API_KEY / KRX_AUTH_KEY / DATA_GO_KR_KEY is configured in env)
  const krxKey = process.env.KRX_API_KEY || process.env.KRX_AUTH_KEY || process.env.DATA_GO_KR_KEY;
  if (krxKey) {
    try {
      const krxUrl = new URL("https://data.krx.co.kr/comm/bldAtt/getJsonData.cmd");
      const krxRes = await fetch(krxUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/x-www-form-urlencoded",
          "AUTH_KEY": krxKey,
          "User-Agent": "Mozilla/5.0",
        },
        body: new URLSearchParams({
          bld: "dbms/MDC/STAT/standard/MDCSTAT01701",
          isuCd: cleanCode,
          strtDd: target,
          endDd: target,
        }),
        signal: AbortSignal.timeout(4_000),
      });
      if (krxRes.ok) {
        const krxData = await krxRes.json() as { output?: Array<{ TDD_CLSPRC?: string }> };
        const closeStr = krxData?.output?.[0]?.TDD_CLSPRC;
        if (closeStr) {
          const parsed = Number(closeStr.replace(/,/g, ""));
          if (Number.isFinite(parsed) && parsed > 0) return parsed;
        }
      }
    } catch {
      // fallback to Public Data Portal
    }

    try {
      const dataGoUrl = new URL("https://apis.data.go.kr/1160100/service/GetStockSecuritiesInfoService/getStockPriceInfo");
      dataGoUrl.searchParams.set("serviceKey", krxKey);
      dataGoUrl.searchParams.set("resultType", "json");
      dataGoUrl.searchParams.set("basDt", target);
      dataGoUrl.searchParams.set("likeSrtnCd", cleanCode);
      const dataGoRes = await fetch(dataGoUrl, { signal: AbortSignal.timeout(4_000) });
      if (dataGoRes.ok) {
        const json = await dataGoRes.json() as { response?: { body?: { items?: { item?: Array<{ clpr?: string }> } } } };
        const item = json.response?.body?.items?.item?.[0];
        if (item?.clpr) {
          const parsed = Number(item.clpr.replace(/,/g, ""));
          if (Number.isFinite(parsed) && parsed > 0) return parsed;
        }
      }
    } catch {
      // fallback to Daum / Naver
    }
  }

  // 2. Primary: Daum / Kakao Finance daily quotes API (Fast, multi-page lookback)
  try {
    for (let page = 1; page <= 8; page++) {
      const response = await fetch(`https://finance.daum.net/api/quote/A${cleanCode}/days?page=${page}`, {
        headers: {
          "Referer": "https://finance.daum.net",
          "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        },
        signal: AbortSignal.timeout(4_000),
      });
      if (!response.ok) break;
      const json = await response.json() as { data?: Array<{ date?: string; tradePrice?: number }> };
      const rows = json.data ?? [];
      if (rows.length === 0) break;
      for (const row of rows) {
        if (!row.date || !row.tradePrice) continue;
        const rowDate = row.date.slice(0, 10).replace(/-/g, "");
        if (rowDate <= target) {
          return row.tradePrice;
        }
      }
    }
  } catch {
    // fallback to Naver
  }

  return null;
}

export type HistoricalOhlc = {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
};

function parseHistoricalPrice(value: unknown): number | null {
  const parsed = typeof value === "number" ? value : Number(String(value ?? "").replace(/[^\d.-]/g, ""));
  return Number.isFinite(parsed) && parsed > 0 ? parsed : null;
}

export async function fetchHistoricalOhlc(
  stockCode: string | null,
  reportDate: string | null,
  windowDays = 20,
  lookbackDays = 0,
): Promise<HistoricalOhlc[]> {
  if (!stockCode || !reportDate) return [];
  const dateMatch = reportDate.match(/(20\d{2})\D+(\d{1,2})\D+(\d{1,2})/)
    ?? reportDate.match(/^\s*(20\d{2})(\d{2})(\d{2})\s*$/);
  if (!dateMatch) return [];
  const target = `${dateMatch[1]}${String(Number(dateMatch[2])).padStart(2, "0")}${String(Number(dateMatch[3])).padStart(2, "0")}`;
  const targetDate = new Date(`${target.slice(0, 4)}-${target.slice(4, 6)}-${target.slice(6, 8)}T00:00:00Z`);
  if (Number.isNaN(targetDate.getTime())) return [];
  const safeWindowDays = Math.max(1, Math.min(120, Math.trunc(windowDays)));
  const safeLookbackDays = Math.max(0, Math.min(240, Math.trunc(lookbackDays)));
  // Weekends and holidays mean that a trading-day window needs a wider
  // calendar range, especially for user-selected longer windows.
  const calendarBuffer = (safeWindowDays + safeLookbackDays) * 2 + 14;
  const start = new Date(targetDate);
  start.setUTCDate(start.getUTCDate() - calendarBuffer);
  const end = new Date(targetDate);
  end.setUTCDate(end.getUTCDate() + calendarBuffer);
  try {
    const cleanStockCode = stockCode.trim().padStart(6, "0");
    const url = new URL(`https://api.stock.naver.com/chart/domestic/item/${encodeURIComponent(cleanStockCode)}/day`);
    url.searchParams.set("startDateTime", `${compactDate(start)}0000`);
    url.searchParams.set("endDateTime", `${compactDate(end)}2359`);
    const response = await fetch(url, {
      headers: {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        "Referer": "https://m.stock.naver.com/",
      },
    });
    if (!response.ok) return [];
    const rows = (await response.json()) as Array<{
      localDate?: string;
      openPrice?: number | string;
      highPrice?: number | string;
      lowPrice?: number | string;
      closePrice?: number | string;
    }>;
    return rows
      .filter((row) => /^\d{8}$/.test(row.localDate ?? ""))
      .map((row) => ({
        date: `${row.localDate!.slice(0, 4)}-${row.localDate!.slice(4, 6)}-${row.localDate!.slice(6, 8)}`,
        open: parseHistoricalPrice(row.openPrice),
        high: parseHistoricalPrice(row.highPrice),
        low: parseHistoricalPrice(row.lowPrice),
        close: parseHistoricalPrice(row.closePrice),
      }))
      .filter((row): row is HistoricalOhlc => (
        /^\d{4}-\d{2}-\d{2}$/.test(row.date)
        && row.open !== null
        && row.high !== null
        && row.low !== null
        && row.close !== null
      ))
      .map((row) => ({
        ...row,
      }))
      .sort((a, b) => a.date.localeCompare(b.date));
  } catch {
    return [];
  }
}

async function isKospiOrKosdaq(stockCode: string): Promise<boolean> {
  const normalized = stockCode?.trim();
  if (!normalized || !/^\d{6}$/.test(normalized)) return false;
  const cached = stockExchangeCache.get(normalized);
  if (cached !== undefined) return cached;

  // 1. Check primary market stock codes master cache (KOSPI & KOSDAQ)
  try {
    const masterCodes = await fetchKospiKosdaqStockCodes();
    if (masterCodes.has(normalized)) {
      stockExchangeCache.set(normalized, true);
      return true;
    }
  } catch {
    // Continue to fallback
  }

  // 2. Query individual Naver mobile API
  try {
    const response = await fetch(`https://m.stock.naver.com/api/stock/${encodeURIComponent(normalized)}/basic`, {
      signal: AbortSignal.timeout(5_000),
      headers: {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
      },
    });
    if (response.ok) {
      const data = (await response.json()) as {
        stockExchangeName?: string;
        stockExchangeType?: { name?: string };
      };
      const exchange = data.stockExchangeName ?? data.stockExchangeType?.name ?? "";
      const listed = exchange === "KOSPI" || exchange === "KOSDAQ";
      stockExchangeCache.set(normalized, listed);
      return listed;
    }
  } catch {
    // Network failure or rate limit
  }

  // 3. Fallback: If Naver was unreachable or rate-limited, NEVER drop a valid 6-digit stock code!
  // In DART, only listed exchange companies have a 6-digit stockCode.
  return true;
}

export type DartStructuredDecisionData = {
  fundingAmount: number | null;
  exactIssuanceName: string | null;
  issueRound: string | null;
  couponRate: string | null;
  maturityRate: string | null;
  conversionPrice: number | null;
  lowestAdjustmentPrice: number | null;
  refixingFloorRate: string | null;
  newShares: number | null;
  conversionPeriod: string | null;
  paymentDate: string | null;
  maturityDate: string | null;
  newShareListingDate: string | null;
  useOfFundsItems: Array<{ purpose: string; amount: number | null }>;
  subscribers: string[];
  recipientDetails: Array<{
    name: string;
    investmentAmount: number | null;
    investmentRatio: number | null;
    largestShareholder: string | null;
    representative: string | null;
    relationship?: string | null;
  }>;
};

export async function fetchDartStructuredDecision(
  receiptNo: string,
  category: string,
  title?: string,
): Promise<DartStructuredDecisionData | null> {
  const isBond = /전환사채|CB/i.test(category) || /전환사채|CB/i.test(title ?? "");
  const isWarrant = /신주인수권부사채|BW/i.test(category) || /신주인수권부사채|BW/i.test(title ?? "");
  const isExchange = /교환사채|EB/i.test(category) || /교환사채|EB/i.test(title ?? "");
  const isPaidIncrease = /유상증자/i.test(category) || /유상증자/i.test(title ?? "");

  if (!isBond && !isWarrant && !isExchange && !isPaidIncrease) return null;

  const endpoint = isPaidIncrease
    ? "piicDecsn.json"
    : isWarrant
      ? "bdwtIsDecsn.json"
      : isExchange
        ? "exbdIsDecsn.json"
        : "cvbdIsDecsn.json";

  try {
    const url = new URL(`${DART_BASE_URL}/${endpoint}`);
    url.searchParams.set("crtfc_key", requireKey());
    url.searchParams.set("rcept_no", receiptNo);
    const res = await fetchJson<{
      status?: string;
      message?: string;
      list?: Array<Record<string, unknown>>;
    }>(url);

    if (res.status !== "000" || !Array.isArray(res.list) || res.list.length === 0) {
      return null;
    }
    const item = res.list[0];

    const parseNum = (val: unknown): number | null => {
      if (typeof val === "number" && Number.isFinite(val)) return val;
      if (typeof val === "string") {
        const parsed = Number(val.replace(/[^\d.-]/g, ""));
        if (Number.isFinite(parsed)) return parsed;
      }
      return null;
    };
    const parseStr = (val: unknown): string | null => {
      if (typeof val === "string" && val.trim() && val.trim() !== "-") return val.trim();
      return null;
    };

    const useOfFundsItems: Array<{ purpose: string; amount: number | null }> = [];
    if (isPaidIncrease) {
      const fclt = parseNum(item.fdpp_fclt);
      const op = parseNum(item.fdpp_op);
      const dbt = parseNum(item.fdpp_dbt_repay);
      const ocp = parseNum(item.fdpp_ocp_acq);
      const etc = parseNum(item.fdpp_etc);
      if (fclt && fclt > 0) useOfFundsItems.push({ purpose: "시설자금", amount: fclt });
      if (op && op > 0) useOfFundsItems.push({ purpose: "운영자금", amount: op });
      if (dbt && dbt > 0) useOfFundsItems.push({ purpose: "채무상환자금", amount: dbt });
      if (ocp && ocp > 0) useOfFundsItems.push({ purpose: "타법인 증권 취득자금", amount: ocp });
      if (etc && etc > 0) useOfFundsItems.push({ purpose: "기타자금", amount: etc });

      const issuePrice = parseNum(item.isu_prc);
      const newShares = parseNum(item.nstk_ostk_cnt);
      const fundingAmount = (issuePrice && newShares) ? issuePrice * newShares : null;
      const paymentDate = parseStr(item.pym_dt);
      const newShareListingDate = parseStr(item.nstk_lst_dt);
      const alotTarget = parseStr(item.alot_trgt);
      const subscribers = alotTarget ? [alotTarget] : [];

      return {
        fundingAmount,
        exactIssuanceName: null,
        issueRound: null,
        couponRate: null,
        maturityRate: null,
        conversionPrice: issuePrice,
        lowestAdjustmentPrice: null,
        refixingFloorRate: null,
        newShares,
        conversionPeriod: null,
        paymentDate,
        maturityDate: null,
        newShareListingDate,
        useOfFundsItems,
        subscribers,
        recipientDetails: subscribers.map((name) => ({
          name,
          investmentAmount: fundingAmount,
          investmentRatio: 100,
          largestShareholder: null,
          representative: null,
          relationship: null,
        })),
      };
    } else {
      const fclt = parseNum(item.fclt_fnd) ?? parseNum(item.fdpp_fclt);
      const op = parseNum(item.op_fnd) ?? parseNum(item.fdpp_op);
      const dbt = parseNum(item.dbt_repay_fnd) ?? parseNum(item.fdpp_dtrp);
      const ocp = parseNum(item.ocp_acq_fnd) ?? parseNum(item.fdpp_ocsa);
      const etc = parseNum(item.etc_fnd) ?? parseNum(item.fdpp_etc);
      if (fclt && fclt > 0) useOfFundsItems.push({ purpose: "시설자금", amount: fclt });
      if (op && op > 0) useOfFundsItems.push({ purpose: "운영자금", amount: op });
      if (dbt && dbt > 0) useOfFundsItems.push({ purpose: "채무상환자금", amount: dbt });
      if (ocp && ocp > 0) useOfFundsItems.push({ purpose: "타법인 증권 취득자금", amount: ocp });
      if (etc && etc > 0) useOfFundsItems.push({ purpose: "기타자금", amount: etc });

      const fundingAmount = parseNum(item.sband_is_amt) ?? parseNum(item.bd_fta);
      const exactIssuanceName = parseStr(item.sband_is_clcd) ?? parseStr(item.bd_knd);
      const couponRate = parseStr(item.sband_intrt_cpn) ?? parseStr(item.bd_intr_sf);
      const maturityRate = parseStr(item.sband_intrt_exp) ?? parseStr(item.bd_intr_ex);
      const conversionPrice = parseNum(item.sband_ex_prc) ?? parseNum(item.ex_prc);
      const lowestAdjustmentPrice = parseNum(item.sband_ex_rat_prc) ?? parseNum(item.act_mktprcfl_cvprc_lwtrsprc);
      const refixingFloorRate = parseStr(item.sband_ex_rat_rate);
      const newShares = parseNum(item.cv_stk_cnt) ?? parseNum(item.extg_stkcnt) ?? parseNum(item.nstk_isstk_cnt);
      const bgd = parseStr(item.cv_req_bgd) ?? parseStr(item.exrqpd_bgd) ?? parseStr(item.expd_bgd);
      const edd = parseStr(item.cv_req_edd) ?? parseStr(item.exrqpd_edd) ?? parseStr(item.expd_edd);
      const conversionPeriod = (bgd && edd) ? `${bgd} ~ ${edd}` : null;
      const paymentDate = parseStr(item.sband_pym_dt) ?? parseStr(item.pymd);
      const maturityDate = parseStr(item.sband_exp_dt) ?? parseStr(item.bd_mtd);
      const alotTarget = parseStr(item.alot_trgt);
      const subscribers = alotTarget ? [alotTarget] : [];

      return {
        fundingAmount,
        exactIssuanceName,
        issueRound: exactIssuanceName?.match(/(\d+)회/)?.[1] ? `${exactIssuanceName.match(/(\d+)회/)![1]}회` : null,
        couponRate,
        maturityRate,
        conversionPrice,
        lowestAdjustmentPrice,
        refixingFloorRate,
        newShares,
        conversionPeriod,
        paymentDate,
        maturityDate,
        newShareListingDate: null,
        useOfFundsItems,
        subscribers,
        recipientDetails: subscribers.map((name) => ({
          name,
          investmentAmount: fundingAmount,
          investmentRatio: 100,
          largestShareholder: null,
          representative: null,
          relationship: null,
        })),
      };
    }
  } catch {
    return null;
  }
}