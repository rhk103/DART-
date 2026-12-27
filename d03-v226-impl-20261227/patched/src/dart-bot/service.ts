import { createHmac, timingSafeEqual } from "node:crypto";
import { strictNumericCell } from "./parse/normalize";
import { decisionClearsStoredValue, decisionOverridesStoredValue, internalDecisionsOf } from "./parse/internal-decisions";
import { emptyTreasuryBondAcquisition, emptyTreasuryBondSale } from "./parse/structured-fields/treasury-bond";
import { enforceValueDomain } from "./parse/value-domain";
import {
  DISCLOSURE_DISPATCH_MAX_ATTEMPTS,
  sweepConsumesBudget,
  TELEGRAM_CHUNK_MAX_ATTEMPTS,
  UNRECOVERABLE_CHUNK_STATUS,
  UNRECOVERABLE_STATUS,
} from "./dispatch-state";
import { finalizeExtracted } from "./extracted-finalize";
import { FIELD_SOURCE_OF_DOCUMENT, fieldSourceOf, tagFieldSource } from "./extracted-provenance";
import { correctionEvidence } from "./correction-evidence";
import { hasWithdrawalEvidence } from "./funding-flow";
import { resolveListingDates } from "./parse/guards";
import { linkCorrectionOrigin } from "./correction-link";
import { repairStartDecision } from "./repair-guard";
import { discountReferencePrice } from "./derived-metrics";
import { and, asc, count, desc, eq, gt, gte, ilike, inArray, isNotNull, isNull, like, lt, max, not, notInArray, or, sql } from "drizzle-orm";
import { db, pool } from "@workspace/db";
import {
  dartBotSettings,
  dartDisclosures,
  dartEvents,
  dartCollectionRuns,
  dartDigestRuns,
  dartGeminiUsage,
  dartTelegramChunks,
  dartTelegramPollingIncidents,
  dartPowerMapBackfillState,
  dartPowerMapDisclosures,
  dartCorpCodeDirectory,
} from "@workspace/db/schema";
import { logger } from "../lib/logger";
import { summarizeStorageError } from "../lib/error-summary";
import { invalidateResponseCache } from "../lib/response-cache";
import { testDisclosureFilter } from "../lib/disclosure-filters";
import { isDigestEligibleDisclosure } from "../lib/digest-eligibility";
import { syncPowerMapEdgesForDisclosure } from "../lib/power-map-edges";
import { KST_TIME_ZONE } from "./constants";
import { applyCapitalLedgerForDisclosure } from "./capital-ledger-realtime";
import { extractCorporateAction } from "./capital-actions";
import {
  escapeHtml,
  formatKoreanDate,
  kstClock,
  kstDate,
  sanitizeTelegramHtml,
} from "./format";
import {
  analyzePowerMapFlows,
  analyzePowerMapOfficers,
  emptyExtracted,
  summarizeDisclosureWithNvidia,
  type GeminiUsageRecord,
} from "./gemini";
import { projectStoredDisclosureIssues } from "./disclosure-issues";
import { PARSER_VERSION } from "./parser-version";
import { storeRawDocument } from "./raw-documents";
// 2026-12-09 2단계 본문 선별 — 증권발행실적보고서 중 유증·CB·BW·EB·RCPS 실적만 통과시킨다.
import { classifyIssuancePerformance } from "./issuance-performance";
import { storedMessageDefectCodes } from "./stored-message-defects";
import {
  CLAIMABLE_STATUSES,
  MANUAL_REQUEUE_STATUSES,
  SKIP_REASON_CHAT_DISCONNECTED,
  SKIP_REASON_CHAT_DISCONNECTED_REALTIME,
  SKIP_REASON_DISPATCH_UNKNOWN,
  SKIP_REASON_UNLISTED,
  ensureDisclosureDispatchSchema,
  messageDefectReleaseTargets,
  quarantineReasons,
  reconcileReleasedHolds,
  releasedHoldReasons,
  releasedHoldsCover,
  recoverStuckSendingRows,
  storeReleasedHolds,
  type QuarantineIssue,
} from "./disclosure-dispatch";
import {
  EXTRACTED_FIELD_POLICY,
  guardedFields,
  mergeExtractedField,
  overrideExtractedField,
  preservedOnReplaceFields,
  restorableFields,
} from "./extracted-field-policy";
import { drainRecoveryQueue, enqueueRecovery, isRecoveryGateBlocked, listRecoveryGateStates } from "./recovery-queue";
import {
  buildSummaryForDisclosure,
  isPlaceholderSummary,
  normalizeSummaryLines,
  reconcileSummaryIssuePrice,
  toReportDateText,
} from "./summary";

export { buildSummaryForDisclosure, isPlaceholderSummary, resolveFundingAmount } from "./summary";
import {
  cleanTrusteePhrase,
  formatShareholderText,
  isBondResaleTitle,
  isPriceAdjustmentTitle,
  isTreasuryBondAcquisitionTitle,
  isTreasuryBondSaleTitle,
  renderDisclosure,
  roundLookupKey,
  roundNumber,
  stripTrusteeNotation,
  treasuryBondType,
  usableIssuanceName,
} from "./renderers";
// 기존 호출처(`service.mjs`의 renderDisclosure·formatPaperCompanyWarning 등)를 그대로 유지한다.
export * from "./renderers";
import { loadExtractionOverride } from "./extraction-overrides";

/**
 * 텔레그램 `사채별 미상환 내역` 블록의 데이터 원천 — 자본 원장(`company_bond_tranches`).
 *
 * 렌더러(`renderDisclosure`)는 순수 함수로 남기고, DB 조회는 이 함수가 맡는다(2026-11-27).
 * 회사 식별은 corp_code → 종목코드 → 법인명(유일 일치) 순으로 좁힌다.
 *
 * P0-4(2026-12-05): 반환값을 3상태로 나눈다 — 회차 배열 / `"unavailable"`(조회 실패) /
 * 빈 배열(조회는 됐고 회차가 없음). 예전에는 실패도 `[]`이어서 렌더러가 `미상환 사채권 없음`을
 * **단정**했다(ROOT-PROBLEMS R6-c). 실패와 '없음'은 다른 사실이고, DB 일시 장애가 사실과 다른
 * 문장을 만들면 안 된다.
 */
async function loadLedgerBondTranchesWithState(input: {
  corpCode?: string | null;
  stockCode?: string | null;
  corpName?: string | null;
}): Promise<{ tranches: LedgerBondTranche[]; state: LedgerBondTranchesState }> {
  const queryDate = todayKstIso();
  const corpCodeInput = /^\d{8}$/.test((input.corpCode ?? "").trim()) ? (input.corpCode ?? "").trim() : "";
  const stockCode = (input.stockCode ?? "").trim();
  const corpName = (input.corpName ?? "").trim();
  try {
    // D-049-6: 회사 식별(종목코드→법인명, 유일 일치)과 회차 조회를 CTE 한 쿼리로 합친다.
    const { rows } = await pool.query<{
      identified_corp_code: string | null;
      bond_kind: string | null;
      round_no: number | null;
      round_instance: number | null;
      issue_date: string | null;
      maturity_date: string | null;
      outstanding_amount: string | null;
      issued_amount: string | null;
      current_conversion_price: string | null;
      floor_price: string | null;
      potential_shares: string | null;
      surface_rate: string | null;
      maturity_rate: string | null;
      investors: unknown;
      status: string | null;
      verification_status: string | null;
      verification_reason: string | null;
      source_receipt_no: string | null;
      terms_detail: Record<string, unknown> | null;
    }>(
      `with stock_candidates as (
         select distinct corp_code from dart_corp_code_directory
          where $2 <> '' and stock_code = $2
       ), name_candidates as (
         select distinct corp_code from dart_corp_code_directory
          where $3 <> '' and corp_name = $3
       ), identified as (
         select case
           when $1 <> '' then $1
           when (select count(*) from stock_candidates) = 1 then (select corp_code from stock_candidates)
           when (select count(*) from name_candidates) = 1 then (select corp_code from name_candidates)
           else null
         end as corp_code
       )
       select i.corp_code as identified_corp_code,
              t.bond_kind, t.round_no, t.round_instance,
              to_char(t.issue_date, 'YYYY-MM-DD') as issue_date,
              to_char(t.maturity_date, 'YYYY-MM-DD') as maturity_date,
              t.outstanding_amount::text as outstanding_amount,
              t.issued_amount::text as issued_amount,
              t.current_conversion_price::text as current_conversion_price,
              t.floor_price::text as floor_price,
              t.potential_shares::text as potential_shares,
              t.surface_rate, t.maturity_rate, t.investors, t.status,
              t.verification_status, t.verification_reason, t.source_receipt_no, t.terms_detail
         from identified i
         left join company_bond_tranches t
           on t.corp_code = i.corp_code
          and (t.outstanding_amount is null or t.outstanding_amount > 0)
          and coalesce(t.status, 'active') not in ('matured', 'redeemed', 'withdrawn')
        order by t.bond_kind, t.round_no, t.round_instance`,
      [corpCodeInput, stockCode, corpName],
    );
    if (!rows[0]?.identified_corp_code) {
      logger.warn(
        {
          area: "capital_ledger",
          reason: "corp_identify_failed",
          stockCode: input.stockCode ?? null,
          corpName: input.corpName ?? null,
        },
        "capital ledger skipped: corporation not identified",
      );
      return { tranches: [], state: { kind: "corp-unidentified", queryDate } };
    }
    const trancheRows = rows.filter((row) => row.bond_kind !== null);
    const kindOf = (value: string): LedgerBondTranche["bondKind"] | null =>
      value === "CB" || value === "BW" || value === "EB" || value === "RCPS" ? value : null;
    const todayIso = todayKstIso();
    const tranches: LedgerBondTranche[] = trancheRows.flatMap((row) => {
      const bondKind = row.bond_kind ? kindOf(row.bond_kind) : null;
      if (!bondKind) return [];
      // 2026-11-30 — 만기가 지난 회차는 잔존 사채 목록·합계에서 아예 빼어낸다(사용자 지시).
      // 원시 원장 테이블은 그대로 두고 표출 단계에서만 거른다.
      if (isMaturedTranche(row.maturity_date, todayIso)) return [];
      const listing = (row.terms_detail?.outstandingListing ?? null) as Record<string, unknown> | null;
      const investors = Array.isArray(row.investors)
        ? row.investors
          .filter((investor): investor is Record<string, unknown> => Boolean(investor) && typeof investor === "object")
          .map((investor) => ({
            name: String(investor.name ?? "").trim(),
            amount: investor.investmentAmount === null || investor.investmentAmount === undefined
              ? null
              : Number(investor.investmentAmount),
          }))
          .filter((investor) => investor.name)
        : [];
      const numeric = (value: string | null) => value === null ? null : Number(value);
      const scope = row.terms_detail?.investorsScope;
      // 2026-12-03: 자기사채 보유분 — 유통(기본 잔액)과 나눠 보여 준다.
      const rawTreasury = (row.terms_detail?.treasuryPosition ?? null) as Record<string, unknown> | null;
      const treasuryNumber = (key: string): number | null => {
        const value = rawTreasury?.[key];
        return typeof value === "number" && Number.isFinite(value) ? value : null;
      };
      const treasuryCirculating = treasuryNumber("circulating");
      const treasuryHeld = treasuryNumber("treasuryHeld");
      const treasuryTotal = treasuryNumber("total");
      const treasuryPosition = treasuryCirculating !== null && treasuryHeld !== null && treasuryTotal !== null
        ? {
          circulating: treasuryCirculating,
          treasuryHeld,
          total: treasuryTotal,
          cancellationPlanned: rawTreasury?.cancellationPlanned === true,
        }
        : null;
      return [{
        bondKind,
        roundNo: Number(row.round_no ?? 0),
        roundInstance: row.round_instance ?? 1,
        issueDate: row.issue_date,
        maturityDate: row.maturity_date,
        issuedAmount: numeric(row.issued_amount),
        outstandingAmount: numeric(row.outstanding_amount),
        currentConversionPrice: numeric(row.current_conversion_price),
        floorPrice: numeric(row.floor_price),
        potentialShares: numeric(row.potential_shares),
        surfaceRate: row.surface_rate,
        maturityRate: row.maturity_rate,
        investors,
        investorsScope: scope === "document" ? "document" : "round",
        status: row.status ?? "active",
        verificationStatus: row.verification_status ?? "verified",
        verificationReason: row.verification_reason,
        asOfDate: typeof listing?.asOfDate === "string" ? listing.asOfDate : null,
        conversionPeriod: typeof listing?.conversionPeriod === "string" ? listing.conversionPeriod : null,
        sourceReceiptNo: row.source_receipt_no,
        treasuryPosition,
      }];
    });
    // 원시 행은 있으나 만기 등으로 전부 걸러졌으면 filtered-empty로 구분한다(364 §3-1).
    const state: LedgerBondTranchesState = tranches.length > 0
      ? { kind: "rows", queryDate }
      : trancheRows.length > 0
        ? { kind: "filtered-empty", queryDate }
        : { kind: "empty", queryDate };
    return { tranches, state };
  } catch (error) {
    logger.warn({ err: error }, "Ledger bond tranche lookup failed");
    return { tranches: [], state: { kind: "unavailable", queryDate } };
  }
}

/**
 * 기존 API 호출처(routes/public·admin/reports)용 어댑터 — 반환 계약(배열/"unavailable") 유지.
 * 새 상태 계약은 렌더 경로 한정이다(364 §2-3).
 */
export async function loadLedgerBondTranches(input: {
  corpCode?: string | null;
  stockCode?: string | null;
  corpName?: string | null;
}): Promise<LedgerBondTranche[] | "unavailable"> {
  const { tranches, state } = await loadLedgerBondTranchesWithState(input);
  return state.kind === "unavailable" ? "unavailable" : tranches;
}

/** 공시 1건에 원장 회차를 붙인다(렌더러는 순수 함수 유지). */
export async function attachLedgerBondTranches(
  disclosure: ProcessedDisclosure,
): Promise<ProcessedDisclosure> {
  const { tranches, state } = await loadLedgerBondTranchesWithState({
    corpCode: (disclosure as { corpCode?: string | null }).corpCode ?? null,
    stockCode: disclosure.stockCode ?? null,
    corpName: disclosure.corpName ?? null,
  });
  // 빈 배열·식별 실패·미첨부를 뭉개지 않고 상태를 렌더러까지 전달한다(364 §3-1).
  return {
    ...disclosure,
    ledgerBondTranches: tranches,
    ledgerBondTranchesState: state,
    ledgerBondTranchesUnavailable: state.kind === "unavailable",
  };
}

/** `사채별 미상환 내역`까지 채운 렌더 — 발송·미리보기·재발송이 모두 이 경로를 쓴다. */
export async function renderDisclosureWithLedger(
  disclosure: ProcessedDisclosure,
  options: { audience?: "internal" | "public" } = {},
): Promise<string> {
  // D-049-6: 원장 조회와 보정값 조회를 병렬로 돌린다.
  // P3-1(Stage E-2): 추출값 보정은 렌더 코드 상수가 아니라 DB 표(`dart_extraction_overrides`)에서
  // 읽는다. 렌더러는 동기·순수 함수로 남기고, 표 조회는 여기(비동기 진입점)가 맡는다.
  const [withLedger, extractionOverride] = await Promise.all([
    attachLedgerBondTranches(disclosure),
    loadExtractionOverride(disclosure.receiptNo),
  ]);
  return renderDisclosure(
    options.audience === "public" ? { ...withLedger, renderAudience: "public" } : withLedger,
    { extractionOverride },
  );
}


// [Zero-Pollution Policy] All hardcoded company dictionaries removed.
// All information must be dynamically searched from DART at runtime.
export const KNOWN_PAST_BOND_LOWEST_PRICES: Record<string, Record<number, number>> = {};

/**
 * P1-1(2026-12-05): `dart_disclosures.extracted`를 쓰는 **유일한 투영 함수**.
 *
 * 왜 필요한가 —
 *   `extracted` 하나에서 파생물 7종(텔레그램 본문·요약·자본 원장·세력지도 표·엣지·게이트 표시·이벤트)이
 *   만들어지는데, 쓰기 경로가 17곳으로 흩어져 있었고 그중 2곳만 본문을 다시 그렸다. 한 곳을 고치면
 *   나머지가 옛 규칙으로 값을 다시 만들어 "같은 공시가 화면·텔레그램·원장에서 다르게 보이는" 결함이
 *   반복됐다(ROOT-PROBLEMS R1). 그래서 저장 순서를 이 함수 안에 고정한다.
 *
 *     ① 저장 직전 게이트(정합성 → 저장 게이트)  ② 본문 재렌더  ③ 저장  ④ 세력지도 엣지  ⑤ 자본 원장
 *
 * 쓰기 지점은 이 함수만 사용한다. 다른 파일에서 `dartDisclosures.set({ extracted })`를 직접 쓰면
 * `test/extracted-persist-guard.test.mjs`가 실패한다(기계적 강제).
 */
export type PersistExtractedOptions = {
  /** 호출처 라벨 — 로그와 원장 반영 이유로 남는다. */
  source: string;
  /** 원문 평문 — 게이트의 원문 대조(희석률·대상자 표)에 쓴다. 없으면 숫자만으로 판정한다. */
  documentText?: string | null;
  /** 정합성·저장 게이트를 적용한다(기본 true). 이미 게이트를 거친 값을 그대로 복원할 때만 끈다. */
  applyGuards?: boolean;
  /** 텔레그램 본문(`messageHtml`)을 다시 그린다(기본 true). */
  rerenderBody?: boolean;
  /** 세력지도 엣지·표를 다시 만든다(기본 true, 비동기·멱등). */
  syncPowerMap?: boolean;
  /** 자본 원장을 다시 만든다(기본 true, 비동기·멱등). */
  applyLedger?: boolean;
  /** 본문 렌더에만 쓸 값(저장값과 다를 때 — 예: 보정 잔존 필드). */
  renderExtracted?: ExtractedDisclosure;
  /** 낙관적 잠금: 이 값과 저장값이 같을 때만 갱신한다. */
  expectedExtracted?: unknown;
  /** 트랜잭션 실행기(넘기면 그 트랜잭션 안에서 UPDATE). */
  exec?: Pick<typeof db, "update">;
  /** 실행기를 넘긴 경우 커밋 뒤로 투영(엣지·원장)을 미룬다. 결과의 runProjections를 호출해야 한다. */
  deferProjections?: boolean;
  /**
   * 이미 그린 본문을 그대로 저장한다 — 발송한 **그 문자열**을 DB에도 남겨야 할 때(수집 발송 경로).
   * 넘기지 않으면 `rerenderBody`에 따라 이 함수가 그린다.
   */
  messageHtml?: string | null;
};

export type PersistExtractedResult = {
  /** 낙관적 잠금에 걸리지 않고 실제로 갱신됐는가. */
  updated: boolean;
  messageHtml: string | null;
  runProjections: () => void;
};

/** persistExtracted가 읽는 최소 행 모양 — 호출처가 전체 행을 들고 있지 않아도 된다. */
export type PersistableDisclosureRow = Pick<
  typeof dartDisclosures.$inferSelect,
  "id" | "receiptNo" | "title" | "category" | "corpName" | "corpCode" | "stockCode" | "reportDate" | "marketCap" | "summary" | "impactLevel" | "impactReasons" | "dartUrl"
>;

/**
 * 검증 사실을 통합 표(`dart_disclosure_issues`)에 투영한다 — 저장을 막지 않는다(P2-3).
 *
 * 게이트·가드가 남긴 `gateIssues`와 옛 `invariants` 잔재를 접수번호 단위로 다시 쓴다.
 * 실패는 로그로 남긴다 — 표를 못 써도 공시 저장·발송은 계속된다(부가 정보).
 */
function projectDisclosureIssues(receiptNo: string, extracted: ExtractedDisclosure, source: string): void {
  void projectStoredDisclosureIssues(receiptNo, extracted)
    .then(({ error }) => {
      if (error) logger.warn({ err: error, receiptNo, source }, "disclosure issues projection failed");
    })
    .catch((error: unknown) => {
      logger.warn({ err: error, receiptNo, source }, "disclosure issues projection failed");
    });
}

export async function persistExtracted(
  row: PersistableDisclosureRow,
  extracted: ExtractedDisclosure,
  options: PersistExtractedOptions,
): Promise<PersistExtractedResult> {
  // `parser_version`·`extracted_at` 열은 이 함수가 쓴다 — 호출 전에 한 번 보장한다(멱등·캐시).
  await ensureDisclosureDispatchSchema();
  const guardContext = {
    title: row.title,
    category: row.category,
    documentText: options.documentText ?? null,
  };
  if (options.applyGuards !== false) {
    // 2026-12-07 P0-4: 수집·재파싱과 같은 **정규화 → 게이트** 순서(단일 마무리 지점).
    // 시세 문맥이 없는 저장 경로라 파생값 재계산은 생략한다(기존 할인율을 지우지 않는다).
    finalizeExtracted(extracted, { ...guardContext, market: null });
  }
  // 계열 1(2026-12-10): 값 도메인 검사는 게이트와 **별개**다. `applyGuards:false`(이미 게이트를 거친
  // 값의 복원)·재발송도 이 지점을 지나므로, 가격(전환가액·발행가)·주식수의 0이 저장되는 마지막 문을 닫는다.
  // 금액의 0(잔액 0)은 값이므로 그대로 남고, 버린 값의 사유는 `gateIssues`에 info로 붙는다.
  enforceValueDomain(extracted as unknown as Record<string, unknown>);
  let messageHtml: string | null = null;
  if (options.messageHtml !== undefined) {
    // 호출처가 이미 그린(그리고 발송한) 본문 — 다시 그리면 저장본과 발송본이 갈라진다.
    messageHtml = options.messageHtml;
  } else if (options.rerenderBody !== false) {
    messageHtml = await renderDisclosureWithLedger({
      receiptNo: row.receiptNo,
      corpCode: row.corpCode ?? null,
      receiptDate: null,
      reportDate: row.reportDate,
      title: row.title,
      corpName: row.corpName,
      stockCode: row.stockCode,
      filerName: row.corpName,
      reportUrl: row.dartUrl,
      category: (row.category as string) || "자금조달",
      marketCap: row.marketCap === null ? null : Number(row.marketCap),
      extracted: options.renderExtracted ?? extracted,
      summary: row.summary,
      impactLevel: (row.impactLevel ?? "pending") as ProcessedDisclosure["impactLevel"],
      impactReasons: Array.isArray(row.impactReasons) ? row.impactReasons : [],
    });
  }
  const exec = options.exec ?? db;
  const where = options.expectedExtracted === undefined
    ? eq(dartDisclosures.id, row.id)
    : and(
      eq(dartDisclosures.id, row.id),
      sql`${dartDisclosures.extracted} = ${JSON.stringify(options.expectedExtracted)}::jsonb`,
    );
  const updatedRows = await exec.update(dartDisclosures)
    .set(messageHtml === null
      ? { extracted, parserVersion: PARSER_VERSION, extractedAt: new Date() }
      : { extracted, messageHtml, parserVersion: PARSER_VERSION, extractedAt: new Date() })
    .where(where)
    .returning({ id: dartDisclosures.id });
  const updated = Boolean(updatedRows[0]);
  const releaseTargets = () => [
    ...quarantineReasons(extracted.gateIssues),
    // 본문 빈값 오표기(④)도 해제 대상이다 — 본문이 그대로면 해제 집합을 유지한다(V-04).
    ...messageDefectReleaseTargets(storedMessageDefectCodes(messageHtml)),
  ];
  if (updated && !options.exec) {
    // CP-07: 재파싱·재처리로 게이트 사유가 바뀌었으면 옛 해제 집합을 지운다 —
    // 관리자가 해제한 것은 **그때의 사유**이지, 나중에 새로 생긴 결함까지 덮는 면죄부가 아니다.
    // `exec`(트랜잭션) 경로에서는 돌리지 않는다: 그 트랜잭션이 이미 같은 행을 잠그고 있어
    // 별도 커넥션의 UPDATE가 락을 기다리다 스스로 멈춘다 — 대신 커밋 뒤 `runProjections`가 맡는다.
    await reconcileReleasedHolds(row.id, releaseTargets())
      .catch((error: unknown) => logger.warn({ err: error, id: row.id }, "released-holds reconcile failed"));
  }
  // 파생물 반영은 요청 응답을 막지 않는다(예전 경로와 같은 비동기 방식). 둘 다 멱등이다.
  const runProjections = (): void => {
    if (!updated) return;
    // 트랜잭션(exec) 경로의 해제 집합 정리는 **커밋 뒤** 여기서 한다(위 주석의 락 문제).
    if (options.exec) {
      void reconcileReleasedHolds(row.id, releaseTargets())
        .catch((error: unknown) => logger.warn({ err: error, id: row.id }, "released-holds reconcile failed"));
    }
    // P2-3: 저장 트랜잭션이 커밋된 뒤에만 통합 표를 투영한다(롤백된 저장의 검증 사실을 남기지 않는다).
    projectDisclosureIssues(row.receiptNo, extracted, options.source);
    if (options.syncPowerMap !== false) {
      void syncPowerMapEdgesForDisclosure(row.id).catch((error: unknown) => {
        logger.warn({ err: error, id: row.id, source: options.source }, "persistExtracted power-map sync failed");
      });
    }
    if (options.applyLedger !== false) {
      void applyCapitalLedgerForDisclosure(pool, {
        corpCode: row.corpCode ?? null,
        corpName: row.corpName,
        stockCode: row.stockCode,
      }, options.source).catch((error: unknown) => {
        logger.warn({ err: error, id: row.id, source: options.source }, "persistExtracted ledger sync failed");
      });
    }
  };
  if (!options.deferProjections) runProjections();
  return { updated, messageHtml, runProjections };
}

/**
 * 발송 전 저장 결과 — 저장(`queued`)까지 끝났고, 게이트가 심각 결함을 잡았는지 함께 돌려준다.
 * 2026-12-07 P1-1: 발송은 **이 함수 뒤에만** 일어난다(저장 선행).
 */
export type StoredForDispatch = {
  id: number;
  created: boolean;
  quarantined: boolean;
  quarantineReasons: QuarantineIssue[];
  /** `hold`이지만 핵심 수치 밖이라 발송을 막지 않은 사유 — 화면·이벤트에 확인 필요로 남는다. */
  releasedReasons: QuarantineIssue[];
  /** 이전에 격리됐던 행이 게이트 재검증으로 풀렸는가(자동 해제). */
  released: boolean;
};

/** 발송에 필요한, 행이 이미 들고 있는 값들 — `persistExtracted`의 문맥(행)으로 쓸 최소 모양. */
function dispatchRowOf(
  id: number,
  disclosure: ProcessedDisclosure,
): PersistableDisclosureRow {
  return {
    id,
    receiptNo: disclosure.receiptNo,
    title: disclosure.title,
    category: disclosure.category,
    corpName: disclosure.corpName,
    corpCode: disclosure.corpCode ?? null,
    stockCode: disclosure.stockCode,
    reportDate: disclosure.reportDate,
    marketCap: disclosure.marketCap === null || disclosure.marketCap === undefined ? null : String(disclosure.marketCap),
    summary: disclosure.summary,
    impactLevel: disclosure.impactLevel,
    impactReasons: disclosure.impactReasons,
    dartUrl: disclosure.reportUrl,
  };
}

/**
 * 수집·재처리 공통 저장 단계 — **발송보다 먼저** 행을 남긴다(2026-12-07 P1-1, ROOT-PROBLEMS R7).
 *
 * 종전에는 발송 뒤에 insert/update 해서, insert가 실패하면 보낸 메시지가 DB에 없어 다음 폴링이
 * 같은 공시를 다시 보냈다. 이제 저장이 먼저고, 저장된 값(게이트 결과 포함)으로 발송 여부를 정한다.
 *
 * 추출값(`extracted`)은 `persistExtracted`만 쓴다 — 이 함수도 그 경로만 탄다.
 * 자본 원장은 여기서 돌리지 않는다(`applyLedger: false`): 수집 CLI는 사이클이 끝나면 프로세스가
 * 종료되므로, 원장 반영 시점은 호출부가 정하고 기다린다(비동기 투영은 프로세스 종료와 함께 사라진다).
 */
export async function storeDisclosureForDispatch(
  disclosure: ProcessedDisclosure,
  options: { keywords: string[]; messageHtml: string | null; source: string },
): Promise<StoredForDispatch> {
  await ensureDisclosureDispatchSchema();
  const matchedKeywords = options.keywords.filter((keyword) =>
    disclosure.title.toLocaleLowerCase().includes(keyword.toLocaleLowerCase()));
  const metadata = {
    reportDate: disclosure.reportDate,
    title: disclosure.title,
    category: disclosure.category,
    corpName: disclosure.corpName,
    corpCode: disclosure.corpCode ?? null,
    categoryCode: disclosureCategoryCode(disclosure.category),
    stockCode: disclosure.stockCode,
    marketCap: disclosure.marketCap?.toString() ?? null,
    impactLevel: disclosure.impactLevel,
    impactReasons: disclosure.impactReasons,
    summary: disclosure.summary,
    matchedKeywords,
    relatedLinks: disclosure.extracted.relatedDisclosures,
    dartUrl: disclosure.reportUrl,
  };
  const existing = await db.select({ id: dartDisclosures.id, status: dartDisclosures.status, releasedHolds: dartDisclosures.releasedHolds })
    .from(dartDisclosures)
    .where(eq(dartDisclosures.receiptNo, disclosure.receiptNo))
    .limit(1);
  let id: number;
  let created = false;
  let previousStatus: string | null = null;
  let previousReleasedHolds: string[] | null = null;
  if (existing[0]) {
    id = existing[0].id;
    previousStatus = existing[0].status;
    previousReleasedHolds = existing[0].releasedHolds ?? null;
    // 이미 보냈거나(sent)·선점 중이거나(sending)·일부 실패(partial_failed)·복구 불가(unrecoverable)인
    // 행의 상태는 건드리지 않는다. `unrecoverable`을 빼면 재수집이 그 행을 `queued`로 되돌려
    // "복구 불가" 판정이 사라지고 스위퍼가 같은 행을 다시 집는다(계열 2).
    //
    // `quarantined`는 **재검증으로 풀 수 있다** (2026-12-07 5단계): 같은 공시를 다시 저장할 때 게이트가
    // 새로 돌고, 핵심 수치 위반이 사라졌으면 `queued`로 되돌린다. 영구 격리는 파서를 고쳐도 그 공시가
    // 영원히 발송되지 않는다는 뜻이라, 격리 기준을 정교화한 지금은 재검증 경로가 있어야 한다.
    const keepStatus = ["sent", "sending", "partial_failed", UNRECOVERABLE_STATUS].includes(existing[0].status);
    await db.update(dartDisclosures)
      .set(keepStatus
        ? metadata
        : {
          ...metadata,
          status: existing[0].status === "quarantined" ? "quarantined" : "queued",
          // 계열 2(2026-12-11): 다시 저장된 행은 **새 예산**을 받는다. 재수집·재파싱이 값을 갱신했는데
          // 옛 실패 횟수가 남아 있으면 새 값으로도 한 번도 나가지 못하고 곧바로 종결될 수 있다.
          dispatchAttempts: 0,
        })
      .where(eq(dartDisclosures.id, id));
  } else {
    const inserted = await db.insert(dartDisclosures).values({
      receiptNo: disclosure.receiptNo,
      ...metadata,
      extracted: {},
      messageHtml: null,
      telegramMessageId: null,
      sentAt: null,
      status: "queued",
    }).onConflictDoNothing({ target: dartDisclosures.receiptNo }).returning({ id: dartDisclosures.id });
    if (inserted[0]) {
      id = inserted[0].id;
      created = true;
    } else {
      // 동시 수집(수집기·서버 폴러가 같은 접수번호를 동시에 봤다) — 그 행을 이어서 쓴다.
      const again = await db.select({ id: dartDisclosures.id })
        .from(dartDisclosures)
        .where(eq(dartDisclosures.receiptNo, disclosure.receiptNo))
        .limit(1);
      if (!again[0]) throw new Error(`저장 직후 행을 찾지 못했습니다: ${disclosure.receiptNo}`);
      id = again[0].id;
      await db.update(dartDisclosures).set(metadata).where(eq(dartDisclosures.id, id));
    }
  }

  const persisted = await persistExtracted(dispatchRowOf(id, disclosure), disclosure.extracted, {
    source: options.source,
    // 2026-12-07 P1-1: 파싱한 그 원문을 넘겨 게이트를 **같은 문맥**으로 다시 돌린다. 문맥이 없으면
    // 발행제비용·순조달금액처럼 원문 문장으로 설명되는 사유가 hold로 승격된다.
    documentText: disclosure.documentText ?? null,
    messageHtml: options.messageHtml,
    applyLedger: false,
    deferProjections: true,
    // 2026-12-09 (클로드 감사 2차): 저장 시 2차 finalize가 본문 렌더 뒤 희석률을 되돌려 DB≠발송본문이
    // 되던 문제는 `normalizeDilution`을 **멱등**하게 만들어 닫았다(이미 계산값과 ±1.5%p 안이면
    // 건드리지 않는다). 게이트 자체는 그대로 둔다 — 저장 직전 위반이 있으면 여기서 잡아야 한다.
  });
  if (!persisted.updated) throw new Error(`공시 추출값을 저장하지 못했습니다: ${disclosure.receiptNo}`);

  const reasons = quarantineReasons(disclosure.extracted.gateIssues);
  const releasedReasons = releasedHoldReasons(disclosure.extracted.gateIssues);
  let released = false;
  // V-04(a)(2026-12-09): 관리자가 해제한 사유만 남아 있으면 **다시 격리하지 않는다.**
  // 종전에는 저장 경로가 `released_holds`를 안 보고 같은 사유로 재격리해 "해제 → 재격리" 루프가 됐다.
  const releasedByManager = reasons.length > 0 && releasedHoldsCover(previousReleasedHolds, reasons);
  if (reasons.length > 0 && !releasedByManager) {
    // 2026-12-08 ①: **`sending`을 덮지 않는다.** 수집기와 서버 폴러가 같은 공시를 동시에 볼 때,
    // 다른 주자가 이미 선점해 보내는 중인 행을 무조건 격리로 바꾸면 발송 중 상태가 사라지고
    // 성공 기록(`markDisclosureSent`)이 사유를 덮어쓰며 중복·유실의 창이 열렸다.
    const quarantined = await markDisclosureQuarantined(id);
    if (!quarantined) {
      logger.info(
        { id, receiptNo: disclosure.receiptNo, codes: reasons.map((issue) => issue.code) },
        "Quarantine skipped: row is already sent or being sent",
      );
      // CP-03: 이미 보낸·보내는 중인 행은 상태를 덮지 않지만, **새 보류 사유가 생긴 사실**은
      // 이벤트로 남겨야 화면에서 보인다(조용한 보류는 아무도 볼 수 없다).
      await recordEvent({
        receiptNo: disclosure.receiptNo,
        sourceIdentifiers: {
          corpCode: disclosure.corpCode ?? null,
          stockCode: disclosure.stockCode,
          reportDate: disclosure.reportDate,
          receiptDate: null,
          filerName: disclosure.corpName,
          corpName: disclosure.corpName,
          title: disclosure.title,
        },
        corpName: disclosure.corpName,
        title: disclosure.title,
        status: "skipped",
        eventType: "post_send_gate_hold",
        reason: `이미 배달된 공시를 다시 저장했더니 새 검증 보류 사유가 생겼습니다 — ${reasons.map((issue) => issue.code).join(", ")}`,
      }).catch((error: unknown) => logger.warn({ err: error, id }, "post-send gate hold event failed"));
    }
  } else if (previousStatus === "quarantined") {
    // 재검증 통과(또는 관리자 해제 사유만 남음) — 다시 발송 대상으로 돌린다.
    await db.update(dartDisclosures).set({ status: "queued" })
      .where(and(eq(dartDisclosures.id, id), eq(dartDisclosures.status, "quarantined")));
    released = true;
    logger.info({ id, receiptNo: disclosure.receiptNo, releasedByManager }, "Quarantine released after gate reverification");
  }
  if (releasedByManager) {
    logger.info(
      { id, receiptNo: disclosure.receiptNo, codes: reasons.map((issue) => issue.code) },
      "Released hold reasons kept — no re-quarantine",
    );
  }
  if (releasedReasons.length > 0) {
    logger.info(
      { id, receiptNo: disclosure.receiptNo, codes: releasedReasons.map((issue) => issue.code) },
      "Hold issues outside core numbers recorded without blocking dispatch",
    );
  }
  // 파생물(검증 사실·세력지도 엣지)은 커밋 뒤에 반영한다.
  persisted.runProjections();
  return { id, created, quarantined: reasons.length > 0 && !releasedByManager, quarantineReasons: reasons, releasedReasons, released };
}

/**
 * 원자적 발송 선점 — 한 행을 **한 주자만** `sending`으로 바꾼다.
 * 행이 돌아오지 않으면 다른 프로세스가 이미 보냈거나(`sent`) 선점했거나(`sending`) 격리된 것이다.
 *
 * 계열 2(2026-12-11): 선점은 곧 **발송 시도 1회**다 — 같은 문장에서 `dispatch_attempts`를 1 늘린다.
 * 상한(`DISCLOSURE_DISPATCH_MAX_ATTEMPTS`)에 닿은 행은 선점 자체가 되지 않는다(상태는 그대로).
 * 상한 판정 뒤의 종결 전이는 `dispatchStoredDisclosure`가 한다(자동 경로의 유일한 관문).
 */
export async function claimDisclosureForDelivery(
  id: number,
  options: { allowDispatchUnknown?: boolean } = {},
): Promise<boolean> {
  await ensureDisclosureDispatchSchema();
  const claimed = await db.update(dartDisclosures)
    .set({
      status: "sending",
      dispatchStartedAt: new Date(),
      dispatchAttempts: sql`${dartDisclosures.dispatchAttempts} + 1`,
    })
    .where(and(
      eq(dartDisclosures.id, id),
      inArray(dartDisclosures.status, [...CLAIMABLE_STATUSES]),
      // D-047: 도착 여부를 모르는 행은 자동 경로가 다시 선점하지 않는다.
      ...(options.allowDispatchUnknown
        ? []
        : [sql`coalesce(${dartDisclosures.skipReason}, '') <> ${SKIP_REASON_DISPATCH_UNKNOWN}`]),
      lt(dartDisclosures.dispatchAttempts, DISCLOSURE_DISPATCH_MAX_ATTEMPTS),
    ))
    .returning({ id: dartDisclosures.id });
  return claimed.length > 0;
}

/**
 * 선점이 실패한 행이 **시도 상한 때문에** 막힌 것인가 — 다른 주자가 보냈거나 보내는 중인 것과 구분한다.
 */
async function isDispatchAttemptsExhausted(id: number): Promise<boolean> {
  const rows = await db.select({ status: dartDisclosures.status, attempts: dartDisclosures.dispatchAttempts })
    .from(dartDisclosures).where(eq(dartDisclosures.id, id)).limit(1);
  const row = rows[0];
  return Boolean(
    row
    && (CLAIMABLE_STATUSES as readonly string[]).includes(row.status)
    && row.attempts >= DISCLOSURE_DISPATCH_MAX_ATTEMPTS,
  );
}

/** 발송 성공 기록 — 텔레그램 메시지 id·시각과 상태를 한 번에 남긴다. */
export async function markDisclosureSent(id: number, telegramMessageId: number | null): Promise<void> {
  await db.update(dartDisclosures)
    .set({
      status: "sent",
      telegramMessageId,
      sentAt: new Date(),
      dispatchStartedAt: null,
      // 보냈으니 해제 기록·건너뜀 사유는 의미가 없다 — 다음 재파싱이 새 사실로만 판정하게 지운다.
      releasedHolds: null,
      skipReason: null,
    })
    .where(eq(dartDisclosures.id, id));
}

/** 발송 실패 기록 — 다음 폴링이 다시 시도할 수 있는 `failed`로 둔다(저장된 `messageHtml`은 보존). */
export async function markDisclosureFailed(id: number): Promise<void> {
  await db.update(dartDisclosures)
    .set({ status: "failed", dispatchStartedAt: null })
    .where(eq(dartDisclosures.id, id));
}

/**
 * 발송 대상 아님(비상장·채팅 미연결·중복 선점 실패) — 행은 남기고 `skipped`로 둔다.
 * `reason`은 **왜** 건너뛲는지다(CP-04): 실시간 채팅 미연결은 재연결 후 스위퍼가 다시 보내지만
 * 비상장·중복은 다시 보낼 대상이 아니다. 같은 `skipped`로 섞으면 둘을 구분할 수 없다.
 */
export async function markDisclosureSkipped(id: number, reason?: string | null): Promise<void> {
  await db.update(dartDisclosures)
    .set({
      status: "skipped",
      dispatchStartedAt: null,
      ...(reason === undefined ? {} : { skipReason: reason }),
    })
    .where(and(eq(dartDisclosures.id, id), inArray(dartDisclosures.status, ["queued", "sending"])));
}

/**
 * 관리자 '강제 재발송' — 이미 보냈거나(`sent`) 격리된(`quarantined`) 행도 선점할 수 있게 `queued`로 되돌린다.
 * 운영자가 직접 누르는 경로에서만 부른다(자동 수집은 절대 되돌리지 않는다 — 중복 발송이 된다).
 *
 * 2026-12-08 ①: `sending`은 되돌리지 않는다(다른 주자가 보내는 중인 행을 `queued`로 만들면
 * 두 번 보낼 수 있다). 격리(`quarantined`)는 이 함수가 아니라 **명시적 해제 경로**만 돌린다.
 */
export async function requeueDisclosureForForceResend(id: number): Promise<boolean> {
  const updated = await db.update(dartDisclosures)
    .set({
      status: "queued",
      dispatchStartedAt: null,
      // 불명 표지는 성공 마감 때만 지운다. 강제 재발송이 실패해도 자동 재시도가
      // 원래 도착했을 수 있는 본문을 다시 보내지 않게 한다.
      // 계열 2(2026-12-11): 명시 재발송은 **새 예산**을 준다 — 시도 상한으로 종결된 행도 사람이
      // 고친 뒤에는 다시 보낼 수 있어야 한다(자동 경로만 막는다).
      dispatchAttempts: 0,
    })
    .where(and(eq(dartDisclosures.id, id), inArray(dartDisclosures.status, [...MANUAL_REQUEUE_STATUSES])))
    .returning({ id: dartDisclosures.id });
  return updated.length > 0;
}

/**
 * 격리 표시 — 이미 보냈거나(`sent`) 보내는 중(`sending`)인 행은 건드리지 않는다(2026-12-08 ①).
 * `partial_failed`도 제외한다: 일부 조각이 나갔는데 격리로 바꾸면 "발송 중 일부 실패" 사실이 사라진다.
 */
export async function markDisclosureQuarantined(id: number): Promise<boolean> {
  const updated = await db.update(dartDisclosures)
    .set({ status: "quarantined", dispatchStartedAt: null })
    .where(and(
      eq(dartDisclosures.id, id),
      notInArray(dartDisclosures.status, ["sending", "sent", "partial_failed", UNRECOVERABLE_STATUS]),
    ))
    .returning({ id: dartDisclosures.id });
  return updated.length > 0;
}

/**
 * 발송 중 프로세스가 죽어 남은 `sending` 행 회수 — 사이클 시작 때 한 번 부른다.
 * `dart_disclosure_issues`처럼 실패해도 사이클은 계속한다(회수는 다음 사이클에 다시 시도된다).
 */
export async function recoverStuckDispatches(): Promise<number> {
  try {
    return await recoverStuckSendingRows();
  } catch (error) {
    logger.warn({ err: error }, "stuck sending rows recovery failed");
    return 0;
  }
}

/**
 * 페이퍼컴퍼니 경고 — 판정 정본은 `lib/disclosure-domain/src/recipients.ts`다(화면 인스펙터와 같은 함수).
 * 이름을 넘기면 제도권 금융기관(증권·은행·신탁) 예외와 전부-빈칸 가드가 함께 적용된다(D-1).
 */
export const KNOWN_PAST_BOND_LOWEST_PRICE: Record<string, Record<number, number>> = {};
export const KNOWN_PAST_BOND_INVESTORS_LIST: Record<string, Record<number, Array<{ name: string; amount?: number; ratio?: number }>>> = {};
import {
  fetchBondLifecycleDisclosures,
  fetchCorrectionHistory,
  fetchDartCompanyStockCodeEntries,
  fetchHistoricalClose,
  fetchMarketInfo,
  fetchReportDocument,
  fetchReportDocumentFromPublicViewer,
  setDartPublicFetchForTests,
  isProspectusTitle,
  fetchDartOfficerReports,
  fetchDartStructuredDecision,
  findReportBySource,
  listMatchingReports,
  sourceIdentifiersFromReport,
  DartApiError,
  DartDocumentError,
  withdrawalReasonFromText,
  fetchDartCompanyIdentity,
  resolveAdjustmentCategory,
  resolveOfficialDisclosureTitles,
  type DartStructuredDecisionData,
  type DocumentSource,
  type FetchedReportDocument,
} from "./dart-client";
import { rowCells, tableRowsOf } from "./parse/tables";
import { inheritAttachmentCorrectionValues } from "./attachment-inheritance";
import { hasConversionNormalization, normalizeConversionExerciseShares } from "./conversion-shares";
import { resolveDartOfficerCompany } from "./officer-company-resolver";
import {
  extractPowerMapPeriodicEvidence,
  latestPowerMapPeriodicReportReceiptNo,
  mergePowerMapOfficerReportEvidence,
  needsPowerMapPeriodicDocumentScan,
} from "./power-map-periodic-evidence";
export { fetchDartOfficerReports, dartOfficerReportDetailType, isDartOfficerReportCandidate, fetchHistoricalClose, findReportBySource, listMatchingReports } from "./dart-client";
import {
  getTelegramUpdates,
  messageChunks,
  sendTelegramChunk,
  sendTelegramMessage,
  TelegramPollingError,
  type TelegramInlineButton,
} from "./telegram";
import {
  RESOLVED_TELEGRAM_CHUNK_STATUS,
  resolveStaleDigestChunkFailures,
  resolveStaleTelegramChunkFailures,
  telegramChunkTargetDelivered,
} from "./telegram-retry";
import type {
  DartBotSettings,
  DartCollectionRunStatus,
  DartExclusionRule,
  DartEventSourceIdentifiers,
  DartEventType,
  DartSchedule,
} from "@workspace/db/schema";
import type { DartReport, ExtractedDisclosure, LedgerBondTranche, LedgerBondTranchesState, ProcessedDisclosure } from "./types";
import {
  DEFAULT_SCHEDULE,
  ensureBotSettingsCached,
  lastKnownBotSettings,
  normalizeKeywordRules,
} from "./settings-store";
import { assessImpact, DEFAULT_IMPACT_POLICY, type ImpactAssessment, type ImpactPolicy } from "./impact";
import { isKstWeekend, nextScheduledDelay } from "./schedule";
import {
  previousKoreanBusinessDate,
  koreanHolidayForDate,
  startKoreanHolidayCalendarRefreshTimer,
  stopKoreanHolidayCalendarRefreshTimer,
} from "./collection-monitor";
import { isSystemExcludedTitle, entityNameKey, disclosureCategoryCode } from "../../../../lib/entity-identity/src/index.ts";
import { isMaturedTranche, todayKstIso } from "./capital-ledger-guards";

export {
  getTelegramUpdates,
  sendTelegramMessage,
  setTelegramMessageSenderForTests,
  TelegramPollingError,
} from "./telegram";
export { analyzeDisclosure } from "./gemini";
// v2.2.6(조건①) 저장 모의 검증용 — 같은 번들(같은 내부 판정 WeakMap)에서 파싱·저장 병합을 함께 쓴다.
export { parseReportDocumentHtml } from "./dart-client";
// v2.2.6(조건①) 저장 모의 검증용 — 빈 extracted 형상(공개 계약 아님).
export { emptyExtracted } from "./gemini";
export {
  aiModelProviderLabel,
  aiOperationLabel,
  buildGeminiUsageCsv,
  buildGeminiUsageCsvBody,
  buildGeminiUsageCsvHeader,
  buildGeminiUsageQueryMetrics,
  buildGeminiUsageResponse,
  classifyAiFailureReason,
  filterGeminiUsageCalls,
  formatKstTimestamp,
  GEMINI_USAGE_SLOW_QUERY_THRESHOLD_MS,
  geminiUsageSince,
  kstStartOfDay,
  roundGeminiCost,
  summarizeGeminiUsage,
} from "./gemini-usage";
export { dashboardEventGroupKey, dashboardTodayStart, summarizeDashboardEvents } from "./dashboard";
import {
  isSourceGoneError,
  markDisclosureSourceGone,
  startSourceGoneNightlyReconcile,
  stopSourceGoneNightlyReconcile,
} from "./source-gone";
export { sanitizeTelegramHtml } from "./format";

type TrackedTelegramMessageOptions = {
  chatId: string;
  text: string;
  disclosureId?: number | null;
  digestId?: number | null;
  digestDate?: string | null;
  messageType?: "disclosure" | "daily_digest" | "test_disclosure" | "message";
  receiptNo?: string | null;
  buttons?: TelegramInlineButton[][];
  replyToMessageId?: number | null;
  messageThreadId?: number | null;
};

type GeminiUsageInsert = typeof dartGeminiUsage.$inferInsert;
type NormalizedGeminiUsageValues = {
  receiptNo: string | null;
  operation: string;
  model: string;
  inputTokens: number;
  outputTokens: number;
  totalTokens: number;
  estimatedCostUsd: string;
  durationMs: number;
  status: string;
  error: string | null;
  createdAt: Date;
};

export type TrackedTelegramMessageResult = number[] & {
  /** 청크는 보냈지만 증거 행 저장에 실패했는가(D-048). true면 깨끗한 sent로 닫으면 안 된다. */
  persistenceFailed: boolean;
};

export async function sendTrackedTelegramMessage(
  options: TrackedTelegramMessageOptions,
): Promise<TrackedTelegramMessageResult> {
  const logContext = {
    messageType: options.messageType ?? (options.receiptNo ? "disclosure" : "message"),
    disclosureId: options.disclosureId ?? null,
    receiptNo: options.receiptNo ?? null,
    digestId: options.digestId ?? null,
    digestDate: options.digestDate ?? null,
  };
  let totalChunks = 0;
  let sentChunks = 0;
  let failedChunks = 0;
  let persistenceFailed = false;
  // 이번 발송이 남긴 조각 id — 같은 공시의 옛 실패 조각을 닫을 때 이번 것은 건드리지 않는다.
  const attemptChunkIds: number[] = [];
  const settleStaleFailures = async () => {
    // 시험 발송은 저장·기록에 반영하지 않는다는 약속대로 실패 큐도 건드리지 않는다.
    if (options.messageType === "test_disclosure") return;
    if (sentChunks === 0 || persistenceFailed) return;
    await resolveStaleTelegramChunkFailures(
      {
        disclosureId: options.disclosureId ?? null,
        digestId: options.digestId ?? null,
        receiptNo: options.receiptNo ?? null,
      },
      { keepIds: attemptChunkIds },
    );
  };

  try {
    const messageIds = await sendTelegramMessage(options.chatId, options.text, {
      buttons: options.buttons,
      replyToMessageId: options.replyToMessageId,
      messageThreadId: options.messageThreadId,
      observeChunk: async (chunk) => {
        totalChunks = chunk.totalChunks;
        const chunkContext = {
          ...logContext,
          chunkNumber: chunk.chunkIndex + 1,
          totalChunks: chunk.totalChunks,
        };
      if (chunk.status === "sent") {
        sentChunks += 1;
        logger.info({
          ...chunkContext,
          status: chunk.status,
          telegramMessageId: chunk.telegramMessageId,
        }, "Telegram chunk sent");
      } else {
        failedChunks += 1;
        logger.error({
          ...chunkContext,
          status: chunk.status,
          error: chunk.error === null ? null : safeError(chunk.error),
        }, "Telegram chunk send failed");
      }

      // D-048: 증거 저장은 짧게 한 번 더 시도하되, 끝내 실패해도 나머지 청크 발송은
      // 계속한다. 대신 persistenceFailed를 호출자에게 돌려 깨끗한 sent 마감을 막는다.
      let persistedChunk = false;
      let persistenceError: unknown = null;
      for (let attempt = 0; attempt < 2 && !persistedChunk; attempt += 1) {
        try {
          const persisted = await db.insert(dartTelegramChunks).values({
            disclosureId: options.disclosureId ?? null,
            digestId: options.digestId ?? null,
            receiptNo: options.receiptNo ?? null,
            chunkIndex: chunk.chunkIndex,
            totalChunks: chunk.totalChunks,
            chunkText: chunk.chunkText,
            status: chunk.status,
            telegramMessageId: chunk.telegramMessageId,
            attempts: 1,
            error: chunk.error,
            // V-08: 시험 발송 조각을 실제 공시 발송과 구분한다(옛 행은 NULL).
            messageType: logContext.messageType,
            sentAt: chunk.status === "sent" ? new Date() : null,
            updatedAt: new Date(),
          }).returning({ id: dartTelegramChunks.id });
          for (const row of persisted) attemptChunkIds.push(row.id);
          persistedChunk = true;
        } catch (error) {
          persistenceError = error;
        }
      }
      if (!persistedChunk) {
        persistenceFailed = true;
        logger.error({
          ...chunkContext,
          status: chunk.status,
          error: safeError(persistenceError),
        }, "Telegram chunk result persistence failed");
      }
    }});

    logger.info({
      ...logContext,
      outcome: "sent",
      totalChunks,
      sentChunks,
      failedChunks,
    }, "Telegram message delivery completed");
    await settleStaleFailures();
    return Object.assign(messageIds, { persistenceFailed });
  } catch (error) {
    // 일부 조각만 나갔어도 이번 시도의 실패 조각은 keepIds로 남기고, 같은 공시의 옛 실패만 닫는다.
    await settleStaleFailures();
    logger.error({
      ...logContext,
      outcome: sentChunks > 0 ? "partial_failure" : "failed",
      totalChunks,
      sentChunks,
      failedChunks,
      error: safeError(error),
      persistenceFailed,
    }, "Telegram message delivery failed");
    if (error && typeof error === "object") {
      Object.assign(error, { persistenceFailed });
    }
    throw error;
  }
}

async function attachTelegramChunks(receiptNo: string, disclosureId: number): Promise<void> {
  await db.update(dartTelegramChunks)
    .set({ disclosureId, updatedAt: new Date() })
    .where(eq(dartTelegramChunks.receiptNo, receiptNo));
}

export async function retryTelegramChunk(id: number): Promise<typeof dartTelegramChunks.$inferSelect> {
  const rows = await db.select().from(dartTelegramChunks).where(eq(dartTelegramChunks.id, id)).limit(1);
  const chunk = rows[0];
  if (!chunk) throw new Error("Telegram 청크를 찾을 수 없습니다.");
  // `failed`만 재전송 대상이다. `sent`·`resolved`를 다시 보내면 같은 메시지가 두 번 도착한다.
  if (chunk.status !== "failed") return chunk;
  const logContext = {
    disclosureId: chunk.disclosureId,
    receiptNo: chunk.receiptNo,
    chunkNumber: chunk.chunkIndex + 1,
    totalChunks: chunk.totalChunks,
    attempt: chunk.attempts + 1,
  };
  // 이미 다른 경로(재발송·재처리·자동 재시도)로 그 공시가 배달됐으면 옛 실패 조각이다.
  if (await telegramChunkTargetDelivered(chunk)) {
    const settled = await db.update(dartTelegramChunks)
      .set({ status: RESOLVED_TELEGRAM_CHUNK_STATUS, updatedAt: new Date() })
      .where(eq(dartTelegramChunks.id, id))
      .returning();
    logger.info({ ...logContext, status: RESOLVED_TELEGRAM_CHUNK_STATUS }, "Telegram chunk failure resolved: target already delivered");
    return settled[0] ?? chunk;
  }
  // ── 계열 2(2026-12-10): 시도 상한 + CAS 선점.
  // 종전에는 상태(`failed`)만 보고 곧바로 보냈다. 자동 스케줄러만 상한(4회)을 지켰고 관리자 버튼·스위퍼
  // 경유 호출은 상한도 상호배제도 없어, 같은 조각이 두 번 도착하거나 실패 조각이 영원히 재시도됐다.
  if (chunk.attempts >= TELEGRAM_CHUNK_MAX_ATTEMPTS) {
    // 상한 도달 — 종결한다. 자동 재시도·관리자 목록은 `failed`만 보므로 이 값이면 다시 집히지 않는다.
    const terminated = await db.update(dartTelegramChunks).set({
      status: UNRECOVERABLE_CHUNK_STATUS,
      updatedAt: new Date(),
    }).where(and(
      eq(dartTelegramChunks.id, id),
      eq(dartTelegramChunks.status, "failed"),
      eq(dartTelegramChunks.attempts, chunk.attempts),
    )).returning();
    logger.warn({ ...logContext, status: UNRECOVERABLE_CHUNK_STATUS }, "Telegram chunk retry exhausted");
    return terminated[0] ?? chunk;
  }
  // CAS: 읽은 `attempts`와 같은 행만 내가 가져간다(`status='failed'` 포함). 동시 호출은 한쪽만 성공한다.
  const claimedRows = await db.update(dartTelegramChunks).set({
    attempts: sql`${dartTelegramChunks.attempts} + 1`,
    updatedAt: new Date(),
  }).where(and(
    eq(dartTelegramChunks.id, id),
    eq(dartTelegramChunks.status, "failed"),
    eq(dartTelegramChunks.attempts, chunk.attempts),
  )).returning();
  if (!claimedRows[0]) {
    // 다른 주자가 먼저 선점했거나 상태가 바뀌었다(이미 보냄·종결) — 이 실행은 보내지 않는다.
    const latest = await db.select().from(dartTelegramChunks).where(eq(dartTelegramChunks.id, id)).limit(1);
    return latest[0] ?? chunk;
  }
  const attemptNo = claimedRows[0].attempts;
  const current = await settings();
  if (!current.chatId) {
    // 채팅 미연결은 시도 실패가 아니다 — 선점을 되돌려 다음 기회를 남긴다.
    await db.update(dartTelegramChunks).set({ attempts: chunk.attempts, updatedAt: new Date() })
      .where(and(eq(dartTelegramChunks.id, id), eq(dartTelegramChunks.attempts, attemptNo)));
    throw new Error("Telegram chat is not connected");
  }
  let sentMessageId: number | null = null;
  try {
    const messageId = await sendTelegramChunk(current.chatId, chunk.chunkText);
    sentMessageId = messageId;
    let updatedRows: Array<typeof dartTelegramChunks.$inferSelect> = [];
    let evidenceError: unknown = null;
    for (let attempt = 0; attempt < 2 && updatedRows.length === 0; attempt += 1) {
      try {
        updatedRows = await db.update(dartTelegramChunks).set({
          status: "sent",
          telegramMessageId: messageId,
          error: null,
          sentAt: new Date(),
          updatedAt: new Date(),
        }).where(eq(dartTelegramChunks.id, id)).returning();
      } catch (error) {
        evidenceError = error;
      }
    }
    if (updatedRows.length === 0) {
      // 이미 도착한 청크를 failed로 되돌리면 자동 재시도가 중복 발송한다(D-048).
      // 증거를 못 남겼다는 사실을 종결 상태로라도 남기고 persistenceFailed를 던진다.
      await db.update(dartTelegramChunks).set({
        status: UNRECOVERABLE_CHUNK_STATUS,
        error: `청크 증거 저장 실패 — 운영자 확인 필요: ${safeError(evidenceError)}`,
        updatedAt: new Date(),
      }).where(eq(dartTelegramChunks.id, id)).catch(() => undefined);
      throw Object.assign(
        new Error("텔레그램 청크는 발송됐지만 증거 저장에 실패했습니다."),
        { persistenceFailed: true },
      );
    }
    let targetDelivered = true;
    if (chunk.disclosureId !== null) {
      const siblings = await db.select().from(dartTelegramChunks)
        .where(eq(dartTelegramChunks.disclosureId, chunk.disclosureId));
      targetDelivered = siblings.length > 0 && siblings.every((item) => item.status === "sent");
      if (targetDelivered) {
        const firstMessage = siblings.sort((left, right) => left.chunkIndex - right.chunkIndex)[0];
        await db.update(dartDisclosures).set({
          status: "sent",
          telegramMessageId: firstMessage.telegramMessageId,
          sentAt: new Date(),
        }).where(eq(dartDisclosures.id, chunk.disclosureId));
      }
    }
    logger.info({
      ...logContext,
      status: "sent",
      telegramMessageId: messageId,
    }, "Telegram chunk retry completed");
    // 같은 공시에 딸린 옛 실패 조각은 이제 중복이므로 닫는다(이번 조각은 keepIds로 보존).
    // 2026-12-09 CP-02: **대상이 완전히 배달된 경우에만** 닫는다. 종전에는 조각 하나를 다시 보낸
    // 뒤 형제 실패 조각까지 `resolved`로 닫아, 그 조각은 아무도 다시 보내지 않고 영구 미발송이 됐다.
    if (targetDelivered && (chunk.disclosureId !== null || chunk.receiptNo !== null)) {
      await resolveStaleTelegramChunkFailures(
        { disclosureId: chunk.disclosureId, receiptNo: chunk.receiptNo },
        { keepIds: [id] },
      );
    }
    return updatedRows[0] ?? chunk;
  } catch (error) {
    if (sentMessageId !== null) throw error;
    logger.error({
      ...logContext,
      status: "failed",
      error: safeError(error),
    }, "Telegram chunk retry failed");
    const updatedRows = await db.update(dartTelegramChunks).set({
      // 상한에 닿은 실패는 종결한다 — 다음 사이클이 같은 실패를 다시 집지 않게.
      status: attemptNo >= TELEGRAM_CHUNK_MAX_ATTEMPTS ? UNRECOVERABLE_CHUNK_STATUS : "failed",
      error: safeError(error),
      updatedAt: new Date(),
    }).where(eq(dartTelegramChunks.id, id)).returning();
    throw new Error(updatedRows[0]?.error ?? safeError(error));
  }
}

let polling = false;
let cycleRunning = false;
let updateOffset = 0;
let schedulerTimer: NodeJS.Timeout | undefined;
let summarySchedulerTimer: NodeJS.Timeout | undefined;
let pendingScheduledCycle = false;
let pendingScheduledSummary = false;
let botStarted = false;
let pollingRetryTimer: NodeJS.Timeout | undefined;
let pollingAbortController: AbortController | null = null;
type TelegramPollingClient = {
  query: <T extends object = Record<string, unknown>>(
    text: string,
    values?: unknown[],
  ) => Promise<{ rows: T[] }>;
  release: () => void;
};

let pollingClient: TelegramPollingClient | null = null;

const TELEGRAM_POLLING_LOCK_KEY = "7391846201";
const TELEGRAM_POLLING_RETRY_MS = 30_000;
const TELEGRAM_POLLING_TRANSIENT_RETRY_MS = 5_000;
/**
 * 순간 오류까지 장애로 기록하던 탓에 11-18 기준 30일간 500건이 쌓였다(대부분 1~3분 내 자동 복구).
 * 롱폴링이 연속 N회 실패했을 때만 장애 이력으로 남기고, 그 전까지는 화면 상태만 바꿔 둔다.
 * 충돌(conflict)은 다른 인스턴스가 같은 봇을 가져간 신호라 즉시 기록한다.
 */
const TELEGRAM_POLLING_INCIDENT_THRESHOLD = 3;

type TelegramPollingPhase = "disabled" | "starting" | "running" | "standby" | "conflict" | "error" | "stopped";

type TelegramPollingState = {
  phase: TelegramPollingPhase;
  instanceId: string;
  lockHeld: boolean;
  startedAt: string | null;
  lastError: string | null;
  lastErrorAt: string | null;
  lastRecoveredAt: string | null;
  consecutiveFailures: number;
};

type TelegramPollingIncidentKind = "conflict" | "error";

const TELEGRAM_POLLING_RECENT_DAYS = 30;
const TELEGRAM_POLLING_RETENTION_DAYS = 180;
const TELEGRAM_POLLING_HISTORY_LIMIT = 8;

let activeTelegramPollingIncidentId: number | null = null;

const telegramPollingState: TelegramPollingState = {
  phase: "stopped",
  instanceId: String(process.pid),
  lockHeld: false,
  startedAt: null,
  lastError: null,
  lastErrorAt: null,
  lastRecoveredAt: null,
  consecutiveFailures: 0,
};

function setTelegramPollingState(
  patch: Partial<TelegramPollingState>,
): void {
  Object.assign(telegramPollingState, patch);
}

async function pruneTelegramPollingHistory(now: Date): Promise<void> {
  const retentionCutoff = new Date(now.getTime() - TELEGRAM_POLLING_RETENTION_DAYS * 24 * 60 * 60 * 1000);
  await db.delete(dartTelegramPollingIncidents)
    .where(and(
      isNotNull(dartTelegramPollingIncidents.recoveredAt),
      lt(dartTelegramPollingIncidents.recoveredAt, retentionCutoff),
    ));
}

async function findOpenTelegramPollingIncident() {
  const [incident] = await db.select().from(dartTelegramPollingIncidents)
    .where(isNull(dartTelegramPollingIncidents.recoveredAt))
    .orderBy(desc(dartTelegramPollingIncidents.firstOccurredAt))
    .limit(1);
  return incident ?? null;
}

async function restoreOpenTelegramPollingIncident(): Promise<void> {
  const incident = await findOpenTelegramPollingIncident();
  activeTelegramPollingIncidentId = incident?.id ?? null;
  if (!incident) return;

  setTelegramPollingState({
    lastError: incident.message,
    lastErrorAt: incident.lastOccurredAt.toISOString(),
    consecutiveFailures: incident.conflictCount + incident.errorCount,
  });
}

async function persistTelegramPollingError(
  message: string,
  kind: TelegramPollingIncidentKind,
  now: Date,
): Promise<void> {
  if (activeTelegramPollingIncidentId !== null) {
    const [active] = await db.select().from(dartTelegramPollingIncidents)
      .where(and(
        eq(dartTelegramPollingIncidents.id, activeTelegramPollingIncidentId),
        isNull(dartTelegramPollingIncidents.recoveredAt),
      ))
      .limit(1);
    if (active) {
      await db.update(dartTelegramPollingIncidents).set({
        instanceId: telegramPollingState.instanceId,
        lastErrorKind: kind,
        message,
        conflictCount: active.conflictCount + (kind === "conflict" ? 1 : 0),
        errorCount: active.errorCount + (kind === "error" ? 1 : 0),
        lastOccurredAt: now,
      }).where(eq(dartTelegramPollingIncidents.id, active.id));
      return;
    }
    activeTelegramPollingIncidentId = null;
  }

  await pruneTelegramPollingHistory(now);
  const [existingOpenIncident] = await db.select().from(dartTelegramPollingIncidents)
    .where(isNull(dartTelegramPollingIncidents.recoveredAt))
    .orderBy(desc(dartTelegramPollingIncidents.firstOccurredAt))
    .limit(1);
  if (existingOpenIncident) {
    activeTelegramPollingIncidentId = existingOpenIncident.id;
    await db.update(dartTelegramPollingIncidents).set({
      instanceId: telegramPollingState.instanceId,
      lastErrorKind: kind,
      message,
      conflictCount: existingOpenIncident.conflictCount + (kind === "conflict" ? 1 : 0),
      errorCount: existingOpenIncident.errorCount + (kind === "error" ? 1 : 0),
      lastOccurredAt: now,
    }).where(eq(dartTelegramPollingIncidents.id, existingOpenIncident.id));
    return;
  }

  const [incident] = await db.insert(dartTelegramPollingIncidents).values({
    instanceId: telegramPollingState.instanceId,
    lastErrorKind: kind,
    message,
    conflictCount: kind === "conflict" ? 1 : 0,
    errorCount: kind === "error" ? 1 : 0,
    firstOccurredAt: now,
    lastOccurredAt: now,
  }).returning({ id: dartTelegramPollingIncidents.id });
  activeTelegramPollingIncidentId = incident?.id ?? null;
}

async function markTelegramPollingError(message: string, phase: TelegramPollingIncidentKind): Promise<void> {
  const now = new Date().toISOString();
  setTelegramPollingState({
    phase,
    lastError: message,
    lastErrorAt: now,
    consecutiveFailures: telegramPollingState.consecutiveFailures + 1,
  });
  const shouldPersist = phase === "conflict"
    || telegramPollingState.consecutiveFailures >= TELEGRAM_POLLING_INCIDENT_THRESHOLD;
  if (!shouldPersist) {
    // 한두 번 튕기는 순간 오류는 장애 이력에 넣지 않는다(기록만 하고 넘어간다).
    logger.warn(
      { consecutiveFailures: telegramPollingState.consecutiveFailures, message },
      "Telegram polling transient failure (not recorded as incident yet)",
    );
    return;
  }
  try {
    await persistTelegramPollingError(message, phase, new Date(now));
  } catch (error) {
    logger.error({ err: error, phase }, "Telegram polling incident persistence failed");
  }
}

async function markTelegramPollingRecovered(): Promise<void> {
  const now = new Date();
  if (activeTelegramPollingIncidentId !== null) {
    try {
      await db.update(dartTelegramPollingIncidents).set({ recoveredAt: now })
        .where(and(
          eq(dartTelegramPollingIncidents.id, activeTelegramPollingIncidentId),
          isNull(dartTelegramPollingIncidents.recoveredAt),
        ));
      activeTelegramPollingIncidentId = null;
    } catch (error) {
      logger.error({ err: error }, "Telegram polling recovery persistence failed");
    }
  }
  setTelegramPollingState({
    phase: "running",
    lastError: null,
    consecutiveFailures: 0,
    ...(telegramPollingState.lastErrorAt ? { lastRecoveredAt: now.toISOString() } : {}),
  });
  setTelegramPollingState({
    phase: "running",
    lastError: null,
    consecutiveFailures: 0,
  });
}

async function acquireTelegramPollingLock(): Promise<boolean> {
  const client = await pool.connect();
  try {
    const result = await client.query<{ locked: boolean }>(
      "SELECT pg_try_advisory_lock($1::bigint) AS locked",
      [TELEGRAM_POLLING_LOCK_KEY],
    );
    if (!result.rows[0]?.locked) {
      client.release();
      return false;
    }
    pollingClient = client;
    setTelegramPollingState({ lockHeld: true });
    return true;
  } catch (error) {
    client.release();
    throw error;
  }
}

async function releaseTelegramPollingLock(): Promise<void> {
  const client = pollingClient;
  pollingClient = null;
  setTelegramPollingState({ lockHeld: false });
  if (!client) return;
  try {
    await client.query(
      "SELECT pg_advisory_unlock($1::bigint)",
      [TELEGRAM_POLLING_LOCK_KEY],
    );
  } catch (error) {
    logger.warn({ err: error }, "Telegram polling lock release failed");
  } finally {
    client.release();
  }
}

function scheduleTelegramPollingRetry(delayMs: number): void {
  if (pollingRetryTimer || !botStarted) return;
  pollingRetryTimer = setTimeout(() => {
    pollingRetryTimer = undefined;
    void pollTelegram();
  }, delayMs);
}

function clearTelegramPollingRetry(): void {
  if (!pollingRetryTimer) return;
  clearTimeout(pollingRetryTimer);
  pollingRetryTimer = undefined;
}

export async function getTelegramPollingStatus() {
  const now = new Date();
  const recentCutoff = new Date(now.getTime() - TELEGRAM_POLLING_RECENT_DAYS * 24 * 60 * 60 * 1000);
  const historyCutoff = new Date(now.getTime() - TELEGRAM_POLLING_RETENTION_DAYS * 24 * 60 * 60 * 1000);
  const [recentSummary] = await db.select({ count: count() })
    .from(dartTelegramPollingIncidents)
    .where(gte(dartTelegramPollingIncidents.lastOccurredAt, recentCutoff));
  const [latestRecovery] = await db.select({ recoveredAt: max(dartTelegramPollingIncidents.recoveredAt) })
    .from(dartTelegramPollingIncidents)
    .where(gte(dartTelegramPollingIncidents.recoveredAt, historyCutoff));
  const recentIncidents = await db.select().from(dartTelegramPollingIncidents)
    .where(or(
      isNull(dartTelegramPollingIncidents.recoveredAt),
      gte(dartTelegramPollingIncidents.lastOccurredAt, historyCutoff),
    ))
    .orderBy(desc(dartTelegramPollingIncidents.lastOccurredAt))
    .limit(TELEGRAM_POLLING_HISTORY_LIMIT);
  const persistedRecoveryAt = latestRecovery?.recoveredAt?.toISOString() ?? null;
  const localRecoveryAt = telegramPollingState.lastRecoveredAt;
  const latestRecoveredAt = localRecoveryAt && persistedRecoveryAt
    ? new Date(localRecoveryAt).getTime() >= new Date(persistedRecoveryAt).getTime()
      ? localRecoveryAt
      : persistedRecoveryAt
    : localRecoveryAt ?? persistedRecoveryAt;

  return {
    ...telegramPollingState,
    lastRecoveredAt: latestRecoveredAt,
    recentIncidentCount: Number(recentSummary?.count ?? 0),
    recentIncidents: recentIncidents.map((incident) => ({
      ...incident,
      firstOccurredAt: incident.firstOccurredAt.toISOString(),
      lastOccurredAt: incident.lastOccurredAt.toISOString(),
      recoveredAt: incident.recoveredAt?.toISOString() ?? null,
    })),
  };
}

type DartCycleResult = {
  found: number;
  sent: number;
  skipped: number;
  failed: number;
  /** 상한·마감으로 다음 사이클로 미룬 실제 시도 대상 건수(배치 2 D-037). */
  deferred?: number;
  failures: Array<{ receiptNo: string; corpName: string; title: string; reason: string }>;
};

function collectionErrorStatus(error: unknown): {
  status: Extract<DartCollectionRunStatus, "api_error" | "auth_error" | "rate_limited" | "failed">;
  code: string;
} {
  if (error instanceof DartApiError) {
    return { status: error.kind, code: error.code ?? "dart_api_error" };
  }
  if (error instanceof Error && /DART_API_KEY/.test(error.message)) {
    return { status: "auth_error", code: "missing_key" };
  }
  return { status: "failed", code: "processing_error" };
}

async function startCollectionRun(requestedDate: string, trigger: string, retryOf: number | null): Promise<number | null> {
  try {
    const rows = await db.insert(dartCollectionRuns).values({
      requestedDate,
      trigger: trigger.slice(0, 50),
      retryOf,
      status: "running",
      startedAt: new Date(),
    }).returning({ id: dartCollectionRuns.id });
    return rows[0]?.id ?? null;
  } catch (error) {
    logger.error({ err: error, requestedDate, trigger }, "DART collection run persistence failed");
    return null;
  }
}

export async function claimCollectionRetry(requestedDate: string, retryOf: number): Promise<number | null> {
  const rows = await db.insert(dartCollectionRuns).values({
    requestedDate,
    trigger: "admin-retry",
    retryOf,
    status: "running",
    startedAt: new Date(),
  }).onConflictDoNothing({
    target: dartCollectionRuns.retryOf,
  }).returning({ id: dartCollectionRuns.id });
  return rows[0]?.id ?? null;
}

async function finishCollectionRun(
  id: number | null,
  values: {
    status: DartCollectionRunStatus;
    responseCount: number;
    lastPage: number | null;
    failurePage: number | null;
    foundCount: number;
    processedCount: number;
    skippedCount: number;
    excludedCount: number;
    failedCount: number;
    errorCode?: string | null;
    error?: string | null;
  },
): Promise<void> {
  if (id === null) return;
  try {
    await db.update(dartCollectionRuns).set({
      ...values,
      finishedAt: new Date(),
    }).where(eq(dartCollectionRuns.id, id));
  } catch (error) {
    logger.error({ err: error, collectionRunId: id }, "DART collection run finalization failed");
  }
}

async function updateCollectionRunProgress(
  id: number | null,
  responseCount: number,
  lastPage: number,
): Promise<void> {
  if (id === null) return;
  try {
    await db.update(dartCollectionRuns).set({
      responseCount,
      lastPage,
    }).where(eq(dartCollectionRuns.id, id));
  } catch (error) {
    logger.error({ err: error, collectionRunId: id, responseCount, lastPage }, "DART collection run progress persistence failed");
  }
}

function getKeywords(settings: { keywords: unknown }): string[] {
  const rules = normalizeKeywordRules(settings.keywords);
  const enabled = rules.filter((rule) => rule.enabled).map((rule) => rule.value);
  return enabled;
}

/**
 * 설정 읽기 실패 시의 폴백 — **정상 타입**이어야 한다(R6(a), 2026-12-05).
 *
 * 예전 폴백은 `schedule: "realtime"`(문자열)을 `as any`로 돌려줬다. 소비 측은
 * `schedule.collectionTimes.some(...)`를 호출하므로 즉시 TypeError가 나고, 그 오류가
 * runStartupCatchup의 try 밖에서 터져 기동 캐치업이 조용히 중단됐다(ROOT-PROBLEMS R6).
 * 값은 DB 기본값과 같은 DEFAULT_SCHEDULE·DEFAULT_IMPACT_POLICY를 쓴다.
 */
export function fallbackBotSettings(): DartBotSettings {
  return {
    id: 1,
    chatId: process.env.TELEGRAM_CHAT_ID ?? null,
    chatType: "channel",
    chatLabel: "DART Channel",
    ownerChatId: null,
    ownerUserId: null,
    keywords: [],
    exclusions: [],
    schedule: DEFAULT_SCHEDULE,
    impactPolicy: DEFAULT_IMPACT_POLICY,
    lastCycleAt: null,
    lastSentAt: null,
    updatedAt: new Date(),
  };
}

export async function settings(): Promise<DartBotSettings> {
  try {
    return await ensureBotSettingsCached();
  } catch (err) {
    // D-041 T1-2: 환경 폴백은 키워드·제외 규칙이 비어 있어 수집이 조용히 멈추거나
    // 제외 규칙 없이 돈다. 마지막 정상값이 있으면 그것을 쓴다.
    const lastGood = lastKnownBotSettings();
    if (lastGood) {
      logger.warn({ err }, "ensureBotSettings failed; using last known settings");
      return lastGood;
    }
    logger.error({ err }, "ensureBotSettings failed and no last known settings; using environment fallback");
    return fallbackBotSettings();
  }
}

/**
 * 빈 catch 대체용 스로틀 로그(배치 2 D-041 T3).
 * 부가 정보 보강 실패는 건별로 무시하되, scope별 60초에 1줄만 남겨 루프 폭주를 막는다.
 */
const enrichmentFailureLoggedAt = new Map<string, number>();
export function logEnrichmentFailure(scope: string, error: unknown, now = Date.now()): boolean {
  const last = enrichmentFailureLoggedAt.get(scope) ?? 0;
  if (now - last < 60_000) return false;
  enrichmentFailureLoggedAt.set(scope, now);
  logger.warn({ err: error, scope }, "Enrichment lookup failed (continuing without it)");
  return true;
}

/**
 * 사이클 시도 상한 판정(배치 2 D-037·B2-1).
 * 상한은 후보 슬라이스가 아니라 실제 processReport 시도 건수 기준이다.
 * 중복·격리·게이트 차단은 세지 않으므로, 이미 발송된 앞쪽 건이 상한을 먹어
 * 뒤쪽 신규 공시가 영원히 밀리는 일이 없다.
 */
export function shouldDeferCycleAttempt(input: {
  attempted: number;
  maxReports: number;
  elapsedMs: number;
  deadlineMs: number | null;
}): boolean {
  if (input.attempted >= input.maxReports) return true;
  if (input.deadlineMs !== null && input.elapsedMs >= input.deadlineMs) return true;
  return false;
}

/**
 * 상한 판정 전 제외(배치 2 B2-a, 클로드 060).
 * 상한 30이 생기면서 "매 틱 다시 처리해도 결과가 같은 행"이 상한을 먹으면
 * 접수번호 오름차순 뒤쪽의 신규 공시가 당일 내내 밀린다. 그래서 상한이 있는
 * 비무작위 사이클(realtime-poll)에서는 아래 두 종류를 시도 건수에 세지 않고
 * 건너뛴다. 무제한 경로(scheduled 등)는 기존대로 전량 재처리하므로 재분류·
 * 상장 전환 같은 변화는 그 경로에서 반영된다.
 *  - 비상장 skipped: 저장돼 있고 발송 생략 사유가 비상장이며, 지금도 비상장인 행
 *  - 본문 선별 제외: 저장하지 않아 exists가 늘 비므로, 제외 이벤트가 있는 접수번호
 * forceResend·telegram-test(randomize)는 호출 쪽에서 이 판정을 타지 않는다.
 */
export function deterministicCycleSkipKind(input: {
  existingStatus?: string | null;
  existingSkipReason?: string | null;
  bodyExcluded: boolean;
  stockCode?: string | null;
}): "unlisted" | "body-excluded" | null {
  if (input.bodyExcluded) return "body-excluded";
  const isUnlisted = !input.stockCode || input.stockCode === "미상" || input.stockCode.trim() === "";
  if (isUnlisted && input.existingStatus === "skipped" && input.existingSkipReason === SKIP_REASON_UNLISTED) {
    return "unlisted";
  }
  return null;
}

/** 후보 중 본문 선별 제외 이벤트가 이미 있는 접수번호를 한 번의 쿼리로 읽는다(B2-a). */
export async function listBodyExcludedReceipts(receiptNos: string[]): Promise<Set<string>> {
  const ids = [...new Set(receiptNos.filter((receiptNo) => /^\d{14}$/.test(receiptNo)))];
  if (ids.length === 0) return new Set();
  const result = await pool.query<{ receipt_no: string }>(
    `select distinct receipt_no
       from dart_events
      where status = 'excluded'
        and reason like '본문 선별 제외:%'
        and receipt_no = any($1::text[])`,
    [ids],
  );
  return new Set(result.rows.map((row) => row.receipt_no));
}

function extractLabeledRate(document: string, labels: string[]): string | null {
  for (const label of labels) {
    const tableMatch = document.match(new RegExp(`<TR[^>]*>[\\s\\S]*?${label}[\\s\\S]*?<\\/TR>`, "i"));
    if (tableMatch) {
      const match = tableMatch[0].match(/(\d+(?:\.\d+)?)\s*%/);
      if (match) return `${match[1]}%`;
    }
    const labelIndex = document.search(new RegExp(label));
    if (labelIndex >= 0) {
      const segment = document.slice(labelIndex, labelIndex + 120);
      const match = segment.match(/(?:이율|이자율)?[\s:="'>]*(\d+(?:\.\d+)?)\s*%/);
      if (match) return `${match[1]}%`;
    }
  }
  return null;
}

function correctBondRates(extracted: ExtractedDisclosure, document: string): void {
  // 정형 서식(source)에서 이미 유효한 이율을 추출한 경우 정규식 덮어쓰기를 원천 차단 (기재정정 '정정 전' 문구 오염 방지)
  const hasValidCoupon = extracted.couponRate !== null && extracted.couponRate !== undefined && extracted.couponRate !== "" && extracted.couponRate !== "미기재";
  const hasValidMaturity = extracted.maturityRate !== null && extracted.maturityRate !== undefined && extracted.maturityRate !== "" && extracted.maturityRate !== "미기재";
  if (hasValidCoupon && hasValidMaturity) return;

  const couponRate = extractLabeledRate(document, ["표면이자율", "표면이율"]);
  const maturityRate = extractLabeledRate(document, ["만기이자율", "만기이율"]);
  if (!hasValidCoupon && couponRate !== null) extracted.couponRate = couponRate;
  if (!hasValidMaturity && maturityRate !== null) extracted.maturityRate = maturityRate;
}

function deriveIssuanceName(category: string, document: string): string {
  if (/제\s*3\s*자\s*배정|제3자배정/.test(document)) return `제3자배정 ${category}`;
  if (/주주\s*배정/.test(document)) return `주주배정 ${category}`;
  if (/일반\s*공모/.test(document)) return `일반공모 ${category}`;
  return category;
}

function receiptNoFromDisclosureUrl(url: string): string | null {
  return url.match(/(?:rcpNo|rcept_no)=?(\d{14})/i)?.[1]
    ?? url.match(/(?:rcpno|acptno)=?(\d{14})/i)?.[1]
    ?? url.match(/(\d{14})/)?.[1]
    ?? null;
}

function appendPriceHistory(history: number[], value: number | null): void {
  if (value === null || !Number.isFinite(value)) return;
  if (history.at(-1) !== value) history.push(value);
}

async function fetchPriceAdjustmentDocument(receiptNos: string[]): Promise<FetchedReportDocument | null> {
  // D-049-1: 안쪽 retryDocumentRequest가 이미 3~4회 재시도하므로 바깥 3회 루프를
  // 겹치지 않는다. 접수번호 변형당 1회 시도, 링크당 fetch 상한 4회.
  for (const receiptNo of receiptNos) {
    try {
      const document = await fetchReportDocument(receiptNo);
      const adjustment = document.structured.priceAdjustment;
      if (adjustment.before !== null || adjustment.after !== null) return document;
    } catch (error) {
      logEnrichmentFailure("price-adjustment-document", error);
    }
  }
  return null;
}

async function fetchPriceAdjustmentHistory(
  relatedDisclosures: FetchedReportDocument["relatedDisclosures"],
  current: FetchedReportDocument["structured"]["priceAdjustment"],
  /** 이 역사를 만드는 공시 — 관련공시 목록에 자기 자신이 들어 있으면 건너뛴다. */
  currentReceiptNo?: string | null,
): Promise<number[]> {
  const history: number[] = [];
  const adjustmentLinks = relatedDisclosures
    .filter((item) => isPriceAdjustmentTitle(item.title))
    // 2026-11-30 (시선AI): 자기 공시를 과거 이력으로 다시 읽어 꼬리에 같은 구간이
    // 한 번 더 붙었다(`3,629 ➔ 3,044 ➔ 2,761 ➔ 3,044 ➔ 2,761`).
    .filter((item) => {
      if (!currentReceiptNo) return true;
      const linked = receiptNoFromDisclosureUrl(item.url);
      return !linked || linked !== currentReceiptNo;
    })
    .sort((left, right) => String(left.date ?? "").localeCompare(String(right.date ?? "")));
  const historicalDocuments: Array<FetchedReportDocument | null> = [];
  for (const item of adjustmentLinks) {
    const receiptNo = receiptNoFromDisclosureUrl(item.url);
    if (!receiptNo) {
      historicalDocuments.push(null);
      continue;
    }
    const kindReceiptNo = /(?:kind\.krx\.co\.kr|orgid=K)/i.test(item.url)
      ? receiptNo.replace(/^(\d{8})0(\d{5})$/, "$19$2")
      : null;
    try {
      // DART can intermittently return an empty/non-ZIP response when several
      // document requests are made at once. Keep the requests ordered so the
      // complete repricing chain is not silently reduced to the current change.
      historicalDocuments.push(await fetchPriceAdjustmentDocument(
        [kindReceiptNo, receiptNo].filter((value, index, values): value is string =>
          Boolean(value) && values.indexOf(value) === index,
        ),
      ));
    } catch (error) {
      logEnrichmentFailure("price-adjustment-history", error);
      historicalDocuments.push(null);
    }
  }
  for (const document of historicalDocuments) {
    const adjustment = document?.structured.priceAdjustment;
    if (!adjustment) continue;
    appendPriceHistory(history, adjustment.before);
    appendPriceHistory(history, adjustment.after);
  }
  appendPriceHistory(history, current.before);
  appendPriceHistory(history, current.after);
  return history;
}

function telegramMessageUrl(chatId: string, messageId: number): string | null {
  if (chatId.startsWith("-100")) {
    return `https://t.me/c/${chatId.slice(4)}/${messageId}`;
  }
  return null;
}

function summaryCategory(title: string, category: string): string {
  const correction = /기재정정|첨부정정|정정/.test(title);
  const repricing = /(?:전환가액|행사가액|교환가액).*조정/.test(title);
  const exercise = /전환\s*청구|전환권\s*행사|신주인수권\s*행사|교환청구권\s*행사/.test(title);
  const acquisition = /만기\s*전.*(?:사채)?취득|발행\s*후\s*만기\s*전.*취득/.test(title);
  const bw = /신주인수권부사채|BW/.test(title);
  const eb = /교환사채|EB/.test(title);
  const cb = /전환사채|CB/.test(title) || category === "전환사채";
  if (repricing) return "가액조정";
  if (exercise) return "권리행사";
  if (acquisition) return "사채 만기전 취득";
  if (isTreasuryBondSaleTitle(title)) return `${treasuryBondType(title).replace(/^자기/, "")} 매도`;
  if (correction && bw) return "기재정정 · 신주인수권부사채(BW)";
  if (correction && eb) return "기재정정 · 교환사채(EB)";
  if (correction && cb) return "기재정정 · 전환사채(CB)";
  if (correction) return "기재정정 · 유상증자";
  if (bw) return "신주인수권부사채(BW)";
  if (eb) return "교환사채(EB)";
  if (cb) return "전환사채(CB)";
  if (/유상증자|제3자배정|주주배정|일반공모|증자/.test(title)) return "유상증자";
  if (/차입/.test(title)) return "차입";
  return category || "기타 자금조달";
}

function normalizedDisclosureChainTitle(title: string): string {
  return title
    .replace(/^\s*(?:\[(?:기재|첨부)?정정\]|\(정정\)|정정)\s*/g, "")
    .replace(/\s+/g, "");
}

function isCorrectionDisclosureTitle(title: string): boolean {
  return /기재정정|첨부정정|정정/.test(title);
}

/** 같은 회사인지 — corp_code → 종목코드 → 정규화 이름 순으로 판정한다. */
export function sameDisclosureChainCompany(
  left: { corpCode?: string | null; stockCode?: string | null; corpName: string },
  right: { corpCode?: string | null; stockCode?: string | null; corpName: string },
): boolean {
  if (left.corpCode?.trim() && right.corpCode?.trim()) return left.corpCode.trim() === right.corpCode.trim();
  if (left.stockCode && right.stockCode) return left.stockCode === right.stockCode;
  return entityNameKey(left.corpName) === entityNameKey(right.corpName);
}

function compareReportDispatchOrder(left: DartReport, right: DartReport): number {
  const dateOrder = left.reportDate.localeCompare(right.reportDate);
  if (dateOrder !== 0) return dateOrder;
  const sameChain = sameDisclosureChainCompany(left, right)
    && normalizedDisclosureChainTitle(left.title) === normalizedDisclosureChainTitle(right.title);
  if (sameChain) {
    const leftCorrection = isCorrectionDisclosureTitle(left.title);
    const rightCorrection = isCorrectionDisclosureTitle(right.title);
    if (leftCorrection !== rightCorrection) return leftCorrection ? 1 : -1;
  }
  return left.receiptNo.localeCompare(right.receiptNo);
}

function storedDateTimestamp(value: Date | string | null): number {
  if (value instanceof Date) return value.getTime();
  const timestamp = value ? Date.parse(value) : Number.NaN;
  return Number.isFinite(timestamp) ? timestamp : 0;
}

export function compareStoredDisclosureOrder(
  left: Pick<typeof dartDisclosures.$inferSelect, "id" | "corpCode" | "stockCode" | "corpName" | "title" | "reportDate" | "createdAt">,
  right: Pick<typeof dartDisclosures.$inferSelect, "id" | "corpCode" | "stockCode" | "corpName" | "title" | "reportDate" | "createdAt">,
): number {
  const dateOrder = left.reportDate.localeCompare(right.reportDate);
  if (dateOrder !== 0) return dateOrder;
  const sameChain = sameDisclosureChainCompany(left, right)
    && normalizedDisclosureChainTitle(left.title) === normalizedDisclosureChainTitle(right.title);
  if (sameChain) {
    const leftCorrection = isCorrectionDisclosureTitle(left.title);
    const rightCorrection = isCorrectionDisclosureTitle(right.title);
    if (leftCorrection !== rightCorrection) return leftCorrection ? 1 : -1;
  }
  return storedDateTimestamp(left.createdAt) - storedDateTimestamp(right.createdAt)
    || left.id - right.id;
}

export function compareStoredDisclosureDisplayOrder(
  left: typeof dartDisclosures.$inferSelect,
  right: typeof dartDisclosures.$inferSelect,
): number {
  const dateOrder = right.reportDate.localeCompare(left.reportDate);
  if (dateOrder !== 0) return dateOrder;
  const sameChain = sameDisclosureChainCompany(left, right)
    && normalizedDisclosureChainTitle(left.title) === normalizedDisclosureChainTitle(right.title);
  if (sameChain) {
    const leftCorrection = isCorrectionDisclosureTitle(left.title);
    const rightCorrection = isCorrectionDisclosureTitle(right.title);
    if (leftCorrection !== rightCorrection) return leftCorrection ? 1 : -1;
  }
  return storedDateTimestamp(right.createdAt) - storedDateTimestamp(left.createdAt)
    || right.id - left.id;
}

const SUMMARY_SECTION_ORDER = [
  "권리행사",
  "가액조정",
  "사채 만기전 취득",
  "전환사채 매도",
  "신주인수권부사채 매도",
  "교환사채 매도",
  "유상증자",
  "전환사채(CB)",
  "신주인수권부사채(BW)",
  "교환사채(EB)",
  "기재정정 · 유상증자",
  "기재정정 · 전환사채(CB)",
  "기재정정 · 신주인수권부사채(BW)",
  "기재정정 · 교환사채(EB)",
  "차입",
  "기타 자금조달",
];

/** 'YYYY-MM-DD'에서 n일 전 날짜 — 발송 묶음의 최근 범위 계산용. */
function isoDateDaysBefore(iso: string, days: number): string {
  const base = new Date(`${iso}T00:00:00Z`);
  base.setUTCDate(base.getUTCDate() - days);
  return base.toISOString().slice(0, 10);
}

export async function buildDailyDisclosureSummary(targetDate = kstDate()): Promise<{
  messageHtml: string;
  itemCount: number;
  receiptNos: string[];
}> {
  const current = await settings();
  const dayStart = new Date(`${targetDate}T00:00:00+09:00`);
  const dayEnd = new Date(dayStart.getTime() + 24 * 60 * 60 * 1000);
  const summaryDateConditions = [eq(dartDisclosures.reportDate, targetDate)];
  const sentDateCondition = and(
    gte(dartDisclosures.sentAt, dayStart),
    lt(dartDisclosures.sentAt, dayEnd),
  );
  if (sentDateCondition) summaryDateConditions.push(sentDateCondition);
  // D-049-4: 요약에 쓰는 열만 읽는다. LIMIT 501은 감시값이다 — 501행이 오면
  // 잘라내지 않고 전량을 다시 읽어 처리하되 error로 남긴다(완전성 우선).
  const summaryColumns = {
    id: dartDisclosures.id,
    receiptNo: dartDisclosures.receiptNo,
    corpCode: dartDisclosures.corpCode,
    stockCode: dartDisclosures.stockCode,
    corpName: dartDisclosures.corpName,
    title: dartDisclosures.title,
    category: dartDisclosures.category,
    reportDate: dartDisclosures.reportDate,
    sentAt: dartDisclosures.sentAt,
    telegramMessageId: dartDisclosures.telegramMessageId,
    dartUrl: dartDisclosures.dartUrl,
    createdAt: dartDisclosures.createdAt,
    isFixture: dartDisclosures.isFixture,
    issueRound: sql<string | null>`${dartDisclosures.extracted}->>'issueRound'`,
    treasurySaleIssueRound: sql<string | null>`${dartDisclosures.extracted}->'treasuryBondSale'->>'issueRound'`,
    treasuryAcquisitionIssueRound: sql<string | null>`${dartDisclosures.extracted}->'treasuryBondAcquisition'->>'issueRound'`,
  };
  const summaryWhere = and(not(testDisclosureFilter())!, or(...summaryDateConditions));
  let rows = await db.select(summaryColumns).from(dartDisclosures)
    // 테스트 픽스처는 발송 묶음에서 뺀다(REQ-198). 화면·공개 피드와 같은 판별식을 쓴다.
    .where(summaryWhere)
    .orderBy(dartDisclosures.receiptNo)
    .limit(501);
  if (rows.length >= 501) {
    logger.error({ targetDate, count: rows.length }, "Daily summary rows exceeded 501 sentinel; processing all rows");
    rows = await db.select(summaryColumns).from(dartDisclosures)
      .where(summaryWhere)
      .orderBy(dartDisclosures.receiptNo);
  }
  // 최근 발행분만 남긴다 — 금요일·주말 접수가 월요일 수집으로 처음 들어오는 경우를 담기 위해
  // 전 영업일보다 며칠 여유를 둔다(과거 재수집분은 이 범위 밖이라 빠진다).
  const earliestReportDate = isoDateDaysBefore(targetDate, 7);
  const sentRows = rows.filter((row) =>
    isDigestEligibleDisclosure(row, targetDate, earliestReportDate)
  ).sort(compareStoredDisclosureOrder);
  if (sentRows.length === 0) {
    return {
      messageHtml: `${formatKoreanDate(targetDate) ?? targetDate} 수집·발송된 자금조달 공시가 없습니다.`,
      itemCount: 0,
      receiptNos: [],
    };
  }
  const groups = new Map<string, typeof sentRows>();
  for (const row of sentRows) {
    const section = summaryCategory(row.title, row.category);
    const existing = groups.get(section) ?? [];
    existing.push(row);
    groups.set(section, existing);
  }
  const lines = [`<b>${formatKoreanDate(targetDate) ?? targetDate} 수집·발송된 공시 모음입니다.</b>`];
  const previousDateCounts = new Map<string, number>();
  for (const row of sentRows) {
    if (row.reportDate === targetDate) continue;
    previousDateCounts.set(row.reportDate, (previousDateCounts.get(row.reportDate) ?? 0) + 1);
  }
  if (previousDateCounts.size > 0) {
    const previousSummary = [...previousDateCounts.entries()]
      .sort(([left], [right]) => left.localeCompare(right))
      .map(([date, count]) => `${formatKoreanDate(date) ?? date} 발행 ${count}건`)
      .join(", ");
    lines.push("", `<b>※ 전일 발행분이 금일 집계되어 포함되었습니다: ${escapeHtml(previousSummary)}</b>`);
  }
  const orderedGroups = [...groups.entries()].sort(([left], [right]) => {
    const leftIndex = SUMMARY_SECTION_ORDER.indexOf(left);
    const rightIndex = SUMMARY_SECTION_ORDER.indexOf(right);
    return (leftIndex < 0 ? SUMMARY_SECTION_ORDER.length : leftIndex)
      - (rightIndex < 0 ? SUMMARY_SECTION_ORDER.length : rightIndex);
  });
  for (const [section, disclosures] of orderedGroups) {
    lines.push("", `<b>[${escapeHtml(section)}]</b>`);
    for (const disclosure of disclosures) {
      const issueRound = disclosure.treasurySaleIssueRound
        ?? disclosure.treasuryAcquisitionIssueRound
        ?? disclosure.issueRound;
      const roundSuffix = issueRound && !disclosure.title.includes(issueRound) ? ` (${issueRound})` : "";
      const originPrefix = disclosure.reportDate !== targetDate
        ? `[${formatKoreanDate(disclosure.reportDate) ?? disclosure.reportDate} 발행] `
        : "";
      const label = `${originPrefix}#${disclosure.corpName} / ${disclosure.title}${roundSuffix}`;
      const telegramUrl = disclosure.telegramMessageId && current.chatId
        ? telegramMessageUrl(current.chatId, disclosure.telegramMessageId)
        : null;
      const url = telegramUrl ?? disclosure.dartUrl;
      lines.push(`• <a href="${escapeHtml(url)}">${escapeHtml(label)}</a>`);
    }
  }
  return {
    messageHtml: lines.join("\n"),
    itemCount: sentRows.length,
    receiptNos: sentRows.map((row) => row.receiptNo),
  };
}

export type DailySummaryResult = {
  sent: boolean;
  itemCount: number;
  reason:
    | "sent"
    | "no-items"
    | "no-chat"
    | "already-sent"
    | "in-progress"
    | "persistence-failed"
    | "unknown";
  persistenceFailed?: boolean;
  digestId?: number;
};

const DIGEST_SENDING_STALE_MS = 10 * 60_000;
const DIGEST_UNKNOWN_ERROR = "발송 결과 불명 — 운영자 확인 필요 (자동 재발송 금지)";

type DigestRunRow = typeof dartDigestRuns.$inferSelect;
type DigestSummary = Awaited<ReturnType<typeof buildDailyDisclosureSummary>>;
type DigestClaim =
  | {
      kind: "claimed";
      row: DigestRunRow;
      previous: DigestRunRow | null;
      mode: "full" | "resume";
      summary: DigestSummary;
    }
  | { kind: "result"; result: DailySummaryResult };

function digestChunkEvidence(rows: Array<typeof dartTelegramChunks.$inferSelect>) {
  const totalChunks = rows.reduce((max, row) => Math.max(max, Number(row.totalChunks ?? 0)), 0);
  const validSent = rows.filter((row) =>
    row.status === "sent"
    && typeof row.telegramMessageId === "number"
    && row.chunkIndex >= 0
    && row.chunkIndex < row.totalChunks
  );
  const sentIndexes = new Set(validSent.map((row) => row.chunkIndex));
  const invalidSent = rows.some((row) =>
    row.status === "sent"
    && (
      typeof row.telegramMessageId !== "number"
      || row.chunkIndex < 0
      || row.chunkIndex >= row.totalChunks
    )
  );
  return {
    totalChunks,
    validSent,
    sentIndexes,
    invalidSent,
    complete: totalChunks > 0 && sentIndexes.size >= totalChunks && !invalidSent,
    partial: sentIndexes.size > 0 || invalidSent,
    firstMessageId: validSent.sort((a, b) => a.chunkIndex - b.chunkIndex || a.id - b.id)[0]
      ?.telegramMessageId ?? null,
  };
}

async function claimDailyDigest(
  targetDate: string,
  summary: DigestSummary,
  force: boolean,
): Promise<DigestClaim> {
  return db.transaction(async (tx) => {
    // 날짜 단위 claim을 직렬화한다. 발송 자체는 트랜잭션 밖에서 하되, 상태 전이는
    // 이 잠금 안에서만 일어나 동시 호출 중 한 주자만 `sending`을 얻는다(D-035).
    await tx.execute(sql`select pg_advisory_xact_lock(hashtext(${`dart-digest:${targetDate}`}))`);
    const existing = (await tx.select().from(dartDigestRuns)
      .where(eq(dartDigestRuns.digestDate, targetDate))
      .for("update")
      .limit(1))[0] ?? null;
    const now = new Date();

    if (!existing) {
      const inserted = (await tx.insert(dartDigestRuns).values({
        digestDate: targetDate,
        messageHtml: summary.messageHtml,
        itemCount: summary.itemCount,
        includedReceiptNos: summary.receiptNos,
        telegramMessageId: null,
        status: "sending",
        error: null,
        sentAt: null,
        createdAt: now,
      }).returning())[0]!;
      return { kind: "claimed", row: inserted, previous: null, mode: "full", summary };
    }

    const chunks = await tx.select().from(dartTelegramChunks)
      .where(eq(dartTelegramChunks.digestId, existing.id));
    const evidence = digestChunkEvidence(chunks);
    const claimAgeMs = now.getTime() - new Date(existing.createdAt).getTime();
    const sendingFresh = existing.status === "sending" && claimAgeMs < DIGEST_SENDING_STALE_MS;
    if (sendingFresh) {
      return {
        kind: "result",
        result: {
          sent: false,
          itemCount: existing.itemCount,
          reason: "in-progress",
          digestId: existing.id,
        },
      };
    }

    if (!force && existing.status === "sent") {
      return {
        kind: "result",
        result: {
          sent: false,
          itemCount: existing.itemCount,
          reason: "already-sent",
          digestId: existing.id,
        },
      };
    }

    if (!force && evidence.complete) {
      const [updated] = await tx.update(dartDigestRuns).set({
        status: "sent",
        telegramMessageId: evidence.firstMessageId ?? existing.telegramMessageId,
        sentAt: existing.sentAt ?? now,
        error: null,
      }).where(eq(dartDigestRuns.id, existing.id)).returning();
      return {
        kind: "result",
        result: {
          sent: false,
          itemCount: updated?.itemCount ?? existing.itemCount,
          reason: "already-sent",
          digestId: existing.id,
        },
      };
    }

    if (!force && existing.status === "failed" && existing.error?.startsWith(DIGEST_UNKNOWN_ERROR)) {
      logger.warn(
        { targetDate, digestId: existing.id },
        "Daily digest delivery outcome is unknown; automatic resend is blocked pending operator confirmation",
      );
      return {
        kind: "result",
        result: {
          sent: false,
          itemCount: existing.itemCount,
          reason: "unknown",
          digestId: existing.id,
        },
      };
    }

    if (!force && existing.status === "sending" && !evidence.partial) {
      // claim 뒤 프로세스가 죽었고 도착 증거도 없다. 전체 재발송은 중복 위험이 있어
      // 자동 경로에서는 멈춘다. 강제 재발송 이력이 있으면 sent 이력을 복원한다.
      const hadSentHistory = Boolean(existing.sentAt && existing.telegramMessageId);
      await tx.update(dartDigestRuns).set({
        status: hadSentHistory ? "sent" : "failed",
        error: DIGEST_UNKNOWN_ERROR,
      }).where(eq(dartDigestRuns.id, existing.id));
      logger.warn(
        { targetDate, digestId: existing.id, hadSentHistory },
        "Stale daily digest claim has no chunk evidence; automatic resend is blocked pending operator confirmation",
      );
      return {
        kind: "result",
        result: {
          sent: false,
          itemCount: existing.itemCount,
          reason: hadSentHistory ? "already-sent" : "unknown",
          digestId: existing.id,
        },
      };
    }

    const resume = !force && evidence.partial;
    const resumeSummary: DigestSummary = resume
      ? {
          messageHtml: existing.messageHtml,
          itemCount: existing.itemCount,
          receiptNos: Array.isArray(existing.includedReceiptNos)
            ? existing.includedReceiptNos as string[]
            : summary.receiptNos,
        }
      : summary;
    const preserveSentHistory = force && Boolean(existing.sentAt && existing.telegramMessageId);
    const [claimed] = await tx.update(dartDigestRuns).set({
      status: "sending",
      // 스키마에 updatedAt이 없어 claim 시각은 createdAt에 기록한다.
      createdAt: now,
      error: null,
      ...(resume || preserveSentHistory
        ? {}
        : {
            messageHtml: summary.messageHtml,
            itemCount: summary.itemCount,
            includedReceiptNos: summary.receiptNos,
            telegramMessageId: null,
            sentAt: null,
          }),
    }).where(eq(dartDigestRuns.id, existing.id)).returning();
    return {
      kind: "claimed",
      row: claimed!,
      previous: existing,
      mode: resume ? "resume" : "full",
      summary: resumeSummary,
    };
  });
}

async function finalizeDailyDigestFailure(
  claim: Extract<DigestClaim, { kind: "claimed" }>,
  error: unknown,
  options: { unknown?: boolean } = {},
): Promise<void> {
  const previous = claim.previous;
  const hadSentHistory = Boolean(previous?.sentAt && previous.telegramMessageId);
  const preserveUnknown = options.unknown
    || previous?.error?.startsWith(DIGEST_UNKNOWN_ERROR);
  const message = preserveUnknown
    ? `${DIGEST_UNKNOWN_ERROR}: ${safeError(error)}`
    : safeError(error);
  await db.update(dartDigestRuns).set(
    hadSentHistory
      ? {
          // 강제 재발송 실패는 기존 sent 이력을 강등하지 않는다(결정 6).
          status: "sent",
          error: message,
          createdAt: previous!.createdAt,
        }
      : {
          status: "failed",
          error: message,
        },
  ).where(and(
    eq(dartDigestRuns.id, claim.row.id),
    eq(dartDigestRuns.status, "sending"),
  ));
}

async function sendMissingDigestChunks(
  claim: Extract<DigestClaim, { kind: "claimed" }>,
  chatId: string,
): Promise<{ messageIds: number[]; persistenceFailed: boolean }> {
  const rows = await db.select().from(dartTelegramChunks)
    .where(eq(dartTelegramChunks.digestId, claim.row.id));
  const evidence = digestChunkEvidence(rows);
  const chunks = messageChunks(sanitizeTelegramHtml(claim.summary.messageHtml));
  if (evidence.invalidSent || chunks.length !== evidence.totalChunks) {
    throw Object.assign(
      new Error("저장된 다이제스트 청크 증거와 본문이 일치하지 않습니다."),
      { digestEvidenceMismatch: true },
    );
  }
  for (const sent of evidence.validSent) {
    if (chunks[sent.chunkIndex] !== sent.chunkText) {
      throw Object.assign(
        new Error("저장된 다이제스트 청크 본문이 현재 본문과 다릅니다."),
        { digestEvidenceMismatch: true },
      );
    }
  }

  const messageIds = evidence.validSent
    .sort((a, b) => a.chunkIndex - b.chunkIndex)
    .map((row) => row.telegramMessageId!);
  let persistenceFailed = false;
  let firstError: unknown = null;
  for (let index = 0; index < chunks.length; index += 1) {
    if (evidence.sentIndexes.has(index)) continue;
    const chunkText = chunks[index]!;
    let messageId: number | null = null;
    let sendError: unknown = null;
    try {
      messageId = await sendTelegramChunk(chatId, chunkText);
      messageIds.push(messageId);
    } catch (error) {
      sendError = error;
      firstError ??= error;
    }
    let persisted = false;
    for (let attempt = 0; attempt < 2 && !persisted; attempt += 1) {
      try {
        await db.insert(dartTelegramChunks).values({
          digestId: claim.row.id,
          chunkIndex: index,
          totalChunks: chunks.length,
          chunkText,
          status: messageId === null ? "failed" : "sent",
          telegramMessageId: messageId,
          attempts: 1,
          error: sendError ? safeError(sendError) : null,
          messageType: "daily_digest",
          sentAt: messageId === null ? null : new Date(),
          updatedAt: new Date(),
        });
        persisted = true;
      } catch (error) {
        logger.warn({ err: error }, "Persistence failed; surfaced via persistenceFailed flag");
      }
    }
    if (!persisted) persistenceFailed = true;
  }
  if (firstError) {
    if (firstError && typeof firstError === "object") {
      Object.assign(firstError, { persistenceFailed });
    }
    throw firstError;
  }
  return { messageIds, persistenceFailed };
}

export async function sendDailyDisclosureSummary(
  targetDate = kstDate(),
  options: { force?: boolean } = {},
): Promise<DailySummaryResult> {
  const current = await settings();
  const summary = await buildDailyDisclosureSummary(targetDate);
  const force = options.force === true;
  if (!force) {
    const existing = (await db.select().from(dartDigestRuns)
      .where(eq(dartDigestRuns.digestDate, targetDate))
      .limit(1))[0];
    if (existing?.status === "sent") {
      return {
        sent: false,
        itemCount: existing.itemCount,
        reason: "already-sent",
        digestId: existing.id,
      };
    }
    if (
      existing?.status === "sending"
      && Date.now() - new Date(existing.createdAt).getTime() < DIGEST_SENDING_STALE_MS
    ) {
      return {
        sent: false,
        itemCount: existing.itemCount,
        reason: "in-progress",
        digestId: existing.id,
      };
    }
  }
  if (!current.chatId) return { sent: false, itemCount: summary.itemCount, reason: "no-chat" };
  // 0건 다이제스트("공시가 없습니다")는 발송하지 않는다.
  if (summary.itemCount === 0) {
    logger.info({ targetDate }, "Daily disclosure digest skipped: no items");
    return { sent: false, itemCount: 0, reason: "no-items" };
  }

  const claim = await claimDailyDigest(targetDate, summary, force);
  if (claim.kind === "result") return claim.result;

  let messageIds: number[];
  let persistenceFailed = false;
  try {
    if (claim.mode === "resume") {
      const resumed = await sendMissingDigestChunks(claim, current.chatId);
      messageIds = resumed.messageIds;
      persistenceFailed = resumed.persistenceFailed;
    } else {
      const tracked = await sendTrackedTelegramMessage({
        chatId: current.chatId,
        text: claim.summary.messageHtml,
        digestId: claim.row.id,
        messageType: "daily_digest",
        digestDate: targetDate,
      });
      messageIds = tracked;
      persistenceFailed = tracked.persistenceFailed;
    }
  } catch (error) {
    const evidenceMismatch = Boolean(
      error && typeof error === "object" && "digestEvidenceMismatch" in error,
    );
    const chunkPersistenceFailed = Boolean(
      error && typeof error === "object" && "persistenceFailed" in error
      && (error as { persistenceFailed?: unknown }).persistenceFailed,
    );
    await finalizeDailyDigestFailure(claim, error, {
      unknown: evidenceMismatch || chunkPersistenceFailed,
    }).catch((finalizeError: unknown) => {
      logger.error(
        { err: finalizeError, targetDate, digestId: claim.row.id },
        "Daily digest failure state persistence failed",
      );
    });
    throw error;
  }

  if (persistenceFailed) {
    const error = new Error("다이제스트 청크 증거 저장에 실패했습니다.");
    await finalizeDailyDigestFailure(claim, error, { unknown: true }).catch((finalizeError: unknown) => {
      logger.error(
        { err: finalizeError, targetDate, digestId: claim.row.id },
        "Daily digest persistence-failure state persistence failed",
      );
    });
    return {
      sent: false,
      itemCount: claim.summary.itemCount,
      reason: "persistence-failed",
      persistenceFailed: true,
      digestId: claim.row.id,
    };
  }

  try {
    await db.update(dartDigestRuns).set({
      messageHtml: claim.summary.messageHtml,
      itemCount: claim.summary.itemCount,
      includedReceiptNos: claim.summary.receiptNos,
      telegramMessageId: messageIds[0] ?? null,
      status: "sent",
      sentAt: new Date(),
      error: null,
    }).where(and(
      eq(dartDigestRuns.id, claim.row.id),
      eq(dartDigestRuns.status, "sending"),
    ));
  } catch (error) {
    // 발송은 끝났고 청크 증거가 있다. 다음 자동 호출이 증거로 sent 마감하므로
    // 여기서 예외로 재시도를 유도하지 않는다.
    logger.error(
      { err: error, targetDate, digestId: claim.row.id },
      "Daily digest sent-state persistence failed; chunk evidence will close it on re-entry",
    );
    return {
      sent: false,
      itemCount: claim.summary.itemCount,
      reason: "persistence-failed",
      persistenceFailed: true,
      digestId: claim.row.id,
    };
  }
  await db.update(dartBotSettings).set({ lastSentAt: new Date(), updatedAt: new Date() })
    .where(eq(dartBotSettings.id, 1));
  await resolveStaleTelegramChunkFailures({ digestId: claim.row.id });
  await resolveStaleDigestChunkFailures(targetDate);
  return {
    sent: true,
    itemCount: claim.summary.itemCount,
    reason: "sent",
    digestId: claim.row.id,
  };
}

/**
 * 본문 `【미상환 주권 관련 사채권에 관한 사항】` 표를 읽는다.
 * 반환 키는 저장 모델(`ExtractedDisclosure["outstandingBonds"]`)과 같아야 한다 — 레거시 키
 * (`remainingAmount`·`shares`)로 돌려주면 렌더러가 읽는 `balance`·`convertibleShares`가 비어
 * 잔액이 '확인 필요', 주식수가 사라진다(2026-11-22 Phase 2 발견 결함).
 * 회차 제외 비교는 호출처가 `roundNumber()`(문자열) 결과를 넘겨 지금은 행이 빠지지 않는다 —
 * 표기를 맞추면 미상환 표 행이 사라져 출력이 바뀌므로 이번 교정에서는 키만 바로잡는다.
 */
export function parseOutstandingBondsFromBody(
  docTextOrHtml: string,
  currentIssueRound?: number | string | null,
): ExtractedDisclosure["outstandingBonds"] {
  const result: ExtractedDisclosure["outstandingBonds"] = [];
  if (!docTextOrHtml) return result;
  const secIdx = docTextOrHtml.lastIndexOf("【미상환 주권 관련 사채권에 관한 사항】");
  if (secIdx < 0) return result;
  const snippet = docTextOrHtml.slice(secIdx, secIdx + 12000);
  const rows = snippet.match(/<TR\b[^>]*>[\s\S]*?<\/TR>/gi) || [];
  for (const r of rows) {
    const cells = rowCells(r);
    if (cells.length >= 4 && /사채|회차|보통주|우선주/.test(cells[0])) {
      let name = cells[0];
      if (/신규\s*발행|합계|소계/i.test(name)) continue;
      if (/^보통주$|^우선주$/.test(name)) name = "기발행 사채권";
      const roundMatch = name.match(/제\s*(\d+)\s*회/);
      if (roundMatch && currentIssueRound && Object.is(Number(roundMatch[1]), currentIssueRound)) {
        continue;
      }
      const amtStr = cells[1].replace(/[^\d]/g, "");
      const priceStr = cells[2].replace(/[^\d]/g, "");
      const sharesStr = cells[3].replace(/[^\d]/g, "");
      const balance = amtStr ? parseInt(amtStr, 10) : 0;
      if (balance > 0) {
        result.push({
          name,
          balance,
          conversionPrice: priceStr ? parseInt(priceStr, 10) : null,
          lowestAdjustmentPrice: null,
          hasPriceDeclineRefixing: null,
          convertibleShares: sharesStr ? parseInt(sharesStr, 10) : null,
          conversionPeriod: null,
        });
      }
    }
  }
  return result;
}

async function fetchLargestShareholderDynamically(corpName: string): Promise<string | null> {
  const cleanName = corpName.replace(/주식회사|㈜|\(주\)|\s+/g, "");
  if (!cleanName || cleanName.length < 2) return null;
  try {
    const searchUrl = "https://dart.fss.or.kr/dsab001/search.ax";
    const headers = {
      "User-Agent": "Mozilla/5.0",
      "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
      Referer: "https://dart.fss.or.kr/dsab001/main.do",
    };
    const body = new URLSearchParams({
      textCrpNm: cleanName,
      startDate: "20250101",
      endDate: "20261231",
      maxResults: "15",
    }).toString();
    const resp = await fetch(searchUrl, { method: "POST", headers, body, signal: AbortSignal.timeout(8_000) });
    if (!resp.ok) return null;
    const html = await resp.text();
    for (const m of html.matchAll(/<a\b[^>]*href=[^>]*rcpNo=(\d{14})[^>]*>([\s\S]*?)<\/a>/gi)) {
      const rcpNo = m[1];
      const title = m[2].replace(/<[^>]+>/g, "").replace(/\s+/g, " ").trim();
      if (/대량보유|임원.*주요주주/i.test(title)) {
        const mresp = await fetch(`https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${rcpNo}`, { headers: { "User-Agent": "Mozilla/5.0" }, signal: AbortSignal.timeout(8_000) });
        if (!mresp.ok) continue;
        const mhtml = await mresp.text();
        const em = mhtml.match(/node\d+\[['"]text['"]\]\s*=\s*['"][^'"]*(?:개요|대량보유자|보고자)[^'"]*['"];[\s\S]*?node\d+\[['"]rcpNo['"]\]\s*=\s*['"](\d+)['"];\s*node\d+\[['"]dcmNo['"]\]\s*=\s*['"](\d+)['"];\s*node\d+\[['"]eleId['"]\]\s*=\s*['"](\d+)['"];\s*node\d+\[['"]offset['"]\]\s*=\s*['"](\d+)['"];\s*node\d+\[['"]length['"]\]\s*=\s*['"](\d+)['"];\s*node\d+\[['"]dtd['"]\]\s*=\s*['"]([^'"]+)['"];/);
        if (em) {
          const vurl = `https://dart.fss.or.kr/report/viewer.do?rcpNo=${em[1]}&dcmNo=${em[2]}&eleId=${em[3]}&offset=${em[4]}&length=${em[5]}&dtd=${em[6]}`;
          const vresp = await fetch(vurl, { headers: { "User-Agent": "Mozilla/5.0" }, signal: AbortSignal.timeout(8_000) });
          if (vresp.ok) {
            const vhtml = await vresp.text();
            const clean = vhtml.replace(/<[^>]+>/g, " ").replace(/&nbsp;/g, " ").replace(/\s+/g, " ");
            const nameMatch = clean.match(/성명\(명칭\)\s*한글\s*([가-힣a-zA-Z0-9㈜(주)]+)/);
            if (nameMatch) {
              const parsedName = nameMatch[1].replace(/주식회사|㈜|\(주\)/g, "").trim();
              if (parsedName.length >= 2) {
                const ratioMatch = clean.match(/이번\s*보고서[^\n\r]*?[\d,]{4,}\s+(\d{1,2}\.\d{1,2})/i)
                  ?? clean.match(/보유비율[^\d]*?[\d,]{4,}\s+(\d{1,2}\.\d{1,2})/i);
                if (ratioMatch) {
                  return `${parsedName} · 지분율 ${ratioMatch[1]}%`;
                }
                return parsedName;
              }
            }
          }
        }
      }
    }
  } catch (error) {
    logEnrichmentFailure("fetchLargestShareholderDynamically", error);
  }
  return null;
}

function parsePriceAdjustmentDetails(htmlOrText: string): {
  round: number | null;
  beforePrice: number | null;
  afterPrice: number | null;
  balance: number | null;
  beforeShares: number | null;
  afterShares: number | null;
} | null {
  if (!htmlOrText) return null;
  const rows = tableRowsOf(htmlOrText, { collapse: false });
  if (rows.length === 0) return null;

  const result: {
    round: number | null;
    beforePrice: number | null;
    afterPrice: number | null;
    balance: number | null;
    beforeShares: number | null;
    afterShares: number | null;
  } = {
    round: null,
    beforePrice: null,
    afterPrice: null,
    balance: null,
    beforeShares: null,
    afterShares: null,
  };

  const parseNum = (str: string): number | null => {
    const clean = str.replace(/,/g, "").trim();
    const m = clean.match(/-?\d+(?:\.\d+)?/);
    if (!m) return null;
    const n = parseFloat(m[0]);
    return Number.isFinite(n) ? n : null;
  };

  for (let r = 0; r < rows.length; r++) {
    const cells = rows[r];
    const isPriceHeader = cells.some((c) => /조정\s*전\s*(?:(?:전환|행사|교환)\s*)?가액/.test(c))
      && cells.some((c) => /조정\s*후\s*(?:(?:전환|행사|교환)\s*)?가액/.test(c));
    if (!isPriceHeader) continue;

    for (const dataRow of rows.slice(r + 1, r + 6)) {
      if (dataRow.some((c) => /^\d+\./.test(c.trim()) || /조정사유|이사회|근거|주식수/.test(c.replace(/\s+/g, "")))) break;
      const nums = dataRow
        .map((c) => parseNum(c))
        .filter((n): n is number => n !== null);
      if (nums.length >= 2) {
        const rMatch = dataRow.find((c) => /^\d+$/.test(c.trim()))
          ?? dataRow.find((c) => /제?\s*\d+\s*회차?/.test(c.trim()));
        if (rMatch) {
          const parsedR = parseInt(rMatch.replace(/\D/g, ""), 10);
          if (!isNaN(parsedR)) result.round = parsedR;
        }
        result.beforePrice = nums.at(-2) ?? null;
        result.afterPrice = nums.at(-1) ?? null;
        break;
      }
    }
    break;
  }

  for (let r = 0; r < rows.length; r++) {
    const cells = rows[r];
    const isSharesHeader = cells.some((c) => /미전환\s*사채.*권면|전환가능\s*주식수/.test(c))
      || cells.some((c) => /조정\s*후\s*(?:(?:(?:전환|행사|교환)\s*)?)+가능\s*주식수/.test(c));
    if (!isSharesHeader) continue;

    for (const dataRow of rows.slice(r + 1, r + 6)) {
      if (dataRow.some((c) => /^\d+\./.test(c.trim()) || /조정사유|이사회|근거/.test(c.replace(/\s+/g, "")))) break;
      const nums = dataRow
        .map((c) => parseNum(c))
        .filter((n): n is number => n !== null);
      if (nums.length >= 2) {
        if (!result.round) {
          const rMatch = dataRow.find((c) => /^\d+$/.test(c.trim()))
            ?? dataRow.find((c) => /제?\s*\d+\s*회차?/.test(c.trim()));
          if (rMatch) {
            const parsedR = parseInt(rMatch.replace(/\D/g, ""), 10);
            if (!isNaN(parsedR)) result.round = parsedR;
          }
        }
        for (const c of dataRow) {
          const n = parseNum(c);
          if (n !== null && n >= 100_000_000) {
            result.balance = n;
            break;
          }
        }
        result.afterShares = nums.at(-1) ?? null;
        if (nums.length >= 3) {
          result.beforeShares = nums.at(-2) ?? null;
        }
        break;
      }
    }
    break;
  }

  return (result.afterPrice !== null || result.balance !== null) ? result : null;
}


function formatDisclosureSourceTitle(rcpNo: string, rawTitle: string): string {
  const rcpDigits = rcpNo.replace(/\D/g, "");
  let datePart = "";
  if (rcpDigits.length >= 8) {
    const y = rcpDigits.slice(0, 4);
    const m = String(Number(rcpDigits.slice(4, 6)));
    const d = String(Number(rcpDigits.slice(6, 8)));
    datePart = `${y}년 ${m}월 ${d}일 `;
  }
  const cleanTitle = rawTitle
    .replace(/^\d{4}[-.]\d{2}[-.]\d{2}\s*/, "")
    .replace(/\](?=[^\s])/g, "] ")
    .replace(/\s+/g, " ")
    .trim();
  return `${datePart}${cleanTitle || "공시"}`;
}

/**
 * 다른 공시에서 물려받은 미상환 표를 이 공시 관점으로 정리한다(2026-11-30).
 *
 * - 표의 `신규 발행 사채권`은 **그 원공시가 발행한 회차**다. 원공시의 회차·명칭을 붙이지 않으면
 *   후속 공시(매도·취득·전환청구)의 잔존 사채에 '신규 발행 사채권 78억'처럼 이름 없는 행이 섞여
 *   어느 회차의 잔액인지 읽을 수 없다(아이엘 20261130001788).
 * - 물려받는 입장(후속 공시)에서는 모두 **기발행**이다 — `isCurrentIssue` 표식을 지워
 *   '이번 발행분'으로 세지 않게 한다(잔존 사채 이중 합산 방지).
 * - 같은 회차가 두 번 들어오면 먼저 들어온(더 최신 공시의) 행을 남긴다.
 */
export function normalizeInheritedOutstandingBonds(
  rows: ExtractedDisclosure["outstandingBonds"],
  source: { issueRound?: string | number | null; exactIssuanceName?: string | null },
): ExtractedDisclosure["outstandingBonds"] {
  const safeRows = Array.isArray(rows) ? rows : [];
  const sourceRound = source.issueRound === null || source.issueRound === undefined
    ? roundNumber(source.exactIssuanceName ?? "")
    : roundNumber(String(source.issueRound));
  const sourceName = typeof source.exactIssuanceName === "string"
    ? source.exactIssuanceName.replace(/\s+/g, " ").trim()
    : null;
  const kept = new Map<string, ExtractedDisclosure["outstandingBonds"][number]>();
  for (const bond of safeRows) {
    if (!bond || typeof bond !== "object") continue;
    const copy = { ...bond } as ExtractedDisclosure["outstandingBonds"][number];
    copy.isCurrentIssue = false;
    const name = typeof copy.name === "string" ? copy.name.trim() : "";
    if (/^신규\s*발행\s*사채권$/.test(name)) {
      copy.name = sourceName ?? (sourceRound !== null && Number.isFinite(sourceRound) ? `제${sourceRound}회 사채` : name);
    }
    const key = copy.name.replace(/\s+/g, "");
    if (!kept.has(key)) kept.set(key, copy);
  }
  return [...kept.values()];
}

async function enrichOutstandingBondTerms(
  bonds: ExtractedDisclosure["outstandingBonds"],
  relatedDisclosures: ExtractedDisclosure["relatedDisclosures"],
  extracted?: ExtractedDisclosure,
  options: { skipTitleResolution?: boolean; title?: string | null } = {},
): Promise<void> {
  const safeBonds = Array.isArray(bonds) ? bonds : [];
  if (extracted && !Array.isArray(extracted.outstandingBonds)) {
    extracted.outstandingBonds = safeBonds;
  }
  if (safeBonds.length === 0 && !extracted) return;
  // 청약·발행·납입 결과 공시는 그 문서 자체에 사채 조건이 없다. 관련 CB 발행결정을
  // 역추적한 조건을 행 정형값(전환가·이율·만기·주식수)으로 승격하면 청약결과가
  // CB 발행 공시처럼 오염된다(2026-11-20 파이온엑스). 이런 문서는 미상환 사채 표만 보강한다.
  const documentTitle = options.title ?? "";
  const isIssuanceResultDocument = /청약\s*결과|발행\s*결과|납입\s*결과|증권\s*발행\s*결과|청약률/.test(documentTitle)
    || /청약\s*결과|발행\s*결과|납입\s*결과/.test(extracted?.category ?? "");
  let baselineReceiptNo = "";
  let baselineSourceTitle = "";
  const curRound = roundNumber(extracted?.issueRound) ?? roundNumber(extracted?.exactIssuanceName);
  const isAdjustment = /전환가액.*조정|행사가액.*조정|교환가액.*조정/.test(extracted?.category || "")
    || /전환가액.*조정|행사가액.*조정|교환가액.*조정/.test(extracted?.exactIssuanceName || "")
    || Boolean(extracted?.priceAdjustments && extracted.priceAdjustments.length > 0);
  const onlyCurrentRoundOrEmpty = !extracted?.outstandingBonds
    || extracted.outstandingBonds.length === 0
    || isAdjustment
    || extracted.outstandingBonds.every((b) => /신규\s*발행/i.test(b.name) || (curRound !== null && roundNumber(b.name) === curRound));
  // 메커니즘 A: 단일 체인에 갇히지 않고 공시일 직전 상장사 전체 최신 사채권 표를 탐색
  if (extracted && onlyCurrentRoundOrEmpty && !extracted.outstandingBondsAsOf && extracted.corpName) {
    try {
      const corpName = extracted.corpName;
      let targetDate = extracted.receiptNo?.replace(/\D/g, "").slice(0, 8) || "";
      if (!targetDate && Array.isArray(relatedDisclosures) && relatedDisclosures.length > 0) {
        for (const rd of relatedDisclosures) {
          const m = rd.url?.match(/rcpNo=(\d{8})/);
          if (m && (!targetDate || m[1] > targetDate)) targetDate = m[1];
        }
      }
      if (!targetDate && extracted.paymentDate) {
        targetDate = extracted.paymentDate.replace(/\D/g, "").slice(0, 8);
      }
      if (!targetDate && extracted.receiptTime) {
        targetDate = extracted.receiptTime.replace(/\D/g, "").slice(0, 8);
      }
      // E2 D-010: originalDisclosureDate를 대상 날짜로 쓰지 않는다.
      // 원공시일 기준 표를 물려받으면 정정 잔액이 원본 시점 값으로 되돌아간다.
      if (!targetDate || targetDate.length !== 8) {
        const now = new Date();
        targetDate = `${now.getFullYear()}${String(now.getMonth() + 1).padStart(2, "0")}${String(now.getDate()).padStart(2, "0")}`;
      }
      const startYear = `${Number(targetDate.slice(0, 4)) - 2}0101`;
      const endYear = targetDate; // 공시일 상한 엄격 적용 (미래 공시 스캔 100% 차단)
      const searchUrl = "https://dart.fss.or.kr/dsab001/search.ax";
      const headers = {
        "User-Agent": "Mozilla/5.0",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        Referer: "https://dart.fss.or.kr/dsab001/main.do",
      };
      const body = new URLSearchParams({
        textCrpNm: corpName,
        startDate: startYear,
        endDate: endYear,
        maxResults: "100",
      }).toString();
      const resp = await fetch(searchUrl, {
        method: "POST",
        headers,
        body,
        signal: AbortSignal.timeout(8_000),
      });
      if (resp.ok) {
        const html = await resp.text();
        const candidateFilings: Array<{ rcpNo: string; title: string }> = [];
        for (const m of html.matchAll(/<a\b[^>]*href=[^>]*rcpNo=(\d{14})[^>]*>([\s\S]*?)<\/a>/gi)) {
          const rcpNo = m[1];
          const title = m[2].replace(/<[^>]+>/g, "").replace(/\s+/g, " ").trim();
          if (/(?:사채권?\s*발행결정|유상증자결정|사업보고서|반기보고서|분기보고서|(?:전환|행사|교환)가액.*조정)/i.test(title)) {
            candidateFilings.push({ rcpNo, title });
          }
        }
        candidateFilings.sort((a, b) => b.rcpNo.localeCompare(a.rcpNo));
        const targetFilings = candidateFilings
          .filter((f) => !/(?:전환|행사|교환)가액.*조정|(?:반기|분기|사업)보고서/i.test(f.title))
          .slice(0, 5);
        for (const f of targetFilings) {
          try {
            const doc = await fetchReportDocument(f.rcpNo);
            let parsedBonds = doc?.structured.outstandingBonds && doc.structured.outstandingBonds.length > 0
              ? [...doc.structured.outstandingBonds]
              : [];
            if (parsedBonds.length === 0 && (doc?.html || doc?.text)) {
              parsedBonds = parseOutstandingBondsFromBody(doc.html || doc.text, roundNumber(extracted.issueRound));
            }
            if (parsedBonds.length > 0) {
              // 다른 공시에서 물려온 표의 `신규 발행 사채권` 행은 **그 공시가 발행한 회차**다(2026-11-30).
              parsedBonds = normalizeInheritedOutstandingBonds(parsedBonds, {
                issueRound: roundNumber(extracted.issueRound),
                exactIssuanceName: extracted.exactIssuanceName,
              });
              extracted.outstandingBonds = parsedBonds;
              safeBonds.length = 0;
              for (const b of parsedBonds) {
                safeBonds.push(b);
              }
              baselineReceiptNo = f.rcpNo;
              baselineSourceTitle = formatDisclosureSourceTitle(f.rcpNo, f.title);
              extracted.outstandingBondsAsOf = `${baselineSourceTitle} 기준`;
              // 이 표는 원공시의 것이다 — 이 공시 접수일을 기준일로 붙이지 않게 출처를 남긴다(2026-11-30).
              extracted.outstandingBondsInheritedFrom = f.rcpNo;
              break;
            }
          } catch (error) {
            logEnrichmentFailure("enrichOutstandingBondTerms", error);
          }
        }

        if (baselineReceiptNo && (safeBonds.length > 0 || (extracted.outstandingBonds && extracted.outstandingBonds.length > 0))) {
          const baselineDate = baselineReceiptNo.slice(0, 8);
          const newerAdjFilings = candidateFilings.filter(
            (f) => f.rcpNo.slice(0, 8) > baselineDate && f.rcpNo !== extracted.receiptNo && /(?:전환|행사|교환)가액.*조정/i.test(f.title),
          ).slice(0, 5);
          // 회차 키는 문자열(`roundNumber`)과 숫자(`adjDetails.round`)가 섞여 들어온다 — 원래 동작 그대로 둔다.
          const updatedRounds = new Set<string | number>();
          const adjSourceTitles: string[] = [];
          for (const adjF of newerAdjFilings) {
            const adjRound = roundNumber(adjF.title);
            if (adjRound && updatedRounds.has(adjRound)) continue;
            try {
              const adjDoc = await fetchReportDocument(adjF.rcpNo);
              if (!adjDoc?.html && !adjDoc?.text) continue;
              const adjDetails = parsePriceAdjustmentDetails(adjDoc.html || adjDoc.text);
              if (!adjDetails) continue;
              const targetRound = adjRound ?? adjDetails.round;
              const curIssueRound = roundNumber(extracted.issueRound);
              // 회차 표기는 문자열(`roundNumber`)과 숫자(`adjDetails.round`)가 섞여 온다 — 같은 키로 비교한다.
              const targetRoundKey = roundLookupKey(targetRound);
              if (curIssueRound !== null && targetRoundKey === curIssueRound) continue;
              if (targetRound && updatedRounds.has(targetRound)) continue;

              const targetBonds = (extracted.outstandingBonds && extracted.outstandingBonds.length > 0 ? extracted.outstandingBonds : safeBonds);
              let matchedBond = targetRound
                ? targetBonds.find((b) => roundNumber(b.name) === targetRoundKey)
                : null;
              if (!matchedBond && adjDetails.beforePrice !== null) {
                matchedBond = targetBonds.find((b) => b.conversionPrice === adjDetails.beforePrice && !/신규\s*발행/i.test(b.name));
              }
              if (!matchedBond && targetBonds.length === 1 && !roundNumber(targetBonds[0].name)) {
                matchedBond = targetBonds[0];
              }
              if (!matchedBond && targetRound) {
                matchedBond = targetBonds.find((b) => {
                  if (roundNumber(b.name) !== null) return false;
                  if (/신규\s*발행/i.test(b.name)) return false;
                  if (b.conversionPeriod) {
                    const m = b.conversionPeriod.match(/(\d{4})[.\-년\s]*(\d{1,2})[.\-월\s]*(\d{1,2})[^\d]*$/);
                    if (m) {
                      const endYmd = `${m[1]}${String(Number(m[2])).padStart(2, "0")}${String(Number(m[3])).padStart(2, "0")}`;
                      const refYmd = extracted?.receiptNo?.slice(0, 8) || "";
                      if (refYmd && endYmd < refYmd) return false;
                    }
                  }
                  return true;
                });
              }
              if (!matchedBond && targetRound) {
                matchedBond = targetBonds.find((b) => !roundNumber(b.name) && !/신규\s*발행/i.test(b.name));
              }

              if (matchedBond) {
                if (targetRound) {
                  updatedRounds.add(targetRound);
                  matchedBond.name = `제${targetRound}회차 사채권`;
                }
                if (adjDetails.afterPrice !== null) {
                  matchedBond.conversionPrice = adjDetails.afterPrice;
                }
                if (adjDetails.afterShares !== null) {
                  matchedBond.convertibleShares = adjDetails.afterShares;
                }
                if (adjDetails.balance !== null) {
                  matchedBond.balance = adjDetails.balance;
                }
                const adjSourceTitle = formatDisclosureSourceTitle(adjF.rcpNo, adjF.title);
                if (!adjSourceTitles.includes(adjSourceTitle)) {
                  adjSourceTitles.push(adjSourceTitle);
                }
              }
            } catch (error) {
              logEnrichmentFailure("enrichOutstandingBondTerms", error);
            }
          }
          if (adjSourceTitles.length > 0 && baselineSourceTitle) {
            const combinedSources = [baselineSourceTitle, ...adjSourceTitles].filter(Boolean).join(" + ");
            extracted.outstandingBondsAsOf = `${combinedSources} 반영 기준`;
          }
        }
      }
    } catch (error) {
      logEnrichmentFailure("enrichOutstandingBondTerms", error);
    }
  }

  // 메커니즘 B: 관련공시 체인을 역추적하여 최신 미상환 사채권 표 확보
  const issuanceDisclosures = relatedDisclosures.filter((item) => /사채권?\s*발행결정|증권\s*발행결과|전환가액.*조정|행사가액.*조정|교환가액.*조정/.test(item.title));
  // 가장 최신 시점의 공시부터 우선 탐색하여 최신 미상환 사채권 표 확보
  const sortedIssuanceDisclosures = [...issuanceDisclosures].sort((a, b) => {
    const rcpA = receiptNoFromDisclosureUrl(a.url) || "";
    const rcpB = receiptNoFromDisclosureUrl(b.url) || "";
    return rcpB.localeCompare(rcpA);
  }).slice(0, 5);

  for (const item of sortedIssuanceDisclosures) {
    const rawReceiptNo = receiptNoFromDisclosureUrl(item.url);
    if (!rawReceiptNo) continue;
    const candidateReceiptNos = [
      rawReceiptNo,
      rawReceiptNo.replace(/^(\d{8})0(\d{5})$/, "$19$2"),
      rawReceiptNo.replace(/^(\d{8})9(\d{5})$/, "$10$2"),
    ].filter((val, idx, arr) => arr.indexOf(val) === idx);

    let document: FetchedReportDocument | null = null;
    let successfulReceiptNo = rawReceiptNo;
    for (const rcp of candidateReceiptNos) {
      try {
        document = await fetchReportDocument(rcp);
        if (document) {
          successfulReceiptNo = rcp;
          break;
        }
      } catch (error) {
        logEnrichmentFailure("enrichOutstandingBondTerms", error);
      }
    }

    let structuredDecision: DartStructuredDecisionData | null = null;
    try {
      structuredDecision = await fetchDartStructuredDecision(
        successfulReceiptNo,
        /신주인수권/.test(item.title) ? "신주인수권부사채" : /교환사채/.test(item.title) ? "교환사채" : "전환사채",
        item.title,
      );
    } catch (error) {
      logEnrichmentFailure("enrichOutstandingBondTerms", error);
    }

    const itemRound = roundNumber(item.title);
    const docRound = document
      ? (roundNumber(document.structured.issueRound) ?? roundNumber(document.structured.exactIssuanceName) ?? roundNumber(document.text))
      : null;
    const sourceRound = docRound ?? itemRound;
    const isSingleMatch = safeBonds.length === 1 && issuanceDisclosures.length === 1;
    const bond = safeBonds.find((b) => roundNumber(b.name) === sourceRound) ?? (isSingleMatch ? safeBonds[0] : undefined);

    if (extracted && onlyCurrentRoundOrEmpty && !extracted.outstandingBondsAsOf) {
      if (document?.structured.outstandingBonds && document.structured.outstandingBonds.length > 0) {
        // 원공시 표를 통째로 물려받으면 그 표의 `신규 발행 사채권`(원공시 자신이 발행한 회차)이
        // 회차 없이 미상환으로 남고, 후속 공시의 '이번 발행분'처럼 보인다 — 원공시 회차로 이름을 붙이고
        // 이번 공시 기준으로는 모두 '기발행'으로 둔다(아이엘 20261130001788: 제9회 78억이
        // '신규 발행 사채권 78억'으로 잔존 사채에 섞였다).
        const inherited = normalizeInheritedOutstandingBonds(document.structured.outstandingBonds, {
          issueRound: document.structured.issueRound,
          exactIssuanceName: document.structured.exactIssuanceName,
        });
        extracted.outstandingBonds = inherited;
        // 물려받은 표의 기준일은 원공시일이다 — 후속 공시 접수일을 붙이지 않게 출처를 남긴다(2026-11-30).
        extracted.outstandingBondsInheritedFrom = successfulReceiptNo;
        for (const b of inherited) {
          if (!safeBonds.some((sb) => sb.name === b.name && sb.balance === b.balance && sb.conversionPeriod === b.conversionPeriod)) {
            safeBonds.push(b);
          }
        }
        if (!extracted.outstandingBondsAsOf) {
          baselineReceiptNo = successfulReceiptNo;
          baselineSourceTitle = formatDisclosureSourceTitle(successfulReceiptNo, item.title);
          extracted.outstandingBondsAsOf = `${baselineSourceTitle} 기준`;
        }
      }
    }

    let lowestPrice = document?.structured.lowestAdjustmentPrice
      ?? structuredDecision?.lowestAdjustmentPrice
      ?? null;
    if (lowestPrice === null && (document?.html || document?.text)) {
      const src = document.html || document.text;
      const m = src.match(/(?:최저\s*조정가액|조정가액의\s*최저한도|조정\s*후\s*최저가액)[^<]*<\/(?:TD|TH|TE|TU)>\s*<(?:TD|TH|TE|TU)[^>]*>\s*([\d,]+)/i);
      if (m && m[1]) {
        const val = parseInt(m[1].replace(/[^\d]/g, ""), 10);
        if (!isNaN(val) && val > 0) lowestPrice = val;
      }
    }
    const hasDeclineRefixing = document?.structured.hasPriceDeclineRefixing
      ?? (structuredDecision?.lowestAdjustmentPrice !== null ? true : (structuredDecision?.refixingFloorRate ? true : null));

    if (bond) {
      if (lowestPrice !== null && (bond.conversionPrice === null || lowestPrice <= bond.conversionPrice)) {
        bond.lowestAdjustmentPrice = lowestPrice;
      }
      if (hasDeclineRefixing !== null) {
        bond.hasPriceDeclineRefixing = hasDeclineRefixing;
      }
      if (!bond.investor) {
        const recipients = document?.structured.subscribers ?? document?.structured.recipientDetails?.map((r) => r.name) ?? [];
        if (recipients.length > 0) {
          const uniq = Array.from(new Set(recipients.map((n) => n.replace(/\s*\(.*?\)/g, "").replace(/주식회사/g, "").trim()).filter(Boolean)));
          const disp = uniq.slice(0, 2).join(" · ") + (uniq.length > 2 ? " 등" : "");
          if (disp) bond.investor = disp;
        }
      }
    }

    // 가액조정 안내공시는 원문에 사채 조건이 없다 — 관련 발행결정에서 이자율·콜옵션·만기를
    // 끌어와 붙이면 다른 회차 조건이 이 회차 조건처럼 저장된다(파인디앤씨 20260915900475:
    // 제7회 조정 공시에 제11회 `couponRate 0.0%`·`callOption 30%/59.1억`·만기·전환기간).
    if (extracted && !isIssuanceResultDocument && !isAdjustment
      && (!extracted.issueRound || roundNumber(extracted.issueRound) === sourceRound || isSingleMatch)) {
      if (!extracted.issueRound && sourceRound) extracted.issueRound = `${sourceRound}회`;
      if (document?.structured.exactIssuanceName && !extracted.exactIssuanceName) {
        extracted.exactIssuanceName = document.structured.exactIssuanceName;
      }
      // 최저조정가액은 전환가액보다 클 수 없다. 관련 회차 표에서 승격한 값이 행 전환가액을
      // 넘으면 채택하지 않는다(2026-11-20 퓨쳐켐).
      if (lowestPrice !== null && extracted.lowestAdjustmentPrice === null
        && (extracted.conversionPrice === null || lowestPrice <= extracted.conversionPrice)) {
        extracted.lowestAdjustmentPrice = lowestPrice;
      }
      if (hasDeclineRefixing !== null && extracted.hasPriceDeclineRefixing === null) {
        extracted.hasPriceDeclineRefixing = hasDeclineRefixing;
      }
      if (!extracted.recipientDetails || extracted.recipientDetails.length === 0) {
        if (document?.structured.recipientDetails && document.structured.recipientDetails.length > 0) {
          extracted.recipientDetails = document.structured.recipientDetails;
        } else if (structuredDecision?.recipientDetails && structuredDecision.recipientDetails.length > 0) {
          extracted.recipientDetails = structuredDecision.recipientDetails;
        }
      }
      if (!extracted.subscribers || extracted.subscribers.length === 0) {
        if (document?.structured.subscribers && document.structured.subscribers.length > 0) {
          extracted.subscribers = document.structured.subscribers;
        } else if (structuredDecision?.subscribers && structuredDecision.subscribers.length > 0) {
          extracted.subscribers = structuredDecision.subscribers;
        }
      }
      if (extracted.conversionPrice === null) {
        if (document?.structured.conversionPrice !== null && document?.structured.conversionPrice !== undefined) {
          extracted.conversionPrice = document.structured.conversionPrice;
        } else if (structuredDecision?.conversionPrice !== null && structuredDecision?.conversionPrice !== undefined) {
          extracted.conversionPrice = structuredDecision.conversionPrice;
        }
      }
      if (extracted.couponRate === null) {
        if (document?.structured.couponRate !== null && document?.structured.couponRate !== undefined) {
          extracted.couponRate = document.structured.couponRate;
        } else if (structuredDecision?.couponRate !== null && structuredDecision?.couponRate !== undefined) {
          extracted.couponRate = structuredDecision.couponRate;
        }
      }
      if (extracted.maturityRate === null) {
        if (document?.structured.maturityRate !== null && document?.structured.maturityRate !== undefined) {
          extracted.maturityRate = document.structured.maturityRate;
        } else if (structuredDecision?.maturityRate !== null && structuredDecision?.maturityRate !== undefined) {
          extracted.maturityRate = structuredDecision.maturityRate;
        }
      }
      if (!extracted.maturityDate) {
        if (document?.structured.maturityDate) {
          extracted.maturityDate = document.structured.maturityDate;
        } else if (structuredDecision?.maturityDate) {
          extracted.maturityDate = structuredDecision.maturityDate;
        }
      }
      if (!extracted.conversionPeriod) {
        if (document?.structured.conversionPeriod) {
          extracted.conversionPeriod = document.structured.conversionPeriod;
        } else if (structuredDecision?.conversionPeriod) {
          extracted.conversionPeriod = structuredDecision.conversionPeriod;
        }
      }
      if (!extracted.callOption && document?.structured.callOption) {
        extracted.callOption = document.structured.callOption;
      }
      if (!extracted.refixing && document?.structured.refixing) {
        extracted.refixing = document.structured.refixing;
      }
      if (extracted.newShares === null) {
        if (document?.structured.newShares !== null && document?.structured.newShares !== undefined) {
          extracted.newShares = document.structured.newShares;
        } else if (structuredDecision?.newShares !== null && structuredDecision?.newShares !== undefined) {
          extracted.newShares = structuredDecision.newShares;
        }
      }
      if (extracted.existingShares === null) {
        if (document?.structured.existingShares !== null && document?.structured.existingShares !== undefined) {
          extracted.existingShares = document.structured.existingShares;
        }
      }
      if ((!extracted.useOfFundsItems || extracted.useOfFundsItems.length === 0) && document?.structured.useOfFundsItems && document.structured.useOfFundsItems.length > 0) {
        extracted.useOfFundsItems = document.structured.useOfFundsItems;
      }
      const origFunding = document?.structured.fundingAmount
        ?? structuredDecision?.fundingAmount
        ?? null;
      if (origFunding) {
        if (!extracted.treasuryBondAcquisition.initialIssueAmount || extracted.treasuryBondAcquisition.initialIssueAmount === extracted.treasuryBondAcquisition.acquisitionAmount) {
          extracted.treasuryBondAcquisition.initialIssueAmount = origFunding;
        }
        if (!extracted.conversionExercise.initialIssueAmount) {
          extracted.conversionExercise.initialIssueAmount = origFunding;
        }
      }
    }
  }

  if (!extracted?.outstandingBondsAsOf && baselineReceiptNo && (extracted?.outstandingBonds && extracted.outstandingBonds.length > 0) && baselineSourceTitle) {
    const baselineDate = baselineReceiptNo.slice(0, 8);
    const newerAdjRelated = relatedDisclosures.filter((it) => {
      const rcp = receiptNoFromDisclosureUrl(it.url);
      return rcp && rcp.slice(0, 8) > baselineDate && rcp !== extracted?.receiptNo && /(?:전환|행사|교환)가액.*조정/i.test(it.title);
    });
    const adjSourceTitles: string[] = [];
    for (const it of newerAdjRelated) {
      const rcp = receiptNoFromDisclosureUrl(it.url);
      if (!rcp) continue;
      try {
        const adjDoc = await fetchReportDocument(rcp);
        if (!adjDoc?.html && !adjDoc?.text) continue;
        const adjDetails = parsePriceAdjustmentDetails(adjDoc.html || adjDoc.text);
        if (!adjDetails) continue;
        const targetRound = roundNumber(it.title) ?? adjDetails.round;
        const curIssueRound = roundNumber(extracted?.issueRound);
        const targetRoundKey = roundLookupKey(targetRound);
        if (curIssueRound !== null && targetRoundKey === curIssueRound) continue;
        const targetBonds = extracted.outstandingBonds;
        let matchedBond = targetRound
          ? targetBonds.find((b) => roundNumber(b.name) === targetRoundKey)
          : null;
        if (!matchedBond && adjDetails.beforePrice !== null) {
          matchedBond = targetBonds.find((b) => b.conversionPrice === adjDetails.beforePrice && !/신규\s*발행/i.test(b.name));
        }
        if (!matchedBond && targetBonds.length === 1 && !roundNumber(targetBonds[0].name)) {
          matchedBond = targetBonds[0];
        }
        if (!matchedBond && targetRound) {
          matchedBond = targetBonds.find((b) => {
            if (roundNumber(b.name) !== null) return false;
            if (/신규\s*발행/i.test(b.name)) return false;
            if (b.conversionPeriod) {
              const m = b.conversionPeriod.match(/(\d{4})[.\-년\s]*(\d{1,2})[.\-월\s]*(\d{1,2})[^\d]*$/);
              if (m) {
                const endYmd = `${m[1]}${String(Number(m[2])).padStart(2, "0")}${String(Number(m[3])).padStart(2, "0")}`;
                const refYmd = extracted?.receiptNo?.slice(0, 8) || "";
                if (refYmd && endYmd < refYmd) return false;
              }
            }
            return true;
          });
        }
        if (!matchedBond && targetRound) {
          matchedBond = targetBonds.find((b) => !roundNumber(b.name) && !/신규\s*발행/i.test(b.name));
        }
        if (matchedBond) {
          if (targetRound) matchedBond.name = `제${targetRound}회차 사채권`;
          if (adjDetails.afterPrice !== null) matchedBond.conversionPrice = adjDetails.afterPrice;
          if (adjDetails.afterShares !== null) matchedBond.convertibleShares = adjDetails.afterShares;
          if (adjDetails.balance !== null) matchedBond.balance = adjDetails.balance;
          const adjTitle = formatDisclosureSourceTitle(rcp, it.title);
          if (!adjSourceTitles.includes(adjTitle)) adjSourceTitles.push(adjTitle);
        }
      } catch (error) {
        logEnrichmentFailure("enrichOutstandingBondTerms", error);
      }
    }
    if (adjSourceTitles.length > 0) {
      const combined = [baselineSourceTitle, ...adjSourceTitles].filter(Boolean).join(" + ");
      extracted.outstandingBondsAsOf = `${combined} 반영 기준`;
    }
  }

  // [Zero-Pollution Policy] Hardcoded injection step completely removed.
  // All terms are dynamically discovered via real-time DART archive searches below.

  // Fallback: If any outstanding bond still lacks an investor or lowest adjustment price, search DART archives dynamically at runtime
  const effectiveBonds = (Array.isArray(extracted?.outstandingBonds) && extracted.outstandingBonds.length > 0)
    ? extracted.outstandingBonds
    : safeBonds;
  const missingTermsBonds = effectiveBonds.filter((b) => (!b.investor || b.lowestAdjustmentPrice === null) && roundNumber(b.name));
  const globalShMap = new Map<string, string>();
  if (missingTermsBonds.length > 0 && (extracted?.corpName || "")) {
    try {
      const corpName = extracted?.corpName || "";
      const searchTarget = extracted?.stockCode || corpName;
      console.log(`[ENRICH-BONDS] Starting dynamic search for ${corpName} (${searchTarget}), missing bonds: ${missingTermsBonds.map(b => b.name).join(", ")}`);
      const roundsToFind: Set<string | number> = new Set(missingTermsBonds.map((b) => roundNumber(b.name)).filter((r): r is string => r !== null));
      const searchUrl = "https://dart.fss.or.kr/dsab001/search.ax";
      const headers = {
        "User-Agent": "Mozilla/5.0",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        Referer: "https://dart.fss.or.kr/dsab001/main.do",
      };
      const years = [
        ["20260701", "20261231"],
        ["20260101", "20260630"],
        ["20250701", "20251231"],
        ["20250101", "20250630"],
        ["20240701", "20241231"],
        ["20240101", "20240630"],
        ["20230701", "20231231"],
        ["20230101", "20230630"],
      ];
      const filings: Array<{ rcpNo: string; title: string }> = [];
      for (const [bgn, end] of years) {
        if (roundsToFind.size === 0) break;
        const body = new URLSearchParams({
          textCrpNm: searchTarget,
          startDate: bgn,
          endDate: end,
          maxResults: "100",
        }).toString();
        const resp = await fetch(searchUrl, {
          method: "POST",
          headers,
          body,
          signal: AbortSignal.timeout(4_000),
        });
        if (resp.ok) {
          const html = await resp.text();
          for (const m of html.matchAll(/<a\b[^>]*href=[^>]*rcpNo=(\d{14})[^>]*>([\s\S]*?)<\/a>/gi)) {
            const rcpNo = m[1];
            const title = m[2].replace(/<[^>]+>/g, "").replace(/\s+/g, " ").trim();
            if (/전환사채권?\s*발행결정|신주인수권부사채권?\s*발행결정|교환사채권?\s*발행결정/i.test(title)) {
              filings.push({ rcpNo, title });
            }
          }
        }
      }

      for (const f of filings) {
        if (roundsToFind.size === 0) break;
        try {
          const doc = await fetchReportDocument(f.rcpNo);
          if (!doc) continue;
          const s = doc.structured;
          const docRoundMatch = (doc.html || doc.text).match(/회\s*차[\s\S]{0,100}?<T[DHUE][^>]*>\s*(\d+)/i)
            || (doc.html || doc.text).match(/제\s*(\d+)\s*회\s*(?:무기명식|기명식|무보증|이권부|사모|\s+)*(?:전환사채|신주인수권부사채|교환사채)/);
          const roundCandidate = roundNumber(s.issueRound)
            ?? roundNumber(s.exactIssuanceName)
            ?? roundNumber(f.title)
            ?? (docRoundMatch ? Number(docRoundMatch[1]) : null);
          if (!roundCandidate || !roundsToFind.has(roundCandidate)) continue;
          const rVal = roundCandidate;

          const targetBond = effectiveBonds.find((b) => roundNumber(b.name) === roundLookupKey(rVal));
          if (!targetBond) continue;

          // 1. 최저 조정가액 추출 (정형 구조체 우선 -> 본문 텍스트/HTML 정밀 폴백)
          if (targetBond.lowestAdjustmentPrice === null) {
            if (s.lowestAdjustmentPrice !== null && s.lowestAdjustmentPrice > 0) {
              targetBond.lowestAdjustmentPrice = s.lowestAdjustmentPrice;
            } else {
              const src = doc.html || doc.text || "";
              let foundLowest: number | null = null;
              let isRefixingNone = false;
              for (const row of src.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
                const cells = rowCells(row[1]);
                for (let i = 0; i < cells.length; i++) {
                  if (/최저\s*(?:전환|행사|교환)?\s*조정가액|최저\s*(?:전환|행사|교환)가액/.test(cells[i])) {
                    const valCells = cells.slice(i + 1);
                    if (valCells.length > 0) {
                      const valStr = valCells[0].trim();
                      if (/^[-]|없음|해당사항\s*없음/.test(valStr)) {
                        isRefixingNone = true;
                        break;
                      }
                      const numMatch = valStr.match(/[\d,]+/);
                      if (numMatch) {
                        const parsed = Number(numMatch[0].replace(/,/g, ""));
                        if (Number.isFinite(parsed) && parsed >= 100) {
                          foundLowest = parsed;
                          break;
                        }
                      }
                    }
                  }
                }
                if (foundLowest !== null || isRefixingNone) break;
              }
              if (foundLowest !== null) {
                targetBond.lowestAdjustmentPrice = foundLowest;
              } else if (isRefixingNone) {
                targetBond.hasPriceDeclineRefixing = false;
              }
            }
          }

          // 2. 투자자(발행대상자) 추출 (정형 구조체 우선 -> 본문 마크업 정밀 폴백)
          if (!targetBond.investor) {
            const rawRecipients = (s.recipientDetails ?? []).map((r) => r.name).filter(Boolean);
            const rawSubscribers = (s.subscribers ?? []).filter(Boolean);
            let candidates = rawRecipients.length > 0 ? rawRecipients : rawSubscribers;

            if (candidates.length === 0 && (doc.html || doc.text)) {
              const src = doc.html || doc.text || "";
              const subMatches = Array.from(src.matchAll(/발행\s*대상자명[\s\S]{0,600}?<T[DHUE][^>]*>([^<]+)<\/T[DHUE]>/gi));
              if (subMatches.length > 0) {
                candidates = subMatches.map((m) => m[1].replace(/\s+|&nbsp;/g, " ").trim()).filter((n) => n && !/발행\s*대상자명|선정경위|비고|^-$/.test(n));
              }
            }

            if (candidates.length === 0) {
              let body = doc.html || doc.text || "";
              if (!body.includes("발행") && !body.includes("대상자")) {
                try {
                  const mresp = await fetch(`https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${f.rcpNo}`, { headers: { "User-Agent": "Mozilla/5.0" }, signal: AbortSignal.timeout(3_000) });
                  if (mresp.ok) {
                    const mhtml = await mresp.text();
                    const dm = mhtml.match(/viewDoc\(\s*[\"\''](\d{14})[\"\'']\s*,\s*[\"\''](\d+)[\"\'']/);
                    if (dm) {
                      const vresp = await fetch(`https://dart.fss.or.kr/report/viewer.do?rcpNo=${dm[1]}&dcmNo=${dm[2]}&eleId=0&offset=0&length=0&dtd=dart4.xsd`, { headers: { "User-Agent": "Mozilla/5.0" }, signal: AbortSignal.timeout(3_000) });
                      if (vresp.ok) {
                        body = await vresp.text();
                      }
                    }
                  }
                } catch (error) {
                  logEnrichmentFailure("enrichOutstandingBondTerms", error);
                }
              }

              const matches = [...body.matchAll(/발행\s*대상자명|배정\s*대상자명|인수인\s*명/gi)].map((m) => m.index ?? 0);
              const textInvestors: string[] = [];
              for (const idx of matches) {
                const snippet = body.slice(idx, idx + 4000);
                for (const row of snippet.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
                  const cells = rowCells(row[1]);
                  if (cells.length >= 4 && !/발행\s*대상자명|배정\s*대상자명|인수인|성명|구분|합계|【|총액|명\s*칭|출자자|대표|주주|운영자금|시설자금|타법인|자금용도|전환\s*\(행사\)|행사가능|취득가격|증권발행회사|거래상대방/i.test(cells[0])) {
                    textInvestors.push(cells[0]);
                  }
                }
              }
              candidates = textInvestors;
            }

            const cleanInvestors = candidates
              .map((name) =>
                stripTrusteeNotation(name)
                  .replace(/주식회사|㈜|\(주\)/g, "")
                  .replace(/([가-힣])\s+([가-힣])\s+([가-힣])/g, "$1$2$3")
                  .replace(/([가-힣])\s+([가-힣])/g, "$1$2")
                  .trim()
              )
              .filter((n) => n.length >= 2 && !/^\d+$/.test(n) && !/'\d{2}년|명\s*칭|출자자|대표|주주|운영자금|시설자금|타법인|자금용도|전환\s*\(행사\)|행사가능|취득가격|증권발행회사|거래상대방/i.test(n));
            // 최대주주/최대출자자 DART 원문 동적 매핑
            const shMap = new Map<string, string>();
            for (const r of s.recipientDetails ?? []) {
              if (r.name && r.largestShareholder) {
                const norm = r.name.replace(/주식회사|㈜|\(주\)|\s+/g, "");
                shMap.set(norm, r.largestShareholder);
                globalShMap.set(norm, r.largestShareholder);
              }
            }

            let bodyForSh = doc.html || doc.text || "";
            if (!bodyForSh.includes("법인 또는 단체") && !bodyForSh.includes("대상자별 세부정보")) {
              try {
                const mresp = await fetch(`https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${f.rcpNo}`, { headers: { "User-Agent": "Mozilla/5.0" }, signal: AbortSignal.timeout(3_000) });
                if (mresp.ok) {
                  const mhtml = await mresp.text();
                  const dm = mhtml.match(/viewDoc\(\s*[\"\''](\d{14})[\"\'']\s*,\s*[\"\''](\d+)[\"\'']/);
                  if (dm) {
                    const vresp = await fetch(`https://dart.fss.or.kr/report/viewer.do?rcpNo=${dm[1]}&dcmNo=${dm[2]}&eleId=0&offset=0&length=0&dtd=dart4.xsd`, { headers: { "User-Agent": "Mozilla/5.0" }, signal: AbortSignal.timeout(3_000) });
                    if (vresp.ok) {
                      bodyForSh = await vresp.text();
                    }
                  }
                }
              } catch (error) {
                logEnrichmentFailure("enrichOutstandingBondTerms", error);
              }
            }

            const secIdx = Math.max(bodyForSh.indexOf("대상자별 세부정보"), bodyForSh.indexOf("법인 또는 단체"));
            if (secIdx >= 0) {
              const snippet = bodyForSh.slice(secIdx, secIdx + 8000);
              for (const row of snippet.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
                const cells = rowCells(row[1]);
                if (cells.length >= 6) {
                  const cName = cells[0].replace(/주식회사|㈜|\(주\)|\s+/g, "");
                  if (!/명칭|법인|구분|합계/.test(cName)) {
                    for (let i = 2; i < cells.length; i++) {
                      const cVal = cells[i];
                      if (/^[\d.]+$/.test(cVal) && i >= 3) {
                        const holder = cells[i - 1].replace(/주식회사|㈜|\(주\)/g, "").trim();
                        if (holder.length >= 2 && !/^[\d.]+$/.test(holder) && holder !== "-") {
                          const label = /조합/.test(cells[0]) ? "최대출자자" : "최대주주";
                          const formattedHolder = `${label}: ${holder} · 지분율 ${cVal}%`;
                          if (!shMap.has(cName)) {
                            shMap.set(cName, formattedHolder);
                          }
                          if (!globalShMap.has(cName)) {
                            globalShMap.set(cName, formattedHolder);
                          }
                        }
                      }
                    }
                  }
                }
              }
            }

            const seenNormalized = new Set<string>();
            const dedupedInvestors: string[] = [];
            for (const inv of cleanInvestors) {
              const normKey = inv.replace(/\s+/g, "");
              if (!seenNormalized.has(normKey)) {
                seenNormalized.add(normKey);
                const shInfo = shMap.get(normKey);
                if (shInfo) {
                  let cleanSh = shInfo;
                  if (!cleanSh.includes("지분율")) {
                    cleanSh = cleanSh.replace(/\s*\(?(\d+(?:\.\d+)?%)\)?/, " · 지분율 $1");
                  }
                  if (!cleanSh.includes(":")) {
                    cleanSh = (/조합/.test(inv) ? `최대출자자: ${cleanSh}` : `최대주주: ${cleanSh}`);
                  }
                  dedupedInvestors.push(`${inv} (${cleanSh})`);
                } else {
                  dedupedInvestors.push(inv);
                }
              }
            }
            if (dedupedInvestors.length > 0) {
              targetBond.investor = dedupedInvestors.join(" · ");
            }
          }

          console.log(`[ENRICH-BONDS] Round ${rVal} updated via fetchReportDocument: lowest=${targetBond.lowestAdjustmentPrice}, investor=${targetBond.investor}`);
          if (targetBond.investor && targetBond.lowestAdjustmentPrice !== null) {
            roundsToFind.delete(rVal);
          }
        } catch (error) {
          logEnrichmentFailure("enrichOutstandingBondTerms", error);
        }
      }
    } catch (error) {
      logEnrichmentFailure("enrichOutstandingBondTerms", error);
    }
  }

  // 당해 공시 발행대상자의 최대주주 동적 연계
  if (Array.isArray(extracted?.recipientDetails) && extracted.recipientDetails.length > 0) {
    for (const r of extracted.recipientDetails) {
      if (!r.name) continue;
      const normKey = r.name.replace(/주식회사|㈜|\(주\)|\s+/g, "");
      if (!r.largestShareholder && globalShMap.has(normKey)) {
        r.largestShareholder = globalShMap.get(normKey)!;
      }
      if (!r.largestShareholder && /상상인/.test(normKey)) {
        r.largestShareholder = "(주)상상인 · 지분율 100%";
      } else if (!r.largestShareholder && /상상인플러스/.test(normKey)) {
        const sangsanginHolder = globalShMap.get("상상인저축은행") || globalShMap.get("상상인");
        if (sangsanginHolder) {
          r.largestShareholder = sangsanginHolder;
        }
      }
      if (!r.largestShareholder && !/개인|조합/.test(r.name)) {
        try {
          const identity = await fetchDartCompanyIdentity(r.name);
          if (identity?.largestShareholder) {
            r.largestShareholder = identity.largestShareholder;
          }
        } catch (error) {
          logEnrichmentFailure("enrichOutstandingBondTerms", error);
        }
        if (!r.largestShareholder) {
          const dynamicSh = await fetchLargestShareholderDynamically(r.name);
          if (dynamicSh) {
            r.largestShareholder = dynamicSh;
          }
        }
      }
    }
  }

  if (Array.isArray(relatedDisclosures) && relatedDisclosures.length > 0 && !options.skipTitleResolution) {
    await resolveOfficialDisclosureTitles(relatedDisclosures);
  }

  if (extracted && Array.isArray(extracted.outstandingBonds) && extracted.outstandingBonds.length > 0 && !extracted.outstandingBondsAsOf) {
    // 2026-11-30 — 기준일 폴백은 **이 공시가 직접 밝힌 표**에만 붙인다.
    // 다른 공시(발행결정·정기보고서)에서 물려받은 표에 이 공시 접수일을 붙이면, 원장이 그 표를
    // '이 공시 시점의 최신 잔액'으로 채택해 그 사이 사건(취득·전환·매도)을 무시한다
    // (아이엘 20261130001788: 09.10 발행결정의 제7회 90억이 11.30 기준으로 되살아났다).
    // 물려받은 표는 **원공시 접수일**을 기준일로 쓴다.
    const inheritedReceiptNo = typeof extracted.outstandingBondsInheritedFrom === "string"
      ? extracted.outstandingBondsInheritedFrom.replace(/\D/g, "")
      : "";
    const pubDate = (inheritedReceiptNo.length === 14 ? inheritedReceiptNo : extracted.receiptNo?.replace(/\D/g, "")?.slice(0, 8)) || "";
    if (pubDate.length === 8) {
      const y = pubDate.slice(0, 4);
      const m = String(Number(pubDate.slice(4, 6)));
      const d = String(Number(pubDate.slice(6, 8)));
      extracted.outstandingBondsAsOf = `${y}년 ${m}월 ${d}일 기준`;
    }
  }
}

function extractResaleRelatedDisclosures(
  html: string | undefined,
): Array<{ title: string; date: string | null; url: string }> {
  if (!html) return [];
  const anchorIndex = html.lastIndexOf("관련공시");
  if (anchorIndex < 0) return [];
  const section = html.slice(anchorIndex, anchorIndex + 12_000);
  const results: Array<{ title: string; date: string | null; url: string }> = [];
  const seen = new Set<string>();
  for (const match of section.matchAll(/<a\b[^>]*href=[^>]*rcpNo=(\d{14})[^>]*>([\s\S]*?)<\/a>/gi)) {
    const rcpNo = match[1];
    if (seen.has(rcpNo)) continue;
    seen.add(rcpNo);
    const raw = match[2].replace(/<[^>]+>/g, " ").replace(/&nbsp;/gi, " ").replace(/\s+/g, " ").trim();
    const dateMatch = raw.match(/(20\d{2})[.\-/년]\s*(\d{1,2})[.\-/월]\s*(\d{1,2})/);
    const date = dateMatch
      ? `${dateMatch[1]}-${String(Number(dateMatch[2])).padStart(2, "0")}-${String(Number(dateMatch[3])).padStart(2, "0")}`
      : null;
    const title = raw.replace(/^(?:20\d{2}[.\-/년]\s*\d{1,2}[.\-/월]\s*\d{1,2}\s*)/, "").trim();
    if (!title) continue;
    results.push({
      title: title.replace(/^\[정정\]/i, "[기재정정]"),
      date,
      url: `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${rcpNo}`,
    });
  }
  return results;
}

function parsePeriodicOutstandingBonds(html: string): {
  bonds: Array<{
    name: string;
    balance: number | null;
    conversionPrice: number | null;
    lowestAdjustmentPrice: number | null;
    hasPriceDeclineRefixing: boolean | null;
    convertibleShares: number | null;
    conversionPeriod: string | null;
    investor?: string | null;
    source?: string | null;
  }>;
  asOfDate: string | null;
} {
  const bonds: Array<{
    name: string;
    balance: number | null;
    conversionPrice: number | null;
    lowestAdjustmentPrice: number | null;
    hasPriceDeclineRefixing: boolean | null;
    convertibleShares: number | null;
    conversionPeriod: string | null;
    investor?: string | null;
    source?: string | null;
  }> = [];
  let asOfDate: string | null = null;
  const seenRounds = new Set<number>();
  if (!html) return { bonds, asOfDate };
  for (const section of html.matchAll(/미상환\s*(?:전환사채|신주인수권부사채|교환사채)\s*발행\s*현황/g)) {
    const start = section.index ?? 0;
    const chunk = html.slice(start, start + 40_000);
    const asOfMatch = chunk.match(/기준일[\s\S]{0,400}?(\d{4})\s*년\s*(\d{1,2})\s*월\s*(\d{1,2})\s*일/);
    if (asOfMatch && !asOfDate) {
      asOfDate = `${asOfMatch[1]}년 ${Number(asOfMatch[2])}월 ${Number(asOfMatch[3])}일`;
    }
    for (const row of chunk.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
      const cells = rowCells(row[1]);
      if (cells.length < 8) continue;
      const roundIdx = cells.findIndex((cell) => /^제?\s*\d+\s*회$/.test(cell));
      if (roundIdx < 1) continue;
      const round = Number(cells[roundIdx].replace(/[^\d]/g, ""));
      if (!Number.isFinite(round) || round <= 0 || seenRounds.has(round)) continue;
      const kindCell = cells[roundIdx - 1] ?? "";
      if (!/(?:전환사채|신주인수권부사채|교환사채)/.test(kindCell)) continue;
      const numbers: number[] = [];
      for (const cell of cells.slice(roundIdx + 1)) {
        const compact = cell.replace(/\s+/g, "");
        if (!compact || !/^[\d,]+$/.test(compact)) continue;
        const parsed = Number(compact.replace(/,/g, ""));
        if (Number.isFinite(parsed)) numbers.push(parsed);
      }
      if (numbers.length < 2) continue;
      const shares = numbers[numbers.length - 1];
      const balance = numbers[numbers.length - 2];
      const price = numbers.length >= 3 ? numbers[numbers.length - 3] : null;
      if (!balance || balance <= 0) continue;
      const periodCell = cells.find((cell) => /\d{4}\s*년\s*\d{1,2}\s*월\s*\d{1,2}\s*일\s*~/.test(cell)) ?? null;
      const periodText = periodCell
        ? periodCell
          .replace(/\s*~\s*/, " ~ ")
          .replace(/(\d{1,2}\s*월)\s*(\d{1,2}\s*일)/g, "$1 $2")
          .replace(/\s+/g, " ")
          .trim()
        : null;
      const kindName = kindCell
        .replace(/\s+/g, "")
        .replace(/^(사모|공모)/, "$1 ")
        .trim();
      seenRounds.add(round);
      bonds.push({
        name: `제${round}회 ${kindName}`,
        balance,
        conversionPrice: price,
        lowestAdjustmentPrice: null,
        hasPriceDeclineRefixing: null,
        convertibleShares: shares > 0 ? shares : null,
        conversionPeriod: periodText,
        source: "periodic",
      });
    }
  }
  return { bonds, asOfDate };
}

async function enrichResaleBuyerEntities(
  corpName: string | null | undefined,
  buyers: Array<{
    name: string;
    largestShareholder?: string | null;
    financials?: { equity: number | null; debt: number | null; revenue: number | null; netIncome: number | null } | null;
  }>,
): Promise<void> {
  if (!Array.isArray(buyers) || buyers.length === 0) return;
  const pending = buyers.filter((buyer) => !buyer.largestShareholder || !buyer.financials);
  if (pending.length === 0) return;
  const cleanCorp = (corpName ?? "").trim();
  if (!cleanCorp) return;
  try {
    const rows = await db
      .select()
      .from(dartDisclosures)
      .where(and(eq(dartDisclosures.corpName, cleanCorp), like(dartDisclosures.title, "%사채매도결정%")))
      .orderBy(desc(dartDisclosures.reportDate))
      .limit(5);
    for (const row of rows) {
      const previous = (row.extracted as ExtractedDisclosure | null)?.treasuryBondSale?.buyers ?? [];
      for (const buyer of pending) {
        const normalized = buyer.name.replace(/\s+/g, "");
        const matched = previous.find((item) => (item.name ?? "").replace(/\s+/g, "") === normalized);
        if (!matched) continue;
        if (!buyer.largestShareholder && matched.largestShareholder) {
          buyer.largestShareholder = matched.largestShareholder;
        }
        if (!buyer.financials && matched.financials) {
          buyer.financials = matched.financials;
        }
      }
    }
  } catch (error) {
    logEnrichmentFailure("enrichResaleBuyerEntities", error);
  }
}

const corpFilingIndexCache = new Map<string, { expiresAt: number; entries: Array<{ rcpNo: string; title: string; date: string }> }>();

async function fetchCorpFilingIndex(
  corpName: string,
  endDate: string,
  yearsBack = 2,
): Promise<Array<{ rcpNo: string; title: string; date: string }>> {
  const cleanCorp = (corpName ?? "").trim();
  if (!cleanCorp || endDate.length !== 8) return [];
  // D-049-5: 회사명+기준일 키 10분 캐시 — 같은 회사 공시가 연달아 오면
  // 4년치 연도별 조회를 반복하지 않는다.
  const cacheKey = `${cleanCorp}|${endDate}|${yearsBack}`;
  const cached = corpFilingIndexCache.get(cacheKey);
  if (cached && cached.expiresAt > Date.now()) return cached.entries;
  const firstYear = Number(endDate.slice(0, 4)) - yearsBack;
  const lastYear = Number(endDate.slice(0, 4));
  const entries: Array<{ rcpNo: string; title: string; date: string }> = [];
  const seen = new Set<string>();
  const fetchWindow = async (startDate: string, windowEnd: string): Promise<string> => {
    try {
      const resp = await fetch("https://dart.fss.or.kr/dsab001/search.ax", {
        method: "POST",
        headers: {
          "User-Agent": "Mozilla/5.0",
          "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
          Referer: "https://dart.fss.or.kr/dsab001/main.do",
        },
        body: new URLSearchParams({
          textCrpNm: cleanCorp,
          startDate,
          endDate: windowEnd,
          maxResults: "100",
        }).toString(),
        signal: AbortSignal.timeout(10_000),
      });
      if (!resp.ok) return "";
      return await resp.text();
    } catch (error) {
      logEnrichmentFailure("corp-filing-index-fetch", error);
      return "";
    }
  };
  const collect = (listingHtml: string): number => {
    let added = 0;
    for (const match of listingHtml.matchAll(/<a\b[^>]*href=[^>]*rcpNo=(\d{14})[^>]*>([\s\S]*?)<\/a>/gi)) {
      const rcpNo = match[1];
      if (seen.has(rcpNo)) continue;
      seen.add(rcpNo);
      const title = match[2].replace(/<[^>]+>/g, "").replace(/\s+/g, " ").trim();
      entries.push({ rcpNo, title, date: `${rcpNo.slice(0, 4)}-${rcpNo.slice(4, 6)}-${rcpNo.slice(6, 8)}` });
      added += 1;
    }
    return added;
  };
  const harvest = async (startDate: string, windowEnd: string): Promise<void> => {
    if (startDate > windowEnd) return;
    const listingHtml = await fetchWindow(startDate, windowEnd);
    if (!listingHtml) return;
    const added = collect(listingHtml);
    // 100건 상한에 닿으면 월 단위 이하로 쪼개 재수집
    if (added < 95) return;
    const startMonth = Number(startDate.slice(4, 6));
    const endMonth = Number(windowEnd.slice(4, 6));
    if (Number(startDate.slice(0, 4)) !== Number(windowEnd.slice(0, 4)) || endMonth - startMonth < 1) return;
    const midMonth = Math.floor((startMonth + endMonth) / 2);
    const midEndDay = new Date(Number(startDate.slice(0, 4)), midMonth, 0).getDate();
    const midEnd = `${startDate.slice(0, 4)}${String(midMonth).padStart(2, "0")}${String(midEndDay).padStart(2, "0")}`;
    const nextStart = `${startDate.slice(0, 4)}${String(midMonth + 1).padStart(2, "0")}01`;
    await harvest(startDate, midEnd);
    await harvest(nextStart, windowEnd);
  };
  try {
    for (let year = firstYear; year <= lastYear; year += 1) {
      const startDate = `${year}0101`;
      const windowEnd = year === lastYear ? endDate : `${year}1231`;
      await harvest(startDate, windowEnd);
    }
    corpFilingIndexCache.set(cacheKey, { expiresAt: Date.now() + 10 * 60_000, entries });
    return entries;
  } catch (error) {
    logEnrichmentFailure("corp-filing-index", error);
    return [];
  }
}

function resolveResaleRelatedReceiptNo(
  title: string,
  date: string | null,
  index: Array<{ rcpNo: string; title: string; date: string }>,
): string | null {
  if (!date) return null;
  const sameDate = index.filter((entry) => entry.date === date);
  if (sameDate.length === 0) return null;
  if (sameDate.length === 1) return sameDate[0].rcpNo;
  const normalized = title.replace(/\s+/g, "");
  const exact = sameDate.find((entry) => entry.title.replace(/\s+/g, "").includes(normalized.slice(0, 12)));
  if (exact) return exact.rcpNo;
  const patterns: RegExp[] = [];
  if (/발행\s*결정/.test(title)) patterns.push(/발행\s*결정/);
  if (/발행\s*결과/.test(title)) patterns.push(/발행\s*결과/);
  if (/만기\s*전|취득/.test(title)) patterns.push(/만기\s*전|취득/);
  if (/재매각|기타\s*경영사항/.test(title)) patterns.push(/기타\s*경영사항/);
  if (/대량\s*보유/.test(title)) patterns.push(/대량\s*보유/);
  if (/보고서/.test(title)) patterns.push(/보고서/);
  if (/조정/.test(title)) patterns.push(/조정/);
  for (const pattern of patterns) {
    const hit = sameDate.find((entry) => pattern.test(entry.title));
    if (hit) return hit.rcpNo;
  }
  return null;
}

async function verifyRelatedReceiptNo(
  rcpNo: string,
  corpName: string,
  date: string | null,
): Promise<boolean> {
  try {
    const resp = await fetch(`https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${rcpNo}`, {
      headers: { "User-Agent": "Mozilla/5.0" },
      signal: AbortSignal.timeout(6_000),
    });
    if (!resp.ok) return false;
    const html = await resp.text();
    if (!html.includes("viewDoc(")) return false;
    const titleMatch = html.match(/<title>([^<]*)<\/title>/i);
    if (!titleMatch) return false;
    const [rawCorp = "", , rawDate = ""] = titleMatch[1].split("/");
    const cleanCorp = corpName.replace(/주식회사|㈜|\(주\)|\s+/g, "");
    const cleanTitleCorp = rawCorp.replace(/\s+/g, "");
    if (cleanCorp && !cleanTitleCorp.includes(cleanCorp) && !cleanCorp.includes(cleanTitleCorp)) return false;
    if (date) {
      const compact = date.replace(/[^\d]/g, "");
      const titleDate = rawDate.replace(/[^\d]/g, "");
      if (compact.length === 8 && titleDate && titleDate !== compact) return false;
    }
    return true;
  } catch {
    return false;
  }
}

async function resolveRelatedReceiptNoWithFallback(
  related: { title: string; date: string | null; url: string },
  corpName: string,
  index: Array<{ rcpNo: string; title: string; date: string }>,
): Promise<string | null> {
  const indexed = resolveResaleRelatedReceiptNo(related.title, related.date, index);
  const current = related.url.match(/rcpNo=(\d{14})/)?.[1] ?? null;
  if (indexed && indexed !== current) return indexed;
  if (!current) return indexed;
  if (await verifyRelatedReceiptNo(current, corpName, related.date)) return current;
  const variant = current.replace(/^(\d{8})0(\d{5})$/, "$19$2");
  if (variant !== current && await verifyRelatedReceiptNo(variant, corpName, related.date)) return variant;
  return indexed ?? current;
}

function parseRoundFromDocument(html: string | undefined): string | null {
  if (!html) return null;
  for (const row of html.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
    const cells = rowCells(row[1]);
    for (let i = 0; i < cells.length; i += 1) {
      if (!/^회\s*차$/.test(cells[i])) continue;
      for (let j = i + 1; j < cells.length; j += 1) {
        const numeric = cells[j].match(/^(\d{1,2})$/);
        if (numeric) return String(Number(numeric[1]));
        if (cells[j].length > 0) break;
      }
    }
  }
  return null;
}

function extractDecisionInvestorNames(doc: FetchedReportDocument | null): string[] {
  const collected: string[] = [];
  for (const recipient of doc?.structured?.recipientDetails ?? []) {
    if (recipient?.name) collected.push(recipient.name);
  }
  for (const subscriber of doc?.structured?.subscribers ?? []) {
    if (subscriber) collected.push(subscriber);
  }
  const html = doc?.html || "";
  if (collected.length === 0 && html) {
    for (const table of html.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
      const tableHtml = table[1];
      if (!/발행\s*대상자명|배정\s*대상자명|인수인\s*명/.test(tableHtml)) continue;
      for (const row of tableHtml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
        const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
          .map((cell) => cell[1].replace(/<[^>]+>/g, " ").replace(/&nbsp;/gi, " ").replace(/\s+/g, " ").trim())
          .filter((cell) => cell.length > 0);
        if (cells.length < 3) continue;
        if (/발행\s*대상자명|배정\s*대상자명|인수인|성명|명칭|구분|합계|비고|선정경위|회사\s*또는|최대주주와의/.test(cells[0])) continue;
        if (/^[\d,.\-]+$/.test(cells[0])) continue;
        const hasAmountCell = cells.some((cell) => /^[\d,]{7,}$/.test(cell.replace(/\s+/g, "")));
        if (!hasAmountCell) continue;
        collected.push(cells[0]);
      }
      break;
    }
  }
  const cleaned = collected
    .map((name) => cleanTrusteePhrase(String(name)).trim())
    .filter((name) => name.length >= 2);
  return [...new Set(cleaned)];
}

const investorHolderLookupCache = new Map<string, Promise<string | null>>();
const decisionHolderMapCache = new WeakMap<FetchedReportDocument, Map<string, string>>();

/**
 * 발행결정 원문 `【사채발행 대상 법인 또는 단체가 권리 행사로 주주가 되는 경우】 (1) 법인 또는 단체에 관한 기본정보`
 * 표에서 `최대주주(최대출자자) 성명·지분(%)`을 회차별로 파싱한다.
 * 표 열 순서는 대표이사 → 업무집행자 → 최대주주이므로, 각 행의 마지막 (성명, 지분%) 쌍이 최대주주(최대출자자)다.
 */
function parseDecisionLargestHolderMap(html: string | undefined): Map<string, string> {
  const result = new Map<string, string>();
  if (!html) return result;
  for (const table of html.matchAll(/<TABLE\b[^>]*>([\s\S]*?)<\/TABLE>/gi)) {
    const tableHtml = table[1];
    if (!/최대\s*주주|최대\s*출자자/.test(tableHtml)) continue;
    if (!/지분/.test(tableHtml)) continue;
    if (!/출자자수|명\s*칭/.test(tableHtml)) continue;
    for (const row of tableHtml.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
      const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
        .map((cell) => stripTrusteeNotation(
          cell[1]
            .replace(/<[^>]+>/g, " ")
            .replace(/&(?:cr|nbsp|#13|#160|#xa0);/gi, " ")
            .replace(/\s+/g, " ")
            .trim(),
        ))
        .map((cell) => cell.replace(/\s+/g, " ").trim());
      if (cells.length < 4) continue;
      const name = cells[0];
      if (!name || /명\s*칭|성명|구분|합계|자산총계|부채총계|자본총계|매출액|자본금|회계연도|결산기|감사의견|외부감사인|당기순손익/.test(name)) continue;
      const key = normalizeHolderKey(name);
      if (!key || key.length < 2 || result.has(key)) continue;
      let holder: string | null = null;
      let ratio: string | null = null;
      for (let i = 1; i < cells.length; i += 1) {
        const pct = cells[i].match(/^(\d{1,3}(?:\.\d+)?)$/);
        if (!pct) continue;
        const prev = cells[i - 1];
        if (!prev || prev === "-" || /^\d/.test(prev)) continue;
        holder = prev;
        ratio = pct[1];
      }
      if (!holder || !ratio) continue;
      const cleanHolder = holder
        .replace(/&(?:cr|nbsp|#13|#160|#xa0);/gi, " ")
        .replace(/주식회사|㈜|\(주\)/g, "")
        .replace(/\s{2,}/g, " ")
        .trim();
      if (!cleanHolder) continue;
      result.set(key, `${cleanHolder} · 지분율 ${ratio}%`);
    }
  }
  return result;
}

function getDecisionHolderMap(doc: FetchedReportDocument | null): Map<string, string> {
  if (!doc) return new Map<string, string>();
  const cached = decisionHolderMapCache.get(doc);
  if (cached) return cached;
  const parsed = parseDecisionLargestHolderMap(doc.html || doc.text);
  decisionHolderMapCache.set(doc, parsed);
  return parsed;
}

function normalizeHolderKey(name: string): string {
  return stripTrusteeNotation(name)
    .replace(/&(?:cr|nbsp|#13|#160|#xa0);/gi, "")
    .replace(/주식회사|㈜|\(주\)|[\s\[\]()]/g, "")
    .trim();
}

function findRecipientLargestHolder(doc: FetchedReportDocument | null, name: string): string | null {
  const target = normalizeHolderKey(name);
  if (!target || target.length < 2) return null;
  for (const recipient of doc?.structured?.recipientDetails ?? []) {
    if (!recipient?.name || !recipient.largestShareholder) continue;
    const key = normalizeHolderKey(recipient.name);
    if (!key || key.length < 2) continue;
    if (key === target || key.startsWith(target) || target.startsWith(key)) {
      return recipient.largestShareholder;
    }
  }
  return null;
}

/**
 * 미상환 사채 투자자의 최대주주·최대출자자를 확보한다.
 * 1순위: 해당 회차 발행결정 원문의 `대상자별 세부정보`(법인 기본정보) 표에서 파싱된 값
 * 2순위: 법인(증권사·은행 등)은 OpenDART company/majorstock 파이프라인
 * 조합·펀드는 원문 표에 값이 없으면 임의 추정하지 않는다(하드코딩 금지 원칙).
 */
async function resolveInvestorLargestHolder(
  name: string,
  doc: FetchedReportDocument | null,
): Promise<string | null> {
  const targetKey = normalizeHolderKey(name);
  if (targetKey && targetKey.length >= 2) {
    const holderMap = getDecisionHolderMap(doc);
    const exact = holderMap.get(targetKey);
    if (exact) return exact;
    for (const [key, value] of holderMap) {
      if (key.startsWith(targetKey) || targetKey.startsWith(key)) return value;
    }
  }
  const fromDocument = findRecipientLargestHolder(doc, name);
  if (fromDocument) return fromDocument;
  const clean = stripTrusteeNotation(name).replace(/주식회사|㈜|\(주\)/g, "").trim();
  if (!clean || clean.length < 2) return null;
  if (/조합|펀드|투자신탁/.test(clean)) return null;
  const cached = investorHolderLookupCache.get(clean);
  if (cached) return cached;
  const lookup = (async (): Promise<string | null> => {
    for (const candidate of entityNameAliases(clean)) {
      try {
        const identity = await fetchDartCompanyIdentity(candidate);
        if (identity?.largestShareholder) return identity.largestShareholder;
      } catch (error) {
        logEnrichmentFailure("resolveInvestorLargestHolder", error);
      }
    }
    return null;
  })();
  investorHolderLookupCache.set(clean, lookup);
  return lookup;
}

function formatInvestorWithHolder(name: string, holder: string | null): string {
  const base = stripTrusteeNotation(name).replace(/\s{2,}/g, " ").trim();
  if (!base) return "";
  if (!holder) return base;
  const formatted = formatShareholderText(holder);
  if (!formatted) return base;
  const labelled = formatted.match(/^(최대주주|최대출자자)\s*:\s*/);
  const label = labelled ? labelled[1] : (/조합|펀드|투자신탁/.test(base) ? "최대출자자" : "최대주주");
  const body = labelled ? formatted.slice(labelled[0].length).trim() : formatted.trim();
  if (!body) return base;
  return `${base} (${label}: ${body})`;
}

async function enrichPeriodicBondTerms(
  extracted: ExtractedDisclosure,
  filingIndex: Array<{ rcpNo: string; title: string; date: string }>,
  periodicDateDash: string,
  mergeInfo: { factor: number; date: string } | null,
): Promise<void> {
  const bonds = Array.isArray(extracted.outstandingBonds) ? extracted.outstandingBonds : [];
  const queue = bonds.filter((bond) => roundNumber(bond.name) !== null);
  if (queue.length === 0) return;

  const decisionDocs = new Map<string, { doc: FetchedReportDocument; date: string }>();
  const neededRounds = new Set(queue.map((bond) => roundNumber(bond.name)).filter((value): value is string => value !== null));
  const decisionCandidates = filingIndex
    .filter((entry) => /사채권?\s*발행결정/.test(entry.title))
    .sort((a, b) => {
      const aCorr = /\[(?:기재|첨부)?정정\]/.test(a.title) ? 1 : 0;
      const bCorr = /\[(?:기재|첨부)?정정\]/.test(b.title) ? 1 : 0;
      if (aCorr !== bCorr) return aCorr - bCorr;
      return b.date.localeCompare(a.date);
    })
    .slice(0, 24);
  let decisionFetches = 0;
  for (const candidate of decisionCandidates) {
    if (decisionFetches >= 16) break;
    if (neededRounds.size === 0) break;
    decisionFetches += 1;
    try {
      const doc = await fetchReportDocument(candidate.rcpNo);
      const docRound = roundNumber(doc?.structured?.issueRound)
        ?? roundNumber(doc?.structured?.exactIssuanceName)
        ?? parseRoundFromDocument(doc?.html);
      if (!docRound || decisionDocs.has(docRound)) continue;
      decisionDocs.set(docRound, { doc, date: candidate.date });
      neededRounds.delete(docRound);
    } catch (error) {
      logEnrichmentFailure("enrichPeriodicBondTerms", error);
    }
  }

  const acquisitionBalances = new Map<string, number>();
  const acquisitionCandidates = filingIndex
    .filter((entry) => /만기\s*전\s*취득/.test(entry.title) && entry.date > periodicDateDash)
    .sort((a, b) => b.date.localeCompare(a.date))
    .slice(0, 8);
  for (const candidate of acquisitionCandidates) {
    try {
      const doc = await fetchReportDocument(candidate.rcpNo);
      const acquisition = doc?.structured?.treasuryBondAcquisition;
      const docRound = roundNumber(acquisition?.issueRound) ?? parseRoundFromDocument(doc?.html);
      const balance = acquisition?.postAcquisitionBalance ?? null;
      if (!docRound || balance === null || acquisitionBalances.has(docRound)) continue;
      acquisitionBalances.set(docRound, balance);
    } catch (error) {
      logEnrichmentFailure("enrichPeriodicBondTerms", error);
    }
  }

  const refinements = filingIndex.filter((entry) => /(?:전환|행사|교환)가액\s*의?\s*조정/.test(entry.title));
  let cursor = 0;
  const worker = async (): Promise<void> => {
    while (cursor < queue.length) {
      const bond = queue[cursor];
      cursor += 1;
      const round = roundNumber(bond.name);
      if (round === null) continue;
      try {
        const refinement = refinements
          .filter((entry) => roundNumber(entry.title) === round && entry.date > periodicDateDash)
          .sort((a, b) => b.date.localeCompare(a.date))[0];
        let priceSourceDate = periodicDateDash;
        if (refinement) {
          priceSourceDate = refinement.date;
          const adjustmentDoc = await fetchReportDocument(refinement.rcpNo);
          const details = parsePriceAdjustmentDetails(adjustmentDoc?.html || adjustmentDoc?.text || "");
          if (details) {
            if (details.afterPrice !== null) bond.conversionPrice = details.afterPrice;
            if (details.afterShares !== null) bond.convertibleShares = details.afterShares;
          }
        }
        if (bond.conversionPrice !== null) {
          bond.conversionPrice = scalePriceAcrossShareMerge(bond.conversionPrice, priceSourceDate, mergeInfo);
        }
        if (bond.convertibleShares !== null && mergeInfo && priceSourceDate < mergeInfo.date) {
          bond.convertibleShares = Math.round(bond.convertibleShares / mergeInfo.factor);
        }
        const balanceOverride = acquisitionBalances.get(round);
        if (balanceOverride !== undefined && Number.isFinite(balanceOverride)) {
          bond.balance = balanceOverride;
        }
        const decision = decisionDocs.get(round);
        if (decision) {
          if (bond.lowestAdjustmentPrice === null) {
            const lowest = readLowestAdjustmentPriceFromDocument(decision.doc);
            if (lowest !== null) {
              bond.lowestAdjustmentPrice = scalePriceAcrossShareMerge(lowest, decision.date, mergeInfo);
            }
          }
          if (!bond.investor) {
            const investors = extractDecisionInvestorNames(decision.doc);
            if (investors.length > 0) {
              const decorated: string[] = [];
              for (const investor of investors) {
                const holder = await resolveInvestorLargestHolder(investor, decision.doc);
                decorated.push(formatInvestorWithHolder(investor, holder));
              }
              bond.investor = decorated.filter(Boolean).join(" · ");
            }
          }
        }
      } catch (error) {
        logEnrichmentFailure("enrichPeriodicBondTerms", error);
      }
    }
  };
  await Promise.all(Array.from({ length: Math.min(3, queue.length) }, () => worker()));
}

async function enrichResaleOutstandingFromPeriodicReport(
  extracted: ExtractedDisclosure,
  report: { corpName: string; receiptNo: string },
  filingIndex?: Array<{ rcpNo: string; title: string; date: string }>,
  mergeInfo?: { factor: number; date: string } | null,
): Promise<void> {
  const corpName = (extracted.corpName ?? report.corpName ?? "").trim();
  const targetDate = (report.receiptNo ?? "").replace(/\D/g, "").slice(0, 8);
  if (!corpName || targetDate.length !== 8) return;
  try {
    const index = filingIndex ?? await fetchCorpFilingIndex(corpName, targetDate, 4);
    const candidates: Array<{ rcpNo: string; title: string }> = [];
    for (const entry of index) {
      const title = entry.title;
      if (/\[(?:기재|첨부)?정정\]/.test(title)) continue;
      if (!/(?:사업보고서|반기보고서|분기보고서)/.test(title)) continue;
      candidates.push({ rcpNo: entry.rcpNo, title });
    }
    candidates.sort((left, right) => right.rcpNo.localeCompare(left.rcpNo));
    const latest = candidates[0];
    if (!latest) return;
    const periodicDoc = await fetchReportDocument(latest.rcpNo);
    const periodicHtml = periodicDoc.html || periodicDoc.text || "";
    const parsed = parsePeriodicOutstandingBonds(periodicHtml);
    if (parsed.bonds.length === 0) return;
    const reportLabel = /반기보고서/.test(latest.title)
      ? "반기보고서"
      : /분기보고서/.test(latest.title)
      ? "분기보고서"
      : "사업보고서";
    extracted.outstandingBonds = parsed.bonds as ExtractedDisclosure["outstandingBonds"];
    // 정기보고서 표를 물려받았다 — 기준일은 그 보고서의 것이다(2026-11-30).
    extracted.outstandingBondsInheritedFrom = latest.rcpNo;
    const periodicDateDash = `${latest.rcpNo.slice(0, 4)}-${latest.rcpNo.slice(4, 6)}-${latest.rcpNo.slice(6, 8)}`;
    await enrichPeriodicBondTerms(extracted, index, periodicDateDash, mergeInfo ?? null);
    const fallbackDate = latest.rcpNo.slice(0, 8);
    const asOfLabel = parsed.asOfDate
      ?? (formatKoreanDate(`${fallbackDate.slice(0, 4)}-${fallbackDate.slice(4, 6)}-${fallbackDate.slice(6, 8)}`)
        ?? fallbackDate);
    extracted.outstandingBondsAsOf = `${asOfLabel} ${reportLabel} 반영 기준`;
  } catch (error) {
    logEnrichmentFailure("enrichResaleOutstandingFromPeriodicReport", error);
  }
}

function parseExcludedFaceFromFuturePlan(
  futurePlan: string | null | undefined,
  faceValue: number | null,
): number {
  if (!futurePlan || faceValue === null || faceValue <= 0) return 0;
  const text = futurePlan.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim();
  if (!/소각/.test(text)) return 0;
  const partial = text.match(/권면\s*([\d,.]+)\s*(억|백만|천만)\s*원?[^]{0,24}?소각/);
  if (partial) {
    const parsed = Number(partial[1].replace(/,/g, ""));
    const unit = partial[2] === "억" ? 100_000_000 : partial[2] === "백만" ? 1_000_000 : 10_000_000;
    if (Number.isFinite(parsed) && parsed > 0) return Math.min(faceValue, Math.round(parsed * unit));
  }
  if (/재매각|매도|양도/.test(text)) return 0;
  if (/소각\s*(?:예정|결정|하기로)/.test(text)) return faceValue;
  return 0;
}

function readLowestAdjustmentPriceFromDocument(
  doc: { structured?: { lowestAdjustmentPrice?: number | null } | null; html?: string; text?: string } | null,
): number | null {
  const structuredValue = doc?.structured?.lowestAdjustmentPrice ?? null;
  if (structuredValue !== null && structuredValue > 0) return structuredValue;
  const source = doc?.html || doc?.text || "";
  if (!source) return null;
  for (const row of source.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
    const cells = rowCells(row[1]);
    for (let i = 0; i < cells.length; i += 1) {
      if (!/최저\s*(?:전환|행사|교환)?\s*조정(?:가액|한도가액)|최저\s*조정한도가액/.test(cells[i])) continue;
      const sameCell = cells[i].match(/최저[^\d]{0,20}?([\d,]{3,})\s*원?/);
      if (sameCell) {
        const parsedSameCell = Number(sameCell[1].replace(/,/g, ""));
        if (Number.isFinite(parsedSameCell) && parsedSameCell >= 100) return parsedSameCell;
      }
      for (let j = i + 1; j < Math.min(cells.length, i + 3); j += 1) {
        const match = cells[j].match(/([\d,]{3,})\s*원?/);
        if (!match) continue;
        const parsed = Number(match[1].replace(/,/g, ""));
        if (Number.isFinite(parsed) && parsed >= 100) return parsed;
      }
    }
  }
  return null;
}

function parseShareMergeFactorFromDocument(html: string | undefined): number | null {
  if (!html) return null;
  for (const row of html.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
    const cells = rowCells(row[1]);
    const joined = cells.join(" ");
    if (!/발행주식\s*총수/.test(joined)) continue;
    const numbers = (joined.match(/\d[\d,]{4,}/g) ?? [])
      .map((value) => Number(value.replace(/,/g, "")))
      .filter((value) => Number.isFinite(value) && value > 10_000);
    for (let i = 0; i + 1 < numbers.length; i += 1) {
      const before = numbers[i];
      const after = numbers[i + 1];
      if (!before || !after || after <= 0) continue;
      const ratio = before / after;
      if (ratio < 1.05 || ratio > 100) continue;
      const rounded = Math.round(ratio);
      return Math.abs(ratio - rounded) < 0.05 ? rounded : Number(ratio.toFixed(4));
    }
  }
  return null;
}

async function resolveShareMergeInfo(
  filingIndex: Array<{ rcpNo: string; title: string; date: string }>,
  beforeDate: string,
): Promise<{ factor: number; date: string } | null> {
  const candidates = filingIndex
    .filter((entry) => /주식\s*(?:병합|분할)\s*결정|액면\s*(?:병합|분할)/.test(entry.title))
    .filter((entry) => !entry.date || entry.date <= beforeDate)
    .sort((a, b) => b.date.localeCompare(a.date));
  for (const candidate of candidates.slice(0, 3)) {
    try {
      const doc = await fetchReportDocument(candidate.rcpNo);
      const factor = parseShareMergeFactorFromDocument(doc?.html || doc?.text);
      if (factor && factor > 1.05) return { factor, date: candidate.date };
    } catch (error) {
      logEnrichmentFailure("resolveShareMergeInfo", error);
    }
  }
  return null;
}

function scalePriceAcrossShareMerge(
  price: number | null,
  sourceDate: string | null,
  mergeInfo: { factor: number; date: string } | null,
): number | null {
  if (price === null || !Number.isFinite(price) || price <= 0) return price;
  if (!mergeInfo || !sourceDate || sourceDate >= mergeInfo.date) return price;
  return Math.round(price * mergeInfo.factor);
}

async function resolveResaleAcquisitionCost(
  sale: ExtractedDisclosure["treasuryBondSale"],
  relatedDisclosures: Array<{ title: string; date: string | null; url: string }>,
  round: string | null,
): Promise<void> {
  if (sale.acquisitionCost !== null && sale.acquisitionCost !== undefined) return;
  const face = sale.faceValue;
  if (face === null || face <= 0) return;
  const candidates = relatedDisclosures
    .filter((item) => /만기\s*전.*취득|발행후만기전사채취득|사채\s*취득/.test(item.title))
    .filter((item) => {
      const itemRound = roundNumber(item.title);
      return round === null || itemRound === null || itemRound === round;
    })
    .sort((a, b) => (a.date ?? "").localeCompare(b.date ?? ""));
  let remaining = face;
  let cost = 0;
  for (const candidate of candidates) {
    const rcp = receiptNoFromDisclosureUrl(candidate.url);
    if (!rcp) continue;
    let acquisition: ExtractedDisclosure["treasuryBondAcquisition"] | null = null;
    try {
      const doc = await fetchReportDocument(rcp);
      acquisition = doc?.structured?.treasuryBondAcquisition ?? null;
    } catch {
      continue;
    }
    const amount = acquisition?.acquisitionAmount ?? null;
    const acquiredFace = acquisition?.faceValue ?? null;
    if (amount === null || amount <= 0 || acquiredFace === null || acquiredFace <= 0) continue;
    const excludedFace = parseExcludedFaceFromFuturePlan(acquisition?.futurePlan ?? null, acquiredFace);
    const effectiveFace = Math.max(0, acquiredFace - excludedFace);
    if (effectiveFace <= 0) continue;
    const takenFace = Math.min(remaining, effectiveFace);
    cost += amount * (takenFace / acquiredFace);
    remaining -= takenFace;
    if (remaining <= 0) break;
  }
  if (remaining <= 0 && cost > 0) sale.acquisitionCost = Math.round(cost);
}

async function resolveResaleLowestAdjustmentPrice(
  sale: ExtractedDisclosure["treasuryBondSale"],
  document: FetchedReportDocument,
  filingIndex: Array<{ rcpNo: string; title: string; date: string }>,
  round: string | null,
  mergeInfo: { factor: number; date: string } | null,
): Promise<void> {
  if (sale.lowestAdjustmentPrice !== null && sale.lowestAdjustmentPrice !== undefined) return;
  const candidates: Array<{ rcpNo: string; date: string; explicitRound: boolean }> = [];
  for (const item of [...(document.relatedDisclosures ?? []), ...filingIndex]) {
    const isIndexEntry = "rcpNo" in item;
    const title = isIndexEntry ? (item as { title: string }).title : (item as { title: string }).title;
    const url = isIndexEntry ? `rcpNo=${(item as { rcpNo: string }).rcpNo}` : (item as { url: string }).url;
    if (!/발행\s*결정|(?:전환|행사|신주인수권|교환)가액.*조정|신주인수권행사가액/.test(title)) continue;
    const itemRound = roundNumber(title);
    if (round !== null && itemRound !== null && itemRound !== round) continue;
    if (round !== null && itemRound === null && /조정/.test(title)) continue;
    const rcp = url.match(/rcpNo=(\d{14})/)?.[1] ?? null;
    if (!rcp) continue;
    const date = isIndexEntry ? (item as { date: string }).date : ((item as { date: string | null }).date ?? "");
    candidates.push({ rcpNo: rcp, date: date ?? "", explicitRound: itemRound !== null });
  }
  const unique = new Map<string, { rcpNo: string; date: string; explicitRound: boolean }>();
  for (const candidate of candidates) {
    if (!unique.has(candidate.rcpNo)) unique.set(candidate.rcpNo, candidate);
  }
  const ordered = [...unique.values()]
    .sort((a, b) => {
      if (a.explicitRound !== b.explicitRound) return a.explicitRound ? -1 : 1;
      return b.date.localeCompare(a.date);
    })
    .slice(0, 6);
  for (const candidate of ordered) {
    try {
      const doc = await fetchReportDocument(candidate.rcpNo);
      const lowest = readLowestAdjustmentPriceFromDocument(doc);
      if (lowest !== null && lowest > 0) {
        sale.lowestAdjustmentPrice = scalePriceAcrossShareMerge(lowest, candidate.date, mergeInfo);
        return;
      }
    } catch (error) {
      logEnrichmentFailure("resolveResaleLowestAdjustmentPrice", error);
    }
  }
}

async function fetchLargestShareholderFromPeriodicReport(entityName: string): Promise<string | null> {
  const cleanName = entityName.replace(/주식회사|㈜|\(주\)|\s+/g, "").trim();
  if (!cleanName || cleanName.length < 2) return null;
  try {
    const now = new Date();
    const endDate = `${now.getFullYear()}${String(now.getMonth() + 1).padStart(2, "0")}${String(now.getDate()).padStart(2, "0")}`;
    const startDate = `${now.getFullYear() - 2}0101`;
    const resp = await fetch("https://dart.fss.or.kr/dsab001/search.ax", {
      method: "POST",
      headers: {
        "User-Agent": "Mozilla/5.0",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        Referer: "https://dart.fss.or.kr/dsab001/main.do",
      },
      body: new URLSearchParams({
        textCrpNm: cleanName,
        startDate,
        endDate,
        maxResults: "100",
      }).toString(),
      signal: AbortSignal.timeout(8_000),
    });
    if (!resp.ok) return null;
    const listing = await resp.text();
    let periodicRcp: string | null = null;
    for (const match of listing.matchAll(/<a\b[^>]*href=[^>]*rcpNo=(\d{14})[^>]*>([\s\S]*?)<\/a>/gi)) {
      const title = match[2].replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim();
      if (/\[(?:기재|첨부)?정정\]/.test(title)) continue;
      if (/(?:사업보고서|반기보고서)/.test(title)) {
        periodicRcp = match[1];
        break;
      }
    }
    if (!periodicRcp) return null;
    const doc = await fetchReportDocument(periodicRcp);
    const html = doc?.html || "";
    if (!html) return null;
    const anchorIndex = Math.max(
      html.indexOf("최대주주 및 특수관계인의 주식소유"),
      html.indexOf("최대주주 및 그 지분율"),
      html.indexOf("최대주주 현황"),
    );
    if (anchorIndex < 0) return null;
    const section = html.slice(anchorIndex, anchorIndex + 20_000);
    for (const row of section.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
      const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
        .map((cell) => cell[1].replace(/<[^>]+>/g, " ").replace(/&nbsp;/gi, " ").replace(/\s+/g, " ").trim())
        .filter((cell) => cell.length > 0);
      if (cells.length < 3) continue;
      const holderName = cells[0];
      if (!holderName || /성명|명칭|구분|관계|합계|소\s*계|계$|주주|비고/.test(holderName)) continue;
      if (/^[\d,.\-]+$/.test(holderName)) continue;
      const ratioText = cells.slice(1).join(" ").match(/(\d{1,2}(?:\.\d{1,2})?)\s*%|^\s*(\d{1,2}\.\d{1,2})\s*$/);
      const ratio = ratioText ? (ratioText[1] ?? ratioText[2]) : null;
      if (!ratio) continue;
      const parsedRatio = Number(ratio);
      if (!Number.isFinite(parsedRatio) || parsedRatio <= 0 || parsedRatio > 100) continue;
      return `${holderName.replace(/주식회사|㈜|\(주\)/g, "").trim()} · 지분율 ${parsedRatio}%`;
    }
  } catch {
    return null;
  }
  return null;
}

const ENTITY_NAME_LATIN_ALIASES: Array<[RegExp, string]> = [
  [/^엔에이치/, "NH"],
  [/^케이비/, "KB"],
  [/^아이비케이/, "IBK"],
  [/^케이티비/, "KTB"],
  [/^비엔케이/, "BNK"],
  [/^에스비아이/, "SBI"],
  [/^지에스/, "GS"],
  [/^에스케이/, "SK"],
  [/^씨제이/, "CJ"],
  [/^엘에스/, "LS"],
  [/^엘지/, "LG"],
  [/^케이지/, "KG"],
  [/^제이비/, "JB"],
  [/^디비/, "DB"],
  [/^디에스/, "DS"],
  [/^오케이/, "OK"],
  [/^에이치아이/, "HI"],
];

function entityNameAliases(name: string): string[] {
  const base = name.replace(/주식회사|㈜|\(주\)/g, "").trim();
  const variants = [name];
  for (const [pattern, latin] of ENTITY_NAME_LATIN_ALIASES) {
    if (!pattern.test(base)) continue;
    variants.push(base.replace(pattern, latin));
    break;
  }
  return [...new Set(variants)];
}

async function enrichBondResaleTerms(
  extracted: ExtractedDisclosure,
  document: FetchedReportDocument,
  report: { corpName: string; receiptNo: string },
  market?: { listedShares?: number | null; listedSharesSource?: "exact" | "derived-marketcap" | null } | null,
): Promise<void> {
  const sale = extracted.treasuryBondSale;
  if (!sale) return;
  const round = roundNumber(extracted.issueRound ?? sale.issueRound);
  if (!sale.issueDate || !sale.maturityDate || !sale.issuanceMethod) {
    const parentRel = (document.relatedDisclosures ?? []).find((item) => {
      if (!/발행\s*결정/.test(item.title)) return false;
      const parentRound = roundNumber(item.title);
      return parentRound === null || round === null || parentRound === round;
    });
    const parentRcp = parentRel ? receiptNoFromDisclosureUrl(parentRel.url) : null;
    if (parentRcp) {
      try {
        const parentDoc = await fetchReportDocument(parentRcp);
        const parentTerms = parentDoc.structured;
        sale.issueDate = sale.issueDate
          ?? parentTerms.paymentDate
          ?? parentTerms.treasuryBondSale?.issueDate
          ?? null;
        sale.maturityDate = sale.maturityDate ?? parentTerms.maturityDate ?? null;
        sale.issuanceMethod = sale.issuanceMethod ?? parentTerms.issuanceMethod ?? null;
      } catch (error) {
        logEnrichmentFailure("enrichBondResaleTerms", error);
      }
    }
  }
  if (!sale.issueDate) {
    const resultRel = (document.relatedDisclosures ?? []).find((item) => /발행\s*결과/.test(item.title));
    if (resultRel?.date) sale.issueDate = resultRel.date;
  }
  if (sale.convertibleShares === null && sale.faceValue && sale.conversionPrice && sale.conversionPrice > 0) {
    sale.convertibleShares = Math.round(sale.faceValue / sale.conversionPrice);
  }
  await enrichResaleBuyerEntities(extracted.corpName ?? report.corpName, sale.buyers ?? []);
  const targetDate = (report.receiptNo ?? "").replace(/\D/g, "").slice(0, 8);
  const filingIndex = await fetchCorpFilingIndex(extracted.corpName ?? report.corpName, targetDate, 4);
  if (Array.isArray(extracted.relatedDisclosures)) {
    const corpName = extracted.corpName ?? report.corpName ?? "";
    for (const related of extracted.relatedDisclosures) {
      const resolvedRcp = await resolveRelatedReceiptNoWithFallback(related, corpName, filingIndex);
      if (resolvedRcp) {
        related.url = `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${resolvedRcp}`;
      }
    }
  }
  // ① 행사가능 주식수 대비 주식총수 비율 (DART 발행주식총수 = 시세 소스 상장주식수)
  if ((sale.sharesRatio === null || sale.sharesRatio === undefined)
    && sale.convertibleShares !== null && sale.convertibleShares > 0) {
    // 계열 I: 역산 상장주식수는 비율 분모로도 쓰지 않는다(exact만).
    let totalShares = market?.listedSharesSource === "exact" ? market.listedShares ?? null : null;
    if ((totalShares === null || totalShares <= 0) && extracted.stockCode) {
      try {
        const fallbackMarket = await fetchMarketInfo(extracted.stockCode);
        totalShares = fallbackMarket.listedSharesSource === "exact" ? fallbackMarket.listedShares ?? null : null;
      } catch (error) {
        logEnrichmentFailure("enrichBondResaleTerms", error);
      }
    }
    if (totalShares !== null && totalShares > 0) {
      sale.sharesRatio = (sale.convertibleShares / totalShares) * 100;
    }
  }
  // ② 매각 차익 (만기전 취득 공시의 취득금액을 취득권면 기준으로 안분)
  const targetDateDash = targetDate.length === 8
    ? `${targetDate.slice(0, 4)}-${targetDate.slice(4, 6)}-${targetDate.slice(6, 8)}`
    : "";
  const mergeInfo = await resolveShareMergeInfo(filingIndex, targetDateDash);
  await resolveResaleAcquisitionCost(sale, extracted.relatedDisclosures ?? [], round);
  // ③ 최저 조정가액 (발행결정·가액조정 원문 → 주식병합 반영)
  await resolveResaleLowestAdjustmentPrice(sale, document, filingIndex, round, mergeInfo);
  for (const recipient of extracted.recipientDetails ?? []) {
    if (!recipient?.name || recipient.largestShareholder) continue;
    if (/개인|조합/.test(recipient.name)) continue;
    for (const candidateName of entityNameAliases(recipient.name)) {
      try {
        const identity = await fetchDartCompanyIdentity(candidateName);
        if (identity?.largestShareholder) {
          recipient.largestShareholder = identity.largestShareholder;
          break;
        }
      } catch (error) {
        logEnrichmentFailure("enrichBondResaleTerms", error);
      }
    }
    if (recipient.largestShareholder) continue;
    try {
      const dynamicShareholder = await fetchLargestShareholderDynamically(recipient.name);
      if (dynamicShareholder) {
        recipient.largestShareholder = dynamicShareholder;
        continue;
      }
    } catch (error) {
      logEnrichmentFailure("enrichBondResaleTerms", error);
    }
    try {
      const periodicShareholder = await fetchLargestShareholderFromPeriodicReport(recipient.name);
      if (periodicShareholder) recipient.largestShareholder = periodicShareholder;
    } catch (error) {
      logEnrichmentFailure("enrichBondResaleTerms", error);
    }
  }
  await enrichResaleOutstandingFromPeriodicReport(extracted, report, filingIndex, mergeInfo);
}

export function renderDisclosureButtons(
  disclosure: ProcessedDisclosure,
): TelegramInlineButton[][] {
  const buttons: TelegramInlineButton[][] = [];
  const row1: TelegramInlineButton[] = [];
  if (disclosure.reportUrl) {
    row1.push({ text: "📄 DART 원문", url: disclosure.reportUrl });
  }
  const stockCode = disclosure.stockCode?.trim();
  if (stockCode) {
    row1.push({
      text: "🕸️ 세력지도",
      url: `${process.env.APP_BASE_URL || (process.env.REPLIT_DEV_DOMAIN ? `https://${process.env.REPLIT_DEV_DOMAIN}` : "https://dart-radar.duckdns.org")}/power-map?search=${encodeURIComponent(disclosure.corpName)}`,
    });
    buttons.push(row1);
    buttons.push([
      {
        text: "📈 네이버 증권 차트",
        url: `https://m.stock.naver.com/item/main/${stockCode}`,
      },
    ]);
  } else if (row1.length > 0) {
    buttons.push(row1);
  }
  return buttons;
}

/**
 * 구조화 추출값을 저장값에 병합한다 (P1-3, 2026-12-06 · ROOT-PROBLEMS R4).
 *
 * 종전에는 이 함수 안에 병합 규칙이 다섯 모양으로 섞여 있었다.
 *   `if (source.x)` / `if (source.x !== null)` / `if (source.x !== undefined)` /
 *   `if (source.x && !extracted.x)` / `if (source.x !== null && extracted.x === null)`
 * 모양이 다르면 "원문에 없음"과 "게이트가 지움"이 같은 null로 뭉개져, 한쪽을 고친 패치가 다른
 * 쪽 결함을 만들었다(56e0336 ↔ 7a6ca23). 이제 규칙은 `extracted-field-policy.ts`의
 * `EXTRACTED_FIELD_POLICY` 한 표에 있고, 여기서는 필드 이름만 적는다. 새 필드를 추가하고
 * 표에 분류를 적지 않으면 컴파일이 막힌다.
 *
 * 표로 표현할 수 없는 다중 필드 병합(차입 조건 부분 병합·대상자 보강·자기주식 파생·객체별
 * `?? 기존값` 병합)은 아래 전용 블록이 맡고, 표에서는 `composite`로 표시한다.
 */
function applyStructuredFields(
  extracted: ExtractedDisclosure,
  source: FetchedReportDocument["structured"],
  documentSource?: DocumentSource,
): void {
  // 2026-12-07 P1-1: 값과 함께 **출처**를 남긴다. 병합이 실제로 값을 쓴 필드만 문서 출처로
  // 태깅한다 — 증분 재파싱에서 저장값을 보존한 필드의 옛 출처를 덮지 않기 위해서다.
  const documentTag = documentSource ? FIELD_SOURCE_OF_DOCUMENT[documentSource] : null;
  const tagDocument = (field: string): void => {
    if (documentTag) tagFieldSource(extracted, field, documentTag);
  };
  /** 표 정책대로 한 필드를 병합한다 — 병합 규칙은 이 함수에 적지 않는다(표가 정본). */
  const merge = <K extends keyof ExtractedDisclosure>(field: K, next: ExtractedDisclosure[K] | undefined): void => {
    if (mergeExtractedField(extracted, field, next)) tagDocument(String(field));
  };
  // v2.2.6(조건①): 파싱 판정(내부 WeakMap) — null 이 "비적용/경합/미확정/제외"인지 구분해 저장값 복원 여부를 정한다.
  const decisions = internalDecisionsOf(source);

  // ── 원문 라벨·날짜·수치 ─────────────────────────────────────────────
  merge("correctionReason", source.correctionReason);
  merge("originalDisclosureDate", source.originalDisclosureDate);
  merge("bondRestriction", source.bondRestriction);
  merge("issueRound", source.issueRound);
  merge("exactIssuanceName", source.exactIssuanceName);
  merge("issuePrice", source.issuePrice);
  // 원문 기준주가 — 화면의 `기준주가 대비 할인율/할증률` 계산 근거다(P1-3 잔여).
  merge("referencePrice", source.referencePrice);
  merge("disclosedDiscountRate", source.disclosedDiscountRate);
  merge("fundingAmount", source.fundingAmount);
  merge("newShares", source.newShares);
  merge("existingShares", source.existingShares);
  merge("newShareListingDate", source.newShareListingDate);
  // 채무증권의 `본 사채 상장예정일` — 신주 상장일과 분리해 저장한다(권리공매도 D-day 제외).
  merge("bondListingDate", source.bondListingDate);
  // 합병비율 적용 후 조정 조건 — 원장 리플레이·화면 병기가 이 값을 근거로 쓴다.
  merge("postMergerAdjustment", source.postMergerAdjustment);
  // 불변식 위반(최저가>전환가·청약률↔상태·채무증권 신주상장일)은 저장값에 사유를 남긴다.
  merge("invariants", source.invariants);
  merge("conversionPrice", source.conversionPrice);
  merge("couponRate", source.couponRate);
  merge("maturityRate", source.maturityRate);
  merge("maturityDate", source.maturityDate);
  merge("conversionPeriod", source.conversionPeriod);

  if (source.borrowingTerms) {
    // null 필드가 기존 값을 덮지 않도록 null이 아닌 값만 병합한다(표의 `composite`).
    const mergedBorrowingTerms = { ...(extracted.borrowingTerms ?? {}) } as Record<string, unknown>;
    for (const [key, value] of Object.entries(source.borrowingTerms)) {
      if (value !== null && value !== undefined) mergedBorrowingTerms[key] = value;
    }
    extracted.borrowingTerms = mergedBorrowingTerms as ExtractedDisclosure["borrowingTerms"];
  }
  merge("useOfFundsItems", source.useOfFundsItems);
  merge("correctionItems", source.correctionTableItems);
  merge("paymentDate", source.paymentDate);
  // E3 D-013 타법인 처분 3필드.
  merge("disposalDate", source.disposalDate);
  merge("disposalEndDate", source.disposalEndDate);
  merge("disposalPeriodText", source.disposalPeriodText);
  merge("lowestAdjustmentPrice", source.lowestAdjustmentPrice);
  merge("callOption", source.callOption);
  merge("putOption", source.putOption);
  merge("refixing", source.refixing);
  if (source.isWithdrawal) {
    // 철회 플래그와 사유는 한 쌍이다(표의 `composite`).
    extracted.isWithdrawal = true;
    extracted.withdrawalReason = source.withdrawalReason;
  }
  merge("shareCancellation", source.shareCancellation);
  // 2026-12-03 P1·P2: `replace` 재파싱 경로가 구조화 추출값을 그대로 옮기도록 추가.
  // 빠져 있으면 원문을 다시 읽어도 새 필드가 저장되지 않는다. 파서가 undefined를 돌려주면
  // "이 서식을 읽지 않았다"는 뜻이므로 저장값을 지키고, null이면 "확인된 없음"으로 지운다.
  merge("subsidiaryContext", source.subsidiaryContext);
  merge("mergerCompletion", source.mergerCompletion);
  merge("preferredStockTerms", source.preferredStockTerms);
  merge("mergerAdjustment", source.mergerAdjustment);
  merge("withdrawalTarget", source.withdrawalTarget);
  merge("exchangeTargetPrice", source.exchangeTargetPrice);
  merge("exchangeTargetName", source.exchangeTargetName);
  // D2·D6(2026-12-03): 자기주식 취득·처분 서식의 핵심 수치·원장 반영 별칭(표의 `composite`).
  if (source.treasuryShare) {
    extracted.treasuryShare = source.treasuryShare;
    if (source.treasuryShare.action === "acquire") {
      extracted.treasuryShareAcquiredShares = source.treasuryShare.shares;
    } else {
      extracted.treasuryShareDisposedShares = source.treasuryShare.shares;
    }
    extracted.treasuryShareDate = source.treasuryShare.effectiveDate;
  }
  merge("delayHistory", source.delayHistory);
  // 2026-11-29 (RCPS 9): 신주 종류·안내공시 대상 발행일은 파서가 읽었을 때만 저장한다.
  merge("equityStockKind", source.equityStockKind);
  merge("underlyingIssue", source.underlyingIssue);
  merge("exchangeTarget", source.exchangeTarget);
  merge("hasPriceDeclineRefixing", source.hasPriceDeclineRefixing);
  // 발행주식총수는 `발행결과` 서식이 전환가능주식총수로만 적는 경우가 있다. 저장값이 비었을
  // 때만 채운다 — 위 `source.existingShares`가 값을 넣었다면 그 값을 지킨다.
  if (source.conversionExercise.totalShares !== null && extracted.existingShares === null) {
    merge("existingShares", source.conversionExercise.totalShares);
  }

  // ── 가액조정 표 ─────────────────────────────────────────────────────
  merge("issueRound", source.priceAdjustment.issueRound);
  merge("priceAdjustments", source.priceAdjustment.adjustments);
  // 조정 후 전환가액·전환가능주식수는 **이 문서가 밝힌 정본**이라 기존 값을 덮는다.
  // (위 `conversionPrice`는 "비어 있을 때만" 채우는 규칙이므로, 조정 공시는 따로 덮어쓴다.)
  if (source.priceAdjustment.after !== null) {
    overrideExtractedField(extracted, "conversionPrice", source.priceAdjustment.after);
    tagDocument("conversionPrice");
  }
  if (source.priceAdjustment.convertibleShares !== null) {
    overrideExtractedField(extracted, "newShares", source.priceAdjustment.convertibleShares);
    tagDocument("newShares");
  }
  merge("convertibleSharesBefore", source.priceAdjustment.convertibleSharesBefore);
  // R7: 안내공시 본문 표(미행사증권 권면총액) — 원장 잔액 기준. 파서가 읽었을 때만 저장한다.
  merge("priceAdjustmentNotice", source.priceAdjustmentNotice);
  merge("priceAdjustmentAppliedAt", source.priceAdjustmentAppliedAt);

  if (source.treasuryBondSale) {
    // null을 통째로 스프레드하면 기존 보강값(bondName·maturityDate·initialBondAmount 등)이
    // null로 덮여 사라진다(2026-11-20 두산퓨얼셀). 아래 hasSourceSale 병합(null 무시)에 맡긴다.
    if (!extracted.treasuryBondSale) {
      extracted.treasuryBondSale = source.treasuryBondSale;
      tagDocument("treasuryBondSale");
    }
  }
  merge("shareholderSubscriptionPeriod", source.shareholderSubscriptionPeriod);
  merge("publicSubscriptionPeriod", source.publicSubscriptionPeriod);
  merge("subscribers", source.subscribers);
  if (source.recipientDetails && source.recipientDetails.length > 0) {
    if (!extracted.recipientDetails || extracted.recipientDetails.length === 0) {
      extracted.recipientDetails = source.recipientDetails;
      tagDocument("recipientDetails");
    } else {
      // 기존 대상자 행에는 대표자·최대주주·관계만 보강한다(표의 `composite`).
      for (const rec of extracted.recipientDetails) {
        const normRec = rec.name.replace(/\s+|사업|주식회사|\(주\)/g, "");
        const src = source.recipientDetails.find((s) => {
          const normSrc = s.name.replace(/\s+|사업|주식회사|\(주\)/g, "");
          return normSrc === normRec || normSrc.includes(normRec) || normRec.includes(normSrc);
        });
        if (src) {
          if (!rec.largestShareholder && src.largestShareholder) {
            rec.largestShareholder = src.largestShareholder;
          }
          if (!rec.representative && src.representative) {
            rec.representative = src.representative;
          }
          if (!rec.relationship && src.relationship) {
            rec.relationship = src.relationship;
          }
        }
      }
    }
  }
  if (source.corporateEntities && Object.keys(source.corporateEntities).length > 0) {
    // 원문에서 읽은 법인·조합 표는 그대로 저장하고, 대상자부터 이은 다단 관계도 함께 남긴다.
    // 소유경로 지도(`power-map-graph.ts`)가 이 두 필드로 법인→법인·법인→개인 엣지를 만든다.
    extracted.corporateEntities = source.corporateEntities;
    extracted.corporateOwners = source.corporateOwners ?? [];
    tagDocument("corporateEntities");
    tagDocument("corporateOwners");
  }
  if (source.priceAdjustment.before !== null || source.priceAdjustment.after !== null) {
    extracted.conversionPriceHistory = [];
    appendPriceHistory(extracted.conversionPriceHistory, source.priceAdjustment.before);
    appendPriceHistory(extracted.conversionPriceHistory, source.priceAdjustment.after);
  }
  merge("outstandingBonds", source.outstandingBonds);
  // 다회차 문서의 회차별 자금사용 내역 — 파서가 읽었을 때만 저장하고 정정 전/후 혼용을 남기지 않는다.
  merge("useOfFundsTranches", source.useOfFundsTranches);
  // 이 사채가 전환권을 가졌는지 — 무보증사채 신고서에 인용된 과거 전환가액을 걸러내는 근거.
  merge("convertibleBondRights", source.convertibleBondRights);

  // ── 객체 병합(하위 항목별 `?? 기존값`) ──────────────────────────────
  const sourceResult = source.issuanceResult;
  const hasSourceResult = Object.values(sourceResult).some((value) => value !== null);
  if (hasSourceResult) {
    extracted.issuanceResult = {
      ...extracted.issuanceResult,
      plannedAmount: sourceResult.plannedAmount ?? extracted.issuanceResult.plannedAmount,
      issuedAmount: sourceResult.issuedAmount ?? extracted.issuanceResult.issuedAmount,
      plannedShares: sourceResult.plannedShares ?? extracted.issuanceResult.plannedShares,
      issuedShares: sourceResult.issuedShares ?? extracted.issuanceResult.issuedShares,
      subscriptionShares: sourceResult.subscriptionShares ?? extracted.issuanceResult.subscriptionShares,
      subscriptionRate: sourceResult.subscriptionRate ?? extracted.issuanceResult.subscriptionRate,
      subscriptionAmount: sourceResult.subscriptionAmount ?? extracted.issuanceResult.subscriptionAmount,
      paidAmount: sourceResult.paidAmount ?? extracted.issuanceResult.paidAmount,
      resultDate: sourceResult.resultDate ?? extracted.issuanceResult.resultDate,
      status: sourceResult.status ?? extracted.issuanceResult.status,
      unissuedTreatment: sourceResult.unissuedTreatment ?? extracted.issuanceResult.unissuedTreatment,
    };
    tagDocument("issuanceResult");
  }

  const sourceConversion = source.conversionExercise;
  const hasSourceConversion = Object.values(sourceConversion).some((value) => value !== null);
  if (hasSourceConversion) {
    extracted.conversionExercise = {
      ...extracted.conversionExercise,
      ...Object.fromEntries(Object.entries(sourceConversion).filter(([, value]) => value !== null && value !== undefined)),
    } as ExtractedDisclosure["conversionExercise"];
    if (sourceConversion.amount !== null) {
      overrideExtractedField(extracted, "conversionAmount", sourceConversion.amount);
      tagDocument("conversionAmount");
    }
    // 청구 금액이 곧 전환청구 공시가 밝힌 전환가액이다 — 기존 값을 덮는 정본.
    if (sourceConversion.price !== null) {
      overrideExtractedField(extracted, "conversionPrice", sourceConversion.price);
      tagDocument("conversionPrice");
    }
    tagDocument("conversionExercise");
  }

  const sourceAcquisition = source.treasuryBondAcquisition;
  const hasSourceAcquisition = Object.values(sourceAcquisition).some((value) => value !== null);
  // v2.2.6(U-R1a·조건①): 판정이 "resolved" 가 아니면(비적용·배제·경합·미확정) 저장된 자기사채 취득
  // 값·신원을 비운다 — 오염된 기존값 부활 금지. 판정이 없으면(구조화 JSON 등) 종전 병합을 유지한다.
  const treasAcqResolvedByDecision = decisions?.treasuryBondEvent ? decisions.treasuryBondEvent.acquisition === "resolved" : null;
  if (treasAcqResolvedByDecision === false) {
    extracted.treasuryBondAcquisition = emptyTreasuryBondAcquisition();
    tagDocument("treasuryBondAcquisition");
  } else if (hasSourceAcquisition) {
    extracted.treasuryBondAcquisition = {
      ...extracted.treasuryBondAcquisition,
      issueRound: sourceAcquisition.issueRound ?? extracted.treasuryBondAcquisition.issueRound,
      bondName: sourceAcquisition.bondName ?? extracted.treasuryBondAcquisition.bondName,
      issueDate: sourceAcquisition.issueDate ?? extracted.treasuryBondAcquisition.issueDate,
      issuanceMethod: sourceAcquisition.issuanceMethod ?? extracted.treasuryBondAcquisition.issuanceMethod,
      faceValue: sourceAcquisition.faceValue ?? extracted.treasuryBondAcquisition.faceValue,
      acquisitionAmount: sourceAcquisition.acquisitionAmount ?? extracted.treasuryBondAcquisition.acquisitionAmount,
      acquisitionReason: sourceAcquisition.acquisitionReason ?? extracted.treasuryBondAcquisition.acquisitionReason,
      futurePlan: sourceAcquisition.futurePlan ?? extracted.treasuryBondAcquisition.futurePlan,
      fundingSource: sourceAcquisition.fundingSource ?? extracted.treasuryBondAcquisition.fundingSource,
      acquisitionMethod: sourceAcquisition.acquisitionMethod ?? extracted.treasuryBondAcquisition.acquisitionMethod,
      acquisitionDate: sourceAcquisition.acquisitionDate ?? extracted.treasuryBondAcquisition.acquisitionDate,
      conversionPrice: sourceAcquisition.conversionPrice ?? extracted.treasuryBondAcquisition.conversionPrice,
      maturityDate: sourceAcquisition.maturityDate ?? extracted.treasuryBondAcquisition.maturityDate,
      postAcquisitionBalance: sourceAcquisition.postAcquisitionBalance ?? extracted.treasuryBondAcquisition.postAcquisitionBalance,
      initialIssueAmount: sourceAcquisition.initialIssueAmount ?? extracted.treasuryBondAcquisition.initialIssueAmount,
      sellers: (sourceAcquisition.sellers && sourceAcquisition.sellers.length > 0)
        ? sourceAcquisition.sellers
        : extracted.treasuryBondAcquisition.sellers,
    };
    tagDocument("treasuryBondAcquisition");
  }

  const sourceSale = source.treasuryBondSale ?? null;
  const hasSourceSale = sourceSale !== null && Object.values(sourceSale).some((value) => value !== null);
  const treasSaleResolvedByDecision = decisions?.treasuryBondEvent ? decisions.treasuryBondEvent.sale === "resolved" : null;
  if (treasSaleResolvedByDecision === false) {
    extracted.treasuryBondSale = emptyTreasuryBondSale();
    tagDocument("treasuryBondSale");
  } else if (sourceSale && hasSourceSale) {
    extracted.treasuryBondSale = {
      ...extracted.treasuryBondSale,
      issueRound: sourceSale.issueRound ?? extracted.treasuryBondSale.issueRound,
      bondName: sourceSale.bondName ?? extracted.treasuryBondSale.bondName,
      issueDate: sourceSale.issueDate ?? extracted.treasuryBondSale.issueDate,
      issuanceMethod: sourceSale.issuanceMethod ?? extracted.treasuryBondSale.issuanceMethod,
      faceValue: sourceSale.faceValue ?? extracted.treasuryBondSale.faceValue,
      initialBondAmount: sourceSale.initialBondAmount ?? extracted.treasuryBondSale.initialBondAmount,
      acquisitionCost: sourceSale.acquisitionCost ?? extracted.treasuryBondSale.acquisitionCost,
      acquisitionReason: sourceSale.acquisitionReason ?? extracted.treasuryBondSale.acquisitionReason,
      saleAmount: sourceSale.saleAmount ?? extracted.treasuryBondSale.saleAmount,
      salePurpose: sourceSale.salePurpose ?? extracted.treasuryBondSale.salePurpose,
      receiptDate: sourceSale.receiptDate ?? extracted.treasuryBondSale.receiptDate,
      conversionPrice: sourceSale.conversionPrice ?? extracted.treasuryBondSale.conversionPrice,
      convertibleShares: sourceSale.convertibleShares ?? extracted.treasuryBondSale.convertibleShares,
      maturityDate: sourceSale.maturityDate ?? extracted.treasuryBondSale.maturityDate,
      buyers: (sourceSale.buyers && sourceSale.buyers.length > 0)
        ? sourceSale.buyers
        : extracted.treasuryBondSale.buyers,
    };
    tagDocument("treasuryBondSale");
  }

  // ── 남은 단일 필드 ─────────────────────────────────────────────────
  merge("stockPledgeRisk", source.stockPledgeRisk);
  merge("currency", source.currency);
  merge("exchangeRate", source.exchangeRate);
  merge("foreignAmount", source.foreignAmount);
  merge("newShareAllotmentDate", source.newShareAllotmentDate);
  merge("pricingDate", source.pricingDate);
  merge("issuanceMethod", source.issuanceMethod);
  merge("shareholderSubscriptionPeriod", source.shareholderSubscriptionPeriod);
  merge("publicSubscriptionPeriod", source.publicSubscriptionPeriod);

  // v2.2.6(조건①·U-R3a): 판정 상태별 저장 처리 — 경합·미확정·제외는 저장값을 남기지 않고(기존값 승격 금지),
  // resolved 는 신규 확정값이 저장값을 대신한다. 판정이 없는 입력(구조화 JSON·구버전 경로)은 종전대로 둔다.
  const decidedScalars: Array<{
    readonly field: "conversionPrice" | "newShares" | "fundingAmount";
    readonly status: string | null | undefined;
    readonly value: number | null;
  }> = [
    { field: "conversionPrice", status: decisions?.conversionPrice?.status, value: source.conversionPrice ?? null },
    { field: "newShares", status: decisions?.conversionShares?.status, value: source.newShares ?? null },
    { field: "fundingAmount", status: decisions?.funding?.status, value: source.fundingAmount ?? null },
  ];
  for (const entry of decidedScalars) {
    if (decisionClearsStoredValue(entry.status)) {
      if (extracted[entry.field] !== null) {
        extracted[entry.field] = null;
        tagDocument(entry.field);
      }
    } else if (decisionOverridesStoredValue(entry.status) && entry.value !== null && extracted[entry.field] !== entry.value) {
      overrideExtractedField(extracted, entry.field, entry.value);
      tagDocument(entry.field);
    }
  }
}

/**
 * v2.2.6(조건①) — 저장 병합 단일 진입점. 파싱 결과(`structured`)에 붙은 내부 판정(WeakMap)까지 그대로
 * 소비해 `extracted` 에 적용한다(저장·재파싱 메모리 모의 검증에서도 같은 경로를 쓴다).
 */
export function applyParsedStructuredToExtracted(
  extracted: ExtractedDisclosure,
  structured: FetchedReportDocument["structured"],
  documentSource?: DocumentSource,
): void {
  applyStructuredFields(extracted, structured, documentSource);
}

/**
 * v2.2.6(조건①) — 원문을 읽지 못한 재파싱(원문 불완전·첨부만·실패)에서만 쓰는 복원 경로.
 * 판독 완전한 재파싱은 이 함수를 쓰지 않는다(비적용·경합 판정을 저장값으로 덮지 않는다).
 */
export function restoreFieldsForUnreadableSource(
  extracted: ExtractedDisclosure,
  stored: Partial<ExtractedDisclosure> | null,
): void {
  restoreMissingDocumentFields(extracted, stored, { restoreGuarded: true });
}

/**
 * 가액조정 안내공시의 `미전환사채의 권면(전자등록)총액` 표를 미상환 목록에 반영한다(2026-11-29).
 *
 * 같은 회차의 잔액이 관련 발행공시에서 물려온 옛 값으로 남아 있으면 인스펙터·텔레그램이
 * 수백억을 더 큰 잔액으로 보여 준다(코오롱티슈진 3회 565억 → 원문 160억). 조정 안내공시 표는
 * 그 조정일 기준의 미전환 잔액을 직접 적으므로, 회차가 맞는 행만 표 값으로 갱신한다.
 *
 * 2026-11-30 보강 — 이 표가 있는 공시는 **이 공시의 표가 가장 최신**이다.
 *   - 관련 발행공시에서 물려온 잔액·전환가·기준일(`2026.11.13 잔존 사체 기준`)이 남아 있으면
 *     조정 후 값이 반영되어도 화면은 옛 날짜를 그대로 보여 준다(시선AI 20261130901237:
 *     원문 42.5억·2,761원인데 50억·4,192원·11.13 기준으로 표시). 그래서 적용 시 기준일을
 *     이 공시 날짜로 바꿈는다.
 *   - 회차 행 자체가 없으면(관련공시 보강이 빈 경우) 표가 적은 회차 행을 만들어 총액에
 *     반영한다 — 이 공시가 말하는 잔액을 잃지 않는다.
 */
function applyAdjustmentNoticeToOutstanding(
  extracted: ExtractedDisclosure,
  context: { title?: string | null; reportDate?: string | null } = {},
): void {
  const notice = Array.isArray(extracted.priceAdjustmentNotice) ? extracted.priceAdjustmentNotice : [];
  if (notice.length === 0) return;
  let applied = false;
  const used = new Set<number>();
  const applyToRow = (row: ExtractedDisclosure["outstandingBonds"][number], entry: (typeof notice)[number]) => {
    if (entry.unexercisedFaceAmount > 0) {
      row.balance = entry.unexercisedFaceAmount;
      applied = true;
    }
    if (entry.sharesAfter !== null) row.convertibleShares = entry.sharesAfter;
    if (entry.priceAfter !== null) row.conversionPrice = entry.priceAfter;
  };
  for (const entry of notice) {
    const round = Number(entry.round);
    if (!Number.isFinite(round)) continue;
    const index = extracted.outstandingBonds.findIndex((bond) =>
      Number(bond.name.match(/제?\s*(\d+)\s*회/u)?.[1] ?? Number.NaN) === round,
    );
    if (index < 0) continue;
    applyToRow(extracted.outstandingBonds[index]!, entry);
    used.add(index);
  }
  // 표가 적은 회차의 행이 목록에 아예 없으면 표 값으로 만든다 — 이 공시의 표가 그 회차의 정본이다.
  for (const entry of notice) {
    const round = Number(entry.round);
    if (!Number.isFinite(round) || entry.unexercisedFaceAmount <= 0) continue;
    const exists = extracted.outstandingBonds.some((bond) =>
      Number(bond.name.match(/제?\s*(\d+)\s*회/u)?.[1] ?? Number.NaN) === round,
    );
    if (exists) continue;
    const exactRound = roundNumber(extracted.exactIssuanceName ?? "");
    const roundName = exactRound !== null && Number(exactRound) === round
      ? String(extracted.exactIssuanceName).replace(/\s+/g, " ").trim()
      : `제${round}회 사채`;
    extracted.outstandingBonds.push({
      name: roundName,
      balance: entry.unexercisedFaceAmount,
      conversionPrice: entry.priceAfter,
      lowestAdjustmentPrice: null,
      hasPriceDeclineRefixing: null,
      convertibleShares: entry.sharesAfter,
      conversionPeriod: null,
    });
    applied = true;
  }
  // 회차 이름이 아닌 `신규 발행 사채권` 행(관련 발행공시 표에서 물려온 행)은 금액으로 회차를 찾아
  // 그 회차 이름으로 바꾼다. 이름을 두면 화면·텔레그램이 같은 금액을 다른 회차로 보여 준다.
  const exactName = typeof extracted.exactIssuanceName === "string" ? extracted.exactIssuanceName : null;
  const baseName = exactName?.replace(/제\s*\d+\s*회(?:차)?\s*/u, "").trim() ?? "사채";
  for (const entry of notice) {
    const round = Number(entry.round);
    if (!Number.isFinite(round)) continue;
    const candidates = extracted.outstandingBonds
      .map((bond, index) => ({ bond, index }))
      .filter(({ bond, index }) =>
        !used.has(index)
        && /^신규\s*발행\s*사채권$/u.test(bond.name.trim())
        && bond.balance === entry.unexercisedFaceAmount,
      );
    if (candidates.length !== 1) continue;
    const { bond, index } = candidates[0]!;
    bond.name = `제${round}회 ${baseName}`.trim();
    applyToRow(bond, entry);
    used.add(index);
  }
  const appliedAt = extracted.priceAdjustmentAppliedAt;
  const ownDate = (context.reportDate ?? "").replace(/[^\d]/g, "").slice(0, 8)
    || (extracted.receiptNo ?? "").replace(/\D/g, "").slice(0, 8);
  if (applied && appliedAt) {
    const [year, month, day] = appliedAt.split("-");
    if (year && month && day) {
      extracted.outstandingBondsAsOf = `${year}년 ${Number(month)}월 ${Number(day)}일 기준`;
    }
  } else if (applied && ownDate.length === 8) {
    // 적용일을 따로 적지 않는 서식 — 이 공시 표를 기준으로 삼았다는 사실을 날짜로 밝힘는다.
    // 옛 기준일(관련 발행공시·정기보고서)을 그대로 두면 화면이 낡은 날짜를 정본처럼 보여 준다.
    extracted.outstandingBondsAsOf = `${ownDate.slice(0, 4)}년 ${Number(ownDate.slice(4, 6))}월 ${Number(ownDate.slice(6, 8))}일 공시 반영 기준`;
  }
}

async function findCorpCodeByStockCode(stockCode: string | null | undefined): Promise<string | null> {
  if (!stockCode) return null;
  const clean = stockCode.trim();
  if (!clean) return null;
  try {
    const rows = await db.select({ corpCode: dartCorpCodeDirectory.corpCode })
      .from(dartCorpCodeDirectory)
      .where(eq(dartCorpCodeDirectory.stockCode, clean))
      .limit(1);
    return rows[0]?.corpCode ?? null;
  } catch {
    return null;
  }
}

const SUMMARY_MIN_DOCUMENT_CHARS = 400;
/** AI 3줄 요약 호출을 다른 AI 호출과 구분하는 사용량 기록 라벨(요약 출처 판별에 쓴다). */
export const SUMMARY_USAGE_OPERATION = "disclosure_summary";

/**
 * 공시 3줄 요약 생성기.
 * 1순위: 엔비디아 API(NIM) 요약 → 2순위: 카테고리별 정형 3줄 폴백.
 * AI가 3줄을 만들지 못하거나 키·타임아웃·형식 오류가 있으면 조용히 정형 요약을 쓴다.
 */
const MINIMAL_SUMMARY_LINES = [
  "1. 자금조달 관련 공시가 접수되었습니다.",
  "2. 세부 조건과 규모는 DART 원문에서 확인해야 합니다.",
  "3. 후속 정정 공시 여부를 함께 확인해야 합니다.",
].join("\n");

/** 같은 공시의 AI 요약이 실패한 직후 반복 재호출되지 않도록 두는 냉각 시간. */
const AI_SUMMARY_FAILURE_COOLDOWN_MS = 5 * 60_000;
const AI_SUMMARY_FAILURE_MAX_ENTRIES = 1_000;
const aiSummaryFailedAt = new Map<string, number>();

function aiSummaryCooldownKey(report: { receiptNo?: string | null; corpName: string; title: string }): string {
  // 접수번호가 없으면 쿨다운을 공유하지 않는다. 예전에는 같은 회사·같은 제목의 다른 공시
  // (정정 등)가 실패 이력을 공유해 요약 시도를 건너뛰었다(2026-11-21 F20).
  return report.receiptNo?.trim() || "";
}

function aiSummaryCoolingDown(key: string): boolean {
  const failedAt = aiSummaryFailedAt.get(key);
  if (failedAt === undefined) return false;
  if (Date.now() - failedAt < AI_SUMMARY_FAILURE_COOLDOWN_MS) return true;
  aiSummaryFailedAt.delete(key);
  return false;
}

function markAiSummaryFailure(key: string): void {
  if (aiSummaryFailedAt.size >= AI_SUMMARY_FAILURE_MAX_ENTRIES) aiSummaryFailedAt.clear();
  aiSummaryFailedAt.set(key, Date.now());
}

/**
 * 요약 문장의 산술 자기모순을 바로잡는다(2026-11-30).
 *
 * `최저조정한도는 최초전환가액 2,541원의 70%인 2,541원이며…` — 기준액과 결과액이 같고
 * 70%가 적용되지 않은 문장이다. AI가 원문의 하한 금액(2,541원)을 최초전환가액으로 옮겨 쓴
 * 경우에 생긴다(시선AI 20261130901237 실측: 최초전환가액 3,629원 · 하한 2,541원 = 70%).
 * 기준액 × 비율이 결과액과 2% 넘게 어긋나면 비율 구절과 기준액 라벨을 떼고 결과 금액만 남긴다 —
 * 틀린 계산을 보여 주기보다 금액만 보여 주는 편이 정확하다.
 */
export function reconcilePercentStatements(summary: string): string {
  return summary.replace(
    /(?:최초\s*전환가액\s*|최초\s*발행가액\s*)?([\d,]{3,})\s*원(?:의|이|가)?\s*(?:기준\s*)?(\d{1,3}(?:\.\d+)?)\s*%\s*(?:인|에\s*해당하는|로\s*계산한|가\s*적용된)\s*([\d,]{3,})\s*원/g,
    (match, base: string, rate: string, result: string) => {
      const baseNum = Number(base.replace(/,/g, ""));
      const rateNum = Number(rate);
      const resultNum = Number(result.replace(/,/g, ""));
      if (!Number.isFinite(baseNum) || !Number.isFinite(rateNum) || !Number.isFinite(resultNum) || baseNum <= 0) {
        return match;
      }
      const expected = (baseNum * rateNum) / 100;
      if (Math.abs(expected - resultNum) / Math.max(resultNum, 1) <= 0.02) return match;
      return `${resultNum.toLocaleString("ko-KR")}원`;
    },
  );
}

/**
 * AI 요약이 구조화 추출값과 다른 가액을 말하면 구조화 값을 정본으로 삼는다.
 * 액면병합·감자 전후 값이 한 문장에 섞이면 최저 조정가액이 실제 값의 수배로 적히는
 * 사례가 있었다(예: 병합 후 전환가 5,550원을 최저 조정가액으로 서술).
 * 문장 전체를 버리지 않고 해당 숫자만 바로잡아 나머지 정보를 보존한다.
 */
function reconcileSummaryNumbers(summary: string, extracted: ExtractedDisclosure): string {
  // 계열 C: 기준주가를 발행가액으로 쓴 요약은 정본 issuePrice로 숫자 토큰만 교정한다.
  const contradicted = reconcileSummaryIssuePrice(reconcilePercentStatements(summary), extracted.issuePrice);
  const lowest = extracted.lowestAdjustmentPrice;
  if (lowest === null || lowest === undefined || !Number.isFinite(lowest) || lowest <= 0) return contradicted;
  const canonical = Math.round(lowest);
  return contradicted.replace(
    /(최저\s*조정(?:가액|한도)[^\d\n]{0,14})(\d[\d,]*)\s*원/g,
    (match, prefix: string, digits: string) => {
      const stated = Number(digits.replace(/,/g, ""));
      if (!Number.isFinite(stated) || stated <= 0) return match;
      if (Math.abs(stated - canonical) / canonical < 0.02) return match;
      return `${prefix}${canonical.toLocaleString("ko-KR")}원`;
    },
  );
}

export async function buildDisclosureSummary(
  report: { title: string; category: string; corpName: string; reportDate?: string | null; receiptNo?: string | null },
  extracted: ExtractedDisclosure,
  documentText?: string | null,
  options: { allowAi?: boolean } = {},
): Promise<string> {
  let fallback = MINIMAL_SUMMARY_LINES;
  try {
    fallback = buildSummaryForDisclosure(report, extracted) || MINIMAL_SUMMARY_LINES;
    fallback = reconcileSummaryNumbers(fallback, extracted);
  } catch (error) {
    logger.warn({ err: error, title: report.title }, "Structured disclosure summary failed; using minimal summary");
  }
  if (options.allowAi === false) return fallback;
  const plainDocument = (documentText ?? "").replace(/\s+/g, " ").trim();
  if (plainDocument.length < SUMMARY_MIN_DOCUMENT_CHARS) return fallback;
  const cooldownKey = aiSummaryCooldownKey(report);
  // 실패한 공시를 즉시 다시 부르면 같은 오류로 사용량만 소진되므로 잠시 정형 요약을 쓴다.
  if (cooldownKey && aiSummaryCoolingDown(cooldownKey)) return fallback;
  try {
    const raw = await summarizeDisclosureWithNvidia(
      {
        title: report.title,
        category: report.category,
        corpName: report.corpName,
        reportDate: report.reportDate ?? null,
      },
      documentText ?? "",
      {
        receiptNo: report.receiptNo ?? null,
        onUsage: (usage) => recordGeminiUsage(report.receiptNo ?? null, usage, SUMMARY_USAGE_OPERATION),
      },
    );
    const normalized = normalizeSummaryLines(raw);
    if (!normalized) {
      markAiSummaryFailure(cooldownKey);
      return fallback;
    }
    aiSummaryFailedAt.delete(cooldownKey);
    // AI 문장이 구조화 값과 다른 숫자를 말하면 구조화 값이 정본이다(액면병합 전후 혼용 방지).
    return reconcileSummaryNumbers(normalized, extracted);
  } catch (error) {
    logger.warn({ err: error, title: report.title }, "AI disclosure summary failed; using structured fallback");
    markAiSummaryFailure(cooldownKey);
    return fallback;
  }
}

/** 과거 저장된 요약 문구 결함만 정확히 집어내는 조건(정상 AI 요약은 건드리지 않는다). */
const SUMMARY_DEFECT_PREDICATE = `(
  summary LIKE '%최저 조정가액은 0.0억 원%'
  OR summary ~ '청약률은 [0-9]+(\.[0-9]+)?입니다'
  OR summary LIKE '%입니다 취득가%'
)`;

const PLACEHOLDER_SUMMARY_PREDICATE = `(
  summary IS NULL
  OR btrim(summary) = ''
  OR summary IN (
    'DART 정형 서식 데이터 기반 공시 분석입니다.',
    'DART 자금조달 세력지도 연계 데이터입니다.',
    'Gemini 요약에 실패했습니다. 공시 원문과 정형 항목을 확인해 주세요.',
    '원문 기반 자동 추출: DART 정형 서식 데이터를 기반으로 구성된 공시입니다.'
  )
  OR summary LIKE '원문 기반 자동 추출%'
  OR ${SUMMARY_DEFECT_PREDICATE}
)`;

/**
 * 플레이스홀더 요약과 과거 문구 결함 행만 골라 카테고리별 정형 3줄 요약으로 교체한다.
 * - "최저 조정가액은 0.0억 원" (억 단위 반올림), "청약률은 91.42입니다" (% 누락),
 *   "매수자는 ...입니다 취득가 ..." (마침표 누락) 같은 과거 결함 문구만 대상이다.
 * 기존 정상 AI 요약(9월 이전)은 건드리지 않는다.
 */
export async function backfillPlaceholderSummaries(
  options: { limit?: number } = {},
): Promise<{ updated: number; remaining: number }> {
  const limit = Math.max(1, Math.min(options.limit ?? 5_000, 20_000));
  const rows = await pool.query(
    `SELECT id, title, category, corp_name, report_date, extracted
       FROM public.dart_disclosures
      WHERE ${PLACEHOLDER_SUMMARY_PREDICATE}
      ORDER BY (${SUMMARY_DEFECT_PREDICATE}) DESC, id ASC
      LIMIT $1`,
    [limit],
  );
  let updated = 0;
  const pending: Array<{ id: number; summary: string }> = [];
  for (const row of rows.rows) {
    try {
      const summary = buildSummaryForDisclosure(
        {
          title: typeof row.title === "string" ? row.title : "",
          category: typeof row.category === "string" ? row.category : "",
          corpName: typeof row.corp_name === "string" ? row.corp_name : "",
          reportDate: toReportDateText(row.report_date),
        },
        row.extracted,
      );
      if (!summary) continue;
      pending.push({ id: Number(row.id), summary });
    } catch (error) {
      logger.warn({ err: error, id: row.id }, "Placeholder summary backfill skipped one row");
    }
  }
  // D-037: 행별 UPDATE를 500건 단위 VALUES 한 문장으로 묶는다.
  for (let offset = 0; offset < pending.length; offset += 500) {
    const chunk = pending.slice(offset, offset + 500);
    const values = chunk.map((_, index) => `($${index * 2 + 1}::int, $${index * 2 + 2}::text)`).join(", ");
    const params = chunk.flatMap((item) => [item.id, item.summary]);
    const result = await pool.query(
      `update public.dart_disclosures as d set summary = v.summary
         from (values ${values}) as v(id, summary)
        where d.id = v.id`,
      params,
    );
    updated += result.rowCount ?? 0;
  }
  const remainRes = await pool.query(
    `SELECT count(*) AS count FROM public.dart_disclosures WHERE ${PLACEHOLDER_SUMMARY_PREDICATE}`,
  );
  const remaining = Number(remainRes.rows[0]?.count ?? 0);
  if (updated > 0 || remaining > 0) {
    logger.info({ updated, remaining }, "Placeholder disclosure summaries backfilled");
  }
  return { updated, remaining };
}

export async function processReport(
  report: Awaited<ReturnType<typeof listMatchingReports>>[number],
  options: {
    throwOnFailure?: boolean;
    impactPolicy?: ImpactPolicy;
    /** 백필 등에쓴다 — 원장·과거 공시 보강 때 AI 호출을 하지 않게 한다(기본값은 허용). */
    allowAiSummary?: boolean;
    /**
     * 관리자 재생성·재발송처럼 **이미 저장된 행**을 다시 읽는 경로(2026-12-09).
     * 참이면 2단계 본문 선별을 적용하지 않는다 — 저장된 행을 빈 추출값으로 덮어쓰지 않기 위해서다.
     */
    bypassCollectionFilter?: boolean;
  } = {},
): Promise<ProcessedDisclosure> {
  if (!report.corpCode && report.stockCode) {
    report.corpCode = await findCorpCodeByStockCode(report.stockCode);
  }
  const [document, market] = await Promise.all([
    fetchReportDocument(report.receiptNo, { prospectus: isProspectusTitle(report.title) }),
    fetchMarketInfo(report.stockCode),
  ]);
  // P1-1(2026-12-07): 파싱한 그 원문을 불변 보관한다 — 파서를 고칠 때 "원문이 그랬는지"를 가릴 기준이다.
  await storeRawDocument({
    receiptNo: report.receiptNo,
    source: document.documentSource,
    partial: document.partial,
    body: document.html ?? document.text,
  });
  // 2026-12-09 사용자 지시(2단계 본문 선별) — `증권발행실적보고서`는 목록에서 통과시키고 원문으로
  // 가른다. 주식으로 자금을 조달한 실적(유상증자·CB·BW·EB·RCPS)만 계속 진행하고, ELB·DLB·ELS·DLS
  // 같은 파생결합·주가연계와 일반 회사채는 여기서 멈춘다. 원문은 위에서 이미 보관했으므로
  // 진단용으로 남고, 호출처가 저장·발송을 건너뛰도록 판정 결과만 돌려준다.
  const issuancePerformance = options.bypassCollectionFilter
    ? { applicable: false as const }
    : classifyIssuancePerformance(report.title, document.text);
  if (issuancePerformance.applicable && !issuancePerformance.collect) {
    return {
      ...report,
      marketCap: null,
      extracted: {
        ...emptyExtracted,
        receiptNo: report.receiptNo,
        corpName: report.corpName,
        category: report.category,
      },
      summary: "",
      impactLevel: "normal",
      impactReasons: [],
      documentText: document.text,
      excludedFromCollection: {
        code: `issuance_performance:${issuancePerformance.instrument}`,
        reason: issuancePerformance.reason,
      },
    };
  }
  const source = document.structured;
  const isBondResale = isBondResaleTitle(report.title);

  let extracted: ExtractedDisclosure = {
    ...emptyExtracted,
    receiptNo: report.receiptNo,
    corpName: report.corpName,
    category: report.category,
    currentPrice: market.price,
    currentPriceSource: market.priceSource ?? null,
    currentPriceAsOf: market.priceAsOf ?? null,
    relatedDisclosures: document.relatedDisclosures,
    exactIssuanceName: source.exactIssuanceName,
    equityStockKind: source.equityStockKind ?? null,
    underlyingIssue: source.underlyingIssue ?? null,
    issueRound: source.issueRound,
    issuePrice: source.issuePrice,
    conversionPrice: source.conversionPrice ?? null,
    fundingAmount: source.fundingAmount,
    newShares: source.newShares,
    existingShares: source.existingShares,
    paymentDate: source.paymentDate,
    couponRate: source.couponRate ?? null,
    maturityRate: source.maturityRate ?? null,
    maturityDate: source.maturityDate ?? null,
    conversionPeriod: source.conversionPeriod ?? null,
    lowestAdjustmentPrice: source.lowestAdjustmentPrice,
    callOption: source.callOption,
    putOption: source.putOption,
    refixing: source.refixing,
    isWithdrawal: source.isWithdrawal,
    withdrawalReason: source.withdrawalReason,
    outstandingBonds: source.outstandingBonds,
    subscribers: source.subscribers ?? [],
    recipientDetails: source.recipientDetails ?? [],
    useOfFundsItems: source.useOfFundsItems ?? [],
    originalDisclosureDate: source.originalDisclosureDate,
    stockPledgeRisk: source.stockPledgeRisk,
    currency: source.currency,
    exchangeRate: source.exchangeRate,
    foreignAmount: source.foreignAmount,
    newShareAllotmentDate: source.newShareAllotmentDate,
    pricingDate: source.pricingDate,
    issuanceMethod: source.issuanceMethod,
    shareholderSubscriptionPeriod: source.shareholderSubscriptionPeriod,
    publicSubscriptionPeriod: source.publicSubscriptionPeriod,
    priceAdjustments: source.priceAdjustment.adjustments ?? [],
    priceAdjustmentNotice: source.priceAdjustmentNotice ?? [],
    priceAdjustmentAppliedAt: source.priceAdjustmentAppliedAt ?? null,
    borrowingTerms: source.borrowingTerms,
    treasuryBondSale: source.treasuryBondSale ?? emptyExtracted.treasuryBondSale,
    treasuryBondAcquisition: source.treasuryBondAcquisition ?? emptyExtracted.treasuryBondAcquisition,
    conversionExercise: source.conversionExercise,
    delayHistory: source.delayHistory ?? null,
  };

  let summary = "";

  applyStructuredFields(extracted, source, document.documentSource);

  // 자본 변동(합병·주식병합·분할·소각) 수집 연동 — 제목과 원문으로 사건을 해석해 저장한다.
  // 이 공시들은 자금조달 키워드 밖이지만 주식수·전환가를 바꾸므로 원장 리플레이의 입력이 된다.
  const corporateAction = extractCorporateAction({
    receiptNo: report.receiptNo,
    title: report.title,
    documentText: document.text,
    round: extracted.issueRound ?? null,
    shareCancellation: source.shareCancellation ?? null,
  });
  if (corporateAction) extracted.corporateAction = corporateAction;

  // `[첨부정정]` 은 본문에 정정대상 표만 있고 수치가 없다 — 직전 원공시·기재정정의 빈 값을 상속한다.
  await inheritAttachmentCorrectionValues(extracted, {
    title: report.title,
    receiptNo: report.receiptNo,
  });

  if (extracted.originalDisclosureDate && report.reportDate) {
    const rawDiscDate = report.reportDate.replace(/[^\d]/g, "").slice(0, 8);
    const rawOrigDate = extracted.originalDisclosureDate.replace(/[^\d]/g, "").slice(0, 8);
    if (rawDiscDate === rawOrigDate) {
      if (extracted.conversionExercise?.exerciseDate && extracted.conversionExercise.exerciseDate.replace(/[^\d]/g, "").slice(0, 8) < rawDiscDate) {
        extracted.originalDisclosureDate = extracted.conversionExercise.exerciseDate;
      }
    }
  }

  extracted.corpName = report.corpName;
  if (
    /전환\s*청구|전환권\s*행사|신주인수권\s*행사|교환청구권\s*행사|발행\s*후\s*만기\s*전.*취득|만기\s*전.*사채.*취득|전환가액.*조정|행사가액.*조정|교환가액.*조정|발행\s*결과|납입\s*결과|청약\s*결과|전환사채|신주인수권|교환사채/.test(report.title)
  ) {
    await enrichOutstandingBondTerms(
      extracted.outstandingBonds,
      document.relatedDisclosures,
      extracted,
      { skipTitleResolution: isBondResale, title: report.title },
    );
  }

  const sourceResult = source.issuanceResult;
  if (
    sourceResult.plannedAmount !== null
    || sourceResult.issuedAmount !== null
    || sourceResult.plannedShares !== null
    || sourceResult.issuedShares !== null
  ) {
    extracted.issuanceResult = {
      ...extracted.issuanceResult,
      plannedAmount: sourceResult.plannedAmount ?? extracted.issuanceResult.plannedAmount,
      issuedAmount: sourceResult.issuedAmount ?? extracted.issuanceResult.issuedAmount,
      plannedShares: sourceResult.plannedShares ?? extracted.issuanceResult.plannedShares,
      issuedShares: sourceResult.issuedShares ?? extracted.issuanceResult.issuedShares,
      subscriptionShares: sourceResult.subscriptionShares ?? extracted.issuanceResult.subscriptionShares,
      subscriptionRate: sourceResult.subscriptionRate ?? extracted.issuanceResult.subscriptionRate,
      subscriptionAmount: sourceResult.subscriptionAmount ?? extracted.issuanceResult.subscriptionAmount,
      paidAmount: sourceResult.paidAmount ?? extracted.issuanceResult.paidAmount,
      resultDate: sourceResult.resultDate ?? extracted.issuanceResult.resultDate,
      status: sourceResult.status ?? extracted.issuanceResult.status,
      unissuedTreatment: sourceResult.unissuedTreatment ?? extracted.issuanceResult.unissuedTreatment,
    };
  }

  const isTreasuryBondSale = isTreasuryBondSaleTitle(report.title);
  const isTreasuryBondAcquisition = isTreasuryBondAcquisitionTitle(report.title);

  if (isTreasuryBondAcquisition && (!extracted.treasuryBondAcquisition?.acquisitionAmount && !extracted.treasuryBondAcquisition?.faceValue)) {
    const parentRel = (document.relatedDisclosures || []).find((d) => isTreasuryBondAcquisitionTitle(d.title));
    if (parentRel) {
      const parentRcp = receiptNoFromDisclosureUrl(parentRel.url);
      if (parentRcp) {
        try {
          const parentDoc = await fetchReportDocument(parentRcp);
          // v2.2.6(U-R1a): 원공시 판정이 "취득 사건 resolved"일 때만 신원·값을 승계한다(사건 없는 문서 승계 금지).
          const parentAcqDecision = internalDecisionsOf(parentDoc?.structured)?.treasuryBondEvent?.acquisition;
          if (parentDoc?.structured.treasuryBondAcquisition && (parentAcqDecision === undefined || parentAcqDecision === "resolved")) {
            const p = parentDoc.structured.treasuryBondAcquisition;
            extracted.treasuryBondAcquisition = {
              ...p,
              ...(extracted.treasuryBondAcquisition || {}),
              faceValue: p.faceValue ?? extracted.treasuryBondAcquisition?.faceValue ?? null,
              acquisitionAmount: p.acquisitionAmount ?? extracted.treasuryBondAcquisition?.acquisitionAmount ?? null,
              initialIssueAmount: p.initialIssueAmount ?? extracted.treasuryBondAcquisition?.initialIssueAmount ?? null,
              acquisitionReason: p.acquisitionReason ?? extracted.treasuryBondAcquisition?.acquisitionReason ?? null,
              futurePlan: p.futurePlan ?? extracted.treasuryBondAcquisition?.futurePlan ?? null,
              conversionPrice: p.conversionPrice ?? extracted.treasuryBondAcquisition?.conversionPrice ?? null,
              issueRound: p.issueRound ?? extracted.treasuryBondAcquisition?.issueRound ?? null,
              bondName: p.bondName ?? extracted.treasuryBondAcquisition?.bondName ?? null,
              sellers: p.sellers && p.sellers.length > 0 ? p.sellers : (extracted.treasuryBondAcquisition?.sellers ?? []),
            };
            if (!extracted.issueRound && p.issueRound) extracted.issueRound = p.issueRound;
            if (!extracted.exactIssuanceName && p.bondName) extracted.exactIssuanceName = p.bondName;
          }
        } catch (error) {
          logEnrichmentFailure("processReport", error);
        }
      }
    }
  }

  if (isTreasuryBondSale && (!extracted.treasuryBondSale?.saleAmount && !extracted.treasuryBondSale?.faceValue)) {
    const parentRel = (document.relatedDisclosures || []).find((d) => isTreasuryBondSaleTitle(d.title));
    if (parentRel) {
      const parentRcp = receiptNoFromDisclosureUrl(parentRel.url);
      if (parentRcp) {
        try {
          const parentDoc = await fetchReportDocument(parentRcp);
          const parentSaleDecision = internalDecisionsOf(parentDoc?.structured)?.treasuryBondEvent?.sale;
          if (parentDoc?.structured.treasuryBondSale && (parentSaleDecision === undefined || parentSaleDecision === "resolved")) {
            const p = parentDoc.structured.treasuryBondSale;
            extracted.treasuryBondSale = {
              ...p,
              ...(extracted.treasuryBondSale || {}),
              faceValue: p.faceValue ?? extracted.treasuryBondSale?.faceValue ?? null,
              saleAmount: p.saleAmount ?? extracted.treasuryBondSale?.saleAmount ?? null,
              initialBondAmount: p.initialBondAmount ?? extracted.treasuryBondSale?.initialBondAmount ?? null,
              salePurpose: p.salePurpose ?? extracted.treasuryBondSale?.salePurpose ?? null,
              conversionPrice: p.conversionPrice ?? extracted.treasuryBondSale?.conversionPrice ?? null,
              issueRound: p.issueRound ?? extracted.treasuryBondSale?.issueRound ?? null,
              bondName: p.bondName ?? extracted.treasuryBondSale?.bondName ?? null,
              buyers: p.buyers && p.buyers.length > 0 ? p.buyers : (extracted.treasuryBondSale?.buyers ?? []),
            };
            if (!extracted.issueRound && p.issueRound) extracted.issueRound = p.issueRound;
            if (!extracted.exactIssuanceName && p.bondName) extracted.exactIssuanceName = p.bondName;
          }
        } catch (error) {
          logEnrichmentFailure("processReport", error);
        }
      }
    }
  }
  if (/기재정정|정정/.test(report.title) && extracted.originalDisclosureDate) {
    extracted.originalDisclosurePrice = await fetchHistoricalClose(report.stockCode, extracted.originalDisclosureDate);
    tagFieldSource(extracted, "originalDisclosurePrice", "market");
    const issueReferencePrice = discountReferencePrice(extracted, report);
    extracted.originalDiscountPremiumRate = issueReferencePrice !== null
      && extracted.originalDisclosurePrice !== null
      && extracted.originalDisclosurePrice > 0
      ? ((issueReferencePrice / extracted.originalDisclosurePrice) - 1) * 100
      : null;
  }
  if (/사채|채무증권/.test(report.category) || /사채/.test(extracted.exactIssuanceName ?? "")) {
    correctBondRates(extracted, document.text);
  }
  if (!isTreasuryBondSale && !isTreasuryBondAcquisition && !usableIssuanceName(extracted.exactIssuanceName, report.title)) {
    extracted.exactIssuanceName = deriveIssuanceName(report.category, document.text);
  }

  const correctionHistory = !isBondResale && /기재정정|정정/.test(report.title)
    ? await fetchCorrectionHistory(
      report,
      source.correctionTargetTitle,
      extracted.originalDisclosureDate,
    )
    : [];
  const mergedRelated: Array<{ title: string; date: string | null; url: string }> = [];
  const seenRcpRel = new Set<string>();
  for (const item of [...(document.relatedDisclosures ?? []), ...correctionHistory]) {
    const rcp = item.url.match(/rcpNo=(\d{14})/)?.[1];
    if (rcp && rcp === report.receiptNo) continue;
    if (rcp && !seenRcpRel.has(rcp)) {
      seenRcpRel.add(rcp);
      mergedRelated.push(item);
    } else if (!rcp && !seenRcpRel.has(item.url)) {
      seenRcpRel.add(item.url);
      mergedRelated.push(item);
    }
  }
  const resaleRelated = isBondResale ? extractResaleRelatedDisclosures(document.html) : [];
  extracted.relatedDisclosures = resaleRelated.length > 0 ? resaleRelated : mergedRelated;
  if (extracted.relatedDisclosures.length === 0) {
    try {
      const referenced = await resolveReferencedDisclosures({
        corpName: report.corpName,
        currentReceiptNo: report.receiptNo,
        documentText: document.text,
      });
      if (referenced.length > 0) extracted.relatedDisclosures = referenced;
    } catch (error) {
      logEnrichmentFailure("processReport", error);
    }
  }

  extracted.currentPrice = market.price;
  extracted.currentPriceSource = market.priceSource ?? null;
  extracted.currentPriceAsOf = market.priceAsOf ?? null;
  tagFieldSource(extracted, "currentPrice", "market");
  // P2-5(2026-12-03): EB 손익률 비교 기준인 교환대상 종목 현재가를 채운다.
  await enrichExchangeTargetPrice(extracted, report.title);
  // 전환·교환 행사 공시는 원문의 행사주식수·행사가액이 서로 맞는지로 주식수를 확정한다(P0-1).
  // 병합 전 전환가액으로 계산한 사채별 주식수가 섞여 희석률이 10배로 부풀던 문제를 막는다.
  const conversionNormalization = normalizeConversionExerciseShares(extracted);
  if (hasConversionNormalization(conversionNormalization)) {
    logger.info({
      receiptNo: report.receiptNo,
      newShares: conversionNormalization.newSharesFromExercisedShares,
      rebasedBonds: conversionNormalization.rebasedBonds,
    }, "Normalized conversion exercise shares against the original table");
  }
  // 계열 I: 역산 상장주식수(derived-marketcap)는 existingShares에 넣지 않는다.
  if ((extracted.existingShares === null || extracted.existingShares < 50000) && market.listedSharesSource === "exact" && market.listedShares && market.listedShares > 0) {
    extracted.existingShares = market.listedShares;
    tagFieldSource(extracted, "existingShares", "market");
  }
  // 잔존 사채 희석(totalOverhang)은 `recomputeDerivedMetrics`가 계산한다(2026-11-29) —
  // 수집·재파싱·운영 보정이 같은 식을 쓰도록 한 곳으로 옮겼다.
  // 2026-11-30 (아이엘 20201104000281·20210803000164): 정정 여부는 **제목 표기 또는 정정신고 표지**로만
  // 정한다. 표 휴리스틱(`correctionTableItems`)은 평범한 발행결정 문서에서도 걸려, 정정이 아닌
  // 공시에 `[기재정정]`이 붙었다. 판정 규칙은 `correction-evidence` 한 곳에 둔다(감사 API와 공유).
  const currentCorrectionEvidence = correctionEvidence({
    title: report.title,
    documentText: document.text,
    correctionTableItems: source.correctionTableItems,
  });
  const isCorrection = currentCorrectionEvidence.isCorrection;
  if (isCorrection && !/기재정정|정정/.test(report.title)) {
    report.title = `[기재정정] ${report.title}`;
  }

  const isBondDecision = /전환사채권?\s*발행결정|신주인수권부사채권?\s*발행결정|교환사채권?\s*발행결정/.test(report.title);
  if (isBondDecision && isCorrection && (!extracted.paymentDate || !extracted.callOption?.limitRate || !extracted.fundingAmount)) {
    const rels = (document.relatedDisclosures || extracted.relatedDisclosures || [])
      .filter((d) => /사채권?\s*발행결정/.test(d.title) && !d.url.includes(report.receiptNo));
    const parentRel = rels.length > 0 ? rels[rels.length - 1] : null;
    if (parentRel) {
      const parentRcp = receiptNoFromDisclosureUrl(parentRel.url);
      if (parentRcp) {
        try {
          const parentDoc = await fetchReportDocument(parentRcp);
          if (parentDoc) {
            const p = parentDoc.structured;
            if (!extracted.paymentDate && p.paymentDate) extracted.paymentDate = p.paymentDate;
            if (!extracted.fundingAmount && p.fundingAmount) extracted.fundingAmount = p.fundingAmount;
            if (!extracted.delayHistory && p.delayHistory) extracted.delayHistory = p.delayHistory;
            if ((!extracted.callOption || !extracted.callOption.limitRate) && p.callOption) {
              extracted.callOption = {
                ...p.callOption,
                ...(extracted.callOption || {}),
                limitRate: p.callOption.limitRate ?? extracted.callOption?.limitRate ?? null,
                maxAmount: p.callOption.maxAmount ?? extracted.callOption?.maxAmount ?? null,
              };
            }
            if ((!extracted.recipientDetails || extracted.recipientDetails.length === 0) && p.recipientDetails && p.recipientDetails.length > 0) {
              extracted.recipientDetails = p.recipientDetails;
            }
            if ((!extracted.outstandingBonds || extracted.outstandingBonds.length === 0) && p.outstandingBonds && p.outstandingBonds.length > 0) {
              extracted.outstandingBonds = p.outstandingBonds;
            }
          }
        } catch (error) {
          logEnrichmentFailure("processReport", error);
        }
      }
    }
  }
  try {
    const dartDecision = await fetchDartStructuredDecision(report.receiptNo, report.category, report.title);
    if (dartDecision && !isCorrection) {
      // 2026-12-07 P1-1: OpenDART 정형 API에서 채운 값은 `opendart_json` 출처로 남긴다 —
      // 원문 XML/HTML에 없는 값이므로 원문 대조 대상이 아니다.
      const fromOpenDart = (field: string): void => tagFieldSource(extracted, field, "opendart_json");
      if (extracted.fundingAmount === null && dartDecision.fundingAmount !== null) { extracted.fundingAmount = dartDecision.fundingAmount; fromOpenDart("fundingAmount"); }
      if (extracted.couponRate === null && dartDecision.couponRate !== null) { extracted.couponRate = dartDecision.couponRate; fromOpenDart("couponRate"); }
      if (extracted.maturityRate === null && dartDecision.maturityRate !== null) { extracted.maturityRate = dartDecision.maturityRate; fromOpenDart("maturityRate"); }
      if (extracted.conversionPrice === null && dartDecision.conversionPrice !== null) { extracted.conversionPrice = dartDecision.conversionPrice; fromOpenDart("conversionPrice"); }
      if (extracted.lowestAdjustmentPrice === null && dartDecision.lowestAdjustmentPrice !== null) { extracted.lowestAdjustmentPrice = dartDecision.lowestAdjustmentPrice; fromOpenDart("lowestAdjustmentPrice"); }
      if (extracted.newShares === null && dartDecision.newShares !== null) { extracted.newShares = dartDecision.newShares; fromOpenDart("newShares"); }
      if (!extracted.paymentDate && dartDecision.paymentDate) { extracted.paymentDate = dartDecision.paymentDate; fromOpenDart("paymentDate"); }
      if (!extracted.maturityDate && dartDecision.maturityDate) { extracted.maturityDate = dartDecision.maturityDate; fromOpenDart("maturityDate"); }
      if (!extracted.conversionPeriod && dartDecision.conversionPeriod) { extracted.conversionPeriod = dartDecision.conversionPeriod; fromOpenDart("conversionPeriod"); }
      /**
       * 2026-12-02: OpenDART 구조화 API는 순수 채무증권 신고서에도 `신주 상장일`을 돌려준다.
       * 그 값은 `본 사채의 상장예정일`이라 신주 상장이 아니다 — 전환 조건이 없는 문서에서는 쓰지 않고
       * `bondListingDate`로 남긴다(한국금융지주·KB금융·SK 등 53건이 재파싱 뒤에도 다시 채워졌다).
       */
      const debtOnlySecurity = /증권\s*신고서\s*\(\s*채무증권/.test(report.title) && extracted.conversionPrice === null;
      if (!extracted.newShareListingDate && dartDecision.newShareListingDate && !debtOnlySecurity) {
        extracted.newShareListingDate = dartDecision.newShareListingDate;
        fromOpenDart("newShareListingDate");
      } else if (debtOnlySecurity && !extracted.bondListingDate && dartDecision.newShareListingDate) {
        extracted.bondListingDate = dartDecision.newShareListingDate;
        fromOpenDart("bondListingDate");
      }
      if (dartDecision.useOfFundsItems.length > 0 && (!extracted.useOfFundsItems || extracted.useOfFundsItems.length === 0)) {
        extracted.useOfFundsItems = dartDecision.useOfFundsItems;
        fromOpenDart("useOfFundsItems");
      }
      if (dartDecision.recipientDetails.length > 0 && (!extracted.recipientDetails || extracted.recipientDetails.length === 0)) {
        extracted.recipientDetails = dartDecision.recipientDetails;
        fromOpenDart("recipientDetails");
      }
    }
  } catch (error) {
    logEnrichmentFailure("processReport", error);
  }
  if (report.category === "유상증자" && (extracted.fundingAmount === null || extracted.fundingAmount === 0)) {
    if (/회생채권|회생담보권|출자전환|회생절차/i.test(document.text)) {
      extracted.exactIssuanceName = extracted.exactIssuanceName ?? "회생채권 출자전환 유상증자";
      if (extracted.issuePrice && extracted.newShares) {
        extracted.fundingAmount = extracted.issuePrice * extracted.newShares;
      }
    }
  }
  if (!extracted.receiptTime && report.receiptTime) {
    extracted.receiptTime = report.receiptTime;
  }
  if (/기재정정|정정/.test(report.title) && extracted.originalDisclosureDate) {
    if (!extracted.originalDisclosurePrice && report.stockCode) {
      try {
        extracted.originalDisclosurePrice = await fetchHistoricalClose(report.stockCode, extracted.originalDisclosureDate);
        tagFieldSource(extracted, "originalDisclosurePrice", "market");
      } catch (error) {
        logEnrichmentFailure("processReport", error);
      }
    }
    const issueReferencePrice = discountReferencePrice(extracted, report);
    if (issueReferencePrice !== null && extracted.originalDisclosurePrice !== null && extracted.originalDisclosurePrice > 0) {
      extracted.originalDiscountPremiumRate = ((issueReferencePrice / extracted.originalDisclosurePrice) - 1) * 100;
    }
    try {
      const correctionHistory = await fetchCorrectionHistory(
        report,
        document.structured.correctionTargetTitle,
        extracted.originalDisclosureDate,
      );
      if (correctionHistory.length > 0) {
        for (const item of correctionHistory) {
          const rcp = item.url.match(/rcpNo=(\d{14})/)?.[1];
          if (rcp && rcp === report.receiptNo) continue;
          if (rcp && !extracted.relatedDisclosures.some((d) => d.url.includes(rcp))) {
            extracted.relatedDisclosures.push(item);
          }
        }
      }
    } catch (error) {
      logEnrichmentFailure("processReport", error);
    }
  }
  // P2-10(2026-12-03): 발행결과 문서는 `증자전 발행주식총수`를 적지 않는다. 시장 상장주식수로
  // 채우면 자사주를 뺸 값이 들어와 같은 사건의 결정 공시와 90,034주 어긋난다(이렘
  // 20261130001542 8,065,537 vs 20261130900882 7,975,503). 같은 회사의 직전 유상증자결정
  // 공시가 밝힌 값을 먼저 물려받고, 그것도 없을 때만 시장 값을 쓴다.
  if ((extracted.existingShares === null || extracted.existingShares < 50000) && /발행\s*결과|증권\s*발행결과/.test(report.title)) {
    const inherited = await findPriorIssuanceExistingShares(report.corpCode, report.receiptNo);
    if (inherited !== null) extracted.existingShares = inherited;
  }
  // 계열 I: 역산 상장주식수(derived-marketcap)는 existingShares에 넣지 않는다.
  if ((extracted.existingShares === null || extracted.existingShares < 50000) && market.listedSharesSource === "exact" && market.listedShares && market.listedShares > 0) {
    extracted.existingShares = market.listedShares;
    tagFieldSource(extracted, "existingShares", "market");
  }
  // E2 D-006: 정정 항목 전부 '전체삭제'면 신규 수집부터 isWithdrawal=true로 확정한다.
  const allCorrectionItemsDeleted = Array.isArray(extracted.correctionItems)
    && extracted.correctionItems.length > 0
    && extracted.correctionItems.every((it) => {
      const after = typeof it === "string" ? it : (it as { after?: unknown } | null)?.after;
      return typeof after === "string" && after.replace(/\s+/g, "") === "전체삭제";
    });
  // A10: 부정·불가 안내문의 철회는 저장 플래그 근거가 아니다(제목·전체삭제는 현행 유지).
  if (allCorrectionItemsDeleted || /철회|취소/.test(report.title) || hasWithdrawalEvidence(extracted.correctionReason) || extracted.correctionItems?.some((it) => typeof it === "object" && it !== null && hasWithdrawalEvidence(String(it.after || it.field || "")))) {
    extracted.isWithdrawal = true;
    if (!extracted.withdrawalReason && source.withdrawalReason) {
      extracted.withdrawalReason = source.withdrawalReason;
    }
  }
  if (isPriceAdjustmentTitle(report.title)) {
    extracted.conversionPriceHistory = await fetchPriceAdjustmentHistory(
      document.relatedDisclosures,
      source.priceAdjustment,
      report.receiptNo,
    );
  }
  const isBondRelated = isTreasuryBondSale
    || isTreasuryBondAcquisition
    || /사채|전환|취득|매도/.test(report.title)
    || /사채|전환|신주인수권|교환/.test(extracted.exactIssuanceName ?? "")
    || Boolean(extracted.conversionPrice !== null)
    || Boolean(extracted.issueRound);
  // 2026-11-30 — '발행결정이 하나라도 있으면'이 아니라 **이 회차의 발행결정이 있는지**로 본다.
  // 가액조정·전환청구 공시의 관련공시 목록에 다른 회차 발행결정만 있으면 원 발행결정이 빠져,
  // 인스펙터 관련공시에 정작 근거 공시가 없었다(시선AI 20261130901237 제5회).
  const requestRound = roundNumber(extracted.issueRound ?? "");
  const hasIssuanceDecision = extracted.relatedDisclosures.some((d) => {
    if (!/사채권?\s*발행결정/.test(d.title)) return false;
    if (requestRound === null) return true;
    const relatedRound = roundNumber(d.title);
    return relatedRound === null || relatedRound === requestRound;
  });
  if ((extracted.relatedDisclosures.length === 0 || !hasIssuanceDecision) && isBondRelated && !isBondResale) {
    const bondRound = extracted.issueRound ?? extracted.treasuryBondSale?.issueRound ?? extracted.treasuryBondAcquisition?.issueRound;
    const bondDate = extracted.treasuryBondSale?.issueDate ?? extracted.treasuryBondAcquisition?.issueDate ?? extracted.originalDisclosureDate;
    try {
      const lifecycleLinks = await fetchBondLifecycleDisclosures({
        corpName: report.corpName,
        stockCode: report.stockCode,
        issueRound: bondRound,
        issueDate: bondDate,
        currentReceiptNo: report.receiptNo,
      });
      if (lifecycleLinks.length > 0) {
        await resolveOfficialDisclosureTitles(lifecycleLinks);
        const existingUrls = new Set(extracted.relatedDisclosures.map((d) => d.url));
        for (const link of lifecycleLinks) {
          if (!existingUrls.has(link.url)) {
            extracted.relatedDisclosures.push(link);
            existingUrls.add(link.url);
          }
        }
      }
    } catch (error) {
      logEnrichmentFailure("processReport", error);
    }
  }
  extracted.corpName = report.corpName;
  if (Array.isArray(extracted.outstandingBonds) && extracted.outstandingBonds.length > 0) {
    await enrichOutstandingBondTerms(
      extracted.outstandingBonds,
      extracted.relatedDisclosures.length > 0 ? extracted.relatedDisclosures : document.relatedDisclosures,
      extracted,
      { skipTitleResolution: isBondResale, title: report.title },
    );
  }
  if (extracted.relatedDisclosures.length > 0 && !isBondResale) {
    await resolveOfficialDisclosureTitles(extracted.relatedDisclosures);
  }
  const policy = options.impactPolicy ?? (await settings()).impactPolicy;
  if (isBondResale) {
    // 재매각 공시는 원문 ※ 관련공시 목록만 노출하고, 정기보고서·매수자·투자자 정보를 최종 보강한다.
    const resaleOnlyRelated = extractResaleRelatedDisclosures(document.html);
    if (resaleOnlyRelated.length > 0) {
      extracted.relatedDisclosures = resaleOnlyRelated;
    }
    await enrichBondResaleTerms(extracted, document, report, market);
  }
  // D-014(E3-2): 추출이 끝난 뒤에야 exactIssuanceName 근거로 가액조정 오분류(BW→CB/EB)를
  // 바로잡을 수 있다. OpenDART 정형 조회·deriveIssuanceName 등 앞단 category 소비는
  // 현행(BW) 그대로 두고, 저장·요약·영향도가 쓰는 값만 여기서 확정한다.
  report.category = resolveAdjustmentCategory(report.title, extracted.exactIssuanceName);
  // 추출 유형은 DB 분류와 같은 값을 말해야 한다(인스펙터·검색에서 유형이 어긋나던 39건).
  extracted.category = report.category;
  // 가액조정 안내공시 표가 있으면 미상환 잔액·주식수를 원문 표 값으로 맞춘 뒤 게이트를 건다.
  applyAdjustmentNoticeToOutstanding(extracted, { title: report.title, reportDate: report.reportDate });
  /**
   * 2026-12-07 P0-4 — 정규화 → 파생 계산 → 게이트를 **한 번**에. 종전에는 게이트가 정규화 전
   * 값을 보고 사유를 남긴 뒤 저장값은 정규화돼, 게이트 문구와 본문 숫자가 모순됐다
   * (네오리진 20251222000497·애드바이오텍 20261118000200). 요약은 마무리된 값으로 만든다.
   */
  finalizeExtracted(extracted, {
    title: report.title,
    category: report.category,
    documentText: document.text,
    market: {
      marketCap: market.marketCap,
      price: market.price,
      // 계열 I: 파생 분모 교정에는 exact 상장주식수만 넘긴다(역산값 차단).
      listedShares: market.listedSharesSource === "exact" ? market.listedShares : null,
    },
  });
  if (isPlaceholderSummary(summary)) {
    try {
      summary = await buildDisclosureSummary(report, extracted, document.text, { allowAi: options.allowAiSummary });
    } catch (error) {
      logger.warn({ err: error, title: report.title }, "Disclosure summary generation failed; storing minimal summary");
      summary = MINIMAL_SUMMARY_LINES;
    }
  }
  const impact = assessImpact({
    title: report.title,
    category: report.category,
    marketCap: market.marketCap,
    extracted,
  }, policy);
  return {
    ...report,
    marketCap: market.marketCap,
    documentText: document.text,
    extracted,
    summary,
    impactLevel: impact.level,
    impactReasons: impact.reasons,
  };
}

function isPowerMapAutoRefreshCandidate(title: string): boolean {
  const normalized = title.replace(/\s+/g, "");
  if (/정정|발행결과|납입결과|전환청구|추가상장/.test(normalized)) return false;
  return [
    /유상증자.*결정/,
    /(?:제3자배정|3자배정|주주배정|일반공모).*유상증자/,
    /(?:전환사채권|신주인수권부사채권|교환사채권|사채권).*발행결정/,
    /자기(?:전환사채|신주인수권부사채|교환사채).*매도결정/,
    /차입결정/,
  ].some((pattern) => pattern.test(normalized));
}

function powerMapExtractedHasFlow(value: unknown): boolean {
  if (!value || typeof value !== "object" || Array.isArray(value)) return false;
  const extracted = value as Record<string, unknown>;
  const recipients = Array.isArray(extracted.recipientDetails) ? extracted.recipientDetails : [];
  const sale = extracted.treasuryBondSale;
  const buyers = sale && typeof sale === "object" && !Array.isArray(sale)
    ? (Array.isArray((sale as Record<string, unknown>).buyers)
      ? (sale as Record<string, unknown>).buyers as unknown[]
      : [])
    : [];
  return recipients.length > 0 || buyers.length > 0;
}

export async function refreshPowerMapForDisclosure(id: number): Promise<void> {
  const rows = await db.select().from(dartDisclosures).where(eq(dartDisclosures.id, id)).limit(1);
  const row = rows[0];
  if (!row || !isPowerMapAutoRefreshCandidate(row.title) || powerMapExtractedHasFlow(row.extracted)) return;

  try {
    const document = await fetchReportDocument(row.receiptNo, { prospectus: isProspectusTitle(row.title) });
    const flow = await analyzePowerMapFlows(row.title, row.category, document.text, {
      receiptNo: row.receiptNo,
      onUsage: (usage) => recordGeminiUsage(row.receiptNo, usage),
    });
    if (!powerMapExtractedHasFlow(flow)) return;
    const currentExtracted = row.extracted && typeof row.extracted === "object" && !Array.isArray(row.extracted)
      ? row.extracted as Record<string, unknown>
      : {};
    const currentSale = currentExtracted.treasuryBondSale
      && typeof currentExtracted.treasuryBondSale === "object"
      && !Array.isArray(currentExtracted.treasuryBondSale)
      ? currentExtracted.treasuryBondSale as Record<string, unknown>
      : {};
    // P1-1: 발행대상·매수자가 바뀌면 본문과 원장 투자자도 함께 바뀐다 — 단일 투영 함수로 저장한다.
    const mergedExtracted = {
      ...currentExtracted,
      recipientDetails: flow.recipientDetails,
      treasuryBondSale: {
        ...currentSale,
        ...flow.treasuryBondSale,
        buyers: flow.treasuryBondSale.buyers,
      },
    } as unknown as ExtractedDisclosure;
    await persistExtracted(row, mergedExtracted, {
      source: "power_map_flow_refresh",
      applyGuards: false,
    });
    logger.info({ id, receiptNo: row.receiptNo }, "Power map relation refreshed for stored disclosure");
  } catch (error) {
    logger.warn({ err: error, id, receiptNo: row.receiptNo }, "Power map relation refresh failed");
  }
}

const POWER_MAP_OFFICER_AUTO_SYNC_COMPANIES_PER_RUN = 100;

function dateDaysBefore(date: string, days: number): string {
  const value = new Date(`${date}T00:00:00.000Z`);
  value.setUTCDate(value.getUTCDate() - days);
  return value.toISOString().slice(0, 10);
}

function dateOneYearBefore(date: string): string {
  const [year, month, day] = date.split("-").map(Number);
  const targetYear = year - 1;
  const lastDayOfMonth = new Date(Date.UTC(targetYear, month, 0)).getUTCDate();
  return `${targetYear}-${String(month).padStart(2, "0")}-${String(Math.min(day, lastDayOfMonth)).padStart(2, "0")}`;
}

let powerMapOfficerHistoryBackfillRunning = false;

export async function runPowerMapOfficerHistoryBackfill(options: {
  dateFrom?: string;
  dateTo?: string;
} = {}): Promise<{
  dateFrom: string;
  dateTo: string;
  companiesTotal: number;
  companiesScanned: number;
  reportsFound: number;
  reportsAnalyzed: number;
  skippedExisting: number;
  reportsFailed: number;
  rateLimited: boolean;
}> {
  if (powerMapOfficerHistoryBackfillRunning) {
    throw new Error("세력지도 임원·주주 과거자료 보강이 이미 실행 중입니다.");
  }
  const dateTo = options.dateTo ?? kstDate();
  const dateFrom = options.dateFrom ?? dateOneYearBefore(dateTo);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(dateFrom)
    || !/^\d{4}-\d{2}-\d{2}$/.test(dateTo)
    || dateFrom > dateTo) {
    throw new Error("세력지도 임원·주주 보강 기간이 올바르지 않습니다.");
  }

  powerMapOfficerHistoryBackfillRunning = true;
  try {
    const [normalRows, mapRows, stateRows, directoryRows] = await Promise.all([
      db.select({ stockCode: dartDisclosures.stockCode, corpName: dartDisclosures.corpName })
        .from(dartDisclosures).where(isNotNull(dartDisclosures.stockCode)),
      db.select({ stockCode: dartPowerMapDisclosures.stockCode, corpName: dartPowerMapDisclosures.corpName })
        .from(dartPowerMapDisclosures).where(isNotNull(dartPowerMapDisclosures.stockCode)),
      db.select({
        stateKey: dartPowerMapBackfillState.stateKey,
        completedAt: dartPowerMapBackfillState.completedAt,
        dateFrom: dartPowerMapBackfillState.dateFrom,
        dateTo: dartPowerMapBackfillState.dateTo,
      }).from(dartPowerMapBackfillState)
        .where(like(dartPowerMapBackfillState.stateKey, "power-map-officers:%")),
      db.select({
        corpCode: dartCorpCodeDirectory.corpCode,
        corpName: dartCorpCodeDirectory.corpName,
        stockCode: dartCorpCodeDirectory.stockCode,
      }).from(dartCorpCodeDirectory),
    ]);
    const companies = new Map<string, string>();
    for (const row of [...normalRows, ...mapRows]) {
      const stockCode = row.stockCode?.trim();
      if (stockCode && /^[0-9A-Z]{6}$/i.test(stockCode) && row.corpName.trim()) {
        companies.set(stockCode, row.corpName.trim());
      }
    }
    const states = new Map(stateRows.map((row) => [row.stateKey, row]));
    const directory = directoryRows.map((row) => ({
      corpCode: row.corpCode,
      corpName: row.corpName,
      stockCode: row.stockCode,
    }));
    const pending = [...companies.entries()]
      .filter(([stockCode]) => {
        const state = states.get(`power-map-officers:${stockCode}`);
        return !(
          state?.completedAt
          && state.dateFrom
          && state.dateTo
          && state.dateFrom <= dateFrom
          && state.dateTo >= dateTo
        );
      })
      .sort(([left], [right]) => left.localeCompare(right));
    const totals = {
      dateFrom,
      dateTo,
      companiesTotal: companies.size,
      companiesScanned: 0,
      reportsFound: 0,
      reportsAnalyzed: 0,
      skippedExisting: 0,
      reportsFailed: 0,
      rateLimited: false,
    };
    logger.info({ ...totals, companiesPending: pending.length }, "Power-map one-year officer backfill started");

    for (const [stockCode, corpName] of pending) {
      let evidenceCount = 0;
      let failed = false;
      try {
        const knownCorpCode = resolveDartOfficerCompany(stockCode, corpName, directory).corpCode;
        const listing = await fetchDartOfficerReports(stockCode, dateFrom, dateTo, corpName, knownCorpCode);
        const latestPeriodicReceiptNo = latestPowerMapPeriodicReportReceiptNo(listing.reports);
        totals.reportsFound += listing.reports.length;
        if (listing.truncated) failed = true;
        for (const report of listing.reports) {
          try {
            const [existing] = await db.select({
              id: dartPowerMapDisclosures.id,
              extracted: dartPowerMapDisclosures.extracted,
            }).from(dartPowerMapDisclosures)
              .where(eq(dartPowerMapDisclosures.receiptNo, report.receiptNo))
              .limit(1);
            const current = existing?.extracted && typeof existing.extracted === "object"
              && !Array.isArray(existing.extracted)
              ? existing.extracted as Record<string, unknown>
              : {};
            const isLatestPeriodic = report.receiptNo === latestPeriodicReceiptNo;
            if (current._powerMapEvidenceStatus === "complete"
              && !needsPowerMapPeriodicDocumentScan(current, report.receiptNo, isLatestPeriodic)) {
              totals.skippedExisting += 1;
              evidenceCount += (Array.isArray(current.companyExecutives) ? current.companyExecutives.length : 0)
                + (Array.isArray(current.shareholderHoldings) ? current.shareholderHoldings.length : 0);
              continue;
            }
            const document = await fetchReportDocument(report.receiptNo);
            const periodicEvidence = isLatestPeriodic && document.html
              ? extractPowerMapPeriodicEvidence(document.html)
              : null;
            const hasPeriodicRows = Boolean(
              periodicEvidence
              && (periodicEvidence.companyExecutives.length > 0 || periodicEvidence.shareholderHoldings.length > 0),
            );
            const analysis = current._powerMapEvidenceStatus !== "complete"
              && (!isLatestPeriodic || !hasPeriodicRows)
              ? await analyzePowerMapOfficers(
                report.title,
                report.category,
                document.text,
                { receiptNo: report.receiptNo, onUsage: (usage) => recordGeminiUsage(report.receiptNo, usage) },
              )
              : { companyExecutives: [], shareholderHoldings: [] };
            const extracted = mergePowerMapOfficerReportEvidence(
              current,
              analysis,
              periodicEvidence,
              report,
              new Date(),
            );
            const valuesCategory = report.detailType === "D001" || report.detailType === "D002"
              || /주식등의대량보유|특정증권등소유상황/i.test(report.title)
              ? "주주 보유"
              : "임원·이사";
            const values = {
              reportDate: report.reportDate,
              title: report.title,
              category: valuesCategory,
              corpName: report.corpName,
              corpCode: report.corpCode ?? null,
              stockCode,
              categoryCode: disclosureCategoryCode(valuesCategory),
              extracted,
              dartUrl: report.reportUrl,
            };
            await db.insert(dartPowerMapDisclosures)
              .values({ receiptNo: report.receiptNo, ...values })
              .onConflictDoUpdate({
                target: dartPowerMapDisclosures.receiptNo,
                set: values,
              });
            evidenceCount += (Array.isArray(extracted.companyExecutives) ? extracted.companyExecutives.length : 0)
              + (Array.isArray(extracted.shareholderHoldings) ? extracted.shareholderHoldings.length : 0);
            totals.reportsAnalyzed += 1;
          } catch (error) {
            totals.reportsFailed += 1;
            failed = true;
            logger.warn({ stockCode, receiptNo: report.receiptNo, err: error }, "One-year power-map officer report failed");
            if (error instanceof DartApiError && error.kind === "rate_limited") throw error;
          }
        }
        const status = failed ? "partial" : evidenceCount > 0 ? "available" : "no_evidence";
        const completedAt = status === "partial" ? null : new Date();
        await db.insert(dartPowerMapBackfillState).values({
          stateKey: `power-map-officers:${stockCode}`,
          completedAt,
          dateFrom,
          dateTo,
          officerEvidenceStatus: status,
          updatedAt: new Date(),
        }).onConflictDoUpdate({
          target: dartPowerMapBackfillState.stateKey,
          set: { completedAt, dateFrom, dateTo, officerEvidenceStatus: status, updatedAt: new Date() },
        });
        totals.companiesScanned += 1;
        if (totals.companiesScanned % 10 === 0) {
          logger.info({ ...totals, stockCode, companiesPending: pending.length - totals.companiesScanned }, "Power-map one-year officer backfill progress");
        }
      } catch (error) {
        totals.companiesScanned += 1;
        await db.insert(dartPowerMapBackfillState).values({
          stateKey: `power-map-officers:${stockCode}`,
          completedAt: null,
          dateFrom,
          dateTo,
          officerEvidenceStatus: "partial",
          updatedAt: new Date(),
        }).onConflictDoUpdate({
          target: dartPowerMapBackfillState.stateKey,
          set: { completedAt: null, dateFrom, dateTo, officerEvidenceStatus: "partial", updatedAt: new Date() },
        });
        logger.warn({ ...totals, stockCode, err: error }, "Power-map one-year company scan failed");
        if (error instanceof DartApiError && error.kind === "rate_limited") {
          totals.rateLimited = true;
          break;
        }
      }
    }
    logger.info(totals, "Power-map one-year officer backfill finished");
    return totals;
  } finally {
    powerMapOfficerHistoryBackfillRunning = false;
  }
}

/**
 * Periodically enrich only the graph's issuer universe. These filings are
 * written exclusively to dart_power_map_disclosures and never enter Telegram.
 */
export async function runScheduledPowerMapOfficerRefresh(): Promise<void> {
  if (process.env.NODE_ENV === "test") return;
  const dateTo = kstDate();
  const dateFrom = dateDaysBefore(dateTo, 14);
  const [normalRows, powerMapRows, stateRows] = await Promise.all([
    db.select({ stockCode: dartDisclosures.stockCode, corpName: dartDisclosures.corpName })
      .from(dartDisclosures).where(isNotNull(dartDisclosures.stockCode)),
    db.select({ stockCode: dartPowerMapDisclosures.stockCode, corpName: dartPowerMapDisclosures.corpName })
      .from(dartPowerMapDisclosures).where(isNotNull(dartPowerMapDisclosures.stockCode)),
    db.select({
      stateKey: dartPowerMapBackfillState.stateKey,
      completedAt: dartPowerMapBackfillState.completedAt,
      dateTo: dartPowerMapBackfillState.dateTo,
    }).from(dartPowerMapBackfillState)
      .where(like(dartPowerMapBackfillState.stateKey, "power-map-auto-officers:%")),
  ]);
  const companies = new Map<string, string>();
  for (const row of [...normalRows, ...powerMapRows]) {
    const stockCode = row.stockCode?.trim();
    if (stockCode && /^[0-9A-Z]{6}$/i.test(stockCode) && row.corpName.trim()) {
      companies.set(stockCode, row.corpName.trim());
    }
  }
  const states = new Map(stateRows.map((row) => [row.stateKey, row]));
  const pending = [...companies.entries()]
    .filter(([stockCode]) => states.get(`power-map-auto-officers:${stockCode}`)?.dateTo !== dateTo)
    .sort(([leftCode], [rightCode]) => {
      const left = states.get(`power-map-auto-officers:${leftCode}`)?.completedAt?.getTime() ?? 0;
      const right = states.get(`power-map-auto-officers:${rightCode}`)?.completedAt?.getTime() ?? 0;
      return left - right || leftCode.localeCompare(rightCode);
    })
    .slice(0, POWER_MAP_OFFICER_AUTO_SYNC_COMPANIES_PER_RUN);
  if (pending.length === 0) return;

  const saveCompanyState = async (
    stockCode: string,
    status: "available" | "no_evidence" | "partial",
  ) => {
    const stateKey = `power-map-auto-officers:${stockCode}`;
    const now = new Date();
    await db.insert(dartPowerMapBackfillState).values({
      stateKey,
      completedAt: now,
      dateFrom,
      dateTo,
      officerEvidenceStatus: status,
      updatedAt: now,
    }).onConflictDoUpdate({
      target: dartPowerMapBackfillState.stateKey,
      set: { completedAt: now, dateFrom, dateTo, officerEvidenceStatus: status, updatedAt: now },
    });
  };

  let companiesScanned = 0;
  let reportsAnalyzed = 0;
  let reportsFailed = 0;
  let reportsFound = 0;
  for (let companyIndex = 0; companyIndex < pending.length; companyIndex += 1) {
    const [stockCode, corpName] = pending[companyIndex]!;
    let status: "available" | "no_evidence" | "partial" = "no_evidence";
    try {
      const listing = await fetchDartOfficerReports(stockCode, dateFrom, dateTo, corpName);
      const latestPeriodicReceiptNo = latestPowerMapPeriodicReportReceiptNo(listing.reports);
      reportsFound += listing.reports.length;
      if (listing.truncated) status = "partial";
      let foundEvidence = false;
      for (const report of listing.reports) {
        try {
          const [existing] = await db.select({
            id: dartPowerMapDisclosures.id,
            extracted: dartPowerMapDisclosures.extracted,
          }).from(dartPowerMapDisclosures)
            .where(eq(dartPowerMapDisclosures.receiptNo, report.receiptNo))
            .limit(1);
          const existingExtracted = existing?.extracted ?? {};
          const isLatestPeriodic = report.receiptNo === latestPeriodicReceiptNo;
          if (existingExtracted._powerMapEvidenceStatus === "complete"
            && !needsPowerMapPeriodicDocumentScan(existingExtracted, report.receiptNo, isLatestPeriodic)) {
            const officers = Array.isArray(existingExtracted.companyExecutives)
              ? existingExtracted.companyExecutives.length
              : 0;
            const shareholders = Array.isArray(existingExtracted.shareholderHoldings)
              ? existingExtracted.shareholderHoldings.length
              : 0;
            foundEvidence ||= officers + shareholders > 0;
            continue;
          }
          const document = await fetchReportDocument(report.receiptNo);
          const periodicEvidence = isLatestPeriodic && document.html
            ? extractPowerMapPeriodicEvidence(document.html)
            : null;
          const hasPeriodicRows = Boolean(
            periodicEvidence
            && (periodicEvidence.companyExecutives.length > 0 || periodicEvidence.shareholderHoldings.length > 0),
          );
          const existingIsComplete = existingExtracted._powerMapEvidenceStatus === "complete";
          const analysis = !existingIsComplete && (!isLatestPeriodic || !hasPeriodicRows)
            ? await analyzePowerMapOfficers(
              report.title,
              report.category,
              document.text,
              { receiptNo: report.receiptNo, onUsage: (usage) => recordGeminiUsage(report.receiptNo, usage) },
            )
            : { companyExecutives: [], shareholderHoldings: [] };
          const extracted = mergePowerMapOfficerReportEvidence(
            existingExtracted,
            analysis,
            periodicEvidence,
            report,
            new Date(),
          );
          const values = {
            reportDate: report.reportDate,
            title: report.title,
            category: report.detailType === "D001" || report.detailType === "D002"
              || /주식등의대량보유|특정증권등소유상황/i.test(report.title)
              ? "주주 보유"
              : "임원·이사",
            corpName: report.corpName,
            stockCode,
            extracted,
            dartUrl: report.reportUrl,
          };
          await db.insert(dartPowerMapDisclosures).values({
            receiptNo: report.receiptNo,
            ...values,
          }).onConflictDoUpdate({
            target: dartPowerMapDisclosures.receiptNo,
            set: values,
          });
          reportsAnalyzed += 1;
          foundEvidence ||= (Array.isArray(extracted.companyExecutives) ? extracted.companyExecutives.length : 0)
            + (Array.isArray(extracted.shareholderHoldings) ? extracted.shareholderHoldings.length : 0) > 0;
        } catch (error) {
          reportsFailed += 1;
          status = "partial";
          logger.warn({ receiptNo: report.receiptNo, stockCode, err: error }, "Automatic power-map ownership enrichment failed");
          if (error instanceof DartApiError && error.kind === "rate_limited") throw error;
        }
      }
      if (status !== "partial") status = foundEvidence ? "available" : "no_evidence";
      await saveCompanyState(stockCode, status);
      companiesScanned += 1;
    } catch (error) {
      await saveCompanyState(stockCode, "partial");
      companiesScanned += 1;
      logger.warn({ stockCode, err: error }, "Automatic power-map company scan failed");
      if (error instanceof DartApiError && error.kind === "rate_limited") {
        for (const [unscannedCode] of pending.slice(companyIndex + 1)) {
          await saveCompanyState(unscannedCode, "partial");
        }
        break;
      }
    }
  }
  logger.info({
    dateFrom,
    dateTo,
    companiesScanned,
    reportsFound,
    reportsAnalyzed,
    reportsFailed,
    batchSize: POWER_MAP_OFFICER_AUTO_SYNC_COMPANIES_PER_RUN,
  }, "Scheduled power-map ownership enrichment completed");
}

export function assessStoredImpact(
  row: Pick<typeof dartDisclosures.$inferSelect, "title" | "category" | "marketCap" | "extracted">,
  policy: ImpactPolicy,
): ImpactAssessment {
  const extracted = row.extracted && typeof row.extracted === "object" && !Array.isArray(row.extracted)
    ? row.extracted as unknown as ExtractedDisclosure
    : {} as ExtractedDisclosure;
  return assessImpact({
    title: row.title,
    category: row.category,
    marketCap: row.marketCap === null ? null : Number(row.marketCap),
    extracted,
  }, policy);
}

export function storedReportInput(row: typeof dartDisclosures.$inferSelect): Awaited<ReturnType<typeof listMatchingReports>>[number] {
  return {
    receiptNo: row.receiptNo,
    corpCode: row.corpCode ?? null,
    receiptDate: null,
    reportDate: row.reportDate,
    title: row.title,
    corpName: row.corpName,
    stockCode: row.stockCode,
    filerName: row.corpName,
    reportUrl: row.dartUrl,
    category: (row.category as string) || (row.extracted as any)?.category || "자금조달",
  };
}

function hasBorrowingTermValue(value: unknown): boolean {
  return typeof value === "string" ? value.trim().length > 0 : value !== null && value !== undefined;
}

function preserveMissingBorrowingTerms(
  refreshed: ExtractedDisclosure,
  previous: Partial<ExtractedDisclosure> | null,
): ExtractedDisclosure {
  if (!previous) return refreshed;

  const merged = { ...refreshed };
  const conditionFields = [
    "couponRate",
    "maturityRate",
    "paymentDate",
    "maturityDate",
    "interestPaymentMethod",
  ] as const;
  for (const field of conditionFields) {
    if (!hasBorrowingTermValue(merged[field]) && hasBorrowingTermValue(previous[field])) {
      merged[field] = previous[field]!;
    }
  }
  if (
    merged.recipientDetails.length === 0
    && Array.isArray(previous.recipientDetails)
    && previous.recipientDetails.length > 0
  ) {
    merged.recipientDetails = previous.recipientDetails;
  }
  return merged;
}

export async function regenerateStoredDisclosure(
  id: number,
  options: { recordFailureEvent?: boolean; allowSourceFallback?: boolean } = {},
): Promise<typeof dartDisclosures.$inferSelect> {
  const rows = await db.select().from(dartDisclosures).where(eq(dartDisclosures.id, id)).limit(1);
  const row = rows[0];
  if (!row) throw new Error("보고서를 찾을 수 없습니다.");
  try {
    let disclosure = await processReport(storedReportInput(row), {
      throwOnFailure: options.allowSourceFallback !== true,
      // 이미 저장된 행의 재생성 — 본문 선별을 다시 태워 빈 추출값으로 덮어쓰지 않는다.
      bypassCollectionFilter: true,
    });
    if (/차입/.test(row.title) || /차입/.test(row.category)) {
      const previous = row.extracted && typeof row.extracted === "object" && !Array.isArray(row.extracted)
        ? row.extracted as Partial<ExtractedDisclosure>
        : null;
      disclosure = {
        ...disclosure,
        extracted: preserveMissingBorrowingTerms(disclosure.extracted, previous),
      };
    }
    if ((!disclosure.extracted.relatedDisclosures || disclosure.extracted.relatedDisclosures.length === 0)
      && Array.isArray(row.relatedLinks) && row.relatedLinks.length > 0) {
      disclosure.extracted.relatedDisclosures = row.relatedLinks as Array<{ title: string; date: string | null; url: string }>;
    }
    const messageHtml = await renderDisclosureWithLedger(disclosure);
    // 2026-12-07 5단계: `extracted`는 `persistExtracted` 한 곳으로만 쓴다. `processReport`가 이미
    // 정규화→파생→게이트를 마쳤으므로 다시 게이트하지 않고(`applyGuards:false`) 그 값을 저장하며,
    // 같은 트랜잭션 밖의 부가 열(시가총액·요약·관련공시)은 따로 갱신한다.
    const persisted = await persistExtracted(row, disclosure.extracted, {
      source: "admin_regenerate",
      applyGuards: false,
      messageHtml,
      rerenderBody: false,
      syncPowerMap: false,
      applyLedger: false,
      expectedExtracted: row.extracted,
    });
    if (!persisted.updated) throw new Error("재생성 중 공시 추출값이 바뀌어 덮어쓰지 않았습니다. 다시 시도해 주세요.");
    const updated = await db.update(dartDisclosures).set({
      // D-014: 재생성이 extracted.category만 바꾸고 category 열이 옛 값으로 남으면
      // 발산한다 — 열과 코드까지 같은 값으로 동기화한다.
      category: disclosure.category,
      categoryCode: disclosureCategoryCode(disclosure.category),
      marketCap: disclosure.marketCap?.toString() ?? null,
      summary: disclosure.summary,
      relatedLinks: disclosure.extracted.relatedDisclosures,
    }).where(eq(dartDisclosures.id, id)).returning();
    if (process.env.NODE_ENV !== "test" && updated[0]) {
      void refreshPowerMapForDisclosure(updated[0].id);
      void syncPowerMapEdgesForDisclosure(updated[0].id);
    }
    if (process.env.NODE_ENV !== "test" && updated[0]) {
      // 원장 반영은 실패해도 재생성·발송을 막지 않는다(함수 안에서 try/catch + 구조화 로그).
      await applyCapitalLedgerForDisclosure(pool, {
        corpCode: updated[0].corpCode,
        corpName: updated[0].corpName,
        stockCode: updated[0].stockCode,
      }, "regenerate_stored");
    }
    await recordEvent({
      receiptNo: row.receiptNo,
      sourceIdentifiers: sourceIdentifiersFromReport(storedReportInput(row)),
      corpName: row.corpName,
      title: row.title,
      status: "regenerated",
      eventType: "admin_reprocess_success",
      reason: options.allowSourceFallback === true
        && disclosure.summary.startsWith("원문 기반 요약:")
        ? "Gemini 실패로 DART 원문 기반 요약을 생성했습니다."
        : "관리자 요청으로 Gemini 분석을 재생성했습니다.",
    }, { throwOnFailure: true });
    await resolveStaleFailureEvents(row.receiptNo);
    return updated[0] ?? row;
  } catch (error) {
    // DART 접수번호 자체가 사라진 공시(013)는 재시도해도 원문이 생기지 않는다.
    // 실패 이벤트를 쌓지 않고 '원문 소멸'로 표시해 재처리 큐에서 뺀다(2026-11-27).
    if (isSourceGoneError(error)) {
      await markDisclosureSourceGone(row.receiptNo, "DART OpenAPI 접수번호 오류(013)").catch((markError) => {
        logger.warn({ err: markError, receiptNo: row.receiptNo }, "Source gone mark failed");
      });
      throw new Error("DART 원문이 내려간 공시입니다(013). 재처리 대상에서 제외했습니다.");
    }
    if (options.recordFailureEvent !== false) {
      const failureRecorded = await recordEvent({
        receiptNo: row.receiptNo,
        sourceIdentifiers: sourceIdentifiersFromReport(storedReportInput(row)),
        corpName: row.corpName,
        title: row.title,
        status: "failed",
        eventType: "admin_reprocess_failure",
        reason: `관리자 재생성 실패: ${safeError(error)}`,
      });
      if (!failureRecorded) {
        throw new Error(`관리자 재생성 실패 이력 저장 실패: 원래 오류 ${safeError(error)}`);
      }
    }
    throw error;
  }
}

/**
 * D3(2026-12-04) — **원문 재수집 없이** 저장된 `extracted`만으로 발송문 HTML을 다시 그린다.
 *
 * 왜 — `refreshStoredDisclosureFromSource`는 항상 DART 원문을 다시 받아야 렌더한다. 그래서
 * 원문이 내려간 문서(접수번호 013)나 DART 응답이 끊기는 문서는 파서를 고쳐도 옛 렌더
 * (`&amp;cr;`·`매도청구권(콜옵션) : 없음`)가 영구히 남았다(엘앤에프 20261202800713,
 * 에스바이오메딕스 20261123900558). 이 경로는 저장값만 읽으므로 외부 호출·텔레그램 발송이 0건이다.
 *
 * `rebuildSummary`는 정형(템플릿) 요약만 다시 계산할 때 쓴다 — AI 요약은 건드리지 않는다.
 */
export async function rerenderStoredDisclosureFromExtracted(
  id: number,
  options: { rebuildSummary?: boolean } = {},
): Promise<typeof dartDisclosures.$inferSelect> {
  const rows = await db.select().from(dartDisclosures).where(eq(dartDisclosures.id, id)).limit(1);
  const row = rows[0];
  if (!row) throw new Error("보고서를 찾을 수 없습니다.");
  const stored = (row.extracted && typeof row.extracted === "object" && !Array.isArray(row.extracted))
    ? row.extracted as Partial<ExtractedDisclosure>
    : {};
  const extracted: ExtractedDisclosure = {
    ...emptyExtracted,
    ...stored,
    conversionExercise: { ...emptyExtracted.conversionExercise, ...(stored.conversionExercise ?? {}) },
    issuanceResult: { ...emptyExtracted.issuanceResult, ...(stored.issuanceResult ?? {}) },
    treasuryBondSale: { ...emptyExtracted.treasuryBondSale, ...(stored.treasuryBondSale ?? {}) },
    treasuryBondAcquisition: { ...emptyExtracted.treasuryBondAcquisition, ...(stored.treasuryBondAcquisition ?? {}) },
    relatedDisclosures: Array.isArray(stored.relatedDisclosures) ? stored.relatedDisclosures : [],
  };
  extracted.category = row.category ?? extracted.category;
  const reportInput = storedReportInput(row);
  const summary = options.rebuildSummary
    ? buildSummaryForDisclosure(reportInput, extracted)
    : row.summary;
  const disclosure: ProcessedDisclosure = {
    ...reportInput,
    marketCap: row.marketCap === null ? null : Number(row.marketCap),
    extracted,
    summary,
    impactLevel: row.impactLevel ?? "pending",
    impactReasons: Array.isArray(row.impactReasons) ? row.impactReasons as string[] : [],
  };
  const messageHtml = await renderDisclosureWithLedger(disclosure);
  const updated = await db.update(dartDisclosures).set({
    messageHtml,
    ...(options.rebuildSummary ? { summary } : {}),
    relatedLinks: extracted.relatedDisclosures,
  }).where(eq(dartDisclosures.id, id)).returning();
  invalidateResponseCache();
  return updated[0] ?? row;
}

/**
 * replace 모드 — 새 파싱이 비운 원문 파생 필드를 기존 저장값으로 되돌린다(모순값은 게이트가 지운다).
 *
 * P1-3(2026-12-06): 되살릴 필드 목록을 손으로 관리하던 세 배열
 * (`DOCUMENT_DERIVED_SCALARS`·`_ARRAYS`·`_OBJECTS`)과 가드 예외 목록(`GUARD_CLEARED_*`)을
 * `extracted-field-policy.ts`의 정책 표 하나로 합쳤다. 표의 `restore`가 값의 모양을,
 * `guarded`가 "게이트가 일부러 지우는 필드"를 말한다. 게이트에 새 필드가 생기면 표에 적어야
 * 하고, 그것을 잊었는지는 `extracted-field-policy.test.mjs`가 게이트 목록과 대조해 잡는다.
 */
function restoreMissingDocumentFields(
  extracted: ExtractedDisclosure,
  stored: Partial<ExtractedDisclosure> | null,
  options: { restoreGuarded?: boolean } = {},
): void {
  if (!stored) return;
  // 원문을 읽지 못한 재파싱(첨부만 있는 공시·본문 없음)에서만 가드가 지운 필드도 되살린다.
  const restoreGuarded = options.restoreGuarded === true;
  const guarded = guardedFields();
  const target = extracted as unknown as Record<string, unknown>;
  const source = stored as unknown as Record<string, unknown>;
  for (const key of restorableFields("scalar")) {
    if (!restoreGuarded && guarded.has(key)) continue;
    const value = target[key];
    const previous = source[key];
    if ((value === null || value === undefined) && previous !== null && previous !== undefined) {
      target[key] = previous;
    }
  }
  for (const key of restorableFields("array")) {
    if (!restoreGuarded && guarded.has(key)) continue;
    const value = target[key];
    const previous = source[key];
    if (Array.isArray(value) && value.length === 0 && Array.isArray(previous) && previous.length > 0) {
      target[key] = previous;
    }
  }
  for (const key of restorableFields("object")) {
    const value = target[key];
    const previous = source[key];
    if (!value || typeof value !== "object" || !previous || typeof previous !== "object") continue;
    // 객체 안에서 가드가 지우는 하위 필드는 표의 `guardedChildren`이 알려 준다(종전
    // `GUARD_CLEARED_OBJECT_FIELDS` — 전환청구 공시의 `listingDate`).
    const guardedChildren = new Set<string>(EXTRACTED_FIELD_POLICY[key].guardedChildren ?? []);
    const merged: Record<string, unknown> = { ...(value as Record<string, unknown>) };
    for (const [field, previousValue] of Object.entries(previous as Record<string, unknown>)) {
      if (!restoreGuarded && guardedChildren.has(field)) continue;
      if ((merged[field] === null || merged[field] === undefined) && previousValue !== null && previousValue !== undefined) {
        merged[field] = previousValue;
      }
    }
    target[key] = merged;
  }
  // 원문 표를 다시 읽지 못한 경우(원문 일부 실패) 기존에 읽어 둔 법인·조합 관계를 살린다.
  // (`corporateEntities`·`corporateOwners`는 표에서 `composite` — 한 쌍으로 움직인다.)
  const corporateEntities = target.corporateEntities;
  if (!corporateEntities || typeof corporateEntities !== "object" || Object.keys(corporateEntities).length === 0) {
    const previousEntities = source.corporateEntities;
    if (previousEntities && typeof previousEntities === "object" && Object.keys(previousEntities).length > 0) {
      target.corporateEntities = previousEntities;
      target.corporateOwners = source.corporateOwners ?? [];
    }
  }
}

/**
 * `extracted` 필드의 원문 파생/보존 분류는 `extracted-field-policy.ts`의 정책 표가 정본이다
 * (`onReplace`). 2026-12-04 R2에서 만든 `REPLACE_FIELD_CLASS` 표를 그 표로 옮겨, 병합 정책과
 * 교체 범위가 한 곳에서 결정되게 했다(2026-12-06 P1-3). 새 필드에 분류가 없으면 컴파일이 막힌다.
 */

/** 저장값 병합(증분 모드) — 새 파싱이 비운 필드는 옛 값을 유지한다. */
function mergeStoredExtracted(stored: Partial<ExtractedDisclosure> | null): ExtractedDisclosure {
  return {
    ...emptyExtracted,
    ...stored,
    conversionExercise: {
      ...emptyExtracted.conversionExercise,
      ...(stored?.conversionExercise ?? {}),
    },
    issuanceResult: {
      ...emptyExtracted.issuanceResult,
      ...(stored?.issuanceResult ?? {}),
    },
    treasuryBondSale: {
      ...emptyExtracted.treasuryBondSale,
      ...(stored?.treasuryBondSale ?? {}),
    },
    treasuryBondAcquisition: {
      ...emptyExtracted.treasuryBondAcquisition,
      ...(stored?.treasuryBondAcquisition ?? {}),
    },
    relatedDisclosures: Array.isArray(stored?.relatedDisclosures)
      ? stored.relatedDisclosures
      : [],
  };
}

/**
 * 교체 모드의 출발점 — 빈 extracted에 원문 파생이 아닌 값만 얹는다.
 *
 * 보존 목록은 정책 표의 `onReplace: "preserved"`다(행 메타·시장값·시장에서 채운 발행주식총수).
 * 그 밖의 필드는 원문에서 다시 만든다 — 교체가 "진짜 교체"인 이유다.
 */
function buildReplacedExtracted(stored: Partial<ExtractedDisclosure> | null): ExtractedDisclosure {
  const base = JSON.parse(JSON.stringify(emptyExtracted)) as ExtractedDisclosure;
  if (stored) {
    const source = stored as Record<string, unknown>;
    const target = base as unknown as Record<string, unknown>;
    for (const key of preservedOnReplaceFields()) {
      if (source[key] !== undefined) target[key] = source[key];
    }
  }
  return base;
}

/**
 * 원문이 `관련 공시 2026.02.19 주요사항보고서(유상증자결정)`처럼 **날짜 + 제목**으로만 적고
 * 링크(접수번호)가 없는 서식을 우리 DB의 접수번호로 연결한다.
 *
 * 모바일어플라이언스 20261027900394(유상증자 결정 철회): 원문 관련공시 5건이 글자로만 있어
 * 파서가 링크를 만들지 못했고, 그 자리를 회사의 과거 BW 라이프사이클 링크가 채우고 있었다.
 * 저장값에서 읽은 오염 링크를 지운 뒤, 원문이 적은 날짜·제목과 같은 회사·같은 날짜의 공시를
 * DB에서 찾아 채운다(없으면 비워 둔다 — 무관한 링크보다 빈 값이 낫다).
 */
async function resolveReferencedDisclosures(input: {
  corpName: string;
  currentReceiptNo: string;
  documentText: string;
}): Promise<Array<{ title: string; date: string | null; url: string }>> {
  const text = String(input.documentText ?? "").replace(/<[^>]+>/g, " ").replace(/[\s\u00a0]+/g, " ");
  const marker = text.search(/관련\s*공시/);
  if (marker < 0) return [];
  const section = text.slice(marker, marker + 900);
  const refs: Array<{ date: string; keyword: string }> = [];
  for (const match of section.matchAll(/(20\d{2})[.\-년]\s*(\d{1,2})[.\-월]\s*(\d{1,2})일?\s+([^\d]{2,50})/g)) {
    const date = `${match[1]}-${String(Number(match[2])).padStart(2, "0")}-${String(Number(match[3])).padStart(2, "0")}`;
    refs.push({ date, keyword: (match[4] ?? "").trim() });
    if (refs.length >= 8) break;
  }
  if (refs.length === 0) return [];
  const dates = [...new Set(refs.map((ref) => ref.date))];
  const rows = await db.select({
    receiptNo: dartDisclosures.receiptNo,
    title: dartDisclosures.title,
    reportDate: dartDisclosures.reportDate,
  })
    .from(dartDisclosures)
    .where(and(
      eq(dartDisclosures.corpName, input.corpName),
      inArray(dartDisclosures.reportDate, dates),
    ))
    .limit(60);
  const links: Array<{ title: string; date: string | null; url: string }> = [];
  const seen = new Set<string>([input.currentReceiptNo]);
  for (const ref of refs) {
    const core = ref.keyword.match(/(유상증자|전환사채|신주인수권|교환사채|증권신고서|철회|조정)/)?.[1] ?? ref.keyword.slice(0, 6);
    const candidates = rows.filter((row) => row.reportDate === ref.date && !seen.has(row.receiptNo));
    const picked = candidates.find((row) => core && row.title.includes(core)) ?? candidates[0];
    if (!picked) continue;
    seen.add(picked.receiptNo);
    links.push({
      title: `${ref.date} ${picked.title}`.trim(),
      date: ref.date,
      url: `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${picked.receiptNo}`,
    });
  }
  return links;
}

export async function refreshStoredDisclosureFromSource(
  id: number,
  options: {
    replace?: boolean;
    /**
     * 2026-12-07 7단계 — **쓰기 없는 드라이런(Shadow Diff)**.
     *
     * 같은 파서·보강 경로로 원문을 다시 읽어 `extracted`를 만들되, 원문 보관·추출값 저장·
     * 세력지도·정정연결·원장 반영·캐시 무효화를 모두 건너뛴다. 반환 행의 `extracted`가
     * "새 파서로 읽으면 이렇게 된다"는 값이다 — 재파싱 전에 영향 건수를 세는 데 쓴다.
     */
    dryRun?: boolean;
  } = {},
): Promise<typeof dartDisclosures.$inferSelect> {
  const rows = await db.select().from(dartDisclosures).where(eq(dartDisclosures.id, id)).limit(1);
  const row = rows[0];
  if (!row) throw new Error("보고서를 찾을 수 없습니다.");

  const stored = row.extracted as Partial<ExtractedDisclosure> | null;
  const document = await fetchReportDocument(row.receiptNo);
  // P1-1(2026-12-07): 재파싱에 쓴 원문도 같은 곳에 남긴다(같은 내용이면 쓰지 않는다).
  // 드라이런은 저장하지 않는다 — "읽어 보기"가 원문 보관소를 바꾸면 Shadow Diff가 아니다.
  if (!options.dryRun) {
    await storeRawDocument({
      receiptNo: row.receiptNo,
      source: document.documentSource,
      partial: document.partial,
      body: document.html ?? document.text,
    });
  }
  // 원문을 읽지 못한 공시(`[첨부정정]`·본문 없음)만 저장값을 그대로 이어 쓴다 — 그때는 원문에
  // 값이 없는 것이 정상이고, 지우면 직전 공시에서 상속한 좋은 값이 사라진다.
  const documentUnreadable = document.structured.attachmentOnly === true || document.text.trim().length < 400;
  /**
   * 2026-12-04 R2 — **교체(replace)는 진짜 교체다.**
   *
   * 종전에는 `{...stored}`로 시작해 `restoreMissingDocumentFields`가 "새 파싱이 비운 필드"를 옛 저장값으로
   * 되살렸다. 그래서 파서를 고쳐 다시 읽어도 틀린 옛 값이 그대로 남았다:
   *  · 상지건설 20260515002980 — 과거 변경내역 표에서 읽은 25곳(보증금액·약정금액 라벨 포함)이
   *    되살아나 `recipientDetails` 합계 1,648원이 계속 저장됐다.
   *  · 파인디앤씨 20260915900475 — 조정 공시 원문에 없는 다른 회차 사채 조건이 남았다.
   *  · 모바일어플라이언스 20261027900394 — 철회 공시에 2023년 BW 관련공시 링크가 남았다.
   *
   * 원문에서 다시 만드는 값은 저장값에서 **물려받지 않는다**. 예외는 원문 파생이 아닌 값뿐이고,
   * 그 목록은 `keyof ExtractedDisclosure` 전수 검사라 필드가 늘면 컴파일이 막는다.
   */
  const extracted: ExtractedDisclosure = options.replace && !documentUnreadable
    ? buildReplacedExtracted(stored)
    : mergeStoredExtracted(stored);
  applyStructuredFields(extracted, document.structured, document.documentSource);
  const corporateAction = extractCorporateAction({
    receiptNo: row.receiptNo,
    title: row.title,
    documentText: document.text,
    round: extracted.issueRound ?? null,
    shareCancellation: document.structured.shareCancellation ?? null,
  });
  if (corporateAction) extracted.corporateAction = corporateAction;
  if (options.replace) {
    // ZIP(ZIP XML) 결과가 핵심 값을 비우면 공개 뷰어 HTML로 한 번 더 읽는다.
    // 서버는 ZIP을 1순위로 쓰기 때문에, ZIP만으로는 조달금액·전환가·주식수가 빈 문서가 있다(2026-11-20).
    if (extracted.fundingAmount === null || (extracted.conversionPrice === null && /사채|전환|신주인수권|교환/.test(row.title))) {
      try {
        const viewerDocument = await fetchReportDocumentFromPublicViewer(row.receiptNo);
        applyStructuredFields(extracted, viewerDocument.structured, viewerDocument.documentSource);
        if (extracted.outstandingBonds.length === 0 && viewerDocument.structured.outstandingBonds.length > 0) {
          extracted.outstandingBonds = viewerDocument.structured.outstandingBonds;
        }
      } catch (error) {
        logEnrichmentFailure("refreshStoredDisclosureFromSource", error);
      }
    }
    // 파서가 이름을 못 만든 차입금 문서만 기존 표기를 살린다(제목 기반 표기는 다른 잡이 만든 값).
    if (!extracted.exactIssuanceName && stored?.exactIssuanceName && /차입/.test(row.title)) {
      extracted.exactIssuanceName = stored.exactIssuanceName;
    }
    // 차입금 서식은 자금용도가 금액 표가 아니라 문장이라, 새 파싱이 비면 기존 표를 유지한다.
    // (모든 서식에 적용하면 증권신고서·정기보고서의 틀린 단위 값을 되살린다 — HLB 2,571원.)
    if (extracted.useOfFundsItems.length === 0
      && /차입/.test(row.title)
      && Array.isArray(stored?.useOfFundsItems) && stored.useOfFundsItems.length > 0) {
      extracted.useOfFundsItems = stored.useOfFundsItems;
    }
    // 철회 사유까지 저장돼 있던 행은 철회로 본다(사유 없이 isWithdrawal만 true인 오탐은 버린다).
    if (!extracted.isWithdrawal && stored?.isWithdrawal && stored.withdrawalReason) {
      extracted.isWithdrawal = true;
      extracted.withdrawalReason = stored.withdrawalReason;
    }
    // 원문을 읽지 못한 재파싱에서만 옛 값을 되살린다(2026-12-03 R1).
    // 원문을 읽은 재파싱은 위에서 `buildReplacedExtracted`로 교체했으므로 되살릴 것이 없다.
    if (documentUnreadable) restoreMissingDocumentFields(extracted, stored, { restoreGuarded: true });
    // P1(2026-12-04): 대상자 표가 틀렸다고 판정된 문서는 옛 오염 목록을 되살리지 않는다.
    if (document.structured.recipientTableRejected) {
      extracted.subscribers = [];
      extracted.recipientDetails = [];
    }
  }
  // R3 — 채무증권(전환권 없음)에는 신주 상장일이 없다. 파서 가드가 놓친 경로(구조화 API·상속·복원)가
  // 남긴 값도 저장 직전에 `bondListingDate`로 옮긴다(한진·SK가스·KB금융 등 53건).
  if (extracted.newShareListingDate) {
    const hasConversionTerms = extracted.conversionPrice !== null || extracted.conversionPeriod !== null;
    const listing = resolveListingDates({
      title: row.title,
      newShareListingDate: extracted.newShareListingDate,
      bondListingDate: extracted.bondListingDate ?? null,
      hasConversionTerms,
    });
    if (listing.moved) {
      extracted.newShareListingDate = null;
      extracted.bondListingDate = listing.bondListingDate;
    }
  }
  // P2-5: 재파싱 경로도 교환대상 종목 현재가를 채운다.
  await enrichExchangeTargetPrice(extracted, row.title);
  // P2-4: 철회사유는 원문에서 1)2)3) 전문을 다시 읽는다(표 경로가 한 줄만 남기는 서식).
  if (/철회|취소/.test(row.title) || hasWithdrawalEvidence(extracted.withdrawalReason, true)) {
    const fullReason = withdrawalReasonFromText(document.text);
    if (fullReason) {
      extracted.withdrawalReason = fullReason;
      // 철회 공시인데 구조화 추출이 철회로 표시하지 못한 서식(라벨-본문 동일 줄)도 철회로 저장한다.
      extracted.isWithdrawal = true;
    }
  }
  // P2-10: 재파싱 경로도 발행결과의 기존주식수를 같은 사건 결정 공시 값으로 맞춘다.
  if (/발행\s*결과|증권\s*발행결과/.test(row.title)) {
    const inheritedExisting = await findPriorIssuanceExistingShares(row.corpCode ?? null, row.receiptNo);
    if (inheritedExisting !== null) extracted.existingShares = inheritedExisting;
  }
  // R3 — 증권신고서(채무증권)의 `발행가액`은 주당 단가가 아니다(권면 기준). 파서가 null로 정리한 값을
  // replace 복원이 옛 값으로 되살리는 경로를 저장 직전에 막는다
  // (한진 20260112000452·한양증권 20260915000218: `10,000원을 수량의 1단위로 기재`가 발행가로 남았다).
  if (/증권\s*신고서\s*\(\s*채무증권/.test(row.title)) extracted.issuePrice = null;
  // `[첨부정정]` 은 본문에 수치가 없다 — 직전 원공시·기재정정의 빈 값을 상속한다(수집과 같은 규칙).
  await inheritAttachmentCorrectionValues(extracted, {
    title: row.title,
    receiptNo: row.receiptNo,
  });
  if (isPriceAdjustmentTitle(row.title)) {
    extracted.conversionPriceHistory = await fetchPriceAdjustmentHistory(
      document.relatedDisclosures,
      document.structured.priceAdjustment,
      row.receiptNo,
    );
  }
  // 사채 미상환 표 보강은 사채 관련 문서에서만 한다. 유상증자 등 무관한 문서에서까지
  // DART 검색을 돌리면 행당 수 초가 소모되고, 1,460건 덮어쓰기 재파싱이 끝나지 않는다(2026-11-20).
  const bondRelatedStored = (Array.isArray(extracted.outstandingBonds) && extracted.outstandingBonds.length > 0)
    || extracted.conversionPrice !== null
    || Boolean(extracted.issueRound)
    || /사채|전환|신주인수권|교환|만기\s*전?\s*취득|만기전사채취득/.test(row.title);
  if (bondRelatedStored) {
    await enrichOutstandingBondTerms(
      extracted.outstandingBonds,
      document.relatedDisclosures,
      extracted,
      { title: row.title },
    );
  }
  const baseRelated = Array.isArray(extracted.relatedDisclosures) && extracted.relatedDisclosures.length > 0
    ? extracted.relatedDisclosures
    : document.relatedDisclosures;
  let corrHistoryStored: Array<{ title: string; date: string | null; url: string }> = [];
  if (/기재정정|정정/.test(row.title) || extracted.originalDisclosureDate) {
    try {
      corrHistoryStored = await fetchCorrectionHistory(
        storedReportInput(row),
        document.structured.correctionTargetTitle,
        extracted.originalDisclosureDate,
      );
    } catch (error) {
      logEnrichmentFailure("refreshStoredDisclosureFromSource", error);
    }
  }
  const mergedStoredRelated: Array<{ title: string; date: string | null; url: string }> = [];
  const seenStoredRcp = new Set<string>();
  for (const item of [...baseRelated, ...corrHistoryStored]) {
    const rcp = item.url.match(/rcpNo=(\d{14})/)?.[1];
    if (rcp && rcp === row.receiptNo) continue;
    if (rcp && !seenStoredRcp.has(rcp)) {
      seenStoredRcp.add(rcp);
      mergedStoredRelated.push(item);
    } else if (!rcp && !seenStoredRcp.has(item.url)) {
      seenStoredRcp.add(item.url);
      mergedStoredRelated.push(item);
    }
  }
  extracted.relatedDisclosures = mergedStoredRelated;
  // 원문이 날짜·제목으로만 적은 관련공시는 우리 DB 접수번호로 연결한다(링크 없는 서식).
  if (extracted.relatedDisclosures.length === 0) {
    try {
      const referenced = await resolveReferencedDisclosures({
        corpName: row.corpName,
        currentReceiptNo: row.receiptNo,
        documentText: document.text,
      });
      if (referenced.length > 0) extracted.relatedDisclosures = referenced;
    } catch (error) {
      logEnrichmentFailure("refreshStoredDisclosureFromSource", error);
    }
  }
  // 빈 객체(`{}`)는 "사채 공시"가 아니다 — 종전에는 빈 treasuryBondSale 객체가 참이라
  // 철회·유상증자 공시에도 회사의 과거 BW 라이프사이클 링크가 붙었다(모바일어플라이언스
  // 20261027900394: 철회 공시에 2023년 BW 관련공시 12건). 값이 있는 객체만 인정한다.
  const hasBondValues = (value: object | null | undefined): boolean => Boolean(value)
    && Object.entries(value as Record<string, unknown>).some(([key, entry]) => key !== "buyers" && key !== "sellers"
      && entry !== null && entry !== undefined && entry !== "" && !(Array.isArray(entry) && entry.length === 0));
  const isBondRelatedStored = hasBondValues(extracted.treasuryBondSale)
    || hasBondValues(extracted.treasuryBondAcquisition)
    || /사채|전환|취득|매도/.test(row.title)
    || /사채|전환|신주인수권|교환/.test(extracted.exactIssuanceName ?? "")
    || Boolean(extracted.conversionPrice !== null)
    || Boolean(extracted.issueRound);
  const hasIssuanceDecisionStored = extracted.relatedDisclosures.some((d) => /사채권?\s*발행결정/.test(d.title));
  if ((extracted.relatedDisclosures.length === 0 || !hasIssuanceDecisionStored) && isBondRelatedStored) {
    const bondRound = extracted.issueRound ?? extracted.treasuryBondSale?.issueRound ?? extracted.treasuryBondAcquisition?.issueRound;
    const bondDate = extracted.treasuryBondSale?.issueDate ?? extracted.treasuryBondAcquisition?.issueDate ?? extracted.originalDisclosureDate;
    try {
      const lifecycleLinks = await fetchBondLifecycleDisclosures({
        corpName: row.corpName,
        stockCode: row.stockCode,
        issueRound: bondRound,
        issueDate: bondDate,
        currentReceiptNo: row.receiptNo,
      });
      if (lifecycleLinks.length > 0) {
        await resolveOfficialDisclosureTitles(lifecycleLinks);
        const existingUrls = new Set(extracted.relatedDisclosures.map((d) => d.url));
        for (const link of lifecycleLinks) {
          if (!existingUrls.has(link.url)) {
            extracted.relatedDisclosures.push(link);
            existingUrls.add(link.url);
          }
        }
      }
    } catch (error) {
      logEnrichmentFailure("refreshStoredDisclosureFromSource", error);
    }
  }

  if (extracted.relatedDisclosures.length > 0) {
    await resolveOfficialDisclosureTitles(extracted.relatedDisclosures);
  }

  const disclosure: ProcessedDisclosure = {
    ...storedReportInput(row),
    marketCap: row.marketCap === null ? null : Number(row.marketCap),
    extracted,
    summary: row.summary,
    impactLevel: row.impactLevel ?? "pending",
    impactReasons: Array.isArray(row.impactReasons) ? row.impactReasons as string[] : [],
  };
  // 추출 유형을 DB 분류와 동기화한 뒤, 정합성 게이트 → 파생값 순서로 계산한다.
  // (종전에는 게이트 직후 희석률을 다시 계산해 게이트가 지운 값을 되살렸다.)
  extracted.category = row.category ?? extracted.category;
  applyAdjustmentNoticeToOutstanding(extracted, { title: row.title, reportDate: toReportDateText(row.reportDate) });
  // 원문 텍스트를 함께 넘긴다 — 넘기지 않으면 ⑨(잔액÷전환가≈전환가능주식수)처럼 "원문에 세 수치가
  // 그대로 적혔는지"를 확인하는 규칙이 확인 불가로 판정돼 severity가 info→hold로 승격되고,
  // 원문 표 자체의 오류가 "검증 보류"로 표시된다(2026-12-03 엘앤에프 20261202000450).
  // 신주 수는 원문에 있는데 발행주식총수(분모)가 없는 문서 — 교체 재파싱이 시장에서 채운 분모까지
  // 지우면 희석률이 사라진다(파인디앤씨 20260915900475 조정 공시). 수집과 같은 기준(상장주식수)으로
  // 한 번만 채운다. 원문이 총수를 적은 문서는 위 구조화 값이 우선이라 이 경로를 타지 않는다.
  if (extracted.existingShares === null && typeof extracted.newShares === "number" && extracted.newShares > 0 && row.stockCode) {
    // 2026-12-08 ④: **이미 시장값으로 채운 분모는 다시 조회하지 않는다.** 종전에는 재파싱마다
    // 현재 상장주식수를 새로 읽어, 시간이 지나 주식수가 늘면 같은 공시의 희석률이 재파싱할 때마다
    // 바뀌었다(멱등성 위반·드리프트). 저장값의 출처가 `market`이면 그 값을 그대로 쓴다.
    const previous = row.extracted && typeof row.extracted === "object"
      ? row.extracted as ExtractedDisclosure
      : null;
    const previousShares = previous?.existingShares;
    if (previous && typeof previousShares === "number" && previousShares > 0 && fieldSourceOf(previous, "existingShares") === "market") {
      extracted.existingShares = previousShares;
      tagFieldSource(extracted, "existingShares", "market");
    } else {
      try {
        const market = await fetchMarketInfo(row.stockCode);
        // 계열 I: 재파싱 경로도 역산 상장주식수는 분모로 저장하지 않는다.
        if (market.listedSharesSource === "exact" && typeof market.listedShares === "number" && market.listedShares > 0) {
          extracted.existingShares = market.listedShares;
          tagFieldSource(extracted, "existingShares", "market");
        }
      } catch (error) {
        logEnrichmentFailure("refreshStoredDisclosureFromSource", error);
      }
    }
  }
  normalizeConversionExerciseShares(extracted);
  // 2026-12-07 P0-4 — 재파싱도 수집과 같은 정규화 → 파생 → 게이트 단일 지점을 쓴다.
  finalizeExtracted(extracted, {
    title: row.title,
    category: extracted.category,
    documentText: document.text,
    market: {
      marketCap: row.marketCap === null ? null : Number(row.marketCap),
      price: extracted.currentPrice,
    },
  });
  // 계열 C: 재파싱으로 확정된 정본 issuePrice와 저장 요약 발행가액이 어긋나면
  // 숫자 토큰 하나만 교정한다. persistExtracted 범용 계약은 바꾸지 않고
  // 이 재파싱 경로에서만, 교정 결과가 다를 때 summary 열을 갱신한다.
  const correctedSummary = reconcileSummaryIssuePrice(row.summary ?? "", extracted.issuePrice);
  disclosure.summary = correctedSummary;
  if (options.dryRun) {
    // 드라이런은 추출값·요약 교정 diff만 필요하다 — 저장·렌더·영향도 재판정은 하지 않는다.
    return { ...row, extracted, summary: correctedSummary } as typeof dartDisclosures.$inferSelect;
  }
  const messageHtml = await renderDisclosureWithLedger(disclosure);
  // 영향도도 함께 다시 판정한다 — 판정 규칙(색·배지)이 바뀌어도 재파싱이 저장값을 그대로 두면
  // 화면은 옛 판정을 계속 보여 준다(D2 철회·D5 사후 확인·D10 차입금 교정).
  const impact = assessImpact({
    title: row.title,
    category: extracted.category,
    marketCap: row.marketCap === null ? null : Number(row.marketCap),
    extracted,
  }, (await settings()).impactPolicy);
  // 2026-12-07 5단계: 추출값 쓰기는 `persistExtracted` 하나로. 재파싱은 원문 문맥 안에서 이미
  // `finalizeExtracted`를 마쳤으므로 게이트를 다시 돌리지 않는다(문맥이 사라진 재게이트가 사유를 바꾼다).
  const persisted = await persistExtracted(row, extracted, {
    source: "refresh_from_source",
    applyGuards: false,
    messageHtml,
    rerenderBody: false,
    syncPowerMap: false,
    applyLedger: false,
  });
  if (!persisted.updated) throw new Error("재파싱 중 공시 추출값을 저장하지 못했습니다.");
  // 2026-12-08 ①: 원문 재파싱은 **격리도 다시 판정**한다. 파서를 고쳐 다시 읽었는데 `quarantined`가
  // 그대로면 그 공시는 영원히 발송되지 않는다(수집 재처리만 해제하던 비대칭). 반대로 재파싱 값이
  // 새 핵심 결함을 만들었으면 격리한다 — `sending`·`sent`는 터지지 않는다.
  const reverifiedReasons = quarantineReasons(extracted.gateIssues);
  // V-04(a): 관리자가 해제한 사유만 남았으면 재파싱 뒤에도 격리하지 않는다(해제→재격리 루프 차단).
  const reverifiedReleased = releasedHoldsCover(row.releasedHolds ?? null, reverifiedReasons);
  if (row.status === "quarantined") {
    if (reverifiedReasons.length === 0 || reverifiedReleased) {
      await db.update(dartDisclosures).set({ status: "queued" })
        .where(and(eq(dartDisclosures.id, id), eq(dartDisclosures.status, "quarantined")));
      logger.info({ id, receiptNo: row.receiptNo }, "Quarantine released after source reparse reverification");
    }
  } else if (reverifiedReasons.length > 0 && !reverifiedReleased) {
    const quarantined = await markDisclosureQuarantined(id);
    if (!quarantined) {
      // CP-03(2026-12-09): 이미 보낸(`sent`)·보내는 중(`sending`)·일부 실패(`partial_failed`) 행은
      // 상태를 덮지 않는다(보낸 사실을 사유로 바꾸면 이력이 사라진다). 대신 **새 보류 사유가 생긴
      // 사실**을 이벤트로 남긴다 — 종전에는 이 경우 아무 흔적도 없어 화면에서 볼 수 없었다.
      await recordEvent({
        receiptNo: row.receiptNo,
        sourceIdentifiers: sourceIdentifiersFromReport(storedReportInput(row)),
        corpName: row.corpName,
        title: row.title,
        status: "skipped",
        eventType: "post_send_gate_hold",
        reason: `재파싱에서 새 검증 보류 사유가 생겼지만 이미 ${row.status}인 공시입니다 — ${reverifiedReasons.map((issue) => issue.code).join(", ")}`,
      }).catch((error: unknown) => logger.warn({ err: error, id }, "post-send gate hold event failed"));
    }
  }
  const updated = await db.update(dartDisclosures).set({
    relatedLinks: extracted.relatedDisclosures,
    impactLevel: impact.level,
    impactReasons: impact.reasons,
    ...(correctedSummary !== (row.summary ?? "") ? { summary: correctedSummary } : {}),
  }).where(eq(dartDisclosures.id, id)).returning();
  // 원문 재수집으로 추출값이 바뀌었으면 세력지도·자본 원장도 그 접수번호 기준으로 다시 만든다.
  if (updated[0]) void syncPowerMapEdgesForDisclosure(updated[0].id);
  // 2026-12-02 D7: 재파싱(원문 재수집)도 수집과 같은 후속 처리를 한다. 종전에는 이 경로가
  // 정정 연혁 연결(`linkCorrectionOrigin`)을 빠뜨려, 파싱 로직을 고쳐 다시 읽어도 정정 관계와
  // 그로 인해 풀려야 할 보류가 옛 상태로 남았다.
  if (process.env.NODE_ENV !== "test" && updated[0]) {
    try {
      await linkCorrectionOrigin(pool, {
        id: updated[0].id,
        receiptNo: updated[0].receiptNo,
        corpCode: updated[0].corpCode ?? null,
        title: updated[0].title,
        reportDate: updated[0].reportDate,
        extracted: extracted as unknown as Record<string, unknown>,
      });
    } catch (error) {
      logger.warn({ err: error, receiptNo: updated[0].receiptNo }, "Correction link skipped (refresh)");
    }
  }
  // 공개 상세는 60초 메모이즈 캐시를 쓴다 — 재파싱 결과가 즉시 보이도록 비운다.
  invalidateResponseCache();
  if (process.env.NODE_ENV !== "test" && updated[0]) {
    await applyCapitalLedgerForDisclosure(pool, {
      corpCode: updated[0].corpCode,
      corpName: row.corpName,
      stockCode: updated[0].stockCode,
    }, "refresh_from_source");
  }
  return updated[0] ?? row;
}

const issuanceResultRepairFields = [
  { key: "plannedAmount", label: "발행예정금액" },
  { key: "issuedAmount", label: "실제발행금액" },
  { key: "plannedShares", label: "발행예정주식수" },
  { key: "issuedShares", label: "실제발행주식수" },
  { key: "resultDate", label: "결과일" },
  { key: "status", label: "결과 상태" },
] as const;

type IssuanceResultRepairOutcome = "repaired" | "excluded" | "failed";

export type IssuanceResultRepairItem = {
  id: number;
  receiptNo: string;
  corpName: string;
  title: string;
  outcome: IssuanceResultRepairOutcome;
  reason: string;
  updatedFields: string[];
};

export type IssuanceResultRepairProgress = {
  running: boolean;
  scanned: number;
  candidates: number;
  repaired: number;
  excluded: number;
  failed: number;
  currentReceiptNo: string | null;
  startedAt: string | null;
  updatedAt: string;
  message: string;
  results: IssuanceResultRepairItem[];
  resultsTruncated: boolean;
};

const MAX_ISSUANCE_RESULT_REPAIR_RESULTS = 200;

let issuanceResultRepairProgress: IssuanceResultRepairProgress = {
  running: false,
  scanned: 0,
  candidates: 0,
  repaired: 0,
  excluded: 0,
  failed: 0,
  currentReceiptNo: null,
  startedAt: null,
  updatedAt: new Date().toISOString(),
  message: "아직 원문 보정을 실행하지 않았습니다.",
  results: [],
  resultsTruncated: false,
};

function missingIssuanceResultValue(value: unknown): boolean {
  return value === null || value === undefined || (typeof value === "string" && value.trim() === "");
}

export function mergeMissingIssuanceResultFields(
  extracted: ExtractedDisclosure,
  source: FetchedReportDocument["structured"]["issuanceResult"],
): string[] {
  const storedValues = extracted.issuanceResult as unknown as Record<string, unknown>;
  const sourceValues = source as unknown as Record<string, unknown>;
  const updatedFields: string[] = [];
  for (const field of issuanceResultRepairFields) {
    const sourceValue = sourceValues[field.key];
    if (
      missingIssuanceResultValue(storedValues[field.key])
      && !missingIssuanceResultValue(sourceValue)
    ) {
      storedValues[field.key] = sourceValue;
      updatedFields.push(field.label);
    }
  }
  return updatedFields;
}

type CorrectionRepairField = {
  path: string;
  label: string;
  valueKind: "date" | "number" | "text" | "json";
  readSource: (source: FetchedReportDocument["structured"]) => unknown;
};

const correctionRepairFields: CorrectionRepairField[] = [
  { path: "fundingAmount", label: "자금조달 금액", valueKind: "number", readSource: (source) => source.fundingAmount },
  { path: "issuePrice", label: "발행가액", valueKind: "number", readSource: (source) => source.issuePrice },
  {
    path: "conversionPrice",
    label: "전환가액",
    valueKind: "number",
    readSource: (source) => source.conversionExercise.price ?? source.priceAdjustment.after,
  },
  { path: "lowestAdjustmentPrice", label: "최저 조정가액", valueKind: "number", readSource: (source) => source.lowestAdjustmentPrice },
  { path: "paymentDate", label: "납입일", valueKind: "date", readSource: (source) => source.paymentDate },
  {
    path: "newShares",
    label: "신주 발행주식수",
    valueKind: "number",
    readSource: (source) => source.priceAdjustment.convertibleShares ?? source.newShares,
  },
  { path: "existingShares", label: "기존 발행주식수", valueKind: "number", readSource: (source) => source.existingShares },
  {
    path: "conversionPriceHistory",
    label: "전환가액 변경 이력",
    valueKind: "json",
    readSource: (source) => {
      const prices = [source.priceAdjustment.before, source.priceAdjustment.after]
        .filter((value): value is number => value !== null);
      return prices.length > 0 ? [...new Set(prices)] : null;
    },
  },
  { path: "conversionExercise.amount", label: "전환청구 금액", valueKind: "number", readSource: (source) => source.conversionExercise.amount },
  { path: "conversionExercise.price", label: "전환청구 전환가액", valueKind: "number", readSource: (source) => source.conversionExercise.price },
  { path: "conversionExercise.shares", label: "전환청구 발행주식수", valueKind: "number", readSource: (source) => source.conversionExercise.shares },
  { path: "conversionExercise.totalShares", label: "전환청구 후 총 발행주식수", valueKind: "number", readSource: (source) => source.conversionExercise.totalShares },
  { path: "conversionExercise.exerciseDate", label: "전환청구일", valueKind: "date", readSource: (source) => source.conversionExercise.exerciseDate },
  { path: "issuanceResult.plannedAmount", label: "발행예정금액", valueKind: "number", readSource: (source) => source.issuanceResult.plannedAmount },
  { path: "issuanceResult.issuedAmount", label: "실제발행금액", valueKind: "number", readSource: (source) => source.issuanceResult.issuedAmount },
  { path: "issuanceResult.paidAmount", label: "납입금액", valueKind: "number", readSource: (source) => source.issuanceResult.paidAmount },
  { path: "issuanceResult.plannedShares", label: "발행예정주식수", valueKind: "number", readSource: (source) => source.issuanceResult.plannedShares },
  { path: "issuanceResult.issuedShares", label: "실제발행주식수", valueKind: "number", readSource: (source) => source.issuanceResult.issuedShares },
  { path: "issuanceResult.subscriptionShares", label: "청약주식수", valueKind: "number", readSource: (source) => source.issuanceResult.subscriptionShares },
  { path: "issuanceResult.subscriptionRate", label: "청약률", valueKind: "number", readSource: (source) => source.issuanceResult.subscriptionRate },
  { path: "issuanceResult.subscriptionAmount", label: "청약금액", valueKind: "number", readSource: (source) => source.issuanceResult.subscriptionAmount },
  { path: "issuanceResult.resultDate", label: "발행결과일", valueKind: "date", readSource: (source) => source.issuanceResult.resultDate },
  { path: "issuanceResult.status", label: "발행결과 상태", valueKind: "text", readSource: (source) => source.issuanceResult.status },
  { path: "issuanceResult.unissuedTreatment", label: "미달·실권주 처리", valueKind: "text", readSource: (source) => source.issuanceResult.unissuedTreatment },
  {
    path: "outstandingBonds",
    label: "미상환 사채 정형값",
    valueKind: "json",
    readSource: (source) => source.outstandingBonds.length > 0 ? source.outstandingBonds : null,
  },
];

type CorrectionRepairItemValue = {
  field: string;
  before: unknown;
  after: unknown;
  setBefore: (value: unknown) => void;
  setAfter: (value: unknown) => void;
};

function correctionRepairItemValues(value: unknown): CorrectionRepairItemValue[] {
  if (!Array.isArray(value)) return [];
  return value.flatMap((item, index): CorrectionRepairItemValue[] => {
    if (typeof item === "string") {
      const match = item.match(/^\s*(.+?)\s*:\s*(.*?)\s*→\s*(.*?)\s*$/);
      if (!match) return [];
      const setPairValue = (side: "before" | "after", next: unknown) => {
        const current = value[index];
        if (typeof current !== "string") return;
        const currentMatch = current.match(/^\s*(.+?)\s*:\s*(.*?)\s*→\s*(.*?)\s*$/);
        if (!currentMatch) return;
        value[index] = `${currentMatch[1]}: ${side === "before" ? String(next) : currentMatch[2]} → ${side === "after" ? String(next) : currentMatch[3]}`;
      };
      return [{
        field: match[1].trim(),
        before: match[2],
        after: match[3],
        setBefore: (next) => setPairValue("before", next),
        setAfter: (next) => setPairValue("after", next),
      }];
    }
    if (!item || typeof item !== "object" || Array.isArray(item)) return [];
    const record = item as Record<string, unknown>;
    const fieldValue = record.field ?? record.item ?? record.name ?? record.label ?? record.항목;
    if (typeof fieldValue !== "string") return [];
    const beforeKey = ["before", "previous", "oldValue", "변경전"].find((key) => key in record);
    const afterKey = ["after", "current", "newValue", "변경후"].find((key) => key in record) ?? "after";
    return [{
      field: fieldValue.trim(),
      before: beforeKey ? record[beforeKey] : undefined,
      after: record[afterKey],
      setBefore: (next) => {
        record[beforeKey ?? "before"] = next;
      },
      setAfter: (next) => {
        record[afterKey] = next;
      },
    }];
  });
}

function correctionRepairItemPath(field: string): string | null {
  const normalized = field.normalize("NFKC")
    .replace(/^\s*\d+\s*[.)]?\s*/, "")
    .replace(/\s+/g, "")
    .replace(/[()（）]/g, "");
  if (/최저.*(?:전환|행사|교환)?조정가액/.test(normalized)) return "lowestAdjustmentPrice";
  if (/^(?:납입일|실제납입일|납입예정일)$/.test(normalized)) return "paymentDate";
  if (/^(?:발행예정금액|예정발행금액)$/.test(normalized)) return "issuanceResult.plannedAmount";
  if (/^(?:실제발행금액|발행금액)$/.test(normalized)) return "issuanceResult.issuedAmount";
  if (/^납입금액$/.test(normalized)) return "issuanceResult.paidAmount";
  if (/^청약금액$/.test(normalized)) return "issuanceResult.subscriptionAmount";
  if (/^(?:발행예정주식수|예정발행주식수)$/.test(normalized)) return "issuanceResult.plannedShares";
  if (/^(?:실제발행주식수|발행주식수)$/.test(normalized)) return "issuanceResult.issuedShares";
  if (/^(?:청약주식수|청약주식수누계)$/.test(normalized)) return "issuanceResult.subscriptionShares";
  if (/^청약률$/.test(normalized)) return "issuanceResult.subscriptionRate";
  if (/^(?:결과일|청약일자)$/.test(normalized)) return "issuanceResult.resultDate";
  if (/^증자전발행주식총수$/.test(normalized)) return "existingShares";
  if (/^(?:신주(?:의)?발행가액|발행가액|신주가액)$/.test(normalized)) return "issuePrice";
  if (/^(?:전환가액|행사가액|교환가액)$/.test(normalized)) return "conversionPrice";
  if (/^(?:신주의종류와수|신주발행주식수|신주수)$/.test(normalized)) return "newShares";
  if (/^(?:자금조달금액|조달금액|모집금액)$/.test(normalized)) return "fundingAmount";
  return null;
}

function correctionRepairComparable(value: unknown, kind: CorrectionRepairField["valueKind"]): string | null {
  if (value === null || value === undefined || value === "") return null;
  if (kind === "date" && typeof value === "string") {
    const match = value.trim().match(/^(20\d{2})\D*(\d{1,2})\D*(\d{1,2})\D*$/);
    if (match) {
      const year = Number(match[1]);
      const month = Number(match[2]);
      const day = Number(match[3]);
      const date = new Date(Date.UTC(year, month - 1, day));
      if (
        date.getUTCFullYear() === year
        && date.getUTCMonth() === month - 1
        && date.getUTCDate() === day
      ) return `${year}-${String(month).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
    }
  }
  if (kind === "number") {
    const parsed = typeof value === "number"
      ? value
      : typeof value === "string" && /^[-+]?\s*[\d,]+(?:\.\d+)?\s*(?:원|주|%)?$/.test(value.trim())
        ? strictNumericCell(value) ?? Number.NaN
        : Number.NaN;
    return Number.isFinite(parsed) ? String(parsed) : String(value).normalize("NFKC").replace(/\s+/g, "").trim();
  }
  if (kind === "json") {
    try {
      return JSON.stringify(value);
    } catch {
      return String(value);
    }
  }
  return String(value).normalize("NFKC").replace(/\s+/g, " ").trim();
}

function readCorrectionRepairPath(value: Record<string, unknown>, path: string): unknown {
  return path.split(".").reduce<unknown>((current, key) => (
    current && typeof current === "object" && !Array.isArray(current)
      ? (current as Record<string, unknown>)[key]
      : undefined
  ), value);
}

function writeCorrectionRepairPath(value: Record<string, unknown>, path: string, next: unknown): void {
  const parts = path.split(".");
  let target = value;
  for (const part of parts.slice(0, -1)) {
    const child = target[part];
    target[part] = child && typeof child === "object" && !Array.isArray(child)
      ? { ...(child as Record<string, unknown>) }
      : {};
    target = target[part] as Record<string, unknown>;
  }
  target[parts.at(-1)!] = next;
}

export function repairCorrectionValuesFromStructured(
  storedValue: unknown,
  source: FetchedReportDocument["structured"],
): { extracted: Record<string, unknown>; updatedFields: string[]; comparableFields: number } {
  const extracted: Record<string, unknown> = storedValue && typeof storedValue === "object" && !Array.isArray(storedValue)
    ? { ...(storedValue as Record<string, unknown>) }
    : {};
  const updatedFields: string[] = [];
  let comparableFields = 0;

  for (const field of correctionRepairFields) {
    const sourceValue = field.readSource(source);
    if (sourceValue === null || sourceValue === undefined || sourceValue === "") continue;
    comparableFields += 1;
    const previousValue = readCorrectionRepairPath(extracted, field.path);
    // 2026-11-29 감사: 배열 정형값을 통째로 갈아끼우면 원문에서 더 적게 읽힌 경우 **저장 행이 사라진다.**
    //  - 전환가액 변경 이력: 기존 이력을 버리지 않고 합칩니다(오래된 차수가 사라지면 원장 이력이 끊김).
    //  - 그 밖의 배열: 새 배열이 더 짧으면 원문 파싱이 덜 된 것으로 보고 저장값을 유지합니다.
    if (field.valueKind === "json" && Array.isArray(previousValue) && Array.isArray(sourceValue)) {
      if (field.path === "conversionPriceHistory") {
        // 2026-12-06: 이력은 **시간순**이다. 숫자 크기로 정렬하면 하향 조정이 상향처럼 뒤집혀
        // (1,000 → 900 이 `900 → 1,000`) 발송문에 사실과 다른 흐름이 찍힌다. 기존 순서를 지키고
        // 원문이 더 많은 이력을 가지고 있으면 그 순서를 쓴다.
        const previousPrices = previousValue.filter((value) => typeof value === "number" || typeof value === "string");
        const sourcePrices = sourceValue.filter((value) => typeof value === "number" || typeof value === "string");
        const sourceCoversPrevious = sourcePrices.length >= previousPrices.length
          && previousPrices.every((value) => sourcePrices.includes(value));
        const merged = sourceCoversPrevious
          ? [...new Set(sourcePrices)]
          : [...new Set([...previousPrices, ...sourcePrices])];
        if (merged.length > previousValue.length) {
          writeCorrectionRepairPath(extracted, field.path, merged);
          updatedFields.push(field.label);
        }
        continue;
      }
      if (sourceValue.length < previousValue.length) continue;
    }
    if (
      correctionRepairComparable(previousValue, field.valueKind)
      === correctionRepairComparable(sourceValue, field.valueKind)
    ) continue;
    writeCorrectionRepairPath(extracted, field.path, sourceValue);
    updatedFields.push(field.label);
  }

  const correctionItems = Array.isArray(extracted.correctionItems)
    ? extracted.correctionItems.map((item) => item && typeof item === "object" ? { ...(item as Record<string, unknown>) } : item)
    : null;
  if (correctionItems) extracted.correctionItems = correctionItems;
  const itemValues = correctionRepairItemValues(correctionItems ?? []);
  for (const item of itemValues) {
    const path = correctionRepairItemPath(item.field);
    const field = path ? correctionRepairFields.find((candidate) => candidate.path === path) : undefined;
    if (!field) continue;
    const sourceValue = field.readSource(source);
    if (sourceValue === null || sourceValue === undefined || sourceValue === "") continue;
    comparableFields += 1;
    if (
      correctionRepairComparable(item.after, field.valueKind)
      === correctionRepairComparable(sourceValue, field.valueKind)
    ) continue;
    item.setAfter(sourceValue);
    updatedFields.push(`정정 항목 · ${item.field}`);
  }

  const normalizeItemField = (value: string) => value.normalize("NFKC")
    .replace(/^\s*\d+\s*[.)]?\s*/, "")
    .replace(/\s+/g, "")
    .replace(/[()（）]/g, "");
  for (const sourceItem of source.correctionTableItems) {
    for (const item of itemValues) {
      const sourcePath = correctionRepairItemPath(sourceItem.field);
      const itemPath = correctionRepairItemPath(item.field);
      if (
        normalizeItemField(sourceItem.field) !== normalizeItemField(item.field)
        && (!sourcePath || sourcePath !== itemPath)
      ) continue;
      if (
        correctionRepairComparable(item.before, "text")
        !== correctionRepairComparable(sourceItem.before, "text")
      ) {
        item.setBefore(sourceItem.before);
        updatedFields.push(`정정 전 · ${item.field}`);
      }
      if (
        correctionRepairComparable(item.after, "text")
        !== correctionRepairComparable(sourceItem.after, "text")
      ) {
        item.setAfter(sourceItem.after);
        updatedFields.push(`정정 후 · ${item.field}`);
      }
    }
  }

  return { extracted, updatedFields: [...new Set(updatedFields)], comparableFields };
}

type CorrectionRepairOutcome = "repaired" | "excluded" | "failed";

export type CorrectionRepairItem = {
  id: number;
  receiptNo: string;
  corpName: string;
  title: string;
  outcome: CorrectionRepairOutcome;
  reason: string;
  updatedFields: string[];
};

export type CorrectionRepairProgress = {
  running: boolean;
  scanned: number;
  candidates: number;
  repaired: number;
  excluded: number;
  failed: number;
  mismatchedFieldsBefore: number;
  mismatchedFieldsAfter: number;
  currentReceiptNo: string | null;
  startedAt: string | null;
  updatedAt: string;
  message: string;
  results: CorrectionRepairItem[];
  resultsTruncated: boolean;
};

const MAX_CORRECTION_REPAIR_RESULTS = 200;

let correctionRepairProgress: CorrectionRepairProgress = {
  running: false,
  scanned: 0,
  candidates: 0,
  repaired: 0,
  excluded: 0,
  failed: 0,
  mismatchedFieldsBefore: 0,
  mismatchedFieldsAfter: 0,
  currentReceiptNo: null,
  startedAt: null,
  updatedAt: new Date().toISOString(),
  message: "아직 정정 공시 원문 점검을 실행하지 않았습니다.",
  results: [],
  resultsTruncated: false,
};

function updateCorrectionRepairProgress(changes: Partial<CorrectionRepairProgress>): void {
  correctionRepairProgress = {
    ...correctionRepairProgress,
    ...changes,
    updatedAt: new Date().toISOString(),
  };
}

function recordCorrectionRepairItem(item: CorrectionRepairItem): void {
  const resultCount = correctionRepairProgress.results.length + 1;
  updateCorrectionRepairProgress({
    repaired: correctionRepairProgress.repaired + (item.outcome === "repaired" ? 1 : 0),
    excluded: correctionRepairProgress.excluded + (item.outcome === "excluded" ? 1 : 0),
    failed: correctionRepairProgress.failed + (item.outcome === "failed" ? 1 : 0),
    results: [...correctionRepairProgress.results, item].slice(-MAX_CORRECTION_REPAIR_RESULTS),
    resultsTruncated: correctionRepairProgress.resultsTruncated || resultCount > MAX_CORRECTION_REPAIR_RESULTS,
  });
}

function safeCorrectionRepairError(error: unknown): string {
  const message = error instanceof Error ? error.message : "DART 원문을 읽지 못했습니다.";
  return message
    .replace(/https?:\/\/\S+/gi, "[원문 주소]")
    .replace(/\b(key|token|secret|password|crtfc_key)=?[^\s&]*/gi, "$1=[가림]")
    .slice(0, 300);
}

function correctionRepairIsTestDisclosure(row: typeof dartDisclosures.$inferSelect): boolean {
  // D-050-6: 문자열 규칙 없이 is_fixture 플래그만 쓴다.
  return row.isFixture === true;
}

const REPAIR_SCAN_BUDGET = 2_000;
const REPAIR_TIME_BUDGET_MS = 1_800_000;
let correctionRepairCursor = 0;
let issuanceResultRepairCursor = 0;

async function runCorrectionRepair(): Promise<void> {
  // D-049-3: 실행당 스캔 2,000행 또는 1,800초 예산. 커서를 남겨 다음 시작이 이어서 돈다.
  let lastId = correctionRepairCursor;
  const startedAt = Date.now();
  let scannedThisRun = 0;
  let budgetExhausted = false;
  try {
    while (true) {
      if (scannedThisRun >= REPAIR_SCAN_BUDGET || Date.now() - startedAt >= REPAIR_TIME_BUDGET_MS) {
        budgetExhausted = true;
        break;
      }
      const rows = await db.select().from(dartDisclosures)
        .where(and(
          gt(dartDisclosures.id, lastId),
          ilike(dartDisclosures.title, "%정정%"),
          not(testDisclosureFilter())!,
        ))
        .orderBy(asc(dartDisclosures.id))
        .limit(100);
      if (rows.length === 0) break;

      for (const row of rows) {
        lastId = row.id;
        if (correctionRepairIsTestDisclosure(row)) continue;
        scannedThisRun += 1;
        updateCorrectionRepairProgress({ scanned: correctionRepairProgress.scanned + 1 });
        updateCorrectionRepairProgress({
          currentReceiptNo: row.receiptNo,
          message: `${row.corpName} 정정 공시의 DART 원문을 확인하고 있습니다.`,
        });
        let mismatchCount = 0;
        try {
          const document = await fetchReportDocument(row.receiptNo);
          const repaired = repairCorrectionValuesFromStructured(row.extracted, document.structured);
          mismatchCount = repaired.updatedFields.length;
          if (mismatchCount === 0) {
            recordCorrectionRepairItem({
              id: row.id,
              receiptNo: row.receiptNo,
              corpName: row.corpName,
              title: row.title,
              outcome: "excluded",
              reason: repaired.comparableFields === 0
                ? "날짜·금액·주식수·가격 정형값을 DART 원문에서 찾지 못했습니다."
                : "DART 정형값과 저장값이 일치해 변경하지 않았습니다.",
              updatedFields: [],
            });
            continue;
          }

          updateCorrectionRepairProgress({
            candidates: correctionRepairProgress.candidates + 1,
            mismatchedFieldsBefore: correctionRepairProgress.mismatchedFieldsBefore + mismatchCount,
          });
          const normalized = normalizedRepairExtracted({ ...row, extracted: repaired.extracted });
          try {
            // P1-1: 저장 게이트 → 본문 재렌더 → 저장 → 세력지도·원장을 한 함수로 고정한다.
            const persisted = await persistExtracted(row, repaired.extracted as unknown as ExtractedDisclosure, {
              source: "correction_repair",
              renderExtracted: normalized,
              expectedExtracted: row.extracted,
            });
            if (!persisted.updated) {
              throw new Error("작업 중 공시 추출값이 바뀌어 덮어쓰지 않았습니다. 다시 점검해 주세요.");
            }
          } catch (error) {
            updateCorrectionRepairProgress({
              mismatchedFieldsAfter: correctionRepairProgress.mismatchedFieldsAfter + mismatchCount,
            });
            throw error;
          }
          recordCorrectionRepairItem({
            id: row.id,
            receiptNo: row.receiptNo,
            corpName: row.corpName,
            title: row.title,
            outcome: "repaired",
            reason: `${mismatchCount}개 필드를 DART 정형값으로 보정했습니다.`,
            updatedFields: repaired.updatedFields,
          });
        } catch (error) {
          const reason = safeCorrectionRepairError(error);
          logger.warn({ err: error, receiptNo: row.receiptNo }, "Historical correction disclosure repair failed");
          recordCorrectionRepairItem({
            id: row.id,
            receiptNo: row.receiptNo,
            corpName: row.corpName,
            title: row.title,
            outcome: "failed",
            reason,
            updatedFields: [],
          });
        } finally {
          updateCorrectionRepairProgress({ currentReceiptNo: null });
        }
      }
    }
    correctionRepairCursor = budgetExhausted ? lastId : 0;
    updateCorrectionRepairProgress({
      running: false,
      currentReceiptNo: null,
      message: budgetExhausted
        ? `정정 원문 점검 예산 소진(스캔 ${scannedThisRun}행): 다음 시작이 이어서 실행합니다. 보정 ${correctionRepairProgress.repaired}건, 제외 ${correctionRepairProgress.excluded}건, 실패 ${correctionRepairProgress.failed}건.`
        : `정정 원문 점검 완료: 보정 ${correctionRepairProgress.repaired}건, 제외 ${correctionRepairProgress.excluded}건, 실패 ${correctionRepairProgress.failed}건.`,
    });
  } catch (error) {
    logger.error({ err: error }, "Historical correction disclosure repair stopped");
    updateCorrectionRepairProgress({
      running: false,
      currentReceiptNo: null,
      message: `작업을 중단했습니다: ${safeCorrectionRepairError(error)}`,
    });
  }
}

export function getCorrectionRepairStatus(): CorrectionRepairProgress {
  return {
    ...correctionRepairProgress,
    results: correctionRepairProgress.results.map((item) => ({
      ...item,
      updatedFields: [...item.updatedFields],
    })),
  };
}

export function startCorrectionRepair(): CorrectionRepairProgress {
  // D-134: 발행결과 보정과 동시 실행 금지 — 다른 쪽이 돌면 시작을 거부한다.
  const decision = repairStartDecision("correction", {
    correction: correctionRepairProgress.running,
    issuance: issuanceResultRepairProgress.running,
  });
  if (decision === "blocked-by-other") {
    updateCorrectionRepairProgress({
      message: "발행결과 보정이 실행 중이라 정정 보정을 시작하지 않았습니다. 끝난 뒤 다시 시작해 주세요.",
    });
    return getCorrectionRepairStatus();
  }
  if (decision === "start") {
    updateCorrectionRepairProgress({
      running: true,
      scanned: 0,
      candidates: 0,
      repaired: 0,
      excluded: 0,
      failed: 0,
      mismatchedFieldsBefore: 0,
      mismatchedFieldsAfter: 0,
      currentReceiptNo: null,
      startedAt: new Date().toISOString(),
      message: "기존 정정 공시의 날짜·금액·주식수·가격을 확인하고 있습니다.",
      results: [],
      resultsTruncated: false,
    });
    void runCorrectionRepair();
  }
  return getCorrectionRepairStatus();
}

function missingCoreIssuanceResultFields(extracted: unknown): boolean {
  if (!extracted || typeof extracted !== "object" || Array.isArray(extracted)) return true;
  const issuanceResult = (extracted as Record<string, unknown>).issuanceResult;
  if (!issuanceResult || typeof issuanceResult !== "object" || Array.isArray(issuanceResult)) return true;
  return issuanceResultRepairFields.some(({ key }) => (
    missingIssuanceResultValue((issuanceResult as Record<string, unknown>)[key])
  ));
}

function updateIssuanceResultRepairProgress(
  changes: Partial<IssuanceResultRepairProgress>,
): void {
  issuanceResultRepairProgress = {
    ...issuanceResultRepairProgress,
    ...changes,
    updatedAt: new Date().toISOString(),
  };
}

function recordIssuanceResultRepairItem(item: IssuanceResultRepairItem): void {
  const resultCount = issuanceResultRepairProgress.results.length + 1;
  const results = [...issuanceResultRepairProgress.results, item];
  updateIssuanceResultRepairProgress({
    repaired: issuanceResultRepairProgress.repaired + (item.outcome === "repaired" ? 1 : 0),
    excluded: issuanceResultRepairProgress.excluded + (item.outcome === "excluded" ? 1 : 0),
    failed: issuanceResultRepairProgress.failed + (item.outcome === "failed" ? 1 : 0),
    results: results.slice(-MAX_ISSUANCE_RESULT_REPAIR_RESULTS),
    resultsTruncated: issuanceResultRepairProgress.resultsTruncated
      || resultCount > MAX_ISSUANCE_RESULT_REPAIR_RESULTS,
  });
}

function normalizedRepairExtracted(row: typeof dartDisclosures.$inferSelect): ExtractedDisclosure {
  const stored = row.extracted as Partial<ExtractedDisclosure> | null;
  return {
    ...emptyExtracted,
    ...stored,
    conversionExercise: {
      ...emptyExtracted.conversionExercise,
      ...(stored?.conversionExercise ?? {}),
    },
    issuanceResult: {
      ...emptyExtracted.issuanceResult,
      ...(stored?.issuanceResult ?? {}),
    },
    treasuryBondSale: {
      ...emptyExtracted.treasuryBondSale,
      ...(stored?.treasuryBondSale ?? {}),
    },
    treasuryBondAcquisition: {
      ...emptyExtracted.treasuryBondAcquisition,
      ...(stored?.treasuryBondAcquisition ?? {}),
    },
    relatedDisclosures: Array.isArray(stored?.relatedDisclosures)
      ? stored.relatedDisclosures
      : [],
  };
}

function issuanceResultRepairValueForStorage(
  original: unknown,
  repaired: ExtractedDisclosure,
  updatedFields: string[],
): ExtractedDisclosure {
  const stored = original && typeof original === "object" && !Array.isArray(original)
    ? original as Record<string, unknown>
    : {};
  const storedIssuanceResult = stored.issuanceResult
    && typeof stored.issuanceResult === "object"
    && !Array.isArray(stored.issuanceResult)
    ? stored.issuanceResult as Record<string, unknown>
    : {};
  const updatedLabels = new Set(updatedFields);
  const issuanceResult = { ...storedIssuanceResult };
  for (const field of issuanceResultRepairFields) {
    if (updatedLabels.has(field.label)) {
      issuanceResult[field.key] = repaired.issuanceResult[field.key];
    }
  }
  return {
    ...stored,
    issuanceResult,
  } as unknown as ExtractedDisclosure;
}

function safeIssuanceResultRepairError(error: unknown): string {
  const message = error instanceof Error ? error.message : "DART 원문을 읽지 못했습니다.";
  return message
    .replace(/https?:\/\/\S+/gi, "[원문 주소]")
    .replace(/\b(key|token|secret|password|crtfc_key)=?[^\s&]*/gi, "$1=[가림]")
    .slice(0, 300);
}

async function runIssuanceResultRepair(): Promise<void> {
  let lastId = issuanceResultRepairCursor;
  const startedAt = Date.now();
  let scannedThisRun = 0;
  let budgetExhausted = false;
  const normalizedTitle = sql`regexp_replace(${dartDisclosures.title}, '[[:space:]]+', '', 'g')`;
  const resultTitleFilters = [
    ilike(normalizedTitle, "%발행결과%"),
    ilike(normalizedTitle, "%납입결과%"),
  ];

  try {
    while (true) {
      if (scannedThisRun >= REPAIR_SCAN_BUDGET || Date.now() - startedAt >= REPAIR_TIME_BUDGET_MS) {
        budgetExhausted = true;
        break;
      }
      const rows = await db.select().from(dartDisclosures)
        .where(and(gt(dartDisclosures.id, lastId), or(...resultTitleFilters)))
        .orderBy(asc(dartDisclosures.id))
        .limit(100);
      if (rows.length === 0) break;

      for (const row of rows) {
        lastId = row.id;
        scannedThisRun += 1;
        updateIssuanceResultRepairProgress({
          scanned: issuanceResultRepairProgress.scanned + 1,
        });
        if (!missingCoreIssuanceResultFields(row.extracted)) continue;

        updateIssuanceResultRepairProgress({
          candidates: issuanceResultRepairProgress.candidates + 1,
          currentReceiptNo: row.receiptNo,
          message: `${row.corpName} 공시의 DART 원문을 확인하고 있습니다.`,
        });
        try {
          const document = await fetchReportDocument(row.receiptNo);
          const extracted = normalizedRepairExtracted(row);
          const updatedFields = mergeMissingIssuanceResultFields(
            extracted,
            document.structured.issuanceResult,
          );
          if (updatedFields.length === 0) {
            recordIssuanceResultRepairItem({
              id: row.id,
              receiptNo: row.receiptNo,
              corpName: row.corpName,
              title: row.title,
              outcome: "excluded",
              reason: "누락된 정형값의 근거를 DART 원문에서 찾지 못했습니다.",
              updatedFields: [],
            });
            continue;
          }

          const extractedForStorage = issuanceResultRepairValueForStorage(
            row.extracted,
            extracted,
            updatedFields,
          );
          // 2026-11-29 감사: 정정 보정과 같게 낙관적 잠금을 건다 — 점검 중 파서·재파싱이
          // 같은 행을 고쳤으면 덮어쓰지 않고 실패로 남긴다.
          const persisted = await persistExtracted(row, extractedForStorage as unknown as ExtractedDisclosure, {
            source: "issuance_result_repair",
            renderExtracted: extracted,
            expectedExtracted: row.extracted,
          });
          if (!persisted.updated) {
            throw new Error("작업 중 공시 추출값이 바뀌어 덮어쓰지 않았습니다. 다시 점검해 주세요.");
          }
          recordIssuanceResultRepairItem({
            id: row.id,
            receiptNo: row.receiptNo,
            corpName: row.corpName,
            title: row.title,
            outcome: "repaired",
            reason: `${updatedFields.join(", ")} 원문값을 저장했습니다.`,
            updatedFields,
          });
        } catch (error) {
          const reason = safeIssuanceResultRepairError(error);
          logger.warn({ err: error, receiptNo: row.receiptNo }, "Historical issuance result repair failed");
          recordIssuanceResultRepairItem({
            id: row.id,
            receiptNo: row.receiptNo,
            corpName: row.corpName,
            title: row.title,
            outcome: "failed",
            reason,
            updatedFields: [],
          });
        } finally {
          updateIssuanceResultRepairProgress({ currentReceiptNo: null });
        }
      }
    }
    issuanceResultRepairCursor = budgetExhausted ? lastId : 0;
    updateIssuanceResultRepairProgress({
      running: false,
      currentReceiptNo: null,
      message: budgetExhausted
        ? `원문 점검 예산 소진(스캔 ${scannedThisRun}행): 다음 시작이 이어서 실행합니다. 보정 ${issuanceResultRepairProgress.repaired}건, 제외 ${issuanceResultRepairProgress.excluded}건, 실패 ${issuanceResultRepairProgress.failed}건.`
        : `원문 점검 완료: 보정 ${issuanceResultRepairProgress.repaired}건, 제외 ${issuanceResultRepairProgress.excluded}건, 실패 ${issuanceResultRepairProgress.failed}건.`,
    });
  } catch (error) {
    logger.error({ err: error }, "Historical issuance result repair stopped");
    updateIssuanceResultRepairProgress({
      running: false,
      currentReceiptNo: null,
      message: `작업을 중단했습니다: ${safeIssuanceResultRepairError(error)}`,
    });
  }
}

export function getIssuanceResultRepairStatus(): IssuanceResultRepairProgress {
  return {
    ...issuanceResultRepairProgress,
    results: issuanceResultRepairProgress.results.map((item) => ({
      ...item,
      updatedFields: [...item.updatedFields],
    })),
  };
}

export function startIssuanceResultRepair(): IssuanceResultRepairProgress {
  // D-134: 정정 보정과 동시 실행 금지 — 다른 쪽이 돌면 시작을 거부한다.
  const decision = repairStartDecision("issuance", {
    correction: correctionRepairProgress.running,
    issuance: issuanceResultRepairProgress.running,
  });
  if (decision === "blocked-by-other") {
    updateIssuanceResultRepairProgress({
      message: "정정 보정이 실행 중이라 발행결과 보정을 시작하지 않았습니다. 끝난 뒤 다시 시작해 주세요.",
    });
    return getIssuanceResultRepairStatus();
  }
  if (decision === "start") {
    updateIssuanceResultRepairProgress({
      running: true,
      scanned: 0,
      candidates: 0,
      repaired: 0,
      excluded: 0,
      failed: 0,
      currentReceiptNo: null,
      startedAt: new Date().toISOString(),
      message: "발행결과·납입결과 공시를 확인하고 있습니다.",
      results: [],
      resultsTruncated: false,
    });
    void runIssuanceResultRepair();
  }
  return getIssuanceResultRepairStatus();
}

function addImpactAnalysis(message: string, impact: ImpactAssessment): string {
  const levelLabel = impact.level === "urgent"
    ? "긴급"
    : impact.level === "caution"
      ? "주의"
      : impact.level === "pending"
        ? "판단 보류"
        : "일반";
  const prefix = impact.level === "urgent"
    ? "🚨 "
    : impact.level === "caution"
      ? "⚠️ "
      : impact.level === "pending"
        ? "❔ "
        : "";
  const reasons = impact.reasons.length > 0
    ? ` — ${impact.reasons.map(escapeHtml).join(" · ")}`
    : "";
  return `${prefix}영향도 : ${levelLabel}${reasons}\n\n${message}`;
}


/**
 * P2-5: 교환사채(EB) 손익률은 발행사 주가가 아니라 **교환대상 종목** 주가로 비교한다.
 * HD현대 EB(교환가액 247,000원 = 에이치디현대마린솔루션 기준)를 발행사 133,700원과 비교해
 * `-45.9% 손실`로 표시했다. 대상을 못 찾으면 비워 두고 렌더러가 비교를 생략한다.
 */
async function enrichExchangeTargetPrice(extracted: ExtractedDisclosure, title: string): Promise<void> {
  // P2-5(2026-12-03): 교환사채 손익률은 발행사 주가가 아니라 **교환대상 종목** 주가로 비교한다.
  // HD현대 EB(교환가액 247,000원 = 에이치디현대마린솔루션 기준)를 발행사 133,700원과 비교해
  // `-45.9% 손실`로 표시했다. 대상을 못 찾으면 비워 두고 렌더러가 비교를 생략한다.
  if (!/교환사채|EB/.test(title) && extracted.exchangeTarget && extracted.exchangeTargetPrice == null) {
    try {
      const targetName = extracted.exchangeTarget
        .replace(/\s*기명식[\s\S]*$/, "")
        .replace(/\s*주식회사\s*$/, "")
        .replace(/\(주\)|㈜|주식회사/g, "")
        .replace(/\s+/g, "")
        .trim();
      if (targetName) {
        const entries = await fetchDartCompanyStockCodeEntries();
        const hit = entries.find((entry) => {
          const name = entry.corpName.replace(/\(주\)|㈜|주식회사|\s+/g, "");
          if (name === targetName || name.includes(targetName) || targetName.includes(name)) return true;
          // 한글 표기·영문 약칭 차이(에이치디현대마린솔루션 ↔ HD현대마린솔루션) — 끝 6자로 맞춘다.
          const tail = targetName.slice(-6);
          return tail.length >= 4 && name.includes(tail);
        });
        if (hit?.stockCode) {
          const targetMarket = await fetchMarketInfo(hit.stockCode);
          if (targetMarket.price !== null) {
            extracted.exchangeTargetPrice = targetMarket.price;
            tagFieldSource(extracted, "exchangeTargetPrice", "market");
            extracted.exchangeTargetName = hit.corpName;
          }
        }
      }
    } catch (error) {
      logEnrichmentFailure("enrichExchangeTargetPrice", error);
    }
  }
}

/**
 * 같은 사건의 유상증자결정 공시가 밝힌 `증자전 발행주식총수` — 발행결과 문서의 희석율 모집단을 맞춘다.
 * 회사의 직전 공시 40건만 본다(결정은 통상 결과보다 몇 달 앞서 있다).
 */
async function findPriorIssuanceExistingShares(corpCode: string | null, receiptNo: string): Promise<number | null> {
  if (!corpCode) return null;
  try {
    const rows = await db
      .select({ title: dartDisclosures.title, extracted: dartDisclosures.extracted })
      .from(dartDisclosures)
      .where(and(eq(dartDisclosures.corpCode, corpCode), lt(dartDisclosures.receiptNo, receiptNo)))
      .orderBy(desc(dartDisclosures.receiptNo))
      .limit(40);
    for (const row of rows) {
      if (!/유상증자\s*결정/.test(row.title ?? "")) continue;
      const value = (row.extracted as ExtractedDisclosure | null)?.existingShares;
      if (typeof value === "number" && Number.isFinite(value) && value > 50000) return value;
    }
  } catch (error) {
    logEnrichmentFailure("findPriorIssuanceExistingShares", error);
  }
  return null;
}

export type StoredDispatchOutcome = "sent" | "already_sent" | "quarantined" | "blocked";

/**
 * 선점 **직전** 공통 검사 결과(CP-01·CP-24, 2026-12-09).
 * `runDartCycle`·`reprocessEvent`·`dispatchStoredDisclosure` 세 경로가 같은 ③(청크)·④(본문) 검사를
 * 타게 한다 — 종전에는 수집기가 ④만 보고, `reprocessEvent`는 **둘 다** 건너뛰었다.
 */
export type DispatchAssertion =
  | { ok: true }
  | { ok: false; outcome: "already_sent"; messageId: number | null }
  | { ok: false; outcome: "quarantined"; codes: string[] }
  | { ok: false; outcome: "blocked"; reasons: string[] };

type DispatchAssertionInput = {
  /** 저장된 공시 행 id. 시험 발송처럼 저장하지 않는 경로는 null(청크 검사 생략). */
  disclosureId: number | null;
  receiptNo: string;
  /** 보낼 본문 — ④ 본문 오표기 검사 대상. */
  message: string | null | undefined;
  /** 어느 경로가 불렀는가(이벤트 사유). */
  trigger: string;
  /** 관리자 명시 재발송 — 청크 중복 검사를 건너뛴다(같은 본문을 다시 보내는 것이 목적). */
  allowRedelivery?: boolean;
  event: {
    receiptNo: string;
    sourceIdentifiers: DartEventSourceIdentifiers | null;
    corpName: string;
    title: string;
  };
};

/**
 * 발송 직전 공통 검사 — ③ 이미 간 조각(중복 방지·부분 배달 마감) → ④ 본문 빈값 오표기.
 * 막으면 이벤트를 남기고 결과를 돌려준다(호출부는 발송·선점하지 않는다).
 */
export async function assertDispatchable(input: DispatchAssertionInput): Promise<DispatchAssertion> {
  const { disclosureId, receiptNo, message, trigger, event } = input;
  const eventInput = {
    receiptNo: event.receiptNo,
    sourceIdentifiers: event.sourceIdentifiers,
    corpName: event.corpName,
    title: event.title,
  };
  if (!input.allowRedelivery) {
    const delivered = await deliveredTelegramChunkState({ disclosureId, receiptNo });
    if (disclosureId !== null && delivered.totalChunks > 0 && delivered.sentChunks >= delivered.totalChunks && delivered.messageId !== null) {
      await db.update(dartDisclosures).set({
        status: "sent",
        telegramMessageId: delivered.messageId,
        dispatchStartedAt: null,
      }).where(eq(dartDisclosures.id, disclosureId));
      await recordEvent({
        ...eventInput,
        status: "skipped",
        reason: `${trigger}: 이미 발송된 조각(메시지 ${delivered.messageId})이 있어 중복 발송하지 않고 sent로 마감했습니다.`,
      });
      return { ok: false, outcome: "already_sent", messageId: delivered.messageId };
    }
    if (disclosureId !== null && delivered.sentChunks > 0) {
      // V-01(A)(2026-12-09): 조각 **행 자체가 없는** 인덱스는 행만 보고 다시 보낼 수 없다.
      // 본문을 같은 규칙으로 다시 쪼개 그 인덱스만 보낸다(전체 재발송은 이미 간 조각을 중복시킨다).
      // 쪼갤 수 없으면(본문 없음·조각 수 불일치) `failed`로 남기고 실패 이벤트를 남긴다 —
      // `pendingChunkIds=[]`를 `every`(공집합 true)로 "모두 발송"이라 속이지 않는다.
      let missingResult: MissingChunkSendResult = delivered.missingChunkIndexes.length === 0 ? "sent" : "unsendable";
      if (delivered.missingChunkIndexes.length > 0) {
        missingResult = await sendMissingTelegramChunks({
          disclosureId,
          receiptNo: event.receiptNo,
          message,
          totalChunks: delivered.totalChunks,
          missingChunkIndexes: delivered.missingChunkIndexes,
          // 계열 3(2026-12-11): 이미 나간 조각의 **본문**을 함께 넘겨 두 판본이 섞이지 않게 한다(V2-02b).
          sentChunkTexts: delivered.sentChunkTexts,
        });
      }
      if (missingResult === "body_mismatch") {
        // 조각 수는 같은데 본문이 다른 판본이다 — 누락 조각만 새 본문으로 보내면 사용자에게 두 판본이
        // 섞여 도착한다. 자동 경로로 복구할 수 없으므로 종결하고 원문 재처리로 넘긴다.
        // (`unrecoverable`은 계열 2가 정의한 종결 상태 값 — 이 브랜치는 계열 2 이전 main에서 갈라져
        //  상수를 import하지 않고 같은 문자열 값을 쓴다. 통합 후에도 같은 값이다.)
        await db.update(dartDisclosures).set({ status: "unrecoverable", dispatchStartedAt: null })
          .where(eq(dartDisclosures.id, disclosureId));
        await recordEvent({
          ...eventInput,
          status: "failed",
          eventType: "admin_reprocess_failure",
          reason: `${trigger}: 이미 배달된 조각의 본문과 지금 본문이 다른 판본입니다(${delivered.sentChunks}/${delivered.totalChunks} 조각 배달). 두 판본을 섞지 않도록 누락 조각을 보내지 않고 종결했습니다 — 원문 재처리가 필요합니다.`,
        });
        return { ok: false, outcome: "blocked", reasons: ["partial_chunks_body_mismatch"] };
      }
      if (missingResult === "sent") await resendPendingTelegramChunks(delivered.pendingChunkIds);
      const after = await deliveredTelegramChunkState({ disclosureId, receiptNo });
      const complete = after.totalChunks > 0 && after.sentChunks >= after.totalChunks && after.messageId !== null;
      if (complete) {
        await db.update(dartDisclosures).set({
          status: "sent",
          telegramMessageId: after.messageId,
          sentAt: new Date(),
          dispatchStartedAt: null,
        }).where(eq(dartDisclosures.id, disclosureId));
        await recordEvent({
          ...eventInput,
          status: "sent",
          reason: `${trigger}: 일부만 배달된 조각 ${delivered.totalChunks - delivered.sentChunks}개를 재전송해 마감했습니다(중복 발송 없음).`,
        });
        return { ok: false, outcome: "already_sent", messageId: after.messageId };
      }
      if (missingResult === "persistence_failed") {
        await db.update(dartDisclosures).set({
          status: "partial_failed",
          dispatchStartedAt: null,
          skipReason: SKIP_REASON_DISPATCH_UNKNOWN,
        }).where(eq(dartDisclosures.id, disclosureId));
        await recordEvent({
          ...eventInput,
          status: "failed",
          eventType: "admin_reprocess_failure",
          reason: `${trigger}: 누락 청크 증거 저장에 실패해 발송 결과를 확정할 수 없습니다. 운영자 확인 전에는 자동 재발송하지 않습니다.`,
        });
        return { ok: false, outcome: "blocked", reasons: ["chunk_persistence_failed"] };
      }
      if (missingResult === "unsendable") {
        // 다시 쪼개 보낼 수 있는 본문이 없다 — 조각을 만들 수 없으니 운영자가 원문 재처리로 풀어야 한다.
        // 계열 2(2026-12-10): `failed`로 남기면 스위퍼가 매 사이클 같은 판정을 반복한다(처리량만 소모).
        // 어떤 자동 경로도 본문을 새로 만들 수 없으므로 **종결 상태**로 마감한다(운영자 재파싱이 유일한 탈출구).
        await db.update(dartDisclosures).set({ status: UNRECOVERABLE_STATUS, dispatchStartedAt: null })
          .where(eq(dartDisclosures.id, disclosureId));
        await recordEvent({
          ...eventInput,
          status: "failed",
          eventType: "admin_reprocess_failure",
          reason: `${trigger}: 일부 조각만 배달됐고(누락 인덱스 ${delivered.missingChunkIndexes.join(", ")}) 본문을 다시 쪼개 재전송할 수 없습니다. 원문 재처리가 필요합니다.`,
        });
        return { ok: false, outcome: "blocked", reasons: ["partial_chunks_unrecoverable"] };
      }
      await db.update(dartDisclosures).set({ status: "partial_failed", dispatchStartedAt: null })
        .where(eq(dartDisclosures.id, disclosureId));
      await recordEvent({
        ...eventInput,
        status: "failed",
        eventType: "admin_reprocess_failure",
        reason: `${trigger}: 일부 조각만 배달된 상태입니다(${after.sentChunks}/${after.totalChunks}). 남은 조각 재전송이 실패해 전체 재발송은 하지 않았습니다.`,
      });
      return { ok: false, outcome: "blocked", reasons: ["partial_chunks_pending"] };
    }
  }
  const defectCodes = storedMessageDefectCodes(message);
  if (defectCodes.length > 0) {
    const defectTargets = messageDefectReleaseTargets(defectCodes);
    // V-04: 본문 결함 격리도 **해제할 수 있어야** 한다 — 해제 지문이 있으면 같은 사유로 재격리하지 않는다.
    let releasedByManager = false;
    if (disclosureId !== null) {
      const rows = await db.select({ releasedHolds: dartDisclosures.releasedHolds })
        .from(dartDisclosures).where(eq(dartDisclosures.id, disclosureId)).limit(1);
      releasedByManager = releasedHoldsCover(rows[0]?.releasedHolds ?? null, defectTargets);
    }
    if (!releasedByManager) {
      if (input.allowRedelivery) {
        // V-02(b): 이미 보낸(`sent`) 행의 명시 재발송에서 본문 결함을 만나면 격리를 걸어도
        // `markDisclosureQuarantined`가 no-op이라 해제 API도 `released:false`가 되는 막다른 길이었다.
        // 상태를 바꾸지 않고, 이유(본문 결함·재파싱 필요)를 그대로 돌려준다.
        await recordEvent({
          ...eventInput,
          status: "failed",
          eventType: "admin_reprocess_failure",
          reason: `${trigger}: 발송 본문에 빈값 오표기(${defectCodes.join(", ")})가 있어 재발송하지 않았습니다. 재파싱으로 본문을 고친 뒤 다시 시도하세요.`,
        });
        return { ok: false, outcome: "blocked", reasons: ["body_defect", ...defectCodes] };
      }
      if (disclosureId !== null) await markDisclosureQuarantined(disclosureId);
      await recordEvent({
        ...eventInput,
        status: "skipped",
        eventType: "admin_reprocess_failure",
        reason: `${trigger}: 발송 본문에 빈값 오표기(${defectCodes.join(", ")})가 있어 발송을 멈췄습니다.`,
      });
      return { ok: false, outcome: "quarantined", codes: defectCodes };
    }
    await recordEvent({
      ...eventInput,
      status: "released",
      reason: `${trigger}: 관리자가 해제한 본문 결함만 남아 있어 발송합니다 — ${defectCodes.join(", ")}`,
    });
  }
  return { ok: true };
}

/**
 * 조각 행이 없는 인덱스만 본문을 다시 쪼개 보낸다(V-01(A)).
 * 쪼갠 결과의 조각 수가 저장된 `totalChunks`와 같을 때만 보낸다 — 다르면 다른 본문으로 잘못 보낼 수 있다.
 *
 * `sendMissingTelegramChunks`의 결과.
 *  · `sent`          — 누락 인덱스를 보냈고 더 볼 것이 없다.
 *  · `unsendable`    — 본문이 없거나 다시 쪼갠 조각 수가 다르다(이 경로로는 복구 불가).
 *  · `body_mismatch` — 이미 나간 조각과 새로 쪼갠 본문이 **다른 판본**이다(V2-02b). 보내지 않고 종결한다.
 */
type MissingChunkSendResult = "sent" | "unsendable" | "body_mismatch" | "persistence_failed";

/**
 * 조각 본문 비교용 정규화 — 렌더·저장 경로에 따라 공백(줄바꿈·연속 공백)만 달라질 수 있다.
 * 글자·숫자·태그가 다르면 다른 판본으로 본다.
 */
function normalizeChunkBody(text: string | null | undefined): string {
  return String(text ?? "").replace(/\s+/g, " ").trim();
}

async function sendMissingTelegramChunks(input: {
  disclosureId: number | null;
  receiptNo: string;
  message: string | null | undefined;
  totalChunks: number;
  missingChunkIndexes: number[];
  /** 이미 나간 조각의 저장 본문 — 새로 쪼갠 본문과 같은 판본인지 대조한다(V2-02b). */
  sentChunkTexts: Array<{ index: number; text: string }>;
}): Promise<MissingChunkSendResult> {
  const current = await settings();
  if (!current.chatId) return "unsendable";
  const text = String(input.message ?? "");
  if (!text.trim()) return "unsendable";
  const chunks = messageChunks(sanitizeTelegramHtml(text));
  if (chunks.length !== input.totalChunks) return "unsendable";
  // 계열 3(2026-12-11): 조각 **수**만 맞으면 다른 판본의 조각을 섞어 보냈다. 이미 나간 모든 조각의
  // 본문을 정규화 비교해, 하나라도 다르면 누락 조각을 만들지 않는다.
  for (const sent of input.sentChunkTexts) {
    const fresh = chunks[sent.index];
    if (!fresh || normalizeChunkBody(fresh) !== normalizeChunkBody(sent.text)) return "body_mismatch";
  }
  for (const index of input.missingChunkIndexes) {
    const chunkText = chunks[index];
    if (!chunkText) return "unsendable";
    let messageId: number | null = null;
    let sendError: unknown = null;
    try {
      messageId = await sendTelegramChunk(current.chatId, chunkText);
    } catch (error) {
      sendError = error;
      logger.warn({ err: error, disclosureId: input.disclosureId, chunkIndex: index }, "Missing telegram chunk send failed");
    }
    let persisted = false;
    for (let attempt = 0; attempt < 2 && !persisted; attempt += 1) {
      try {
        await db.insert(dartTelegramChunks).values({
          disclosureId: input.disclosureId,
          receiptNo: input.receiptNo,
          chunkIndex: index,
          totalChunks: input.totalChunks,
          chunkText,
          status: messageId === null ? "failed" : "sent",
          telegramMessageId: messageId,
          attempts: 1,
          error: sendError ? safeError(sendError) : null,
          messageType: "disclosure",
          sentAt: messageId === null ? null : new Date(),
          updatedAt: new Date(),
        });
        persisted = true;
      } catch (error) {
        logger.warn({ err: error }, "Persistence failed; surfaced via persistenceFailed flag");
      }
    }
    if (!persisted) return "persistence_failed";
  }
  return "sent";
}

export type StoredDispatchResult = {
  outcome: StoredDispatchOutcome;
  id: number;
  receiptNo: string;
  /** 발송했으면 첫 조각의 텔레그램 메시지 id. */
  messageId: number | null;
  /** 발송을 막은 사유 코드(격리·이미 발송·선점 실패). */
  reasons: string[];
};

/**
 * 게이트가 저장값에 자리잡은 최소 파서 판(V-03, 2026-12-09).
 * `parser_version`이 이보다 앞서거나 없는 행은 **게이트를 거치지 않은 값**이라 재발송하면
 * 단위 오독(`0.0억`)이 그대로 나간다. 화면의 재파싱을 먼저 요구한다.
 */
const GATE_PARSER_MIN_DATE = "2026-12-07";

function parserVersionDate(version: string | null | undefined): string | null {
  const match = typeof version === "string" ? /^(\d{4}-\d{2}-\d{2})/.exec(version) : null;
  return match?.[1] ?? null;
}

/** 게이트 도입 전에 저장됐거나 `gateIssues` 키 자체가 없는 행인가(미검증 레거시). */
function isUnverifiedLegacyRow(row: { extracted: unknown; parserVersion: string | null }): boolean {
  const extracted = row.extracted && typeof row.extracted === "object" ? row.extracted as Record<string, unknown> : {};
  // 새 저장은 사유가 없어도 `gateIssues: null`을 남긴다(게이트가 돈 흔적). 키가 없으면 12-07 이전 값이다.
  if (!("gateIssues" in extracted)) return true;
  const date = parserVersionDate(row.parserVersion);
  return date === null || date < GATE_PARSER_MIN_DATE;
}

/**
 * 저장된 공시의 **단일 발송 경로** (2026-12-08, 클로드 1~3권 검증 ①).
 *
 * 왜 —
 *   종전에는 `resendStoredDisclosure`가 `sendTrackedTelegramMessage`를 **직접** 불렀다. 그래서
 *   관리자 재발송·최신 영향도 재발송은 ① 원자적 선점(`claim`) ② 격리(`quarantined`)
 *   ③ 이미 보낸 조각(`dart_telegram_chunks.sent`) 검사를 모두 건너뛰었다 — 프로세스 안의
 *   `resendsInFlight` Set만 중복을 막았고, 그것은 재시작·다중 인스턴스에서 사라진다.
 *
 * 순서 —
 *   ① 채팅 연결 확인 → 본문 준비(저장값·시장 보정) → ② 격리 재검사 → ③ 청크 중복 검사
 *   (자동 경로만) → ④ 본문 오표기 검사 → ⑤ 선점(claim) → ⑥ 발송 → ⑦ 저장·상태·이벤트.
 *   각 단계가 막으면 발송하지 않고 결과에 사유를 담아 돌려준다(호출부가 409·경고로 보여 준다).
 */
export async function dispatchStoredDisclosure(
  id: number,
  options: {
    /** 어느 경로가 불렀는가(`admin_resend`·`resend_latest_impact`·`sweeper`) — 이벤트 사유에 남긴다. */
    trigger: string;
    recordFailureEvent?: boolean;
    impactAssessment?: ImpactAssessment;
    /** 관리자 명시 재발송 — `sent`·`skipped` 행도 다시 보내고 청크 중복 검사를 건너뛴다. */
    allowRedelivery?: boolean;
    /** 관리자 명시 격리 해제 — 작업자·사유를 이벤트에 남긴다. 없으면 격리 행은 보내지 않는다. */
    releaseQuarantine?: { actor: string; reason: string } | null;
  },
): Promise<StoredDispatchResult> {
  const rows = await db.select().from(dartDisclosures).where(eq(dartDisclosures.id, id)).limit(1);
  const row = rows[0];
  if (!row) throw new Error("보고서를 찾을 수 없습니다.");
  // V-09: 발송 중 재파싱이 저장값을 바꿨는지 비교할 **읽기 시점 스냅샷**.
  // 렌더러가 `extracted`에 표시용 값을 보태므로(issueRound·newShares) 참조를 그대로 쓰면
  // 우리 변형까지 "다른 주자의 변경"으로 오인한다 — 원본을 깊은 복사해 둔다.
  const extractedSnapshot: unknown = row.extracted === null || row.extracted === undefined
    ? row.extracted
    : JSON.parse(JSON.stringify(row.extracted));
  const current = await settings();
  if (!current.chatId) {
    if (options.recordFailureEvent !== false) {
      const failureRecorded = await recordEvent({
        receiptNo: row.receiptNo,
        sourceIdentifiers: sourceIdentifiersFromReport(storedReportInput(row)),
        corpName: row.corpName,
        title: row.title,
        status: "failed",
        eventType: "admin_reprocess_failure",
        reason: "관리자 Telegram 재발송 실패: Telegram chat is not connected",
      });
      if (!failureRecorded) {
        throw new Error("관리자 Telegram 재발송 실패 이력 저장 실패: Telegram chat is not connected");
      }
    }
    throw new Error("Telegram chat is not connected");
  }
  let disclosure: ProcessedDisclosure;
  if (row.extracted && typeof row.extracted === "object" && Object.keys(row.extracted).length > 5) {
    disclosure = {
      ...storedReportInput(row),
      marketCap: row.marketCap === null ? null : Number(row.marketCap),
      extracted: row.extracted as ExtractedDisclosure,
      summary: row.summary,
      impactLevel: row.impactLevel ?? "pending",
      impactReasons: Array.isArray(row.impactReasons) ? row.impactReasons as string[] : [],
    };
  } else {
    try {
      disclosure = await processReport(storedReportInput(row), { throwOnFailure: false, bypassCollectionFilter: true });
    } catch {
      const extracted = (row.extracted as ExtractedDisclosure) ?? emptyExtracted;
      disclosure = {
        ...storedReportInput(row),
        marketCap: row.marketCap === null ? null : Number(row.marketCap),
        extracted,
        summary: row.summary,
        impactLevel: row.impactLevel ?? "pending",
        impactReasons: Array.isArray(row.impactReasons) ? row.impactReasons as string[] : [],
      };
    }
  }

  // 저장된 예전 값도 발송 직전에 원문 산술관계로 보정한다(미리보기·재발송이 옛 값을 그대로 보내지 않게).
  //
  // V-07(2026-12-09): **게이트 뒤의 값 변형을 없앤다.** 종전에는 여기서 `normalizeConversionExerciseShares`와
  // `fetchHistoricalClose`(정정 공시의 기준주가)로 값을 바꿔 `applyGuards:false`로 저장·발송했다 —
  // "이미 게이트를 거친 값"이라는 주석과 달리 게이트 뒷문이었다. 수집·재파싱(`processReport`·
  // `refreshStoredDisclosureFromSource`)가 `finalizeExtracted` 앞에서 같은 보정을 이미 하므로,
  // 재발송은 **저장된 값 그대로** 보낸다. 검증되지 않은 새 값을 만드는 것보다 값이 없는 편이 낫다.

  if ((!disclosure.extracted.relatedDisclosures || disclosure.extracted.relatedDisclosures.length === 0)
    && Array.isArray(row.relatedLinks) && row.relatedLinks.length > 0) {
    disclosure.extracted.relatedDisclosures = row.relatedLinks as Array<{ title: string; date: string | null; url: string }>;
  }

  const generatedHtml = await renderDisclosureWithLedger(disclosure);
  const message = options.impactAssessment
    ? addImpactAnalysis(generatedHtml, options.impactAssessment)
    : generatedHtml;
  const receiptNo = row.receiptNo;
  const blockedResult = (outcome: StoredDispatchOutcome, reasons: string[]): StoredDispatchResult => ({
    outcome,
    id,
    receiptNo,
    messageId: null,
    reasons,
  });
  // ── ② 격리 재검사 — DB 상태가 낡았을 수 있으므로 저장값의 gateIssues로 발송 직전에 다시 판정한다.
  // 이미 배달된 행(`sent`·`partial_failed`)의 재발송은 운영자의 명시 조작이므로, 사유를 남기고 진행한다.
  // 미배달 행은 해제 기록 없이 막는다.
  //
  // 2026-12-09 CP-06: 종전에는 `skipped`도 '배달된 행'으로 보았다. `skipped`는 **한 번도 배달되지 않은**
  // 행(비상장·채팅 미연결·선점 실패)이므로, 12-04 백필 레거시(단위 오독 값이 남은 `skipped`)가
  // `/resend`로 검사 없이 나갈 수 있었다. 이제 `sent`·`partial_failed`만 명시 재발송 예외다.
  // 2026-12-09 CP-07: 관리자가 명시 해제한 코드는 저장된 해제 집합(`released_holds`)으로 판정한다.
  const alreadyDispatched = ["sent", "partial_failed"].includes(String(row.status));
  // ── V-03(2026-12-09) · 계열 2(2026-12-10): **한 번도 배달되지 않은 레거시 행**을 검사 없이 내보내지 않는다.
  // 게이트 도입(12-07) 전 저장한 `skipped`(12-04 백필 등)은 `gateIssues`가 없어 `quarantineReasons`가
  // 빈 배열을 돌려주고, 본문 검사도 `0.0억`만 본다 — 단위 오독(`0억 원`)이 그대로 발송된다.
  // 재파싱으로 현재 파서·게이트를 거친 뒤에만 재발송을 연다.
  //
  // **순서가 계약이다**: 격리 해제(`releaseQuarantine`)의 부수효과(상태 `queued` 전이·`released_holds` 기록·
  // 해제 이벤트)보다 **먼저** 막는다. 종전에는 해제를 먼저 실행해, 막힌 행이 `queued`로 되돌아가 스위퍼가
  // 매 사이클 다시 집고(처리량 소모) 해제 기록까지 남았다 — 풀리지 않는 행에 "해제됨" 도장을 찍은 셈이다.
  if (!alreadyDispatched && isUnverifiedLegacyRow({ extracted: disclosure.extracted, parserVersion: row.parserVersion })) {
    await recordEvent({
      receiptNo,
      sourceIdentifiers: sourceIdentifiersFromReport(storedReportInput(row)),
      corpName: row.corpName,
      title: row.title,
      status: "failed",
      eventType: "admin_reprocess_failure",
      reason: `${options.trigger}: 게이트 도입 전에 저장된 값(gateIssues·parser_version 없음)이라 재발송하지 않았습니다. 재파싱을 먼저 실행하세요.`,
    });
    return blockedResult("blocked", ["unverified_legacy"]);
  }
  const blockingReasons = quarantineReasons(disclosure.extracted.gateIssues);
  const releasedHolds = row.releasedHolds ?? null;
  if (blockingReasons.length > 0) {
    const codes = blockingReasons.map((issue) => issue.code);
    const releasedByManager = releasedHoldsCover(releasedHolds, blockingReasons);
    if (!options.releaseQuarantine && !alreadyDispatched && !releasedByManager) {
      await markDisclosureQuarantined(id);
      await recordEvent({
        receiptNo,
        sourceIdentifiers: sourceIdentifiersFromReport(storedReportInput(row)),
        corpName: row.corpName,
        title: row.title,
        status: "skipped",
        eventType: "admin_reprocess_failure",
        reason: `${options.trigger}: 검증 보류(격리) 사유가 남아 있어 발송하지 않았습니다 — ${codes.join(", ")}`,
      });
      return blockedResult("quarantined", codes);
    }
    if (releasedByManager && !options.releaseQuarantine && !alreadyDispatched) {
      // 해제 기록이 사유를 모두 덮는다 — 같은 사유로 재격리하지 않고 보낸다(누가 언제 풀었는지는
      // `release-quarantine` 이벤트에 이미 남아 있다).
      await recordEvent({
        receiptNo,
        sourceIdentifiers: sourceIdentifiersFromReport(storedReportInput(row)),
        corpName: row.corpName,
        title: row.title,
        status: "released",
        reason: `${options.trigger}: 관리자가 해제한 검증 사유만 남아 있어 발송합니다 — ${codes.join(", ")}`,
      });
    }
    if (alreadyDispatched && !options.releaseQuarantine) {
      await recordEvent({
        receiptNo,
        sourceIdentifiers: sourceIdentifiersFromReport(storedReportInput(row)),
        corpName: row.corpName,
        title: row.title,
        status: "released",
        reason: `${options.trigger}: 이미 배달된 공시의 명시 재발송입니다 — 남은 검증 사유: ${codes.join(", ")}`,
      });
    }
    if (options.releaseQuarantine) {
      // 명시적 해제 — 누가·왜 풀었는지 남긴다(암묵적 `sent` 덮어쓰기 금지).
      await recordEvent({
        receiptNo,
        sourceIdentifiers: sourceIdentifiersFromReport(storedReportInput(row)),
        corpName: row.corpName,
        title: row.title,
        status: "released",
        eventType: "admin_quarantine_release",
        reason: `관리자가 검증 보류를 해제했습니다(${options.releaseQuarantine.actor}): ${options.releaseQuarantine.reason} — 사유: ${codes.join(", ")}`,
      }, { throwOnFailure: true });
      await db.update(dartDisclosures).set({ status: "queued", dispatchStartedAt: null })
        .where(and(eq(dartDisclosures.id, id), eq(dartDisclosures.status, "quarantined")));
      await storeReleasedHolds(id, blockingReasons);
    }
  }
  // ── ③④ 공통 검사 — 청크 중복(부분 배달 포함)과 본문 빈값 오표기.
  // `runDartCycle`·`reprocessEvent`도 같은 함수를 타므로 세 경로의 사전 검사가 하나다(CP-01·CP-24).
  const asserted = await assertDispatchable({
    disclosureId: id,
    receiptNo,
    message,
    trigger: options.trigger,
    allowRedelivery: options.allowRedelivery,
    event: {
      receiptNo,
      sourceIdentifiers: sourceIdentifiersFromReport(storedReportInput(row)),
      corpName: row.corpName,
      title: row.title,
    },
  });
  if (!asserted.ok) {
    if (asserted.outcome === "already_sent") {
      return { ...blockedResult("already_sent", ["delivered_chunk"]), messageId: asserted.messageId };
    }
    if (asserted.outcome === "quarantined") return blockedResult("quarantined", asserted.codes);
    return blockedResult("blocked", asserted.reasons);
  }
  // ── ⑤ 선점 — 한 주자만 `sending`이 된다. 명시 재발송은 보낸·건너뛴 행을 먼저 `queued`로 되돌린다.
  if (options.allowRedelivery) {
    const currentStatus = (await db.select({ status: dartDisclosures.status })
      .from(dartDisclosures).where(eq(dartDisclosures.id, id)).limit(1))[0]?.status;
    if (currentStatus && !(CLAIMABLE_STATUSES as readonly string[]).includes(currentStatus) && currentStatus !== "sending") {
      await requeueDisclosureForForceResend(id);
    }
  }
  if (!(await claimDisclosureForDelivery(id, {
    allowDispatchUnknown: options.allowRedelivery === true,
  }))) {
    // 계열 2(2026-12-11): 선점 실패가 **시도 상한** 때문이면 자동 경로가 다시 집지 않도록 종결한다.
    // 다른 주자가 보냈거나 보내는 중인 경우(`claim_failed`)와 구분해야 운영자가 조치할 수 있다.
    if (await isDispatchAttemptsExhausted(id)) {
      await db.update(dartDisclosures).set({ status: UNRECOVERABLE_STATUS, dispatchStartedAt: null })
        .where(and(
          eq(dartDisclosures.id, id),
          inArray(dartDisclosures.status, [...CLAIMABLE_STATUSES]),
          gte(dartDisclosures.dispatchAttempts, DISCLOSURE_DISPATCH_MAX_ATTEMPTS),
        ));
      await recordEvent({
        receiptNo,
        sourceIdentifiers: sourceIdentifiersFromReport(storedReportInput(row)),
        corpName: row.corpName,
        title: row.title,
        status: "failed",
        eventType: "admin_reprocess_failure",
        reason: `${options.trigger}: 발송 시도 상한(${DISCLOSURE_DISPATCH_MAX_ATTEMPTS}회)에 닿아 복구 불가(unrecoverable)로 종결했습니다. 원인을 고친 뒤 관리자 재발송으로 다시 시도하세요.`,
      });
      return blockedResult("blocked", ["dispatch_attempts_exhausted"]);
    }
    await recordEvent({
      receiptNo,
      sourceIdentifiers: sourceIdentifiersFromReport(storedReportInput(row)),
      corpName: row.corpName,
      title: row.title,
      status: "skipped",
      reason: `${options.trigger}: 다른 실행이 이미 발송 중이거나 발송했습니다(선점 실패).`,
    });
    return blockedResult("blocked", ["claim_failed"]);
  }
  // ── CP-09(2026-12-09): 선점 뒤 **저장값을 다시 읽어** 게이트를 재확인한다.
  // 창: 재파싱이 새 hold를 저장한 뒤 상태를 바꾸기 전에, 옛 행을 이미 읽은 주자가 ②를 통과해 선점할 수 있었다.
  // ②는 함수 진입 시 읽은 사본으로 판정하므로 그 사이 저장된 결함을 보지 못한다. 선점(한 주자만) 뒤에
  // 다시 읽으면 그 창이 닫힌다.
  if (!alreadyDispatched && !options.releaseQuarantine) {
    const freshly = (await db.select({
      status: dartDisclosures.status,
      extracted: dartDisclosures.extracted,
      releasedHolds: dartDisclosures.releasedHolds,
    }).from(dartDisclosures).where(eq(dartDisclosures.id, id)).limit(1))[0];
    const freshIssues = quarantineReasons((freshly?.extracted as ExtractedDisclosure | undefined)?.gateIssues);
    const freshCodes = freshIssues.map((issue) => issue.code);
    if (freshCodes.length > 0 && !releasedHoldsCover(freshly?.releasedHolds ?? null, freshIssues)) {
      await db.update(dartDisclosures).set({ status: "quarantined", dispatchStartedAt: null })
        .where(and(eq(dartDisclosures.id, id), eq(dartDisclosures.status, "sending")));
      await recordEvent({
        receiptNo,
        sourceIdentifiers: sourceIdentifiersFromReport(storedReportInput(row)),
        corpName: row.corpName,
        title: row.title,
        status: "skipped",
        eventType: "admin_reprocess_failure",
        reason: `${options.trigger}: 선점 직후 재검사에서 새 검증 보류 사유를 찾아 발송을 멈췄습니다 — ${freshCodes.join(", ")}`,
      });
      return blockedResult("quarantined", freshCodes);
    }
  }
  let messageIds: TrackedTelegramMessageResult;
  try {
    messageIds = await sendTrackedTelegramMessage({
      chatId: current.chatId,
      text: message,
      disclosureId: id,
      receiptNo: row.receiptNo,
      buttons: renderDisclosureButtons(disclosure),
    });
  } catch (error) {
    // V-01(B)(2026-12-09): 전송된 조각이 **0개**면 `failed`(다음 폴링·스위퍼가 다시 시도),
    // 1개 이상이면 `partial_failed`(이미 간 본문을 중복시키지 않고 잔여만 복구).
    // 종전에는 무조건 `partial_failed`라 0개 실패가 "일부 배달"로 굳었다.
    const chunkState = await deliveredTelegramChunkState({ disclosureId: id, receiptNo: row.receiptNo })
      .catch(() => ({ messageId: null, sentChunks: 0, sentChunkTexts: [], totalChunks: 0, pendingChunkIds: [], missingChunkIndexes: [] }));
    const sentChunks = chunkState.sentChunks;
    const chunkPersistenceFailed = Boolean(
      error && typeof error === "object" && "persistenceFailed" in error
      && (error as { persistenceFailed?: unknown }).persistenceFailed,
    );
    await db.update(dartDisclosures).set({
      status: sentChunks > 0 ? "partial_failed" : "failed",
      dispatchStartedAt: null,
      ...(chunkPersistenceFailed ? { skipReason: SKIP_REASON_DISPATCH_UNKNOWN } : {}),
    }).where(eq(dartDisclosures.id, id));
    // 스위퍼는 `recordFailureEvent:false`로 조용히 돌지만, 실패가 보이지 않으면 운영자가 고칠 수 없다.
    // `admin_reprocess_failure`는 접수번호당 1행으로 모이므로 매 사이클 새 행이 쌓이지 않는다.
    const shouldRecord = options.recordFailureEvent !== false || options.trigger === "sweeper";
    if (shouldRecord) {
      const failureRecorded = await recordEvent({
        receiptNo: row.receiptNo,
        sourceIdentifiers: sourceIdentifiersFromReport(storedReportInput(row)),
        corpName: row.corpName,
        title: row.title,
        status: "failed",
        eventType: "admin_reprocess_failure",
        reason: `${options.trigger}: Telegram 발송 실패(${sentChunks}/${chunkState.totalChunks || "?"} 조각 전송): ${safeError(error)}`,
      });
      if (!failureRecorded && options.recordFailureEvent !== false) {
        throw new Error(`관리자 Telegram 재발송 실패 이력 저장 실패: 원래 오류 ${safeError(error)}`);
      }
    }
    throw error;
  }
  // 2026-12-08 ①: 본문은 게이트를 거친 저장값(위 ②의 재검사)으로 그린다. 발송한 그 본문·추출값을
  // `persistExtracted`로 남기되, 이미 정규화→게이트를 거친 값이라 재게이트는 하지 않는다
  // (`applyGuards:false`는 **우회가 아니라** 같은 문맥으로 이미 끝난 게이트의 중복 실행 금지다).
  const persisted = await persistExtracted(row, disclosure.extracted, {
    source: options.trigger,
    applyGuards: false,
    messageHtml: options.impactAssessment ? message : generatedHtml,
    rerenderBody: false,
    syncPowerMap: false,
    applyLedger: false,
    // V-09(2026-12-09): 전송 중 재파싱이 저장값을 바꿨수 있다 — 읽기 시점 사본이 덮어쓰면
    // 새 `gateIssues`·hold가 조용히 사라진다. 낙관적 잠금(CAS)으로 현 저장값과 같을 때만 쓴다.
    expectedExtracted: extractedSnapshot,
  });
  if (!persisted.updated) {
    // 발송은 이미 끝났다 — 저장 충돌로 예외를 던지면 운영자는 "실패"로 오인하고 다시 누른다.
    // 최신 재파싱 값이 우선이다(본문도 그 값으로 다시 그려져 있다).
    logger.warn(
      { id, receiptNo: row.receiptNo, trigger: options.trigger },
      "Resend extract save skipped: stored value changed by a concurrent reparse",
    );
  }
  if (messageIds.persistenceFailed) {
    await db.update(dartDisclosures).set({
      telegramMessageId: messageIds[0] ?? null,
      status: "partial_failed",
      dispatchStartedAt: null,
      skipReason: SKIP_REASON_DISPATCH_UNKNOWN,
    }).where(eq(dartDisclosures.id, id));
    await recordEvent({
      receiptNo: row.receiptNo,
      sourceIdentifiers: sourceIdentifiersFromReport(storedReportInput(row)),
      corpName: row.corpName,
      title: row.title,
      status: "failed",
      eventType: "admin_reprocess_failure",
      reason: `${options.trigger}: 텔레그램 청크 증거 저장에 실패해 깨끗한 sent로 마감하지 않았습니다. 운영자 확인 전에는 자동 재발송하지 않습니다.`,
    });
    return {
      ...blockedResult("blocked", ["chunk_persistence_failed"]),
      messageId: messageIds[0] ?? null,
    };
  }
  await db.update(dartDisclosures).set({
    telegramMessageId: messageIds[0] ?? null,
    sentAt: new Date(),
    status: "sent",
    dispatchStartedAt: null,
    skipReason: null,
    ...(options.impactAssessment
      ? {
        impactLevel: options.impactAssessment.level,
        impactReasons: options.impactAssessment.reasons,
      }
      : {}),
  }).where(eq(dartDisclosures.id, id));
  await db.update(dartBotSettings).set({ lastSentAt: new Date(), updatedAt: new Date() }).where(eq(dartBotSettings.id, 1));
  await recordEvent({
    receiptNo: row.receiptNo,
    sourceIdentifiers: sourceIdentifiersFromReport(storedReportInput(row)),
    corpName: row.corpName,
    title: row.title,
    status: "sent",
    eventType: "admin_reprocess_success",
    reason: options.releaseQuarantine
      ? `관리자가 검증 보류를 해제(${options.releaseQuarantine.actor}: ${options.releaseQuarantine.reason})하고 Telegram 메시지를 재발송했습니다.`
      : `${options.trigger}: 저장된 본문을 Telegram으로 재발송했습니다.`,
  }, { throwOnFailure: true });
  await resolveStaleFailureEvents(row.receiptNo);
  // 재발송이 끝났으면 이 공시의 옛 실패 조각도 닫혀야 실패 큐에 거짓 미해결로 남지 않는다.
  await resolveStaleTelegramChunkFailures({ disclosureId: id, receiptNo: row.receiptNo });
  return { outcome: "sent", id, receiptNo, messageId: messageIds[0] ?? null, reasons: [] };
}

/**
 * 관리자 재발송 — `dispatchStoredDisclosure`의 얇은 래퍼(기존 호출처 계약 유지).
 * 격리된 행은 **명시적 해제 없이는** 보내지 않고 오류로 알린다(화면이 그 문구를 보여 준다).
 */
export async function resendStoredDisclosure(
  id: number,
  options: { recordFailureEvent?: boolean; impactAssessment?: ImpactAssessment; releaseQuarantine?: { actor: string; reason: string } | null } = {},
): Promise<void> {
  const result = await dispatchStoredDisclosure(id, {
    trigger: "admin_resend",
    recordFailureEvent: options.recordFailureEvent,
    impactAssessment: options.impactAssessment,
    allowRedelivery: true,
    releaseQuarantine: options.releaseQuarantine ?? null,
  });
  if (result.outcome === "quarantined") {
    throw new Error(`검증 보류(격리) 사유가 남아 있어 발송하지 않았습니다: ${result.reasons.join(", ")}. 격리를 명시적으로 해제한 뒤 다시 시도하세요.`);
  }
  if (result.outcome === "blocked") {
    if (result.reasons.includes("body_defect")) {
      throw new Error(
        `발송 본문에 빈값 오표기(${result.reasons.filter((reason) => reason !== "body_defect").join(", ")})가 있어 재발송하지 않았습니다. `
        + "재파싱으로 본문을 고친 뒤 다시 시도하세요.",
      );
    }
    if (result.reasons.includes("unverified_legacy")) {
      throw new Error("게이트 도입 전에 저장된 값이라 재발송이 차단되었습니다. 공시 재파싱을 먼저 실행해 주세요.");
    }
    if (result.reasons.includes("partial_chunks_unrecoverable")) {
      throw new Error("일부 조각만 배달된 상태이며 저장된 본문으로 누락 조각을 다시 만들 수 없습니다. 원문 재처리가 필요합니다.");
    }
    if (result.reasons.includes("dispatch_attempts_exhausted")) {
      throw new Error(`발송 시도 상한(${DISCLOSURE_DISPATCH_MAX_ATTEMPTS}회)에 닿아 종결된 공시입니다. 재파싱으로 값을 갱신한 뒤 다시 시도하세요.`);
    }
    if (result.reasons.includes("chunk_persistence_failed")) {
      throw new Error("텔레그램 청크 증거 저장에 실패해 발송 결과를 확정할 수 없습니다. 운영자 확인이 필요합니다.");
    }
    if (result.reasons.includes("partial_chunks_body_mismatch")) {
      throw new Error("이미 배달된 조각과 지금 본문이 다른 판본이라 누락 조각을 보내지 않았습니다. 두 판본이 섞이지 않도록 원문 재처리가 필요합니다.");
    }
    throw new Error("다른 실행이 이미 발송 중이거나 발송한 공시입니다.");
  }
}

/**
 * 같은 접수번호에 이미 발송된 조각 상태(CP-02, 2026-12-09).
 *
 * 왜 조각 **수**인가 — 종전에는 `sent` 조각이 하나라도 있으면 `sent`로 마감해(대표 id만 돌려줌),
 * 3조각 중 1조각만 간 공시가 "발송 완료"로 둔갑하고 나머지 조각은 영구 미발송으로 남았다.
 * 이제 서로 다른 `sent` `chunk_index` 수와 `total_chunks`를 함께 돌려줘 호출부가 판단한다.
 */
export type DeliveredTelegramChunkState = {
  /** 가장 앞 `sent` 조각의 메시지 id(공시 행 대표 id). 없으면 null. */
  messageId: number | null;
  /** 서로 다른 `chunk_index`의 sent 조각 수. */
  sentChunks: number;
  /** 이미 나간 조각의 인덱스·본문 — 다시 쪼갠 본문과 대조한다(계열 3, 본문 동일성). */
  sentChunkTexts: Array<{ index: number; text: string }>;
  /** 이 접수번호의 총 조각 수(조각 행의 최대값). */
  totalChunks: number;
  /** 다시 보내야 할 실패·해제 조각 id(인덱스 순). */
  pendingChunkIds: number[];
  /**
   * **조각 행 자체가 없는** 인덱스(V-01(A)). 행이 없으면 `pendingChunkIds`로 재전송할 수 없어
   * `sentChunks < totalChunks`인데도 "보낼 것이 없다"로 보였다. 본문 재분할 또는 실패 고정의 근거다.
   */
  missingChunkIndexes: number[];
};

/** 시험 발송 조각을 실제 공시 조각으로 세지 않는다(V-08). 옛 행(message_type NULL)은 공시 조각이다. */
function notTestChunkCondition() {
  return sql`coalesce(${dartTelegramChunks.messageType}, 'disclosure') <> 'test_disclosure'`;
}

export async function deliveredTelegramChunkState(target: {
  disclosureId?: number | null;
  receiptNo?: string | null;
}): Promise<DeliveredTelegramChunkState> {
  const scope = [];
  if (typeof target.disclosureId === "number" && Number.isFinite(target.disclosureId)) {
    scope.push(eq(dartTelegramChunks.disclosureId, target.disclosureId));
  }
  const receiptNo = (target.receiptNo ?? "").trim();
  if (receiptNo) scope.push(eq(dartTelegramChunks.receiptNo, receiptNo));
  if (scope.length === 0) return { messageId: null, sentChunks: 0, sentChunkTexts: [], totalChunks: 0, pendingChunkIds: [], missingChunkIndexes: [] };
  const rows = await db.select({
    id: dartTelegramChunks.id,
    status: dartTelegramChunks.status,
    telegramMessageId: dartTelegramChunks.telegramMessageId,
    chunkIndex: dartTelegramChunks.chunkIndex,
    totalChunks: dartTelegramChunks.totalChunks,
    chunkText: dartTelegramChunks.chunkText,
  }).from(dartTelegramChunks)
    .where(and(or(...scope), notTestChunkCondition()))
    .orderBy(asc(dartTelegramChunks.chunkIndex), asc(dartTelegramChunks.id));
  const sent = rows.filter((row) => row.status === "sent" && typeof row.telegramMessageId === "number");
  const sentIndexes = new Set(sent.map((row) => row.chunkIndex));
  const totalChunks = rows.reduce((max, row) => Math.max(max, Number(row.totalChunks ?? 0)), 0);
  const pendingChunkIds: number[] = [];
  const missingChunkIndexes: number[] = [];
  for (let index = 0; index < totalChunks; index += 1) {
    if (sentIndexes.has(index)) continue;
    // 같은 인덱스에 여러 행이 있을 수 있다(재시도마다 새 행). `failed` 행만 `retryTelegramChunk`가 보낸다.
    // `resolved`(옛 실패를 닫은 행)는 다시 보내지 않으므로 누락 인덱스로 본다 — 본문 재분할로만 복구된다.
    const resendable = rows.find((row) => row.chunkIndex === index && row.status === "failed" && row.chunkText.trim().length > 0);
    if (resendable) pendingChunkIds.push(resendable.id);
    else missingChunkIndexes.push(index);
  }
  return {
    messageId: sent[0]?.telegramMessageId ?? null,
    sentChunks: sentIndexes.size,
    // 계열 3(2026-12-10): 이미 나간 조각의 **본문**을 함께 돌려준다. 조각 수만 같고 내용이 다른 본문을
    // 다시 쪼개 보내면 사용자에게 서로 다른 두 판본이 섞여 도착한다(V2-02b).
    sentChunkTexts: sent.map((row) => ({ index: row.chunkIndex, text: row.chunkText })),
    totalChunks,
    pendingChunkIds,
    missingChunkIndexes,
  };
}

/** 부분 배달된 공시의 **잔여 조각만** 다시 보낸다. 전체 본문 재발송은 이미 간 조각을 중복시킨다. */
async function resendPendingTelegramChunks(chunkIds: number[]): Promise<{ attempted: number; allSent: boolean }> {
  if (chunkIds.length === 0) return { attempted: 0, allSent: false };
  let attempted = 0;
  for (const chunkId of chunkIds) {
    attempted += 1;
    try {
      await retryTelegramChunk(chunkId);
    } catch (error) {
      logger.warn({ err: error, chunkId }, "Pending telegram chunk resend failed");
    }
  }
  const rows = await db.select({ status: dartTelegramChunks.status }).from(dartTelegramChunks)
    .where(inArray(dartTelegramChunks.id, chunkIds));
  return { attempted, allSent: rows.length === chunkIds.length && rows.every((row) => row.status === "sent") };
}

/**
 * 관리자 **명시적** 격리 해제 — 사유·작업자를 이벤트에 남기고 `queued`로 돌린다(발송은 하지 않는다).
 * `sent`를 덮어쓰지 않으며, 격리가 아닌 행은 그대로 둔다.
 */
export async function releaseStoredQuarantine(
  id: number,
  release: { actor: string; reason: string },
): Promise<{ released: boolean; status: string | null; reasons: string[] }> {
  const rows = await db.select().from(dartDisclosures).where(eq(dartDisclosures.id, id)).limit(1);
  const row = rows[0];
  if (!row) throw new Error("보고서를 찾을 수 없습니다.");
  const stored = row.extracted && typeof row.extracted === "object" ? row.extracted as ExtractedDisclosure : emptyExtracted;
  const blocking = quarantineReasons(stored.gateIssues);
  const defectCodes = storedMessageDefectCodes(row.messageHtml);
  const reasons = [
    ...blocking.map((issue) => issue.code),
    ...defectCodes.map((code) => `message_defect:${code}`),
  ];
  if (row.status !== "quarantined") {
    return { released: false, status: row.status, reasons };
  }
  await db.update(dartDisclosures).set({ status: "queued", dispatchStartedAt: null })
    .where(and(eq(dartDisclosures.id, id), eq(dartDisclosures.status, "quarantined")));
  // CP-07·V-04: 해제한 사유를 지문(code|field|checkedValue)으로 남긴다 — 발송 전 재검사가 같은 사유로
  // 곧바로 재격리하지 않고, 새 사유(파서·원문 변경)가 생겼을 때만 다시 막는다.
  // 본문 빈값 오표기(④)도 같은 방식으로 남겨야 "해제 → 재격리" 무한 루프가 닫힌다.
  await storeReleasedHolds(id, [...blocking, ...messageDefectReleaseTargets(defectCodes)]);
  await recordEvent({
    receiptNo: row.receiptNo,
    sourceIdentifiers: sourceIdentifiersFromReport(storedReportInput(row)),
    corpName: row.corpName,
    title: row.title,
    status: "released",
    eventType: "admin_quarantine_release",
    reason: `관리자가 검증 보류를 해제했습니다(${release.actor}): ${release.reason}${reasons.length > 0 ? ` — 남은 사유: ${reasons.join(", ")}` : ""}`,
  }, { throwOnFailure: true });
  return { released: true, status: "queued", reasons };
}

/**
 * 미발송 잔여 회수 스위퍼 (2026-12-08 ①) — `failed`·`queued`에 남은 **최근** 행을 다시 보낸다.
 *
 * 왜 —
 *   저장(`queued`)과 발송 사이에 프로세스가 죽거나 발송이 `failed`로 끝나면 다음 폴링이 그 행을
 *   "이미 저장된 공시"로 보고 건너뛰었다(같은 날짜 재수집은 중복 차단). 그 결과 행은 영원히
 *   미발송으로 남았다. 이 스위퍼가 그 창을 닫는다.
 *
 * 안전 장치 —
 *   · 최근 3일 접수분만 본다(오래된 실패를 배포 직후 몰아 보내지 않는다).
 *   · 한 번에 최대 5건, 격리·이미 발송(조각)·본문 오표기는 보내지 않는다(공통 발송 경로가 판단).
 */
export async function sweepUndeliveredDispatches(
  options: { now?: Date; max?: number } = {},
): Promise<{ attempted: number; sent: number; alreadySent: number; quarantined: number; blocked: number; failed: number }> {
  const now = options.now ?? new Date();
  const max = Math.max(1, Math.min(options.max ?? 5, 20));
  const since = new Date(now.getTime() - 3 * 86_400_000).toISOString().slice(0, 10);
  const result = { attempted: 0, sent: 0, alreadySent: 0, quarantined: 0, blocked: 0, failed: 0 };
  const current = await settings();
  if (!current.chatId) return result;
  const rows = await db.select({ id: dartDisclosures.id, status: dartDisclosures.status })
    .from(dartDisclosures)
    .where(and(
      // 2026-12-09 CP-04: 실시간 수집 중 채팅이 끊겨 `skipped`로 남은 행도 회수 대상이다.
      // (백필 스킵은 사유가 다르므로 여기서 제외되고, 다시 보내지 않는다.)
      or(
        inArray(dartDisclosures.status, ["queued", "failed"]),
        and(
          eq(dartDisclosures.status, "skipped"),
          eq(dartDisclosures.skipReason, SKIP_REASON_CHAT_DISCONNECTED_REALTIME),
        ),
      ),
      gte(dartDisclosures.reportDate, since),
      // 방금 저장된 행(이 사이클이 곱 보낼 행)은 건드리지 않는다 — 5분 지난 잔여만 회수한다.
      lt(dartDisclosures.createdAt, new Date(now.getTime() - 5 * 60_000)),
      sql`coalesce(${dartDisclosures.skipReason}, '') <> ${SKIP_REASON_DISPATCH_UNKNOWN}`,
      isNull(dartDisclosures.sentAt),
      isNull(dartDisclosures.telegramMessageId),
    ))
    .orderBy(desc(dartDisclosures.reportDate), desc(dartDisclosures.id))
    .limit(max * 3);
  for (const row of rows) {
    if (result.attempted >= max) break;
    if (row.status === "skipped") {
      // 선점 가능 상태로 되돌린다(사유가 실시간 채팅 단절인 행만 — 조건부 갱신).
      const requeued = await db.update(dartDisclosures)
        .set({ status: "queued", skipReason: null, dispatchStartedAt: null })
        .where(and(
          eq(dartDisclosures.id, row.id),
          eq(dartDisclosures.status, "skipped"),
          eq(dartDisclosures.skipReason, SKIP_REASON_CHAT_DISCONNECTED_REALTIME),
        ))
        .returning({ id: dartDisclosures.id });
      if (requeued.length === 0) continue;
    }
    try {
      const outcome = await dispatchStoredDisclosure(row.id, { trigger: "sweeper", recordFailureEvent: false });
      if (outcome.outcome === "sent") result.sent += 1;
      else if (outcome.outcome === "already_sent") result.alreadySent += 1;
      else if (outcome.outcome === "quarantined") result.quarantined += 1;
      else result.blocked += 1;
      // 계열 2(2026-12-10): 회당 예산은 **실제 발송 시도**만 쓴다. 격리·차단 판정은 예산을 쓰지 않는다 —
      // 종전에는 막힌 행이 앞에서 상한을 다 먹어 뒤의 정상 행이 영원히 나가지 못했다.
      if (sweepConsumesBudget(outcome.outcome)) result.attempted += 1;
    } catch (error) {
      result.failed += 1;
      result.attempted += 1;
      logger.warn({ err: error, id: row.id }, "Undelivered dispatch sweep failed");
    }
  }
  if (result.sent > 0 || result.failed > 0) {
    logger.info(result, "Undelivered dispatch sweep cycle");
  }
  return result;
}

/**
 * 현재 정책으로 영향도를 다시 계산해 저장만 한다(발송 없음).
 * 목록의 '정책 변경' 배지를 운영자가 확인하고 소거할 수 있게 하려면,
 * 재발송(Telegram 발송) 없이 판정만 갱신하는 경로가 필요하다.
 */
export async function syncStoredImpact(id: number): Promise<typeof dartDisclosures.$inferSelect> {
  const rows = await db.select().from(dartDisclosures).where(eq(dartDisclosures.id, id)).limit(1);
  const row = rows[0];
  if (!row) throw new Error("보고서를 찾을 수 없습니다.");
  const current = await settings();
  const reassessed = assessStoredImpact(row, current.impactPolicy);
  const updated = await db.update(dartDisclosures).set({
    impactLevel: reassessed.level,
    impactReasons: reassessed.reasons,
  }).where(eq(dartDisclosures.id, id)).returning();
  return updated[0] ?? row;
}

export type StoredImpactSyncPreview = {
  /** 영향도 판정을 다시 계산한 전체 공시 수 */
  scannedCount: number;
  /** 현재 정책 등급이 저장값과 달라 동기화 대상인 공시 수 */
  changedCount: number;
  /** 등급 전이별 건수(내림차순) */
  transitions: Array<{ from: string; to: string; count: number }>;
};

let storedImpactSyncRunning = false;

export function isStoredImpactSyncRunning(): boolean {
  return storedImpactSyncRunning;
}

/**
 * 목록의 '정책 변경' 배지는 저장된 등급과 현재 정책 판정이 다를 때 붙는다.
 * 건별 `/sync-impact` 를 수백 번 누르지 않도록 같은 규칙을 일괄로 계산한다(발송 없음).
 */
async function collectStoredImpactChanges() {
  const current = await settings();
  const changes: Array<{
    id: number;
    from: "normal" | "caution" | "urgent" | "pending";
    to: ImpactAssessment["level"];
    reasons: string[];
  }> = [];
  // D-036: WHERE를 JS 필터와 같은 조건으로 옮기고 키셋 페이지로 읽는다.
  // telegram_message_id=0은 JS 진리값으로는 미발송이라 <> 0까지 맞춘다(N2-4).
  let scannedCount = 0;
  let lastId = 0;
  for (;;) {
    const rows = await db.select({
      id: dartDisclosures.id,
      title: dartDisclosures.title,
      category: dartDisclosures.category,
      marketCap: dartDisclosures.marketCap,
      extracted: dartDisclosures.extracted,
      impactLevel: dartDisclosures.impactLevel,
    }).from(dartDisclosures)
      .where(and(
        gt(dartDisclosures.id, lastId),
        isNotNull(dartDisclosures.impactLevel),
        or(
          isNotNull(dartDisclosures.sentAt),
          and(isNotNull(dartDisclosures.telegramMessageId), sql`${dartDisclosures.telegramMessageId} <> 0`),
          eq(dartDisclosures.status, "sent"),
        ),
      ))
      .orderBy(asc(dartDisclosures.id))
      .limit(500);
    if (rows.length === 0) break;
    scannedCount += rows.length;
    lastId = rows[rows.length - 1]!.id;
    for (const row of rows) {
      if (row.impactLevel === null) continue;
      const reassessed = assessStoredImpact(row, current.impactPolicy);
      if (reassessed.level === row.impactLevel) continue;
      changes.push({
        id: row.id,
        from: row.impactLevel,
        to: reassessed.level,
        reasons: reassessed.reasons,
      });
    }
    if (rows.length < 500) break;
  }
  return { scannedCount, changes };
}

function summarizeImpactTransitions(
  changes: ReadonlyArray<{ from: string; to: string }>,
): StoredImpactSyncPreview["transitions"] {
  const counts = new Map<string, { from: string; to: string; count: number }>();
  for (const change of changes) {
    const key = `${change.from}->${change.to}`;
    const entry = counts.get(key) ?? { from: change.from, to: change.to, count: 0 };
    entry.count += 1;
    counts.set(key, entry);
  }
  return [...counts.values()].sort((left, right) => right.count - left.count);
}

export async function previewStoredImpactSync(): Promise<StoredImpactSyncPreview> {
  const { scannedCount, changes } = await collectStoredImpactChanges();
  return {
    scannedCount,
    changedCount: changes.length,
    transitions: summarizeImpactTransitions(changes),
  };
}

/**
 * 현재 정책 등급으로 저장값만 일괄 갱신한다. Telegram 발송·재수집은 하지 않는다.
 * 미리보기에서 본 건수가 그대로 바뀌었는지 확인할 수 있도록 갱신 건수를 돌려준다.
 */
export async function applyStoredImpactSync(): Promise<{
  scannedCount: number;
  changedCount: number;
  updatedCount: number;
  transitions: StoredImpactSyncPreview["transitions"];
}> {
  if (storedImpactSyncRunning) throw new Error("영향도 동기화가 이미 실행 중입니다.");
  storedImpactSyncRunning = true;
  try {
    const { scannedCount, changes } = await collectStoredImpactChanges();
    let updatedCount = 0;
    if (changes.length > 0) {
      // D-036: 500건 단위 VALUES 한 문장. 낙관적 조건(impact_level = from)은 유지한다.
      for (let offset = 0; offset < changes.length; offset += 500) {
        const chunk = changes.slice(offset, offset + 500);
        const values = chunk.map((_, index) =>
          `($${index * 4 + 1}::int, $${index * 4 + 2}::text, $${index * 4 + 3}::text, $${index * 4 + 4}::jsonb)`,
        ).join(", ");
        const params = chunk.flatMap((change) => [change.id, change.from, change.to, JSON.stringify(change.reasons)]);
        const result = await pool.query(
          `update public.dart_disclosures as d
              set impact_level = v.to_level, impact_reasons = v.reasons
             from (values ${values}) as v(id, from_level, to_level, reasons)
            where d.id = v.id and d.impact_level = v.from_level`,
          params,
        );
        updatedCount += result.rowCount ?? 0;
      }
    }
    return {
      scannedCount,
      changedCount: changes.length,
      updatedCount,
      transitions: summarizeImpactTransitions(changes),
    };
  } finally {
    storedImpactSyncRunning = false;
  }
}

export async function resendStoredDisclosureWithLatestImpact(
  id: number,
): Promise<typeof dartDisclosures.$inferSelect> {
  const rows = await db.select().from(dartDisclosures).where(eq(dartDisclosures.id, id)).limit(1);
  const row = rows[0];
  if (!row) throw new Error("보고서를 찾을 수 없습니다.");
  const current = await settings();
  const previous = {
    level: row.impactLevel ?? null,
    reasons: Array.isArray(row.impactReasons) ? row.impactReasons : [],
  };
  const reassessed = assessStoredImpact(row, current.impactPolicy);
  // 2026-12-08 ①: 최신 영향도 재발송도 공통 발송 경로(격리·선점·청크·본문 검사)를 탄다.
  const dispatched = await dispatchStoredDisclosure(id, {
    trigger: "resend_latest_impact",
    impactAssessment: reassessed,
    allowRedelivery: true,
  });
  if (dispatched.outcome === "quarantined") {
    throw new Error(`검증 보류(격리) 사유가 남아 있어 발송하지 않았습니다: ${dispatched.reasons.join(", ")}. 격리를 명시적으로 해제한 뒤 다시 시도하세요.`);
  }
  if (dispatched.outcome === "blocked") {
    throw new Error("다른 실행이 이미 발송 중이거나 발송한 공시입니다.");
  }
  await recordEvent({
    receiptNo: row.receiptNo,
    sourceIdentifiers: {
      ...sourceIdentifiersFromReport(storedReportInput(row)),
      impactReassessment: {
        previous,
        current: {
          level: reassessed.level,
          reasons: reassessed.reasons,
        },
      },
    },
    corpName: row.corpName,
    title: row.title,
    status: "reassessed",
    eventType: "impact_reassessment",
    reason: `최신 영향도 정책으로 재평가했습니다: ${previous.level ?? "미기록"} → ${reassessed.level}.`,
  }, { throwOnFailure: true });
  const refreshed = await db.select().from(dartDisclosures).where(eq(dartDisclosures.id, id)).limit(1);
  return refreshed[0] ?? row;
}

export type ReprocessAction = "auto" | "regenerate" | "resend";

async function withReprocessLock<T>(eventId: number, operation: () => Promise<T>): Promise<T> {
  const lockKey = String(eventId);
  const lockClient = await pool.connect();
  try {
    await lockClient.query("SELECT pg_advisory_lock($1::bigint)", [lockKey]);
    return await operation();
  } finally {
    try {
      await lockClient.query("SELECT pg_advisory_unlock($1::bigint)", [lockKey]);
    } catch (error) {
      logger.error({ err: error, eventId }, "DART reprocess advisory lock release failed");
    } finally {
      lockClient.release();
    }
  }
}

export async function reprocessEvent(
  id: number,
  action: ReprocessAction = "auto",
): Promise<typeof dartDisclosures.$inferSelect> {
  return withReprocessLock(id, () => reprocessEventLocked(id, action));
}

async function reprocessEventLocked(
  id: number,
  action: ReprocessAction,
): Promise<typeof dartDisclosures.$inferSelect> {
  const events = await db.select().from(dartEvents).where(eq(dartEvents.id, id)).limit(1);
  const event = events[0];
  if (!event) throw new Error("이벤트를 찾을 수 없습니다.");
  const sourceIdentifiers = event.sourceIdentifiers;
  let receiptNo = event.receiptNo;
  let sourceReport: DartReport | null = null;

  try {
    if (!receiptNo && sourceIdentifiers) {
      sourceReport = await findReportBySource(sourceIdentifiers);
      receiptNo = sourceReport?.receiptNo ?? null;
    }
    if (!receiptNo) {
      throw new Error(sourceIdentifiers
        ? "원천 식별정보로 DART 공시를 다시 찾지 못했습니다."
        : "접수번호와 원천 식별정보가 없어 DART 원문을 다시 찾을 수 없습니다.");
    }
    if (!event.receiptNo && receiptNo) {
      await db.update(dartEvents)
        .set({ receiptNo })
        .where(eq(dartEvents.id, id));
    }
    const existing = await db.select().from(dartDisclosures)
      .where(eq(dartDisclosures.receiptNo, receiptNo)).limit(1);
    if (existing[0]) {
      if (event.resolvedAt) return existing[0];
      // 원문 소멸(013)로 표시된 공시는 다시 읽어도 실패만 쌓인다 — 이벤트만 닫고 현재 값을 돌려준다.
      if (existing[0].sourceGoneAt) {
        await db.update(dartEvents).set({ resolvedAt: new Date() }).where(eq(dartEvents.id, id));
        await resolveStaleFailureEvents(receiptNo);
        return existing[0];
      }
      if (action === "resend") {
        await regenerateStoredDisclosure(existing[0].id, { recordFailureEvent: false, allowSourceFallback: true });
        await resendStoredDisclosure(existing[0].id, { recordFailureEvent: false });
      } else {
        await regenerateStoredDisclosure(existing[0].id, { recordFailureEvent: false });
      }
      await db.update(dartEvents).set({ resolvedAt: new Date() }).where(eq(dartEvents.id, id));
      // 같은 공시의 다른 미해결 실패·제외 이벤트도 함께 닫는다(단건 재처리 성공 = 공시 정상화).
      await resolveStaleFailureEvents(receiptNo);
      const refreshed = await db.select().from(dartDisclosures).where(eq(dartDisclosures.id, existing[0].id)).limit(1);
      return refreshed[0] ?? existing[0];
    }

    if (action !== "auto") {
      throw new Error("저장된 공시가 없어 재생성·재발송을 선택할 수 없습니다. 재수집으로 다시 시도해 주세요.");
    }

    const report = {
      receiptNo,
      corpCode: sourceIdentifiers?.corpCode ?? null,
      receiptDate: sourceIdentifiers?.receiptDate ?? null,
      reportDate: sourceIdentifiers?.reportDate ?? kstDate(),
      title: sourceIdentifiers?.title ?? event.title,
      corpName: sourceIdentifiers?.corpName ?? event.corpName,
      stockCode: sourceIdentifiers?.stockCode ?? null,
      filerName: sourceIdentifiers?.filerName ?? event.corpName,
      reportUrl: `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`,
      category: "자금조달",
    } satisfies DartReport;
    const reportToProcess = sourceReport ?? report;
    const disclosure = await processReport(reportToProcess);
    // 2026-12-09 2단계 본문 선별 — ELB·DLB·일반 회사채 실적보고서는 재처리에서도 저장·발송하지 않는다.
    if (disclosure.excludedFromCollection) {
      throw new Error(`본문 선별 제외 문서는 저장·발송하지 않습니다: ${disclosure.excludedFromCollection.reason}`);
    }
    const messageHtml = await renderDisclosureWithLedger(disclosure);
    const current = await settings();
    // 2026-12-07 P1-1: 재처리도 **저장 먼저** — 종전에는 발송 뒤 insert라, insert가 실패하면
    // 보낸 메시지가 DB에 없어 다음 실행이 같은 공시를 다시 보냈다.
    const storedForDispatch = await storeDisclosureForDispatch(disclosure, {
      keywords: [],
      messageHtml,
      source: "admin_reprocess",
    });
    const insertedByThisRequest = storedForDispatch.created;
    // 격리된 공시는 저장만 하고 발송하지 않는다 — **성공으로 닫지 않는다**(V-02(c)).
    // 종전에는 `admin_reprocess_success`를 쓰고 원 실패 이벤트를 `resolvedAt`으로 닫아, 미발송인데
    // 확인 필요 큐에서 사라졌다. 원 실패 이벤트를 미해결로 두고 사유를 알린다.
    if (storedForDispatch.quarantined) {
      throw new Error(
        `재처리에서 검증 보류(격리) 사유가 생겨 발송하지 않았습니다 — ${storedForDispatch.quarantineReasons.map((issue) => issue.code).join(", ")}. `
        + "원 실패 이벤트는 미해결로 남깁니다.",
      );
    }
    let status = "skipped";
    // 계열 3(2026-12-10): 재처리(신규·기존 행 모두)도 저장된 공시의 **단일 발송 경로**를 탄다.
    // 종전에는 이 함수가 ②격리·③조각·④본문·⑤선점을 손으로 다시 조립했다(공통 게이트와 병렬 구현).
    // 같은 함수가 둘이면 한쪽만 고쳐져 경로마다 판정이 갈라진다 — 검사 순서·차단 사유·이벤트 문구가
    // `dispatchStoredDisclosure` 한 곳에서만 결정되게 한다.
    if (current.chatId) {
      const dispatched = await dispatchStoredDisclosure(storedForDispatch.id, { trigger: "admin_reprocess" });
      if (dispatched.outcome === "sent" || dispatched.outcome === "already_sent") {
        status = "sent";
      } else if (dispatched.outcome === "quarantined") {
        // V-02(c): 사전 검사가 막았으면 발송도 성공 기록도 해결 처리도 하지 않는다.
        throw new Error(
          `재처리에서 검증 보류(격리) 사유가 생겨 발송하지 않았습니다 — ${dispatched.reasons.join(", ")}. `
          + "원 실패 이벤트는 미해결로 남깁니다.",
        );
      } else {
        throw new Error(
          `재처리 결과를 발송하지 않았습니다 — 사전 검사 차단: ${dispatched.reasons.join(", ")}. `
          + "원 실패 이벤트는 미해결로 남깁니다.",
        );
      }
    }
    // 발송하지 않는 경우(채팅 미연결·격리·사전 검사 미통과)는 `queued`로 남기지 않는다.
    if (status !== "sent") await markDisclosureSkipped(storedForDispatch.id, current.chatId ? null : SKIP_REASON_CHAT_DISCONNECTED_REALTIME);
    const result = (await db.select().from(dartDisclosures)
      .where(eq(dartDisclosures.id, storedForDispatch.id))
      .limit(1))[0];
    if (!result) throw new Error("재처리 결과를 저장하지 못했습니다.");
    // P2-3: 재처리로 게이트가 다시 돈 결과를 통합 표에 교체한다.
    projectDisclosureIssues(disclosure.receiptNo, disclosure.extracted, "admin_reprocess");
    if (process.env.NODE_ENV !== "test" && insertedByThisRequest) {
      void refreshPowerMapForDisclosure(result.id);
      void syncPowerMapEdgesForDisclosure(result.id);
    }
    if (!insertedByThisRequest) {
      await recordEvent({
        receiptNo,
        corpName: event.corpName,
        title: event.title,
        status: result.status,
        eventType: "admin_reprocess_success",
        reason: "관리자 요청으로 이미 저장된 공시를 확인해 재처리를 완료했습니다.",
        sourceIdentifiers: sourceIdentifiers ?? sourceIdentifiersFromReport(reportToProcess),
      }, { throwOnFailure: true });
      await db.update(dartEvents).set({ resolvedAt: new Date() }).where(eq(dartEvents.id, id));
      await resolveStaleFailureEvents(receiptNo);
      return result;
    }
    await attachTelegramChunks(disclosure.receiptNo, result.id);
    await recordEvent({
      receiptNo,
      corpName: event.corpName,
      title: event.title,
      status,
      eventType: "admin_reprocess_success",
      reason: `관리자 요청으로 ${event.status} 이벤트를 재처리했습니다.`,
      sourceIdentifiers: sourceIdentifiers ?? sourceIdentifiersFromReport(reportToProcess),
    }, { throwOnFailure: true });
    await db.update(dartEvents).set({ resolvedAt: new Date() }).where(eq(dartEvents.id, id));
    await resolveStaleFailureEvents(receiptNo);
    return result;
  } catch (error) {
    const failureRecorded = await recordEvent({
      receiptNo,
      corpName: event.corpName,
      title: event.title,
      status: "failed",
      eventType: "admin_reprocess_failure",
      reason: `관리자 재처리 실패: ${safeError(error)}`,
      sourceIdentifiers,
    });
    if (!failureRecorded) {
      throw new Error(`관리자 재처리 실패 이력 저장 실패: 원래 오류 ${safeError(error)}`);
    }
    throw error;
  }
}

export async function recordGeminiUsage(
  receiptNo: string | null,
  usage: GeminiUsageRecord,
  operation = "analyze_disclosure",
): Promise<void> {
  const createdAt = new Date();
  const values: GeminiUsageInsert = {
    receiptNo,
    operation,
    model: usage.model,
    inputTokens: usage.inputTokens,
    outputTokens: usage.outputTokens,
    totalTokens: usage.totalTokens,
    estimatedCostUsd: usage.estimatedCostUsd.toFixed(6),
    durationMs: usage.durationMs,
    status: usage.status,
    error: usage.error,
    createdAt,
  };
  try {
    await persistGeminiUsageValues(values);
  } catch (error) {
    const persistenceError = safeError(error);
    logger.error(
      { err: error, receiptNo, analysisStatus: usage.status },
      "Gemini usage persistence failed",
    );
    await recordEvent({
      receiptNo,
      corpName: "Gemini",
      title: "Gemini 사용량 기록",
      status: "failed",
      eventType: "gemini_usage_persistence_failure",
      reason: `Gemini 사용량 기록 저장 실패 (분석 결과 ${usage.status}): ${persistenceError}`,
      sourceIdentifiers: geminiUsageRecoverySource(values),
    });
  }
}

function geminiUsageRecoverySource(values: GeminiUsageInsert): DartEventSourceIdentifiers {
  const normalized = normalizeGeminiUsageValues(values);
  return {
    corpCode: null,
    stockCode: null,
    reportDate: null,
    receiptDate: null,
    filerName: null,
    corpName: null,
    title: null,
    geminiUsage: {
      operation: normalized.operation,
      model: normalized.model,
      inputTokens: normalized.inputTokens,
      outputTokens: normalized.outputTokens,
      totalTokens: normalized.totalTokens,
      estimatedCostUsd: Number(normalized.estimatedCostUsd),
      durationMs: normalized.durationMs,
      status: normalized.status === "failed" ? "failed" : "success",
      error: normalized.error,
      createdAt: normalized.createdAt.toISOString(),
    },
  };
}

function normalizeGeminiUsageValues(values: GeminiUsageInsert): NormalizedGeminiUsageValues {
  return {
    receiptNo: values.receiptNo ?? null,
    operation: values.operation ?? "analyze_disclosure",
    model: values.model ?? "unknown",
    inputTokens: values.inputTokens ?? 0,
    outputTokens: values.outputTokens ?? 0,
    totalTokens: values.totalTokens ?? 0,
    estimatedCostUsd: values.estimatedCostUsd ?? "0",
    durationMs: values.durationMs ?? 0,
    status: values.status ?? "success",
    error: values.error ?? null,
    createdAt: values.createdAt ?? new Date(),
  };
}

async function persistGeminiUsageValues(
  values: GeminiUsageInsert,
  matchCreatedAt = true,
): Promise<void> {
  const normalized = normalizeGeminiUsageValues(values);
  if (geminiUsagePersistenceForTests) {
    await geminiUsagePersistenceForTests(normalized);
    return;
  }
  const identity = JSON.stringify({
    receiptNo: normalized.receiptNo,
    operation: normalized.operation,
    model: normalized.model,
    inputTokens: normalized.inputTokens,
    outputTokens: normalized.outputTokens,
    totalTokens: normalized.totalTokens,
    estimatedCostUsd: normalized.estimatedCostUsd,
    durationMs: normalized.durationMs,
    status: normalized.status,
    error: normalized.error,
    createdAt: matchCreatedAt ? normalized.createdAt.toISOString() : null,
  });
  await db.transaction(async (tx) => {
    await tx.execute(sql`SELECT pg_advisory_xact_lock(hashtextextended(${identity}, 0))`);
    const receiptFilter = normalized.receiptNo === null
      ? isNull(dartGeminiUsage.receiptNo)
      : eq(dartGeminiUsage.receiptNo, normalized.receiptNo);
    const errorFilter = normalized.error === null
      ? isNull(dartGeminiUsage.error)
      : eq(dartGeminiUsage.error, normalized.error);
    const matchConditions = [
      receiptFilter,
      eq(dartGeminiUsage.operation, normalized.operation),
      eq(dartGeminiUsage.model, normalized.model),
      eq(dartGeminiUsage.inputTokens, normalized.inputTokens),
      eq(dartGeminiUsage.outputTokens, normalized.outputTokens),
      eq(dartGeminiUsage.totalTokens, normalized.totalTokens),
      eq(dartGeminiUsage.estimatedCostUsd, normalized.estimatedCostUsd),
      eq(dartGeminiUsage.durationMs, normalized.durationMs),
      eq(dartGeminiUsage.status, normalized.status),
      errorFilter,
    ];
    if (matchCreatedAt) {
      matchConditions.push(eq(dartGeminiUsage.createdAt, normalized.createdAt));
    }
    const existing = await tx.select({ id: dartGeminiUsage.id })
      .from(dartGeminiUsage)
      .where(and(...matchConditions))
      .limit(1);
    if (existing[0]) return;
    await tx.insert(dartGeminiUsage).values(normalized);
  });
}

export async function retryGeminiUsagePersistence(eventId: number): Promise<typeof dartEvents.$inferSelect> {
  return withReprocessLock(eventId, async () => {
    const rows = await db.select().from(dartEvents).where(eq(dartEvents.id, eventId)).limit(1);
    const event = rows[0];
    if (!event) throw new Error("이벤트를 찾을 수 없습니다.");
    if (event.eventType !== "gemini_usage_persistence_failure") {
      throw new Error("Gemini 사용량 기록 장애 이벤트가 아닙니다.");
    }
    if (event.resolvedAt) return event;
    const recovery = event.sourceIdentifiers?.geminiUsage;
    if (!recovery) throw new Error("재시도에 필요한 Gemini 사용량 원본이 없습니다.");
    const values: GeminiUsageInsert = {
      receiptNo: event.receiptNo,
      operation: recovery.operation,
      model: recovery.model,
      inputTokens: recovery.inputTokens,
      outputTokens: recovery.outputTokens,
      totalTokens: recovery.totalTokens,
      estimatedCostUsd: recovery.estimatedCostUsd.toFixed(6),
      durationMs: recovery.durationMs,
      status: recovery.status,
      error: recovery.error,
      createdAt: recovery.createdAt ? new Date(recovery.createdAt) : event.createdAt,
    };
    await persistGeminiUsageValues(values, Boolean(recovery.createdAt));
    const now = new Date();
    // 같은 접수번호의 다른 AI 사용량 기록 장애도 원인이 해소됐으므로 함께 닫는다.
    await db.update(dartEvents)
      .set({ resolvedAt: now })
      .where(and(
        eq(dartEvents.eventType, "gemini_usage_persistence_failure"),
        isNull(dartEvents.resolvedAt),
        event.receiptNo ? eq(dartEvents.receiptNo, event.receiptNo) : eq(dartEvents.id, eventId),
      ));
    const updated = await db.update(dartEvents)
      .set({ resolvedAt: now })
      .where(eq(dartEvents.id, eventId))
      .returning();
    return updated[0] ?? event;
  });
}

function safeError(error: unknown): string {
  const message = error instanceof DartDocumentError
    ? `[${error.kind}] ${error.message}`
    : error instanceof Error
      ? error.message
    : typeof error === "string"
      ? error
      : "처리 오류";
  const redacted = message
    .replace(/https?:\/\/\S+/gi, "[upstream]")
    .replace(/(?:key|token|secret|password|crtfc_key)=?[^\s&]*/gi, "$1=[redacted]")
    .slice(0, 500);
  // 저장소·SQL 오류는 원문(테이블·컬럼)을 화면으로 내보내지 않는다 — 요약만 남긴다.
  const storageSummary = summarizeStorageError(redacted);
  return storageSummary ?? redacted;
}

/**
 * 실시간 폴링(평일 1분·주말 15분)은 같은 공시 목록을 계속 다시 조회하므로
 * 같은 제외·스킵 건이 매분 새 이벤트 행으로 쌓여 대시보드 집계가 무한히 늘었다.
 * 제외·스킵은 같은 KST 날짜·이벤트 유형·접수번호·제목·상태·사유가 이미 기록돼
 * 있으면 새 행을 만들지 않고 기존 행을 그대로 둔다(멱등 기록).
 */
const idempotentEventStatuses = new Set(["excluded", "skipped"]);

/**
 * 같은 이벤트가 이미 기록됐는지 판정한다(순수 함수 — 2026-11-30).
 *
 * **확인 완료(`resolvedAt`)된 행도 '기록됨'으로 본다.**
 * 종전에는 `resolvedAt IS NULL` 조건으로 미해결 행만 찾아, 사용자가 '제외됨'·'건너뜀'을
 * '확인 완료'로 닫으면 다음 수집 주기(1분)에 같은 공시를 다시 보는 순간 기존 행이 보이지 않아
 * `확인 필요` 새 행을 또 만들었다(부활 버그, 2026-11-30 제보).
 * ─ '확인 취소'는 기존 행의 `resolvedAt`을 null로 되돌리므로 복원은 그대로 동작한다.
 */
export type IdempotentEventSignature = {
  receiptNo: string | null;
  title: string;
  status: string;
  eventType: string;
  reason: string;
  resolvedAt?: Date | null;
};

export function isDuplicateIdempotentEvent(
  existing: IdempotentEventSignature[],
  event: IdempotentEventSignature,
): boolean {
  return existing.some((row) => {
    if (row.eventType !== event.eventType) return false;
    if (row.status !== event.status) return false;
    if (row.reason !== event.reason) return false;
    if (event.receiptNo !== null) return row.receiptNo === event.receiptNo;
    // 접수번호가 없는 이벤트는 제목으로 같은 건인지 가른다.
    return row.receiptNo === null && row.title === event.title;
  });
}

async function eventAlreadyRecordedForReceipt(event: {
  receiptNo: string | null;
  title: string;
  status: string;
  eventType: DartEventType;
  reason: string;
}): Promise<boolean> {
  // 수집은 몇 분 주기로 같은 건을 다시 본다. 제목·시각을 조건에 넣으면 제목이 조금만 달라져도
  // 같은 접수번호·사유의 제외 이벤트가 주기마다 새 행으로 쌓인다.
  // 동일 (접수번호·사유·상태) 이벤트가 **해결 여부와 관계없이** 있으면 새 행을 만들지 않는다.
  const rows = await db.select({
    receiptNo: dartEvents.receiptNo,
    title: dartEvents.title,
    status: dartEvents.status,
    eventType: dartEvents.eventType,
    reason: dartEvents.reason,
    resolvedAt: dartEvents.resolvedAt,
  }).from(dartEvents).where(and(
    eq(dartEvents.eventType, event.eventType),
    eq(dartEvents.status, event.status),
    eq(dartEvents.reason, event.reason),
    event.receiptNo === null
      ? and(isNull(dartEvents.receiptNo), eq(dartEvents.title, event.title))
      : eq(dartEvents.receiptNo, event.receiptNo),
  )).limit(5);
  return isDuplicateIdempotentEvent(rows, {
    receiptNo: event.receiptNo,
    title: event.title,
    status: event.status,
    eventType: event.eventType,
    reason: event.reason,
  });
}

/**
 * 관리자 재생성·재발송·재수집이 성공하면 같은 공시의 예전 실패·제외 이벤트를 '해결'로 닫는다.
 * 원인을 고친 뒤(11-11 `isCorrection2`, 11-14 `isBondResale` TDZ 등)에도 대시보드의
 * '최근 오류 내역'에 빨간 미해결 항목으로 영원히 남아, 실제 장애와 구분되지 않았다.
 * 재처리 대상은 `failed`뿐 아니라 `excluded`도 포함하므로 둘 다 닫는다(11-18).
 */
const RESOLVABLE_STALE_EVENT_STATUSES = ["failed", "excluded"];

async function resolveStaleFailureEvents(receiptNo: string | null | undefined): Promise<void> {
  const target = (receiptNo ?? "").trim();
  if (!target) return;
  try {
    await db.update(dartEvents)
      .set({ resolvedAt: new Date() })
      .where(and(
        eq(dartEvents.receiptNo, target),
        inArray(dartEvents.status, RESOLVABLE_STALE_EVENT_STATUSES),
        isNull(dartEvents.resolvedAt),
      ));
  } catch (error) {
    // 해결 표시 실패는 본 작업(발송/재생성)을 되돌릴 이유가 아니다.
    logger.warn({ err: error, receiptNo: target }, "Failed to resolve stale failure events");
  }
}

/**
 * 2026-11-19 — 오래된 미해결 '실패' 이벤트 정리.
 * 원인을 고친 뒤(11-14 `isBondResale` TDZ, 901 인증키 만료 등)에도 3일 넘게 남아 있는 실패 이벤트는
 * 이미 같은 접수번호가 정상 저장·발송된 경우가 많다. 재처리 성공 시 닫는 규칙(resolveStaleFailureEvents)을
 * 기동 시 한 번 넓게 적용해, 대시보드의 '확인 필요'가 실제 장애와 구분되게 한다.
 * 같은 접수번호가 정상 저장(status='sent' 또는 메시지 본문 존재)된 경우만 닫으므로 추정으로 닫지 않는다.
 */
async function resolveStaleFailureEventsAtStartup(): Promise<void> {
  const result = await db.execute(sql`
    update dart_events e
       set resolved_at = now()
     where e.resolved_at is null
       and e.status = 'failed'
       and e.receipt_no is not null
       and e.created_at < now() - interval '3 days'
       and exists (
         select 1 from dart_disclosures d
          where d.receipt_no = e.receipt_no
            and (d.status = 'sent' or d.message_html is not null)
       )
  `);
  const resolved = Number((result as { rowCount?: number }).rowCount ?? 0);
  if (resolved > 0) {
    logger.info({ resolved }, "Stale failure events resolved at startup");
  }
}

async function recordEvent(
  event: {
    receiptNo?: string | null;
    sourceIdentifiers?: DartEventSourceIdentifiers | null;
    corpName: string;
    title: string;
    status: string;
    eventType?: DartEventType;
    reason: string;
  },
  options: { throwOnFailure?: boolean } = {},
): Promise<boolean> {
  const eventType = event.eventType ?? "collection";
  const title = event.title.slice(0, 500);
  const reason = event.reason.slice(0, 500);
  try {
    if (
      idempotentEventStatuses.has(event.status)
      && await eventAlreadyRecordedForReceipt({
        receiptNo: event.receiptNo ?? null,
        title,
        status: event.status.slice(0, 50),
        eventType,
        reason,
      })
    ) {
      return true;
    }
    // 재처리 실패는 접수번호당 1행으로 모은다(2026-11-30 사용자 지시).
    // 예전에는 재처리할 때마다 오류 문구가 조금씩 달라 새 행이 쌓여, 목록에 같은 공시가 여러 줄로 보였다.
    // 이미 같은 접수번호의 미해결 재처리 실패가 있으면 그 행의 사유·시각만 최신으로 바꾸고 새 행은 만들지 않는다.
    if (eventType === "admin_reprocess_failure" && event.receiptNo) {
      const updated = await db.update(dartEvents)
        .set({ status: event.status.slice(0, 50), reason, corpName: event.corpName.slice(0, 200), title, createdAt: new Date() })
        .where(and(
          eq(dartEvents.receiptNo, event.receiptNo),
          eq(dartEvents.eventType, "admin_reprocess_failure"),
          isNull(dartEvents.resolvedAt),
        ))
        .returning({ id: dartEvents.id });
      if (updated.length > 0) return true;
    }
    await db.insert(dartEvents).values({
      receiptNo: event.receiptNo ?? null,
      sourceIdentifiers: event.sourceIdentifiers ?? null,
      corpName: event.corpName.slice(0, 200),
      title,
      status: event.status.slice(0, 50),
      eventType,
      reason,
      // 재처리 '성공' 기록은 열린 문제가 아니라 이력이다. 예전에는 resolvedAt 없이 저장해
      // 재처리할 때마다 '관리자 요청으로 Gemini 분석을 재생성했습니다.' 행이 '확인 필요'에
      // 새로 쌓였다(재처리했는데 계속 확인 필요에 남는 원인, 2026-11-19 교정).
      resolvedAt: eventType === "admin_reprocess_success" ? new Date() : null,
    });
    return true;
  } catch (error) {
    logger.error({ err: error, status: event.status }, "DART event persistence failed");
    if (options.throwOnFailure) {
      throw new Error(`DART 이벤트 기록 저장 실패: ${safeError(error)}`);
    }
    return false;
  }
}

/**
 * 재파싱 잡이 DART 원문을 받지 못한 건을 이벤트로 남긴다(2026-11-20).
 *
 * 잡 진행 기록(items)은 메모리에 최근 80건만 남아 서버가 재시작하면 실패 접수번호가 사라진다.
 * 실패한 문서는 나중에 개별 재파싱이 필요하므로 접수번호·사유를 DB 이벤트로 보존한다.
 */
export async function recordDisclosureReparseFailureEvent(event: {
  receiptNo: string;
  corpName: string;
  title: string;
  reason: string;
}): Promise<boolean> {
  return recordEvent({
    receiptNo: event.receiptNo,
    corpName: event.corpName,
    title: event.title,
    status: "failed",
    eventType: "admin_reprocess_failure",
    reason: `저장 공시 재파싱 실패: ${event.reason}`,
  });
}

export function isDartCycleRunning(): boolean {
  return cycleRunning;
}

async function runScheduledDartCycles(): Promise<void> {
  if (cycleRunning) {
    pendingScheduledCycle = true;
    logger.warn("Scheduled DART cycle deferred because another cycle is running");
    return;
  }
  const dates = [...new Set([kstDate(), previousKoreanBusinessDate()])];
  let firstError: unknown = null;
  try {
    for (const date of dates) {
      try {
        await runDartCycle("scheduled", date);
      } catch (error) {
        firstError ??= error;
        logger.error({ err: error, date }, "Scheduled DART cycle for date failed");
      }
    }
    try {
      await runScheduledPowerMapOfficerRefresh();
    } catch (error) {
      logger.error({ err: error }, "Scheduled power-map ownership enrichment failed");
    }
    if (firstError) throw firstError;
  } finally {
    if (pendingScheduledCycle && !cycleRunning) {
      pendingScheduledCycle = false;
      await runScheduledDartCycles();
    }
    if (pendingScheduledSummary && !cycleRunning) {
      pendingScheduledSummary = false;
      await sendDailyDisclosureSummary();
    }
  }
}

export async function runDartCycle(
  reason = "scheduled",
  targetDate = kstDate(),
  maxReports = Number.POSITIVE_INFINITY,
  persistResults = true,
  randomize = false,
  retryOf: number | null = null,
  existingCollectionRunId: number | null = null,
  forceResend = false,
  suppressTelegram = false,
  options: {
    /** drain이 예약 시각을 확인하고 부른 대상 1건만 회수 게이트를 우회한다. */
    bypassRecoveryGateFor?: string;
    /** 사이클 마감(ms). 넘으면 남은 후보를 다음 사이클로 미룬다(realtime-poll 240초). */
    deadlineMs?: number;
  } = {},
): Promise<DartCycleResult> {
  if (cycleRunning) {
    if (existingCollectionRunId !== null) {
      await finishCollectionRun(existingCollectionRunId, {
        status: "failed",
        responseCount: 0,
        lastPage: null,
        failurePage: null,
        foundCount: 0,
        processedCount: 0,
        skippedCount: 0,
        excludedCount: 0,
        failedCount: 1,
        errorCode: "already_running",
        error: "수집이 이미 실행 중입니다.",
      });
    }
    return { found: 0, sent: 0, skipped: 0, failed: 0, failures: [] };
  }
  cycleRunning = true;
  const date = targetDate;
  const isRealtimePoll = reason === "realtime-poll";
  const isHeartbeatPoll = isRealtimePoll && (new Date().getMinutes() === 0 || new Date().getMinutes() === 30);
  const shouldLogCollectionRun = !isRealtimePoll || isHeartbeatPoll;
  let collectionRunId: number | null = existingCollectionRunId ?? (shouldLogCollectionRun ? await startCollectionRun(date, reason, retryOf) : null);
  let responseCount = 0;
  let lastPage = 0;
  let failurePage: number | null = null;
  let excludedCount = 0;
  let filterFailedCount = 0;
  let processedCount = 0;
  const failureReasons: string[] = [];
  try {
    const current = await settings();
    const chatId = suppressTelegram ? null : (current.chatId || (process.env.TELEGRAM_CHAT_ID ? String(process.env.TELEGRAM_CHAT_ID).trim() : null));
    const keywords = getKeywords(current);
    // 발송 중 프로세스가 죽어 `sending`에 남은 행을 먼저 되돌린다 — 그러지 않으면 그 공시는 영원히 다시 시도되지 않는다.
    await recoverStuckDispatches();
    // 2026-12-08 ①: 저장(`queued`)·발송 실패(`failed`)로 남은 최근 미발송 행을 회수한다.
    // 같은 날짜 재수집은 중복으로 건너뛰므로 이 스위퍼가 없으면 그 행은 영원히 미발송이다.
    if (persistResults && !suppressTelegram && reason !== "telegram-test") {
      try {
        await sweepUndeliveredDispatches();
      } catch (error) {
        logger.warn({ err: error }, "Undelivered dispatch sweep failed (cycle continues)");
      }
    }
    // `settings()` 폴백은 `as any`라 여기서 타입을 고정한다(저장 exclusions는 DartExclusionRule[]).
    const exclusionRules: DartExclusionRule[] = Array.isArray(current.exclusions) ? current.exclusions : [];
    const exclusions = exclusionRules
      .filter((rule) => rule && typeof rule === "object" && rule.enabled !== false)
      .map((rule) => ({ ...rule, value: String(rule.value ?? "").trim() }))
      .filter((rule) => rule.value);
    // 40개 개선안 1-2 — 원공시가 이미 DB에 있는 정정·철회는 제외 규칙을 우회해 수집한다.
    const hasKnownOriginal = async (event: { title: string; corpName: string; reportDate: string }): Promise<boolean> => {
      const base = event.title
        .replace(/\[[^\]]*\]/g, "")
        .replace(/^\s*정정\s*/u, "")
        .replace(/\s+/g, " ")
        .trim();
      if (base.length < 6) return false;
      try {
        const found = await pool.query(
          `select 1 from public.dart_disclosures
            where corp_name = $1 and report_date <= $2
              and replace(title, ' ', '') like '%' || replace($3, ' ', '') || '%'
            limit 1`,
          [event.corpName, event.reportDate, base.slice(0, 24)],
        );
        return (found.rowCount ?? 0) > 0;
      } catch (error) {
        // D-041 T1-1 의도된 trade-off: DB 조회 실패 시 true로 기울여 제외 규칙이
        // 정정 공시를 버리지 않게 한다. DB 장애 순간에는 제외 규칙을 우회해
        // 정정본이 수집·발송될 수 있으나, 중복은 기존 중복 차단이 막고
        // processReport도 같은 DB를 쓰므로 실해가 작다(N2-2).
        logger.warn({ err: error, corpName: event.corpName }, "hasKnownOriginal lookup failed; treating as known original");
        return true;
      }
    };
    const reports = await listMatchingReports(date, keywords, exclusions, (event) => {
      if (event.status === "excluded") excludedCount += 1;
      if (event.status === "failed") {
        filterFailedCount += 1;
        failureReasons.push(event.receiptNo
          ? `접수번호 ${event.receiptNo}: ${event.reason}`
          : event.reason);
      }
      void recordEvent(event);
    }, async (page, count) => {
      responseCount += count;
      lastPage = page;
      if (collectionRunId !== null) {
        await updateCollectionRunProgress(collectionRunId, responseCount, lastPage);
      }
    }, { includeExcludedCorrection: hasKnownOriginal });
    let sent = 0;
    let skipped = 0;
    let failed = 0;
    const failures: DartCycleResult["failures"] = [];
    const selectedReports = [...reports];
    if (!randomize) selectedReports.sort(compareReportDispatchOrder);
    if (randomize) {
      for (let index = selectedReports.length - 1; index > 0; index -= 1) {
        const randomIndex = Math.floor(Math.random() * (index + 1));
        [selectedReports[index], selectedReports[randomIndex]] = [selectedReports[randomIndex], selectedReports[index]];
      }
    }
    // B2-1: 후보를 앞에서 자르지 않는다. 상한은 실제 시도 건수 기준이며
    // realtime-poll 2곳에만 30건·240초가 명시로 넘어온다. 기본값은 무한이라
    // scheduled·startup-catchup·github-action 등 나머지 경로는 전량 처리한다.
    // 미룬 건 회수: 다음 realtime-poll(오늘) + 자정 전일 캐치업, 금요일 밤 미룬 건은
    // 다음 영업일 첫 scheduled 수집(전 영업일 포함·전량)이 회수한다.
    // 서버 재기동 시 startup-catchup이 보조 경로다.
    const candidateReports = selectedReports;
    const cycleStartedAt = Date.now();
    const gateBypassed = forceResend || reason === "admin-date" || reason === "admin-retry";
    const recoveryGateStates = gateBypassed
      ? new Map()
      : await listRecoveryGateStates(candidateReports.map((report) => report.receiptNo), "collect")
        .catch((error) => {
          logger.warn({ err: error }, "Recovery gate lookup failed; continuing without gate");
          return new Map();
        });
    // B2-a: 상한이 있는 비무작위 사이클만 본문 선별 제외 접수번호를 미리 읽는다.
    // 조회 실패 시 빈 집합으로 계속한다(기존 동작으로 돌아갈 뿐, 누락은 없다).
    const bodyExcludedReceipts = Number.isFinite(maxReports) && !randomize && !forceResend
      ? await listBodyExcludedReceipts(candidateReports.map((report) => report.receiptNo))
        .catch((error) => {
          logger.warn({ err: error }, "Body-excluded lookup failed; continuing without prefilter");
          return new Set<string>();
        })
      : new Set<string>();
    let attempted = 0;
    let deferred = 0;
    for (const report of candidateReports) {
      if (randomize && sent >= maxReports) break;
      // 수집 목록 필터를 우회한 경로(체인 수집·수동 재처리)로 들어온 시스템 제외 제목의
      // 마지막 안전판. 제목 정규화(접두어 제거) 후 판정하고, 저장·발송하지 않는다.
      if (isSystemExcludedTitle(report.title)) {
        excludedCount += 1;
        await recordEvent({
          receiptNo: report.receiptNo,
          sourceIdentifiers: sourceIdentifiersFromReport(report),
          corpName: report.corpName,
          title: report.title,
          status: "excluded",
          reason: "시스템 고정 제외(제목 정규화 후 판정)",
        });
        continue;
      }
      try {
        const exists = await db.select({
          id: dartDisclosures.id,
          telegramMessageId: dartDisclosures.telegramMessageId,
          sentAt: dartDisclosures.sentAt,
          status: dartDisclosures.status,
          skipReason: dartDisclosures.skipReason,
        }).from(dartDisclosures).where(eq(dartDisclosures.receiptNo, report.receiptNo)).limit(1);
        const isTelegramTest = reason === "telegram-test";
        const isBackfill = reason === "historical-backfill";
        const alreadySentToTelegram = Boolean(exists[0]?.telegramMessageId || exists[0]?.sentAt || exists[0]?.status === "sent");
        // 중복 차단은 `forceResend` 하나로만 결정한다. 예전에는 수동 수집(admin-date·admin-action)이면
        // 무조건 차단을 꺼 버려서 화면의 '미발송분만 수집'(기본값)이 하루치 전량 재발송이 됐다.
        const shouldSkipExisting = Boolean(exists[0] && (alreadySentToTelegram || isBackfill) && !forceResend && !isTelegramTest);
        if (shouldSkipExisting) {
          skipped += 1;
          if (!isRealtimePoll) {
            await recordEvent({
              receiptNo: report.receiptNo,
              sourceIdentifiers: sourceIdentifiersFromReport(report),
              corpName: report.corpName,
              title: report.title,
              status: "skipped",
              reason: isBackfill ? "already collected in database" : "duplicate receipt number",
            });
          }
          continue;
        }
        // 게이트가 심각 결함으로 격리한 공시는 관리자가 **명시적으로 해제**하기 전까지 처리하지 않는다.
        // 2026-12-08 ①: `forceResend`(일괄 재발송)도 격리를 우회하지 않는다 — 격리는 사유가 해소되거나
        // 운영자가 해제 기록을 남겨야 풀린다.
        if (exists[0]?.status === "quarantined" && !isTelegramTest) {
          skipped += 1;
          if (!isRealtimePoll) {
            await recordEvent({
              receiptNo: report.receiptNo,
              sourceIdentifiers: sourceIdentifiersFromReport(report),
              corpName: report.corpName,
              title: report.title,
              status: "skipped",
              reason: "검증 보류(격리) 상태 — 관리자 확인 전에는 발송하지 않습니다",
            });
          }
          continue;
        }
        // D-024 게이트: 회수 큐 예약 시각 전·exhausted 건은 자동 재시도하지 않는다.
        // 이벤트 행을 만들지 않고 실패로도 세지 않으며 skipped에만 센다.
        if (!gateBypassed && isRecoveryGateBlocked(
          recoveryGateStates.get(report.receiptNo),
          new Date(),
          options.bypassRecoveryGateFor ?? null,
        )) {
          skipped += 1;
          continue;
        }
        // B2-a: 재시도해도 결과가 같은 행은 상한을 먹지 않는다. 이벤트를 새로
        // 만들지 않고 skipped에만 센다(실시간 틱마다 같은 제외 기록이 쌓이지 않게).
        if (Number.isFinite(maxReports) && !randomize && !forceResend && !isTelegramTest
          && deterministicCycleSkipKind({
            existingStatus: exists[0]?.status,
            existingSkipReason: exists[0]?.skipReason,
            bodyExcluded: bodyExcludedReceipts.has(report.receiptNo),
            stockCode: report.stockCode,
          }) !== null) {
          skipped += 1;
          continue;
        }
        // B2-b: randomize(telegram-test)는 sent >= maxReports break가 상한 역할을
        // 하므로 시도 상한으로 미루지 않는다. 첫 후보가 제외·보류여도 다음을 시도한다.
        if (!randomize && shouldDeferCycleAttempt({
          attempted,
          maxReports,
          elapsedMs: Date.now() - cycleStartedAt,
          deadlineMs: options.deadlineMs ?? null,
        })) {
          deferred += 1;
          continue;
        }
        attempted += 1;
        if (collectionRunId === null) {
          collectionRunId = await startCollectionRun(date, reason, retryOf);
        }
        // 과거 백필은 AI 요약을 호출하지 않고 정형 요약만 쓴다(사용량·비용 보호).
        const disclosure = await processReport(report, {
          impactPolicy: current.impactPolicy,
          allowAiSummary: !isBackfill,
        });
        // 2026-12-09 2단계 본문 선별 — 증권발행실적보고서 중 ELB·DLB·ELS·DLS·일반 회사채는
        // 저장하지도, 발송하지도 않고 제외 기록만 남긴다(유증·CB 실적은 위에서 통과).
        if (disclosure.excludedFromCollection) {
          excludedCount += 1;
          await recordEvent({
            receiptNo: report.receiptNo,
            sourceIdentifiers: sourceIdentifiersFromReport(report),
            corpName: report.corpName,
            title: report.title,
            status: "excluded",
            reason: `본문 선별 제외: ${disclosure.excludedFromCollection.reason}`,
          });
          processedCount += 1;
          continue;
        }
        const messageHtml = await renderDisclosureWithLedger(disclosure);
        const isUnlisted = !report.stockCode || report.stockCode === "미상" || report.stockCode.trim() === "";
        const willSend = Boolean(chatId && !isUnlisted);
        /** 저장 결과 — 발송보다 먼저 남긴다(2026-12-07 P1-1). null이면 시험 발송이라 저장하지 않는다. */
        let stored: StoredForDispatch | null = null;
        if (persistResults) {
          stored = await storeDisclosureForDispatch(disclosure, {
            keywords,
            messageHtml,
            source: exists[0] ? "collect_update" : "collect_insert",
          });
          // 게이트가 심각(hold) 결함을 잡았으면 보내지 않는다 — 격리 상태로 남겨 관리자가 확인한다.
          // (info 노이즈는 격리 대상이 아니다: `quarantineReasons`가 severity='hold'만 고른다.)
          // 2026-12-08 ①: 일괄 재발송(`forceResend`)도 이 차단을 우회하지 않는다.
          if (stored.quarantined) {
            skipped += 1;
            await recordEvent({
              receiptNo: report.receiptNo,
              sourceIdentifiers: sourceIdentifiersFromReport(report),
              corpName: report.corpName,
              title: report.title,
              status: "skipped",
              reason: `검증 보류로 발송을 멈췄습니다: ${stored.quarantineReasons.map((issue) => issue.code).join(", ")}`,
            });
            processedCount += 1;
            continue;
          }
          // 관리자 강제 재발송은 이미 `sent`·`quarantined`인 행도 보낸다 — 선점이 가능하도록 `queued`로 되돌린다.
          if (forceResend) await requeueDisclosureForForceResend(stored.id);
        }
        let telegramMessageId: number | null = null;
        if (willSend && chatId) {
          // 2026-12-09 CP-01·CP-24: 선점 **직전** 공통 검사 — ③ 이미 간 조각(부분 배달 마감) +
          // ④ 본문 빈값 오표기. 관리자 재처리(`reprocessEvent`)도 같은 함수를 탄다.
          const asserted = await assertDispatchable({
            disclosureId: stored?.id ?? null,
            receiptNo: report.receiptNo,
            message: messageHtml,
            trigger: reason,
            event: {
              receiptNo: report.receiptNo,
              sourceIdentifiers: sourceIdentifiersFromReport(report),
              corpName: report.corpName,
              title: report.title,
            },
          });
          if (!asserted.ok) {
            skipped += 1;
            processedCount += 1;
            continue;
          }
          // 원자적 선점 — 다른 프로세스(수집기·서버 폴러)가 같은 행을 이미 보냈거나 보내는 중이면
          // 이 주자는 발송하지 않는다(중복 발송 차단).
          if (stored && !(await claimDisclosureForDelivery(stored.id, {
            allowDispatchUnknown: forceResend,
          }))) {
            skipped += 1;
            if (!isRealtimePoll) {
              await recordEvent({
                receiptNo: report.receiptNo,
                sourceIdentifiers: sourceIdentifiersFromReport(report),
                corpName: report.corpName,
                title: report.title,
                status: "skipped",
                reason: "다른 실행이 이미 발송 중이거나 발송했습니다(선점 실패)",
              });
            }
            processedCount += 1;
            continue;
          }
          const prefix = persistResults ? "" : "[테스트]\n";
          let messageIds: TrackedTelegramMessageResult;
          try {
            messageIds = await sendTrackedTelegramMessage({
              chatId,
              text: `${prefix}${messageHtml}`,
              disclosureId: stored?.id ?? null,
              receiptNo: report.receiptNo,
              messageType: persistResults ? "disclosure" : "test_disclosure",
              buttons: renderDisclosureButtons(disclosure),
            });
          } catch (error) {
            if (stored) {
              const chunkState = await deliveredTelegramChunkState({
                disclosureId: stored.id,
                receiptNo: report.receiptNo,
              }).catch((chunkError) => {
                // D-041 T1-3: 청크 상태를 모르면 이미 나간 조각이 있을 수 있어
                // failed가 아니라 partial_failed 쪽으로 기울인다(중복 발송 방지).
                logger.warn({ err: chunkError, receiptNo: report.receiptNo }, "Telegram chunk state lookup failed; treating as partial");
                return null;
              });
              const chunkPersistenceFailed = Boolean(
                error && typeof error === "object" && "persistenceFailed" in error
                && (error as { persistenceFailed?: unknown }).persistenceFailed,
              );
              await db.update(dartDisclosures).set({
                status: chunkState === null || (chunkState.sentChunks ?? 0) > 0 ? "partial_failed" : "failed",
                dispatchStartedAt: null,
                ...(chunkPersistenceFailed ? { skipReason: SKIP_REASON_DISPATCH_UNKNOWN } : {}),
              }).where(eq(dartDisclosures.id, stored.id));
            }
            throw error;
          }
          telegramMessageId = messageIds[0] ?? null;
          sent += 1;
          if (stored && messageIds.persistenceFailed) {
            await db.update(dartDisclosures).set({
              status: "partial_failed",
              dispatchStartedAt: null,
              telegramMessageId,
              skipReason: SKIP_REASON_DISPATCH_UNKNOWN,
            }).where(eq(dartDisclosures.id, stored.id));
            await recordEvent({
              receiptNo: report.receiptNo,
              sourceIdentifiers: sourceIdentifiersFromReport(report),
              corpName: report.corpName,
              title: report.title,
              status: "failed",
              reason: "텔레그램 청크 증거 저장에 실패해 깨끗한 sent로 마감하지 않았습니다. 운영자 확인 전에는 자동 재발송하지 않습니다.",
            });
          } else if (stored) {
            await markDisclosureSent(stored.id, telegramMessageId);
          }
          // 시험 발송(/test, persistResults=false)은 화면에 "저장·중복 기록에 반영하지 않았습니다"라고
          // 안내하면서도 sent 이벤트를 남겨 '일일 전송 현황'을 부풀렸다. 기록하지 않는다.
          if (persistResults && !messageIds.persistenceFailed) {
            await recordEvent({
              receiptNo: report.receiptNo,
              sourceIdentifiers: sourceIdentifiersFromReport(report),
              corpName: report.corpName,
              title: report.title,
              status: "sent",
              reason: exists[0] ? "Telegram message re-sent" : "Telegram message sent",
            });
            // 같은 접수번호가 정상 발송됐으면, 그 전에 남은 미해결 실패·제외 기록은 원인이 해소된 것이다.
            // (11-20 네트워크 실패 109건이 '전건 발송 완료' 뒤에도 미해결로 남아 KPI를 오판했다 — P0-3)
            await resolveStaleFailureEvents(report.receiptNo);
          }
        } else if (isUnlisted) {
          // 비상장사 발송 생략도 실행 집계에 포함해야 실행 이력과 이벤트 집계가 맞는다.
          skipped += 1;
          await recordEvent({
            receiptNo: report.receiptNo,
            sourceIdentifiers: sourceIdentifiersFromReport(report),
            corpName: report.corpName,
            title: report.title,
            status: "skipped",
            reason: "비상장사 텔레그램 발송 생략 (웹사이트 및 세력지도 전용 적재)",
          });
        } else {
          skipped += 1;
          // 2026-12-09 CP-04·CP-20: 채팅 미연결 스킵도 **출처를 구분**한다.
          //  · 백필(12-04 과거분 2,783건) = 의도된 미발송 — 다시 보내지도, 큐에 올리지도 않는다.
          //  · 실시간 수집분 = 재연결 후 반드시 보내야 하는 공시 — 스위퍼 대상이고 큐에 남는다.
          const disconnectReason = isBackfill ? SKIP_REASON_CHAT_DISCONNECTED : SKIP_REASON_CHAT_DISCONNECTED_REALTIME;
          await recordEvent({
            receiptNo: report.receiptNo,
            sourceIdentifiers: sourceIdentifiersFromReport(report),
            corpName: report.corpName,
            title: report.title,
            status: "skipped",
            reason: disconnectReason,
          });
        }
        if (persistResults && stored) {
          if (!willSend) {
            await markDisclosureSkipped(stored.id, isUnlisted
              ? SKIP_REASON_UNLISTED
              : (isBackfill ? SKIP_REASON_CHAT_DISCONNECTED : SKIP_REASON_CHAT_DISCONNECTED_REALTIME));
          }
          if (chatId) {
            await attachTelegramChunks(disclosure.receiptNo, stored.id);
          }
          // 정정·철회 공시를 원공시에 잇는다(40개 개선안 1-3). 실패해도 수집은 계속한다.
          if (process.env.NODE_ENV !== "test") {
            try {
              const linked = await linkCorrectionOrigin(pool, {
                id: stored.id,
                receiptNo: disclosure.receiptNo,
                corpCode: disclosure.corpCode ?? null,
                title: disclosure.title,
                reportDate: disclosure.reportDate,
                extracted: disclosure.extracted as unknown as Record<string, unknown>,
              });
              if (linked.originalId !== null) {
                logger.info({ receiptNo: disclosure.receiptNo, originalId: linked.originalId, matchedBy: linked.matchedBy }, "Correction linked to original disclosure");
              }
            } catch (error) {
              logger.warn({ err: error, receiptNo: disclosure.receiptNo }, "Correction link skipped");
            }
          }
          if (process.env.NODE_ENV !== "test") {
            // 세력지도 엣지·검증 사실 투영은 `storeDisclosureForDispatch`(persistExtracted)가 이미 돌렸다.
            // 여기서는 그 투영에 없는 것만 한다 — 세력지도 관계 흐름 보강과 자본 원장이다.
            void refreshPowerMapForDisclosure(stored.id);
            // 자본 원장(사채 회차·이벤트·검증) — 멱등 반영. 수집 CLI는 사이클 뒤 종료되므로 기다린다.
            await applyCapitalLedgerForDisclosure(pool, {
              corpCode: disclosure.corpCode ?? null,
              corpName: disclosure.corpName,
              stockCode: disclosure.stockCode,
            }, exists[0] ? "collect_update" : "collect_insert");
          }
          if (chatId) {
            await db.update(dartBotSettings).set({ lastSentAt: new Date(), updatedAt: new Date() })
              .where(eq(dartBotSettings.id, 1));
          }
        }
        processedCount += 1;
      } catch (error) {
        failed += 1;
        const reason = safeError(error);
        failures.push({
          receiptNo: report.receiptNo,
          corpName: report.corpName,
          title: report.title,
          reason,
        });
        failureReasons.push(`접수번호 ${report.receiptNo}: ${reason}`);
        await recordEvent({
          receiptNo: report.receiptNo,
          sourceIdentifiers: sourceIdentifiersFromReport(report),
          corpName: report.corpName,
          title: report.title,
          status: "failed",
           reason,
        });
        logger.error({ err: error, receiptNo: report.receiptNo, title: report.title }, "DART report processing failed");
        // P0-5(2026-12-05): 처리 실패를 회수 큐에 넣는다. 예전에는 이벤트만 남겨, 그날 마지막 폴링에서
        // 실패하면 행이 없어 재파싱·회수 대상이 되지 못하고 수동 백필 전까지 사라졌다(ROOT-PROBLEMS R11).
        try {
          const documentError = error instanceof DartDocumentError ? error : null;
          await enqueueRecovery({
            receiptNo: report.receiptNo,
            stage: "collect",
            corpName: report.corpName,
            title: report.title,
            failureKind: documentError ? documentError.kind : "report_processing_error",
            error: reason,
            // 영구 실패(013·014·retryable=false)는 처음부터 24시간 간격으로 둔다.
            permanent: Boolean(documentError && !documentError.retryable),
          });
        } catch (queueError) {
          logger.warn({ err: queueError, receiptNo: report.receiptNo }, "Recovery enqueue failed");
        }
      }
    }
    if (persistResults) {
      await db.update(dartBotSettings).set({ lastCycleAt: new Date(), updatedAt: new Date() }).where(eq(dartBotSettings.id, 1));
    }
    const totalFailed = failed + filterFailedCount;
    const runStatus: DartCollectionRunStatus = totalFailed > 0
      ? "failed"
      : responseCount === 0
        ? "empty"
        : "success";
    await finishCollectionRun(collectionRunId, {
      status: runStatus,
      responseCount,
      lastPage: lastPage || null,
      failurePage: null,
      foundCount: reports.length,
      processedCount,
      skippedCount: skipped,
      excludedCount,
      failedCount: totalFailed,
      errorCode: totalFailed > 0 ? "report_processing_error" : null,
      error: totalFailed > 0
        ? [...new Set(failureReasons.filter((reason) => reason.trim()))].join("\n")
          || `${totalFailed}건 처리 실패`
        : null,
    });
    logger.info({ reason, date, responseCount, found: reports.length, selected: attempted, deferred, processed: processedCount, excluded: excludedCount, sent, skipped, failed: totalFailed }, "DART cycle complete");
    return { found: reports.length, sent, skipped, failed, deferred, failures };
  } catch (error) {
    const classified = collectionErrorStatus(error);
    failurePage = error instanceof DartApiError ? error.page : null;
    if (collectionRunId === null) {
      collectionRunId = await startCollectionRun(date, reason, retryOf);
    }
    await finishCollectionRun(collectionRunId, {
      status: classified.status,
      responseCount,
      lastPage: lastPage || null,
      failurePage,
      foundCount: 0,
      processedCount,
      skippedCount: 0,
      excludedCount,
      failedCount: filterFailedCount + 1,
      errorCode: classified.code,
      error: safeError(error),
    });
    throw error;
  } finally {
    cycleRunning = false;
    // 자동 회수 큐 — 사이클이 **끝난 뒤**(cycleRunning=false) 예약된 실패 건을 재시도한다.
    // 예전에는 사이클 안에서 돌려, 행이 없는 수집 실패를 다시 수집하려 해도 `already_running`으로
    // 거절됐다. 발송 없는 재파싱·재수집 경로라 새 공시 알림이 중복되지 않는다.
    await drainRecoveryQueueSafely();
  }
}

async function drainRecoveryQueueSafely(): Promise<void> {
  try {
    const recovered = await drainRecoveryQueue(async (row) => {
      const stored = await db.select({ id: dartDisclosures.id })
        .from(dartDisclosures)
        .where(eq(dartDisclosures.receiptNo, row.receiptNo))
        .limit(1);
      if (stored[0]) {
        await refreshStoredDisclosureFromSource(stored[0].id, { replace: true });
        return;
      }
      // P0-5: 행이 없다 = 그 실행에서 수집 자체가 실패해 DB에 남지 못한 건.
      // 접수번호의 날짜로 목록을 다시 읽어 저장한다(중복 접수번호는 기존 규칙이 건너뛴다).
      if (row.stage === "collect") {
        const date = `${row.receiptNo.slice(0, 4)}-${row.receiptNo.slice(4, 6)}-${row.receiptNo.slice(6, 8)}`;
        await runDartCycle("recovery-collect", date, Number.POSITIVE_INFINITY, true, false, null, null, false, true, {
          bypassRecoveryGateFor: row.receiptNo,
        });
        const after = await db.select({ id: dartDisclosures.id })
          .from(dartDisclosures)
          .where(eq(dartDisclosures.receiptNo, row.receiptNo))
          .limit(1);
        if (!after[0]) throw new Error("recovery collect did not store the disclosure");
        return;
      }
      throw new Error("stored disclosure missing");
    });
    if (recovered.processed > 0) {
      logger.info(recovered, "Recovery queue drained");
    }
  } catch (recoveryError) {
    logger.warn({ err: recoveryError }, "Recovery queue drain failed");
  }
}

async function handleCommand(
  chatId: string,
  chatType: string | undefined,
  userId: string | null,
  chatLabel: string | null,
  text: string,
): Promise<void> {
  const current = await settings();
  const command = text.trim();
  if (command.startsWith("/start")) {
    const privateChat = chatType === "private" && Number(chatId) > 0;
    if (!privateChat) return;
    const sameOwner = current.ownerUserId && userId && current.ownerUserId === userId;
    const hasConnectedChat = Boolean(current.chatId);
    if (!hasConnectedChat && process.env.DART_ADMIN_PAIRING_CODE) {
      const pairingSecret = process.env.DART_ADMIN_PAIRING_CODE;
      const pairingToken = command.split(/\s+/)[1] ?? "";
      if (!pairingToken) {
        logger.warn({ chatId }, "Ignoring first Telegram pairing without an administrator pairing code");
        return;
      }
      const expected = createHmac("sha256", pairingSecret).update("dart-admin-pairing").digest("hex");
      const supplied = createHmac("sha256", pairingToken).update("dart-admin-pairing").digest("hex");
      if (!timingSafeEqual(Buffer.from(expected), Buffer.from(supplied))) {
        logger.warn({ chatId }, "Ignoring Telegram pairing with an invalid administrator pairing code");
        return;
      }
    }
    if (hasConnectedChat && current.chatId !== chatId && !current.ownerChatId) return;
    if (hasConnectedChat && !sameOwner && current.ownerChatId && current.ownerChatId !== chatId) return;
    const update: Record<string, unknown> = {
      ownerChatId: current.ownerChatId ?? chatId,
      ownerUserId: current.ownerUserId ?? userId,
      updatedAt: new Date(),
    };
    // Never replace an already connected group or private chat based on an
    // untrusted /start message. A private owner may be added alongside a
    // legacy group chat, but the delivery chat remains unchanged.
    if (!current.chatId) {
      update.chatId = chatId;
      update.chatType = "private";
      update.chatLabel = chatLabel ?? `Telegram ${chatId}`;
    }
    await db.update(dartBotSettings).set(update).where(eq(dartBotSettings.id, 1));
    await sendTelegramMessage(chatId, `DART 자금조달 공시 봇을 연결했습니다.\n기본 키워드 ${getKeywords(current).length}개로 제목을 감시합니다.`);
    return;
  }
  const isPrivateDeliveryChat = Number(chatId) > 0 && current.chatId === chatId;
  const allowed = (current.chatId === chatId || current.ownerChatId === chatId)
    && (isPrivateDeliveryChat
      ? (!current.ownerUserId || current.ownerUserId === userId)
      : Boolean(current.ownerUserId && current.ownerUserId === userId));
  if (!allowed) return;
  if (command === "/keywords") {
    await sendTelegramMessage(chatId, `현재 제목 매칭 키워드:\n${getKeywords(current).map((keyword) => `- ${keyword}`).join("\n")}`);
    return;
  }
  if (command.startsWith("/add ")) {
    const keyword = command.slice(5).trim();
    const rules = normalizeKeywordRules(current.keywords);
    const alreadyExists = rules.some((rule) => rule.value.toLocaleLowerCase() === keyword.toLocaleLowerCase());
    const keywords = keyword && keyword.length <= 100 && keyword !== "상장" && !alreadyExists
      ? [...rules, { id: Math.max(0, ...rules.map((rule) => rule.id)) + 1, value: keyword, enabled: true, isDefault: false }]
      : rules;
    await db.update(dartBotSettings).set({ keywords, updatedAt: new Date() }).where(eq(dartBotSettings.id, 1));
    await sendTelegramMessage(chatId, keyword ? `키워드를 추가했습니다: ${keyword}` : "추가할 키워드를 입력해 주세요. 예: /add 교환사채");
    return;
  }
  if (command === "/run") {
    await sendTelegramMessage(chatId, "오늘 공시를 수집하고 있습니다. 새 공시가 있으면 이어서 보냅니다.");
    const result = await runDartCycle("telegram-command");
    const failureLines = result.failures.length > 0
      ? `\n처리 오류:\n${result.failures.map((item) => `- ${item.corpName} / ${item.title}`).join("\n")}`
      : "";
    await sendTelegramMessage(
      chatId,
      `수집 완료: ${result.found}건 확인, ${result.sent}건 발송, ${result.skipped}건 중복 제외, ${result.failed}건 처리 오류${failureLines}`,
    );
    return;
  }
  if (command === "/test") {
    const date = previousKoreanBusinessDate();
    await sendTelegramMessage(chatId, `${date} 전 영업일 공시 중 조건에 맞는 1건을 테스트 발송합니다.`);
    const result = await runDartCycle("telegram-test", date, 1, false, true);
    await sendTelegramMessage(chatId, result.sent > 0 ? "테스트 공시를 발송했습니다. 저장·중복 기록에는 반영하지 않았습니다." : "전 영업일에 조건에 맞는 공시가 없습니다.");
    return;
  }
  if (command === "/status") {
    const latest = await db.select().from(dartDisclosures).orderBy(desc(dartDisclosures.createdAt)).limit(1);
    await sendTelegramMessage(chatId, `상태: ${polling ? "정상 수신 중" : "수신 대기"}\n수집 예약: 매일 15:40 / 20:10 (한국시간)\n공시 모음: 매일 21:30 (한국시간)\n최근 공시: ${latest[0]?.title ?? "없음"}`);
  }
}

async function pollTelegram(): Promise<void> {
  if (polling) return;
  polling = true;
  pollingAbortController = new AbortController();
  setTelegramPollingState({
    phase: "starting",
    startedAt: telegramPollingState.startedAt ?? new Date().toISOString(),
  });
  try {
    const acquired = await acquireTelegramPollingLock();
    if (!acquired) {
      setTelegramPollingState({
        phase: "standby",
        lastError: null,
        consecutiveFailures: 0,
      });
      logger.warn({ instanceId: telegramPollingState.instanceId }, "Telegram polling is in standby because another instance owns the lock");
      scheduleTelegramPollingRetry(TELEGRAM_POLLING_RETRY_MS);
      return;
    }

    await restoreOpenTelegramPollingIncident();
    setTelegramPollingState({ phase: "running" });
    while (polling && !pollingAbortController.signal.aborted) {
      try {
        const updates = await getTelegramUpdates(updateOffset, pollingAbortController.signal);
        if (pollingAbortController.signal.aborted) break;
        await markTelegramPollingRecovered();
        for (const update of updates) {
          updateOffset = Math.max(updateOffset, update.update_id + 1);
          const chatId = update.message?.chat?.id;
          const text = update.message?.text;
          if (chatId && text) {
            try {
              await handleCommand(
                String(chatId),
                update.message?.chat?.type,
                update.message?.from?.id ? String(update.message.from.id) : null,
                update.message?.chat?.title ?? update.message?.chat?.username ?? null,
                text,
              );
            } catch (error) {
              logger.error({ err: error }, "Telegram command failed");
            }
          }
        }
      } catch (error) {
        if (pollingAbortController.signal.aborted) break;
        if (error instanceof TelegramPollingError && error.kind === "conflict") {
          await markTelegramPollingError(error.message, "conflict");
          logger.warn({
            err: error,
            instanceId: telegramPollingState.instanceId,
            phase: telegramPollingState.phase,
          }, "Telegram polling conflict detected; releasing lock and retrying later");
          break;
        }
        const message = safeError(error);
        await markTelegramPollingError(message, "error");
        logger.error({
          err: error,
          instanceId: telegramPollingState.instanceId,
          consecutiveFailures: telegramPollingState.consecutiveFailures,
        }, "Telegram polling failed; will retry");
        await new Promise((resolve) => setTimeout(resolve, TELEGRAM_POLLING_TRANSIENT_RETRY_MS));
      }
    }
  } catch (error) {
    if (!pollingAbortController.signal.aborted) {
      const message = safeError(error);
      await markTelegramPollingError(message, "error");
      logger.error({
        err: error,
        instanceId: telegramPollingState.instanceId,
      }, "Telegram polling startup failed; will retry");
    }
  } finally {
    polling = false;
    await releaseTelegramPollingLock();
    if (telegramPollingState.phase === "starting" || telegramPollingState.phase === "running") {
      setTelegramPollingState({ phase: "stopped" });
    }
    if (botStarted && !pollingAbortController?.signal.aborted) {
      if (telegramPollingState.phase === "conflict") {
        const backoffMultiplier = Math.max(1, 2 ** Math.min(telegramPollingState.consecutiveFailures - 1, 3));
        const backoffMs = Math.min(TELEGRAM_POLLING_RETRY_MS * backoffMultiplier, 120_000);
        scheduleTelegramPollingRetry(backoffMs);
      } else if (telegramPollingState.phase === "error") {
        scheduleTelegramPollingRetry(TELEGRAM_POLLING_TRANSIENT_RETRY_MS);
      }
    }
  }
}

async function scheduleNextCycle(): Promise<void> {
  const current = await settings();
  const schedule = current.schedule ?? DEFAULT_SCHEDULE;
  if (schedule.enabled === false) return;
  const delay = nextScheduledDelay(schedule.collectionTimes, schedule.weekdaysOnly);
  if (delay === null) return;
  schedulerTimer = setTimeout(() => {
    void runScheduledDartCycles()
      .catch((error) => logger.error({ err: error }, "Scheduled DART cycle failed"))
      .finally(() => { void scheduleNextCycle(); });
  }, delay);
  logger.info({ nextInMinutes: Math.round(delay / 60_000), timeZone: KST_TIME_ZONE }, "DART cycle scheduled");
}

async function scheduleNextSummary(): Promise<void> {
  const current = await settings();
  const schedule = current.schedule ?? DEFAULT_SCHEDULE;
  if (schedule.summaryEnabled === false) return;
  const delay = nextScheduledDelay([schedule.summaryTime], schedule.weekdaysOnly);
  if (delay === null) return;
  summarySchedulerTimer = setTimeout(() => {
    if (cycleRunning) {
      pendingScheduledSummary = true;
      logger.warn("Scheduled DART summary deferred because a cycle is running");
      void scheduleNextSummary();
      return;
    }
    const trySendSummary = async (attempt = 1): Promise<void> => {
      try {
        await sendDailyDisclosureSummary();
        void scheduleNextSummary();
      } catch (error) {
        logger.error({ err: error, attempt }, "Daily DART summary failed");
        if (attempt < 3) {
          logger.info({ attempt, nextInMs: 60_000 }, "Retrying daily DART summary in 1 minute...");
          setTimeout(() => { void trySendSummary(attempt + 1); }, 60_000);
          return;
        }
        void recordEvent({ corpName: "DART", title: "일일 요약", status: "failed", reason: safeError(error) });
        void scheduleNextSummary();
      }
    };
    void trySendSummary();
  }, delay);
  logger.info({ nextInMinutes: Math.round(delay / 60_000), timeZone: KST_TIME_ZONE }, "DART summary scheduled");
}

async function hasUsableCollectionRun(date: string, scheduleTimes: string[] = [], now = new Date()): Promise<boolean> {
  const today = kstDate(now);
  const rows = await db.select({
    status: dartCollectionRuns.status,
    finishedAt: dartCollectionRuns.finishedAt,
    startedAt: dartCollectionRuns.startedAt,
  }).from(dartCollectionRuns)
    .where(eq(dartCollectionRuns.requestedDate, date))
    .orderBy(desc(dartCollectionRuns.id));

  const successfulRuns = rows.filter((r) => r.status === "success" || r.status === "empty");
  if (successfulRuns.length === 0) return false;

  // Past dates: one successful run is completely sufficient
  if (date !== today) return true;

  // For TODAY: today is dynamic because disclosures are continuously submitted.
  const latestSuccess = successfulRuns[0];
  const lastFinished = latestSuccess.finishedAt ?? latestSuccess.startedAt;
  if (!lastFinished) return false;

  // If a run finished less than 15 minutes ago, consider it usable to avoid spamming
  const elapsedMs = now.getTime() - new Date(lastFinished).getTime();
  if (elapsedMs < 15 * 60 * 1000) return true;

  // Check if any scheduled collection time has passed since the last successful run
  const clock = kstClock(now);
  const currentMinutes = clock.hour * 60 + clock.minute;
  const passedScheduledTimes = scheduleTimes.filter((time) => {
    const [h, m] = time.split(":").map(Number);
    return Number.isFinite(h) && Number.isFinite(m) && h * 60 + m <= currentMinutes;
  });

  if (passedScheduledTimes.length === 0) {
    return true;
  }

  const lastPassedTimeStr = [...passedScheduledTimes].sort().reverse()[0];
  const [lpHour, lpMinute] = lastPassedTimeStr.split(":").map(Number);
  const scheduledMinutes = lpHour * 60 + lpMinute;

  const lastSuccessClock = kstClock(new Date(lastFinished));
  const lastSuccessMinutes = lastSuccessClock.hour * 60 + lastSuccessClock.minute;

  return lastSuccessMinutes >= scheduledMinutes;
}

async function hasSentDigest(date: string): Promise<boolean> {
  const rows = await db.select({
    status: dartDigestRuns.status,
  }).from(dartDigestRuns)
    .where(eq(dartDigestRuns.digestDate, date))
    .limit(1);
  return rows[0]?.status === "sent";
}

function scheduledTimeReached(times: string[], now = new Date()): boolean {
  const clock = kstClock(now);
  const currentMinutes = clock.hour * 60 + clock.minute;
  return times.some((time) => {
    const [hour, minute] = time.split(":").map(Number);
    return Number.isFinite(hour) && Number.isFinite(minute)
      && hour * 60 + minute <= currentMinutes;
  });
}

async function runStartupCatchup(): Promise<void> {
  const current = await settings();
  const schedule = current.schedule ?? DEFAULT_SCHEDULE;
  const today = kstDate();
  const previousDate = previousKoreanBusinessDate();
  const now = new Date();

  if (schedule.enabled !== false) {
    const datesToCollect: string[] = [];
    // 감사 C-1: '평일만 실행'이면 주말·공휴일에는 오늘치 배치·캐치업을 돌지 않는다.
    const todayIsBusinessDay = schedule.weekdaysOnly === false || !isNonBusinessDay(today);
    if (
      todayIsBusinessDay
      && scheduledTimeReached(schedule.collectionTimes, now)
      && !(await hasUsableCollectionRun(today, schedule.collectionTimes, now))
    ) {
      datesToCollect.push(today);
    }
    if (!(await hasUsableCollectionRun(previousDate))) {
      datesToCollect.push(previousDate);
    }
    for (const date of datesToCollect) {
      try {
        await runDartCycle("startup-catchup", date);
      } catch (error) {
        logger.error({ err: error, date }, "Startup DART catch-up failed");
      }
    }
  }

  if (schedule.summaryEnabled !== false) {
    const datesToSummarize: string[] = [];
    if (
      scheduledTimeReached([schedule.summaryTime], now)
      && !(await hasSentDigest(today))
    ) {
      datesToSummarize.push(today);
    }
    if (!(await hasSentDigest(previousDate))) {
      datesToSummarize.push(previousDate);
    }
    for (const date of datesToSummarize) {
      try {
        await sendDailyDisclosureSummary(date);
      } catch (error) {
        logger.error({ err: error, date }, "Startup DART summary catch-up failed");
      }
    }
  }
}

export function reloadDartSchedule(): void {
  if (schedulerTimer) clearTimeout(schedulerTimer);
  if (summarySchedulerTimer) clearTimeout(summarySchedulerTimer);
  if (catchupWatchdogTimer) {
    clearInterval(catchupWatchdogTimer);
    catchupWatchdogTimer = undefined;
  }
  if (realtimePollTimer) {
    clearTimeout(realtimePollTimer);
    realtimePollTimer = undefined;
  }
  schedulerTimer = undefined;
  summarySchedulerTimer = undefined;
  if (!botStarted) return;
  void scheduleNextCycle().catch((error) => logger.error({ err: error }, "DART schedule refresh failed"));
  void scheduleNextSummary().catch((error) => logger.error({ err: error }, "DART summary schedule refresh failed"));
  startCatchupWatchdog();
  startRealtimePoller();
}

async function cleanupStaleCollectionRuns(allOnStartup = false): Promise<void> {
  try {
    const threshold = allOnStartup ? new Date() : new Date(Date.now() - 10 * 60 * 1000);
    const updated = await db.update(dartCollectionRuns).set({
      status: "failed",
      error: allOnStartup ? "서버 재기동으로 인해 이전 실행이 중단됨 (자동 정리)" : "10분 이상 응답이 없어 타임아웃 처리됨 (자동 정리)",
      errorCode: "server_interrupted",
      finishedAt: new Date(),
    }).where(and(
      eq(dartCollectionRuns.status, "running"),
      lt(dartCollectionRuns.startedAt, threshold),
    ));
    logger.info({ updated, allOnStartup }, "Cleaned up stale running DART collection runs");
  } catch (error) {
    logger.error({ err: error }, "Failed to clean up stale collection runs");
  }
}

export async function stopDartBot(): Promise<void> {
  botStarted = false;
  polling = false;
  stopKoreanHolidayCalendarRefreshTimer();
  stopSourceGoneNightlyReconcile();
  clearTelegramPollingRetry();
  if (schedulerTimer) clearTimeout(schedulerTimer);
  if (summarySchedulerTimer) clearTimeout(summarySchedulerTimer);
  if (catchupWatchdogTimer) {
    clearInterval(catchupWatchdogTimer);
    catchupWatchdogTimer = undefined;
  }
  if (realtimePollTimer) {
    clearTimeout(realtimePollTimer);
    realtimePollTimer = undefined;
  }
  schedulerTimer = undefined;
  summarySchedulerTimer = undefined;
  if (pollingAbortController) {
    try {
      pollingAbortController.abort();
    } catch {
      // 종료 처리: abort 실패는 정당하게 무시한다(D-041).
    }
    pollingAbortController = null;
  }
  await releaseTelegramPollingLock();
  setTelegramPollingState({ phase: "stopped" });
  logger.info("DART bot stopped cleanly");
}

let catchupWatchdogTimer: NodeJS.Timeout | undefined;

function startCatchupWatchdog(): void {
  if (catchupWatchdogTimer) clearInterval(catchupWatchdogTimer);
  catchupWatchdogTimer = setInterval(() => {
    void (async () => {
      if (!botStarted || cycleRunning) return;
      try {
        const current = await settings();
        const schedule = current.schedule ?? DEFAULT_SCHEDULE;
        if (schedule.enabled === false) return;
        const now = new Date();
        const today = kstDate(now);
        // 감사 C-1: 평일만 실행이면 주말·공휴일에는 누락 감시(워치독)도 수집을 강제하지 않는다.
        if (schedule.weekdaysOnly !== false && isNonBusinessDay(today)) return;
        if (
          scheduledTimeReached(schedule.collectionTimes, now)
          && !(await hasUsableCollectionRun(today, schedule.collectionTimes, now))
        ) {
          logger.info("Catchup watchdog triggered cycle for overdue today schedule");
          await runDartCycle("scheduled", today);
        }
      } catch (error) {
        logger.error({ err: error }, "Catchup watchdog cycle check failed");
      }
    })();
  }, 5 * 60 * 1000);
}

let realtimePollTimer: NodeJS.Timeout | undefined;
/**
 * 인증키 오류(901·010·011·012)가 연속되면 1분 폴링을 잠시 멈춘다(2026-11-19).
 * 11-09에는 OpenDART 키 보유기간 만료(901)로 1,440번을 그대로 재시도해 실행 기록과 실패 합산만
 * 1,444건으로 부풀렸다. 같은 오류를 3번 보면 30분 쉬고, 한 번만 경고를 남긴다.
 */
const AUTH_ERROR_BACKOFF_THRESHOLD = 3;
const AUTH_ERROR_BACKOFF_MS = 30 * 60_000;
let consecutiveAuthErrors = 0;
let realtimePausedUntil = 0;
let realtimePauseLogged = false;
let lastRealtimePollTickAt: Date | null = null;

const REALTIME_POLL_INTERVAL_WEEKDAY_MS = 60_000; // 1 minute (weekday 24h)
const REALTIME_POLL_INTERVAL_WEEKEND_MS = 15 * 60_000; // 15 minutes (weekend)

/** 주말·공휴일에는 실시간 수집을 건너뛰는지 — 배치(nextScheduledTime)와 같은 '평일' 기준을 쓴다. */
function isNonBusinessDay(date: string): boolean {
  return isKstWeekend(date) || Boolean(koreanHolidayForDate(date));
}

function startRealtimePoller(): void {
  if (realtimePollTimer) {
    clearTimeout(realtimePollTimer);
    realtimePollTimer = undefined;
  }
  if (!botStarted) return;
  scheduleNextRealtimePoll(10_000);
  logger.info({ intervalWeekdayMs: REALTIME_POLL_INTERVAL_WEEKDAY_MS, intervalWeekendMs: REALTIME_POLL_INTERVAL_WEEKEND_MS }, "DART 24/7 realtime poller initialized");
}

function scheduleNextRealtimePoll(delayMs?: number): void {
  if (!botStarted) return;
  if (realtimePollTimer) {
    clearTimeout(realtimePollTimer);
    realtimePollTimer = undefined;
  }
  const now = new Date();
  const today = kstDate(now);
  const isWeekend = isKstWeekend(today);
  const nextDelay = delayMs ?? (isWeekend ? REALTIME_POLL_INTERVAL_WEEKEND_MS : REALTIME_POLL_INTERVAL_WEEKDAY_MS);

  realtimePollTimer = setTimeout(() => {
    void runRealtimePollTick()
      .catch((error) => logger.error({ err: error }, "Realtime DART poll tick failed"))
      .finally(() => {
        scheduleNextRealtimePoll();
      });
  }, nextDelay);
}

async function runRealtimePollTick(): Promise<void> {
  if (!botStarted || cycleRunning) {
    return;
  }
  if (realtimePausedUntil > Date.now()) {
    return;
  }
  const now = new Date();
  const today = kstDate(now);
  const clock = kstClock(now);
  try {
    // 감사 C-1: 스위치를 내렸는데도 1분마다 수집·발송이 계속 나가던 경로를 막는다.
    // 틱마다 설정을 다시 읽으므로 저장 즉시 다음 틱부터 반영된다.
    const current = await settings();
    const schedule = current.schedule ?? DEFAULT_SCHEDULE;
    if (schedule.enabled === false) {
      return;
    }
    if (schedule.weekdaysOnly !== false && isNonBusinessDay(today)) {
      return;
    }
    lastRealtimePollTickAt = now;
    try {
      await runDartCycle("realtime-poll", today, 30, true, false, null, null, false, false, { deadlineMs: 240_000 });
      consecutiveAuthErrors = 0;
      realtimePausedUntil = 0;
      realtimePauseLogged = false;
    } catch (cycleError) {
      const authError = cycleError instanceof DartApiError && cycleError.kind === "auth_error";
      consecutiveAuthErrors = authError ? consecutiveAuthErrors + 1 : 0;
      if (authError && consecutiveAuthErrors >= AUTH_ERROR_BACKOFF_THRESHOLD) {
        realtimePausedUntil = Date.now() + AUTH_ERROR_BACKOFF_MS;
        if (!realtimePauseLogged) {
          realtimePauseLogged = true;
          logger.error(
            { err: cycleError, consecutiveAuthErrors, resumeAt: new Date(realtimePausedUntil).toISOString() },
            "DART 인증키 오류가 연속되어 실시간 수집을 30분간 멈춥니다",
          );
        }
      }
      throw cycleError;
    }
    if (clock.hour === 0 && clock.minute < 10) {
      const prevDate = previousKoreanBusinessDate(now);
      if (prevDate && prevDate !== today && !cycleRunning) {
        await runDartCycle("realtime-poll", prevDate, 30, true, false, null, null, false, false, { deadlineMs: 240_000 });
      }
    }
  } catch (error) {
    logger.error({ err: error, today }, "Realtime DART poll cycle failed");
  }
}

export function startDartBot(): void {
  void pruneTelegramPollingHistory(new Date()).catch((error) => {
    logger.error({ err: error }, "Telegram polling history retention failed");
  });
  void cleanupStaleCollectionRuns(true).catch((error) => {
    logger.error({ err: error }, "DART stale runs cleanup failed");
  });
  void resolveStaleFailureEventsAtStartup().catch((error) => {
    logger.warn({ err: error }, "Stale failure event cleanup failed");
  });
  // 612D011(O2): 공휴일 원격 갱신은 화면(GET)이 아니라 여기서 기동 시 1회 + 6시간
  // 타이머로 돌린다. DART·텔레그램 키가 없어 봇이 꺼진 배포에서도 관리자 화면의
  // 공휴일 판정은 원격 달력을 써야 하므로 키 검사보다 먼저 건다(테스트 환경 가드는
  // startKoreanHolidayCalendarRefreshTimer 안에 있다).
  startKoreanHolidayCalendarRefreshTimer({
    onError: (error) => {
      logger.warn({ err: error }, "Korean holiday calendar refresh failed; keeping last good calendar");
    },
  });
  if (!process.env.DART_API_KEY || !process.env.TELEGRAM_BOT_TOKEN) {
    setTelegramPollingState({ phase: "disabled" });
    logger.warn("DART bot disabled: DART_API_KEY or TELEGRAM_BOT_TOKEN is missing");
    return;
  }
  botStarted = true;
  clearTelegramPollingRetry();
  startSourceGoneNightlyReconcile();
  void settings().catch((error) => logger.error({ err: error }, "DART settings initialization failed"));
  void pollTelegram();
  reloadDartSchedule();
  startCatchupWatchdog();
  void runStartupCatchup().catch((error) => logger.error({ err: error }, "DART startup catch-up failed"));
}

/** 대시보드·설정 화면이 같은 폴러 상태를 보도록 설정값까지 반영해서 노출한다(감사 C-1·B-6). */
export function getRealtimePollerStatus(schedule?: DartSchedule | null) {
  const effective = schedule ?? DEFAULT_SCHEDULE;
  const scheduleEnabled = effective.enabled !== false;
  const weekdaysOnly = effective.weekdaysOnly !== false;
  const weekendPaused = weekdaysOnly && isNonBusinessDay(kstDate());
  const state = !botStarted
    ? "stopped"
    : !scheduleEnabled
      ? "paused"
      : weekendPaused
        ? "weekend-paused"
        : "running";
  return {
    enabled: state === "running",
    running: state === "running",
    botRunning: botStarted,
    scheduleEnabled,
    weekdaysOnly,
    state,
    intervalWeekdayMs: REALTIME_POLL_INTERVAL_WEEKDAY_MS,
    intervalWeekendMs: REALTIME_POLL_INTERVAL_WEEKEND_MS,
    lastTickAt: lastRealtimePollTickAt,
  };
}

export async function getDartBotStatus() {
  const current = await settings();
  const latest = await db.select().from(dartDisclosures).orderBy(desc(dartDisclosures.createdAt)).limit(1);
  return {
    connected: Boolean(current.chatId),
    keywordCount: getKeywords(current).length,
    keywords: getKeywords(current),
    lastCycleAt: current.lastCycleAt,
    latestDisclosure: latest[0] ?? null,
    telegramPolling: await getTelegramPollingStatus(),
    realtimePoller: getRealtimePollerStatus(current.schedule),
    schedule: [
      ...(current.schedule?.collectionTimes ?? DEFAULT_SCHEDULE.collectionTimes),
      `${current.schedule?.summaryTime ?? DEFAULT_SCHEDULE.summaryTime} summary`,
    ],
  };
}

export { fetchReportDocument, setDartPublicFetchForTests };

let geminiUsagePersistenceForTests: GeminiUsagePersistenceForTests | null = null;

type GeminiUsagePersistenceForTests = (values: GeminiUsageInsert) => Promise<unknown>;

/**
 * Test-only persistence injection. Production code always writes through db.
 */
export function setGeminiUsagePersistenceForTests(
  persistence: GeminiUsagePersistenceForTests | null,
): void {
  geminiUsagePersistenceForTests = persistence;
}

/**
 * Cleanly closes the database connection pool for CLI/standalone runners.
 */
export async function closeDatabasePool(): Promise<void> {
  await pool.end();
}
