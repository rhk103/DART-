var __defProp = Object.defineProperty;
var __getOwnPropNames = Object.getOwnPropertyNames;
var __esm = (fn, res, err) => function __init() {
  if (err) throw err[0];
  try {
    return fn && (res = (0, fn[__getOwnPropNames(fn)[0]])(fn = 0)), res;
  } catch (e) {
    throw err = [e], e;
  }
};
var __export = (target, all) => {
  for (var name in all)
    __defProp(target, name, { get: all[name], enumerable: true });
};

// stub:stub
var stub_exports = {};
__export(stub_exports, {
  CUMULATIVE_FUNDING_DEFINITION: () => CUMULATIVE_FUNDING_DEFINITION,
  DISCLOSURE_CATEGORY_CODES: () => DISCLOSURE_CATEGORY_CODES,
  Router: () => Router,
  and: () => and,
  asc: () => asc,
  assessStoredImpact: () => assessStoredImpact,
  attachMatchedFormerNames: () => attachMatchedFormerNames,
  buildSummaryForDisclosure: () => buildSummaryForDisclosure,
  classifyFundingAmountKind: () => classifyFundingAmountKind,
  companyNameSearchPredicate: () => companyNameSearchPredicate,
  count: () => count,
  dartDisclosures: () => dartDisclosures,
  dartEvents: () => dartEvents,
  dartGeminiUsage: () => dartGeminiUsage,
  db: () => db,
  default: () => stub_default,
  desc: () => desc,
  disclosureCategoryCode: () => disclosureCategoryCode,
  displayDilutionRate: () => displayDilutionRate,
  ensureBotSettings: () => ensureBotSettings,
  eq: () => eq,
  fundingAmountKindLabel: () => fundingAmountKindLabel,
  getRealtimePollerStatus: () => getRealtimePollerStatus,
  ilike: () => ilike,
  inArray: () => inArray,
  isListedStockCode: () => isListedStockCode,
  isPublicFeedDisclosure: () => isPublicFeedDisclosure,
  isWithdrawnDisclosure: () => isWithdrawnDisclosure,
  listedFirstOrderExpr: () => listedFirstOrderExpr,
  loadCompanyFormerNameHistory: () => loadCompanyFormerNameHistory,
  loadLedgerBondTranches: () => loadLedgerBondTranches,
  memoizeGet: () => memoizeGet,
  normalizeConversionExerciseShares: () => normalizeConversionExerciseShares,
  normalizeExtractedTerms: () => normalizeExtractedTerms,
  not: () => not,
  or: () => or,
  pool: () => pool,
  publicFeedScopeFilter: () => publicFeedScopeFilter,
  readCumulativeNewFundingSummary: () => readCumulativeNewFundingSummary,
  requireAdmin: () => requireAdmin,
  requireCsrf: () => requireCsrf,
  resolveFundingAmount: () => resolveFundingAmount,
  safeError: () => safeError,
  sql: () => sql,
  testDisclosureFilter: () => testDisclosureFilter,
  toReportDateText: () => toReportDateText
});
var universal, Router, and, asc, count, desc, eq, ilike, inArray, not, or, sql, db, dartDisclosures, dartEvents, dartGeminiUsage, pool, requireAdmin, requireCsrf, testDisclosureFilter, isPublicFeedDisclosure, publicFeedScopeFilter, displayDilutionRate, isWithdrawnDisclosure, memoizeGet, CUMULATIVE_FUNDING_DEFINITION, readCumulativeNewFundingSummary, buildSummaryForDisclosure, classifyFundingAmountKind, fundingAmountKindLabel, resolveFundingAmount, toReportDateText, assessStoredImpact, loadLedgerBondTranches, normalizeConversionExerciseShares, normalizeExtractedTerms, ensureBotSettings, getRealtimePollerStatus, attachMatchedFormerNames, companyNameSearchPredicate, isListedStockCode, listedFirstOrderExpr, loadCompanyFormerNameHistory, safeError, DISCLOSURE_CATEGORY_CODES, disclosureCategoryCode, stub_default;
var init_stub = __esm({
  "stub:stub"() {
    universal = new Proxy(function() {
    }, {
      get(_t, prop) {
        if (prop === Symbol.toPrimitive) return () => "";
        if (prop === "toString") return () => "";
        if (prop === "then") return void 0;
        return universal;
      },
      apply() {
        return universal;
      },
      construct() {
        return universal;
      }
    });
    Router = universal;
    and = universal;
    asc = universal;
    count = universal;
    desc = universal;
    eq = universal;
    ilike = universal;
    inArray = universal;
    not = universal;
    or = universal;
    sql = universal;
    db = universal;
    dartDisclosures = universal;
    dartEvents = universal;
    dartGeminiUsage = universal;
    pool = universal;
    requireAdmin = universal;
    requireCsrf = universal;
    testDisclosureFilter = universal;
    isPublicFeedDisclosure = universal;
    publicFeedScopeFilter = universal;
    displayDilutionRate = universal;
    isWithdrawnDisclosure = universal;
    memoizeGet = universal;
    CUMULATIVE_FUNDING_DEFINITION = universal;
    readCumulativeNewFundingSummary = universal;
    buildSummaryForDisclosure = universal;
    classifyFundingAmountKind = universal;
    fundingAmountKindLabel = universal;
    resolveFundingAmount = universal;
    toReportDateText = universal;
    assessStoredImpact = universal;
    loadLedgerBondTranches = universal;
    normalizeConversionExerciseShares = universal;
    normalizeExtractedTerms = universal;
    ensureBotSettings = universal;
    getRealtimePollerStatus = universal;
    attachMatchedFormerNames = universal;
    companyNameSearchPredicate = universal;
    isListedStockCode = universal;
    listedFirstOrderExpr = universal;
    loadCompanyFormerNameHistory = universal;
    safeError = universal;
    DISCLOSURE_CATEGORY_CODES = universal;
    disclosureCategoryCode = universal;
    stub_default = universal;
  }
});

// dart/artifacts/api-server/src/routes/public.ts
init_stub();
init_stub();
init_stub();
init_stub();
init_stub();
init_stub();
init_stub();
init_stub();
init_stub();
init_stub();
init_stub();
init_stub();
init_stub();
init_stub();
init_stub();
init_stub();
init_stub();
init_stub();
var router = Router();
function disclosureFundingAmount(row) {
  return resolveFundingAmount(row.extracted, row.title);
}
function effectiveReportDateExpr() {
  const digits = sql`regexp_replace(COALESCE(${dartDisclosures.extracted}->>'originalDisclosureDate', ''), '[^0-9]', '', 'g')`;
  return sql`CASE
    WHEN ${dartDisclosures.title} ~* '(정정|첨부추가)'
      AND ${digits} ~ '^(19|20)[0-9]{6}$'
      AND substr(${digits}, 5, 2)::int BETWEEN 1 AND 12
      AND substr(${digits}, 7, 2)::int BETWEEN 1 AND 31
      AND to_date(substr(${digits}, 1, 8), 'YYYYMMDD') <= ${dartDisclosures.reportDate}
    THEN to_date(substr(${digits}, 1, 8), 'YYYYMMDD')
    ELSE ${dartDisclosures.reportDate}
  END`;
}
function displayDilutionExpr() {
  const extracted = dartDisclosures.extracted;
  const numeric = (key) => sql`CASE WHEN ${extracted}->>${key} ~ '^-?[0-9]+(\\.[0-9]+)?$' THEN (${extracted}->>${key})::numeric ELSE NULL END`;
  const post = numeric("dilutionRatePostIssuance");
  const newShares = numeric("newShares");
  const existingShares = numeric("existingShares");
  const pre = numeric("dilutionRate");
  return sql`CASE
    WHEN ${dartDisclosures.title} ~ '교환사채|EB' OR ${dartDisclosures.category} ~ '교환사채|EB' THEN 0
    WHEN ${newShares} IS NULL THEN NULL
    WHEN ${post} IS NOT NULL THEN ${post}
    WHEN ${existingShares} IS NOT NULL AND (${newShares} + ${existingShares}) > 0
      THEN ${newShares} / (${newShares} + ${existingShares}) * 100
    WHEN ${pre} IS NOT NULL AND ${pre} > 0 THEN ${pre} / (100 + ${pre}) * 100
    ELSE NULL
  END`;
}
function reportDateValue(value) {
  if (!value) return "";
  if (typeof value === "string") return value.slice(0, 10);
  return value.toISOString().slice(0, 10);
}
function extractedNumber(extracted, key) {
  if (!extracted || typeof extracted !== "object") return null;
  const raw = extracted[key];
  if (raw === null || raw === void 0 || raw === "") return null;
  const value = typeof raw === "number" ? raw : Number(String(raw).replace(/[,\s%]/g, ""));
  return Number.isFinite(value) ? value : null;
}
function disclosureIsCorrection(row) {
  return /정정|첨부추가/iu.test(row.title);
}
async function currentImpactLevels(rows) {
  try {
    const settings = await ensureBotSettings();
    return new Map(rows.map((row) => [row.id, assessStoredImpact(row, settings.impactPolicy).level]));
  } catch {
    return /* @__PURE__ */ new Map();
  }
}
async function resolvePreviewImpactLevel(row) {
  const impactLevels = await currentImpactLevels([row]);
  return impactLevels.get(row.id) ?? row.impactLevel ?? "normal";
}
async function chainCountsByRoot(rows) {
  const roots = [...new Set(rows.map((row) => row.chainRootId).filter((id) => id !== null))];
  const counts = /* @__PURE__ */ new Map();
  if (roots.length === 0) return counts;
  const grouped = await db.select({ chainRootId: dartDisclosures.chainRootId, value: count() }).from(dartDisclosures).where(and(
    inArray(dartDisclosures.chainRootId, roots),
    not(testDisclosureFilter()),
    publicFeedScopeFilter()
  )).groupBy(dartDisclosures.chainRootId);
  for (const row of grouped) {
    if (row.chainRootId !== null) counts.set(row.chainRootId, Number(row.value ?? 0));
  }
  return counts;
}
function chainFields(row, counts) {
  const total = row.chainRootId === null ? 0 : counts.get(row.chainRootId) ?? 0;
  const chainPreviousCount = Math.max(total - 1, 0);
  const rootIsLatest = row.chainRootId !== null && row.id === row.chainRootId && row.isChainLatest;
  return {
    chainPreviousCount,
    // 펼치기는 체인 최신본이면서 정정 제목인 행에만 연다 — 원본·비최신 행에서
    // 열면 같은 이력이 중복 노출되고, 루트 최신 이상 체인도 함께 걸러진다.
    chainExpandable: chainPreviousCount > 0 && !rootIsLatest && row.isChainLatest && disclosureIsCorrection(row),
    isChainLatest: row.isChainLatest
  };
}
var SUMMARY_USAGE_OPERATION = "disclosure_summary";
async function disclosureSummarySources(rows) {
  const result = /* @__PURE__ */ new Map();
  const withSummary = rows.filter((row) => (row.summary ?? "").trim());
  for (const row of rows) {
    result.set(row.receiptNo, (row.summary ?? "").trim() ? "structured" : "none");
  }
  if (withSummary.length === 0) return result;
  try {
    const aiRows = await db.select({ receiptNo: dartGeminiUsage.receiptNo }).from(dartGeminiUsage).where(and(
      inArray(dartGeminiUsage.receiptNo, withSummary.map((row) => row.receiptNo)),
      eq(dartGeminiUsage.operation, SUMMARY_USAGE_OPERATION),
      eq(dartGeminiUsage.status, "success")
    ));
    for (const row of aiRows) {
      if (row.receiptNo) result.set(row.receiptNo, "ai");
    }
  } catch {
  }
  return result;
}
async function toPublicDisclosureItems(rows, search) {
  const summarySources = await disclosureSummarySources(rows);
  const impactLevels = await currentImpactLevels(rows);
  const rowsWithFormerName = await attachMatchedFormerNames(search, rows);
  const counts = await chainCountsByRoot(rows);
  return rowsWithFormerName.map((row) => {
    const extracted = row.extracted && typeof row.extracted === "object" ? row.extracted : {};
    const isWithdrawn = isWithdrawnDisclosure({
      isWithdrawal: extracted.isWithdrawal,
      correctionItems: extracted.correctionItems
    });
    return {
      id: row.id,
      receiptNo: row.receiptNo,
      title: row.title,
      corpName: row.corpName,
      corpCode: row.corpCode ?? null,
      stockCode: row.stockCode ?? "",
      category: row.category,
      categoryCode: row.categoryCode ?? disclosureCategoryCode(row.category),
      reportDate: reportDateValue(row.reportDate),
      summary: row.summary,
      summarySource: summarySources.get(row.receiptNo) ?? "none",
      fundingAmount: isWithdrawn ? null : disclosureFundingAmount(row),
      // 금액 숫자만 보이면 발행인지 취득인지 알 수 없다 — 성격 라벨을 함께 내보낸다(2026-11-22).
      amountKind: classifyFundingAmountKind(row.title),
      amountKindLabel: fundingAmountKindLabel(row.title),
      dartUrl: row.dartUrl,
      impactLevel: impactLevels.get(row.id) ?? row.impactLevel ?? "normal",
      isCorrection: disclosureIsCorrection(row),
      ...chainFields(row, counts),
      // 검색어가 현재 사명이 아니라 과거 사명과 맞았을 때 그 이름(아니면 null).
      matchedFormerName: row.matchedFormerName,
      // 종목코드 유무 기준 상장 여부 — 비상장(종목코드 없는 옛 행) 표시·정렬 차등용.
      isListed: row.isListed,
      // 검색어와 무관한 '가장 최근 옛 이름' — 개명한 회사의 카드에는 항상 같은 표기가 붙는다.
      formerName: row.formerName,
      dilutionRate: extractedNumber(row.extracted, "dilutionRate"),
      // A(2026-12-12): 통일 표시용 희석률 — 발행 후 총수 대비(EB 0%, 신주 수 없음 null).
      dilutionRateDisplay: displayDilutionRate({
        dilutionRate: extractedNumber(row.extracted, "dilutionRate"),
        dilutionRatePostIssuance: extractedNumber(row.extracted, "dilutionRatePostIssuance"),
        newShares: extractedNumber(row.extracted, "newShares"),
        existingShares: extractedNumber(row.extracted, "existingShares"),
        title: row.title,
        category: row.category
      }),
      isWithdrawn,
      // E3 D-013 타법인 처분 3필드 — 목록 카드·필터 결과 표시용.
      disposalDate: typeof extracted.disposalDate === "string" ? extracted.disposalDate : null,
      disposalEndDate: typeof extracted.disposalEndDate === "string" ? extracted.disposalEndDate : null,
      disposalPeriodText: typeof extracted.disposalPeriodText === "string" ? extracted.disposalPeriodText : null,
      marketCapRatio: extractedNumber(row.extracted, "marketCapRatio"),
      // 정정 카드에서 '원공시 2021-10-29 · 200억'처럼 기준일을 병기하기 위한 값(F-1·R-4).
      originalDisclosureDate: (() => {
        const extracted2 = row.extracted && typeof row.extracted === "object" ? row.extracted : {};
        const value = extracted2.originalDisclosureDate;
        if (typeof value !== "string" || !value.trim()) return null;
        const iso = value.trim().match(/^(\d{4})[-./](\d{1,2})[-./](\d{1,2})/);
        const korean = value.trim().match(/(\d{4})\s*년\s*(\d{1,2})\s*월\s*(\d{1,2})\s*일?/);
        const parts = iso ?? korean;
        if (!parts) return null;
        return `${parts[1]}-${parts[2].padStart(2, "0")}-${parts[3].padStart(2, "0")}`;
      })()
    };
  });
}
router.get("/public/disclosures", memoizeGet(2e4), async (req, res) => {
  try {
    const search = typeof req.query.search === "string" ? req.query.search.trim() : "";
    const category = typeof req.query.category === "string" && req.query.category !== "_all" ? req.query.category.trim() : "";
    const page = Math.max(1, Number(req.query.page) || 1);
    const pageSize = Math.min(50, Math.max(5, Number(req.query.pageSize) || 20));
    const excludeCorrections = req.query.excludeCorrections === "1" || req.query.excludeCorrections === "true";
    const dedup = req.query.dedup !== "off";
    const disposalFrom = typeof req.query.disposalFrom === "string" && req.query.disposalFrom.trim() ? req.query.disposalFrom.trim() : null;
    const disposalTo = typeof req.query.disposalTo === "string" && req.query.disposalTo.trim() ? req.query.disposalTo.trim() : null;
    const isIsoDate = (value) => {
      if (value === null) return true;
      const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value);
      if (!match) return false;
      const [year, month, day] = [Number(match[1]), Number(match[2]), Number(match[3])];
      const date = new Date(Date.UTC(2e3, month - 1, day));
      date.setUTCFullYear(year);
      return date.getUTCFullYear() === year && date.getUTCMonth() === month - 1 && date.getUTCDate() === day;
    };
    if (!isIsoDate(disposalFrom) || !isIsoDate(disposalTo) || disposalFrom !== null && disposalTo !== null && disposalFrom > disposalTo) {
      res.status(400).json({ error: "disposalFrom/disposalTo\uB294 YYYY-MM-DD \uD615\uC2DD\uC774\uC5B4\uC57C \uD569\uB2C8\uB2E4." });
      return;
    }
    const hasDisposalFilter = disposalFrom !== null || disposalTo !== null;
    const filters = [not(testDisclosureFilter()), publicFeedScopeFilter()];
    if (dedup && !excludeCorrections) {
      filters.push(eq(dartDisclosures.isChainLatest, true));
    }
    if (excludeCorrections) {
      filters.push(sql`${dartDisclosures.title} !~* '(정정|첨부추가)'`);
    }
    if (search) {
      const likeTerm = search.replace(/[%_\\]/g, "");
      filters.push(or(
        companyNameSearchPredicate({
          name: dartDisclosures.corpName,
          choseong: dartDisclosures.nameChoseong,
          stockCode: dartDisclosures.stockCode,
          corpCode: dartDisclosures.corpCode
        }, search),
        ilike(dartDisclosures.title, `%${likeTerm}%`),
        sql`COALESCE(${dartDisclosures.stockCode}, '') ILIKE ${`%${likeTerm}%`}`
      ));
    }
    if (category) {
      const normalizedCategory = category.toLowerCase();
      const categoryCode = Object.prototype.hasOwnProperty.call(DISCLOSURE_CATEGORY_CODES, normalizedCategory) ? normalizedCategory : disclosureCategoryCode(category);
      const labelFilter = (() => {
        if (category === "\uAE30\uD0C0" || category === "\uAE30\uD0C0 \uC790\uAE08\uC870\uB2EC") {
          return inArray(dartDisclosures.category, [
            "\uAE30\uD0C0 \uC790\uAE08\uC870\uB2EC",
            "\uC790\uAE08\uC870\uB2EC",
            "\uCC28\uC785\uAE08",
            "\uC0C1\uD658\uC804\uD658\uC6B0\uC120\uC8FC",
            "\uAE30\uD0C0"
          ]);
        }
        if (category === "\uC804\uD658\uC0AC\uCC44") {
          return or(eq(dartDisclosures.category, "\uC804\uD658\uC0AC\uCC44"), ilike(dartDisclosures.category, "%\uC804\uD658\uC0AC\uCC44%"));
        }
        if (category === "\uC2E0\uC8FC\uC778\uC218\uAD8C\uBD80\uC0AC\uCC44") {
          return or(eq(dartDisclosures.category, "\uC2E0\uC8FC\uC778\uC218\uAD8C\uBD80\uC0AC\uCC44"), ilike(dartDisclosures.category, "%\uC2E0\uC8FC\uC778\uC218\uAD8C\uBD80\uC0AC\uCC44%"));
        }
        if (category === "\uAD50\uD658\uC0AC\uCC44") {
          return or(eq(dartDisclosures.category, "\uAD50\uD658\uC0AC\uCC44"), ilike(dartDisclosures.category, "%\uAD50\uD658\uC0AC\uCC44%"));
        }
        if (category === "\uC720\uC0C1\uC99D\uC790") {
          return or(eq(dartDisclosures.category, "\uC720\uC0C1\uC99D\uC790"), ilike(dartDisclosures.category, "%\uC720\uC0C1\uC99D\uC790%"));
        }
        return eq(dartDisclosures.category, category);
      })();
      filters.push(or(eq(dartDisclosures.categoryCode, categoryCode), labelFilter));
    }
    const baseFilters = [...filters];
    if (hasDisposalFilter) {
      const disposalStart = sql`${dartDisclosures.extracted}->>'disposalDate'`;
      const disposalEnd = sql`COALESCE(${dartDisclosures.extracted}->>'disposalEndDate', ${dartDisclosures.extracted}->>'disposalDate')`;
      if (disposalTo !== null) {
        filters.push(sql`${disposalStart} IS NOT NULL AND ${disposalStart} <= ${disposalTo}`);
      }
      if (disposalFrom !== null) {
        filters.push(sql`${disposalEnd} IS NOT NULL AND ${disposalEnd} >= ${disposalFrom}`);
      }
    }
    const sort = req.query.sort === "dilution" ? "dilution" : "date";
    const dir = req.query.dir === "asc" ? "asc" : "desc";
    const listedFirst = search ? [listedFirstOrderExpr(dartDisclosures.stockCode)] : [];
    const orderBy = sort === "dilution" ? [
      dir === "asc" ? sql`${displayDilutionExpr()} ASC NULLS LAST` : sql`${displayDilutionExpr()} DESC NULLS LAST`,
      desc(effectiveReportDateExpr()),
      desc(dartDisclosures.reportDate),
      desc(dartDisclosures.id)
    ] : dir === "asc" ? [asc(effectiveReportDateExpr()), asc(dartDisclosures.reportDate), asc(dartDisclosures.id)] : [desc(effectiveReportDateExpr()), desc(dartDisclosures.reportDate), desc(dartDisclosures.id)];
    const where = filters.length > 0 ? and(...filters) : void 0;
    const [totalRows, pageRows, undatedRows] = await Promise.all([
      db.select({ value: count() }).from(dartDisclosures).where(where),
      db.select().from(dartDisclosures).where(where).orderBy(...listedFirst, ...orderBy).limit(pageSize).offset((page - 1) * pageSize),
      // 미기재/백필 전 건수는 처분 필터가 걸렸을 때만, 처분 술어를 뺀 같은
      // 범위(검색·카테고리·체인 최신 등)의 타법인 처분 행에서 센다.
      // disposalPeriodText 키가 있으면 추출이 끝난 행이라 날짜 null이
      // 미기재('-')·파싱 실패 확정이고, 키가 없으면 백필 전이라 날짜를
      // 아직 모르는 행이다.
      hasDisposalFilter ? db.select({
        undated: sql`count(*) filter (where jsonb_exists(${dartDisclosures.extracted}, 'disposalPeriodText') and ${dartDisclosures.extracted}->>'disposalDate' is null)::int`,
        pending: sql`count(*) filter (where not jsonb_exists(${dartDisclosures.extracted}, 'disposalPeriodText'))::int`
      }).from(dartDisclosures).where(and(
        ...baseFilters,
        sql`${dartDisclosures.title} ~ '타법인주식및출자증권처분결정'`
      )) : Promise.resolve([{ undated: 0, pending: 0 }])
    ]);
    const total = Number(totalRows[0]?.value ?? 0);
    const disposalUndatedCount = Number(undatedRows[0]?.undated ?? 0);
    const disposalPendingCount = Number(undatedRows[0]?.pending ?? 0);
    const items = await toPublicDisclosureItems(pageRows, search);
    res.json({ items, total, page, pageSize, disposalUndatedCount, disposalPendingCount });
  } catch (error) {
    res.status(500).json({ error: "\uACF5\uC2DC \uBAA9\uB85D\uC744 \uBD88\uB7EC\uC624\uC9C0 \uBABB\uD588\uC2B5\uB2C8\uB2E4." });
  }
});
var INTERNAL_EXTRACTED_KEYS = [
  "gateIssues",
  "fieldSources",
  "amountCandidates",
  "extractedDocumentId",
  "extractedEventId",
  "extractedTemporalRole",
  "recipientProjectionMarker"
];
var INTERNAL_RECIPIENT_ROW_KEYS = [
  "amountCandidates",
  "candidateAmount",
  "ownership",
  "amountOwnership",
  "sourceCellId",
  "allocationRowKey",
  "disposition",
  "reasonCodes",
  "extractedDocumentId",
  "extractedEventId",
  "extractedTemporalRole",
  "recipientProjectionMarker",
  "gateIssues",
  "fieldSources",
  "rowEvidence",
  "identityEvidence",
  "allocationEvidence",
  "identityProof",
  "identityBasis",
  "ownershipEvidence",
  "allocationFacts"
];
function toPublicRecipientRow(row) {
  if (!row || typeof row !== "object") return row;
  const entry = row;
  const output = { ...entry };
  for (const key of INTERNAL_RECIPIENT_ROW_KEYS) delete output[key];
  if (!Object.prototype.hasOwnProperty.call(entry, "amountStatus")) return output;
  output.amountStatus = entry.amountStatus === "CONFLICT" ? "CONFLICT" : "HELD";
  output.investmentAmount = null;
  return output;
}
function toPublicExtracted(extracted) {
  const copy = { ...extracted };
  for (const key of INTERNAL_EXTRACTED_KEYS) delete copy[key];
  if (Array.isArray(copy.recipientDetails)) {
    copy.recipientDetails = copy.recipientDetails.map(toPublicRecipientRow);
  }
  return copy;
}
router.get("/public/disclosures/:id/chain", memoizeGet(2e4), async (req, res) => {
  try {
    const id = Number(req.params.id);
    if (!Number.isInteger(id) || id <= 0) {
      res.status(400).json({ error: "\uC720\uD6A8\uD558\uC9C0 \uC54A\uC740 \uACF5\uC2DC ID\uC785\uB2C8\uB2E4." });
      return;
    }
    const rows = await db.select().from(dartDisclosures).where(eq(dartDisclosures.id, id)).limit(1);
    const target = rows[0];
    if (!target || !isPublicFeedDisclosure(target)) {
      res.status(404).json({ error: "\uACF5\uC2DC\uB97C \uCC3E\uC744 \uC218 \uC5C6\uC2B5\uB2C8\uB2E4." });
      return;
    }
    if (target.chainRootId === null) {
      res.json({ items: [] });
      return;
    }
    const chainRows = await db.select().from(dartDisclosures).where(and(
      eq(dartDisclosures.chainRootId, target.chainRootId),
      not(testDisclosureFilter()),
      publicFeedScopeFilter()
    )).orderBy(asc(dartDisclosures.receiptNo));
    const others = chainRows.filter((row) => row.id !== target.id);
    res.json({ items: await toPublicDisclosureItems(others, "") });
  } catch (error) {
    res.status(500).json({ error: "\uC815\uC815 \uC774\uB825\uC744 \uBD88\uB7EC\uC624\uC9C0 \uBABB\uD588\uC2B5\uB2C8\uB2E4." });
  }
});
router.get("/public/disclosures/:id", memoizeGet(6e4), async (req, res) => {
  try {
    const id = Number(req.params.id);
    if (!Number.isFinite(id)) {
      res.status(400).json({ error: "\uC720\uD6A8\uD558\uC9C0 \uC54A\uC740 \uACF5\uC2DC ID\uC785\uB2C8\uB2E4." });
      return;
    }
    const rows = await db.select().from(dartDisclosures).where(eq(dartDisclosures.id, id)).limit(1);
    const row = rows[0];
    if (!row || !isPublicFeedDisclosure(row)) {
      res.status(404).json({ error: "\uACF5\uC2DC\uB97C \uCC3E\uC744 \uC218 \uC5C6\uC2B5\uB2C8\uB2E4." });
      return;
    }
    const extracted = normalizeExtractedTerms(
      row.extracted && typeof row.extracted === "object" ? row.extracted : {}
    );
    const isWithdrawn = isWithdrawnDisclosure({
      isWithdrawal: extracted.isWithdrawal,
      correctionItems: extracted.correctionItems
    });
    const summarySources = await disclosureSummarySources([row]);
    const impactLevels = await currentImpactLevels([row]);
    const related = Array.isArray(extracted.relatedDisclosures) ? extracted.relatedDisclosures : [];
    if (related.length > 0) {
      const relatedReceipts = [...new Set(related.map((item) => String(item.url ?? "").match(/rcpno=(\d{14})/i)?.[1]).filter((value) => Boolean(value)))];
      if (relatedReceipts.length > 0) {
        const officialRows = await db.select({ receiptNo: dartDisclosures.receiptNo, title: dartDisclosures.title }).from(dartDisclosures).where(inArray(dartDisclosures.receiptNo, relatedReceipts));
        const officialTitle = new Map(officialRows.map((item) => [item.receiptNo, item.title]));
        extracted.relatedDisclosures = related.map((item) => {
          const rcp = String(item.url ?? "").match(/rcpno=(\d{14})/i)?.[1] ?? "";
          const title = officialTitle.get(rcp);
          const isCorrection = Boolean(title && /^\s*\[(?:기재정정|첨부정정|첨부추가|정정)\s*\]/.test(title));
          return {
            ...item,
            // M(612D042): DB 공식 제목 무조건 우선 — 비정정이어도 저장 제목보다 정본이다.
            title: title ?? item.title,
            officialTitle: title ?? null,
            isCorrection
          };
        });
      }
    }
    const formerNameRows = await attachMatchedFormerNames("", [{
      stockCode: row.stockCode ?? null,
      corpCode: row.corpCode ?? null,
      corpName: row.corpName
    }]);
    const ledgerTranches = await loadLedgerBondTranches({
      corpCode: row.corpCode ?? null,
      stockCode: row.stockCode ?? null,
      corpName: row.corpName ?? null
    });
    res.json({
      id: row.id,
      receiptNo: row.receiptNo,
      title: row.title,
      corpName: row.corpName,
      // 개명한 회사면 가장 최근 옛 이름을 함께 — 인스펙터 머리글의 '구)' 표기 근거.
      formerName: formerNameRows[0]?.formerName ?? null,
      isListed: formerNameRows[0]?.isListed ?? isListedStockCode(row.stockCode),
      corpCode: row.corpCode ?? null,
      stockCode: row.stockCode ?? "",
      category: row.category,
      categoryCode: row.categoryCode ?? disclosureCategoryCode(row.category),
      reportDate: reportDateValue(row.reportDate),
      summary: row.summary,
      summarySource: summarySources.get(row.receiptNo) ?? "none",
      extracted: toPublicExtracted(extracted),
      // A(2026-12-12): 철회 딜은 헤더 금액을 내지 않는다. 통일 표시용 희석률은 발행 후 총수 대비다.
      fundingAmount: isWithdrawn ? null : disclosureFundingAmount(row),
      dilutionRateDisplay: displayDilutionRate({
        dilutionRate: extractedNumber(extracted, "dilutionRate"),
        dilutionRatePostIssuance: extractedNumber(extracted, "dilutionRatePostIssuance"),
        newShares: extractedNumber(extracted, "newShares"),
        existingShares: extractedNumber(extracted, "existingShares"),
        title: row.title,
        category: row.category
      }),
      isWithdrawn,
      // 2026-11-30 — 잔존 사채의 SSOT는 자본 원장(`company_bond_tranches`)이다. 인스펙터가
      // extracted만 읽으면 관련 발행공시·정기보고서에서 물려받은 옛 잔액·전환가·기준일이
      // 남는다(아이엘 90↔344억 이중합산, 시선AI 50억·4,192원). 원장 회차를 함께 내려
      // 화면이 원장 잔액을 정본으로 쓰고, 원장에 없을 때만 extracted로 폴백한다.
      ledgerBonds: (() => {
        const tranches = ledgerTranches;
        if (!Array.isArray(tranches)) return [];
        return tranches.map((bond) => {
          const { verificationReason: _internalReason, ...publicBond } = bond;
          return publicBond;
        });
      })(),
      ledgerBondsUnavailable: ledgerTranches === "unavailable",
      marketCap: row.marketCap === null ? null : Number(row.marketCap),
      amountKind: classifyFundingAmountKind(row.title),
      amountKindLabel: fundingAmountKindLabel(row.title),
      dartUrl: row.dartUrl,
      impactLevel: impactLevels.get(row.id) ?? row.impactLevel ?? "normal",
      isCorrection: disclosureIsCorrection(row),
      ...chainFields(row, await chainCountsByRoot([row])),
      originalDisclosureDate: (() => {
        const value = extracted.originalDisclosureDate;
        if (typeof value !== "string" || !value.trim()) return null;
        const iso = value.trim().match(/^(\d{4})[-./](\d{1,2})[-./](\d{1,2})/);
        const korean = value.trim().match(/(\d{4})\s*년\s*(\d{1,2})\s*월\s*(\d{1,2})\s*일?/);
        const parts = iso ?? korean;
        return parts ? `${parts[1]}-${parts[2].padStart(2, "0")}-${parts[3].padStart(2, "0")}` : null;
      })()
    });
  } catch (error) {
    res.status(500).json({ error: "\uACF5\uC2DC \uC0C1\uC138\uB97C \uBD88\uB7EC\uC624\uC9C0 \uBABB\uD588\uC2B5\uB2C8\uB2E4." });
  }
});
router.get("/public/company-name-history", memoizeGet(6e4), async (req, res) => {
  const raw = typeof req.query.stockCode === "string" ? req.query.stockCode.trim().toUpperCase() : "";
  if (!/^[0-9A-Z]{6}$/.test(raw)) {
    res.status(400).json({ error: "\uC885\uBAA9\uCF54\uB4DC 6\uC790\uB9AC\uB97C \uC785\uB825\uD574 \uC8FC\uC138\uC694." });
    return;
  }
  try {
    const history = await loadCompanyFormerNameHistory(raw);
    res.setHeader("Cache-Control", "public, max-age=300");
    res.json({
      stockCode: raw,
      currentName: history?.currentName ?? null,
      entries: history?.entries ?? [],
      total: history?.entries.length ?? 0
    });
  } catch {
    res.status(500).json({ error: "\uC0AC\uBA85 \uBCC0\uACBD \uC774\uB825\uC744 \uBD88\uB7EC\uC624\uC9C0 \uBABB\uD588\uC2B5\uB2C8\uB2E4." });
  }
});
router.get("/public/stats", memoizeGet(3e4), async (_req, res) => {
  try {
    const rows = await db.select({
      trackedCount: sql`count(*)::int`
    }).from(dartDisclosures).where(publicFeedScopeFilter());
    const fundingSummary = await readCumulativeNewFundingSummary();
    const cumulativeFunding = Number.isFinite(fundingSummary.total) ? fundingSummary.total : 0;
    const stats = rows[0];
    const settings = await ensureBotSettings();
    const poller = getRealtimePollerStatus(settings.schedule);
    res.json({
      trackedCount: Number(stats?.trackedCount ?? 0),
      sampleFundingAmount: cumulativeFunding,
      cumulativeFunding: {
        amount: cumulativeFunding,
        label: CUMULATIVE_FUNDING_DEFINITION.label,
        description: CUMULATIVE_FUNDING_DEFINITION.description,
        // CP-14: 철회했지만 차감할 결정을 찾지 못한 건수 — 0보다 크면 누적이 실제보다 클 수 있다.
        unmatchedWithdrawals: fundingSummary.unmatchedWithdrawals,
        // V-10: 원인 진단용 접수번호(최대 50건). "차감 실패"인지 "대상이 모집단 밖"인지 가른다.
        unmatchedWithdrawalReceipts: fundingSummary.unmatchedWithdrawalReceiptNos ?? [],
        // E2 D-028 경고안: 합산은 유지하고 미매칭 철회만 경고로 노출한다.
        unmatchedWithdrawalWarning: fundingSummary.unmatchedWithdrawalWarning ?? null
      },
      poller: {
        state: poller.state,
        lastTickAt: poller.lastTickAt,
        weekdayIntervalMinutes: Math.round(poller.intervalWeekdayMs / 6e4)
      }
    });
  } catch (error) {
    res.status(500).json({ error: "\uD1B5\uACC4\uB97C \uBD88\uB7EC\uC624\uC9C0 \uBABB\uD588\uC2B5\uB2C8\uB2E4." });
  }
});
router.post("/public/sync-power-map-to-feed", requireAdmin, requireCsrf, async (_req, res) => {
  try {
    const mergeQuery = `
      WITH inserted AS (
        INSERT INTO public.dart_disclosures (
          receipt_no, report_date, title, category, corp_name, stock_code, extracted, summary, dart_url, status
        )
        SELECT
          receipt_no, report_date, title, category, corp_name, stock_code, extracted, NULL, dart_url, 'skipped'
        FROM public.dart_power_map_disclosures
        ON CONFLICT (receipt_no) DO NOTHING
        RETURNING id, title, category, corp_name, report_date, extracted
      )
      SELECT * FROM inserted LIMIT 2000;
    `;
    const result = await pool.query(mergeQuery);
    let summaryFilled = 0;
    for (const row of result.rows) {
      const summary = buildSummaryForDisclosure(
        {
          title: typeof row.title === "string" ? row.title : "",
          category: typeof row.category === "string" ? row.category : "",
          corpName: typeof row.corp_name === "string" ? row.corp_name : "",
          reportDate: toReportDateText(row.report_date)
        },
        row.extracted
      );
      if (!summary) continue;
      await pool.query("UPDATE public.dart_disclosures SET summary = $1 WHERE id = $2", [summary, row.id]);
      summaryFilled += 1;
    }
    const countRes = await pool.query("SELECT count(*) as count FROM public.dart_disclosures");
    res.json({
      success: true,
      mergedCount: result.rowCount,
      summaryFilled,
      totalDisclosures: countRes.rows[0]?.count
    });
  } catch (err) {
    res.status(500).json({ error: String(err) });
  }
});
router.post("/public/send-daily-summary", requireAdmin, requireCsrf, async (req, res) => {
  try {
    const targetDate = typeof req.body?.targetDate === "string" ? req.body.targetDate : typeof req.body?.date === "string" ? req.body.date : void 0;
    const { sendDailyDisclosureSummary } = await Promise.resolve().then(() => (init_stub(), stub_exports));
    const result = await sendDailyDisclosureSummary(targetDate, {
      force: req.body?.force === true
    });
    res.json(result);
  } catch (err) {
    res.status(500).json({ error: safeError(err) });
  }
});
router.post("/public/resend-disclosure/:receiptNo", requireAdmin, requireCsrf, async (req, res) => {
  try {
    const receiptNo = String(req.params.receiptNo ?? "");
    const forceRefresh = req.query.refresh === "true";
    const { regenerateStoredDisclosure, resendStoredDisclosure } = await Promise.resolve().then(() => (init_stub(), stub_exports));
    const rows = await db.select().from(dartDisclosures).where(eq(dartDisclosures.receiptNo, receiptNo)).limit(1);
    let row = rows[0];
    if (!row) {
      res.status(404).json({ error: `\uBCF4\uACE0\uC11C\uB97C \uCC3E\uC744 \uC218 \uC5C6\uC2B5\uB2C8\uB2E4: ${receiptNo}` });
      return;
    }
    if (forceRefresh || !row.extracted || Object.keys(row.extracted).length === 0) {
      await regenerateStoredDisclosure(row.id, { allowSourceFallback: true });
      const refetched = await db.select().from(dartDisclosures).where(eq(dartDisclosures.id, row.id)).limit(1);
      if (refetched[0]) row = refetched[0];
    }
    await resendStoredDisclosure(row.id);
    const updatedRows = await db.select().from(dartDisclosures).where(eq(dartDisclosures.id, row.id)).limit(1);
    const updated = updatedRows[0] || row;
    res.json({
      success: true,
      message: `\uACF5\uC2DC ${receiptNo} \uD154\uB808\uADF8\uB7A8 \uC7AC\uBC1C\uC1A1 \uC644\uB8CC`,
      id: updated.id,
      title: updated.title,
      corpName: updated.corpName,
      messageHtml: updated.messageHtml
    });
  } catch (err) {
    res.status(500).json({ error: String(err) });
  }
});
router.get("/public/preview-disclosure/:receiptNo", requireAdmin, async (req, res) => {
  try {
    const receiptNo = String(req.params.receiptNo ?? "");
    const forceRefresh = req.query.refresh === "true";
    const { regenerateStoredDisclosure, renderDisclosureWithLedger } = await Promise.resolve().then(() => (init_stub(), stub_exports));
    const rows = await db.select().from(dartDisclosures).where(eq(dartDisclosures.receiptNo, receiptNo)).limit(1);
    let row = rows[0];
    if (!row) {
      res.status(404).json({ error: `\uBCF4\uACE0\uC11C\uB97C \uCC3E\uC744 \uC218 \uC5C6\uC2B5\uB2C8\uB2E4: ${receiptNo}` });
      return;
    }
    if (forceRefresh || !row.extracted || Object.keys(row.extracted).length === 0) {
      await regenerateStoredDisclosure(row.id, { allowSourceFallback: true });
      const refetched = await db.select().from(dartDisclosures).where(eq(dartDisclosures.id, row.id)).limit(1);
      if (refetched[0]) row = refetched[0];
    }
    const extracted = row.extracted ?? {};
    normalizeConversionExerciseShares(extracted);
    const filerRows = await db.select({
      filerName: sql`${dartEvents.sourceIdentifiers}->>'filerName'`
    }).from(dartEvents).where(eq(dartEvents.receiptNo, row.receiptNo)).orderBy(desc(dartEvents.id)).limit(1);
    const filerName = filerRows[0]?.filerName?.trim() || "";
    const messageHtml = await renderDisclosureWithLedger({
      corpCode: row.corpCode ?? null,
      receiptNo: row.receiptNo,
      receiptDate: null,
      reportDate: row.reportDate,
      title: row.title,
      corpName: row.corpName,
      stockCode: row.stockCode,
      filerName,
      reportUrl: row.dartUrl,
      marketCap: row.marketCap ? Number(row.marketCap) : null,
      category: row.category ?? extracted.category ?? "\uC790\uAE08\uC870\uB2EC",
      extracted,
      summary: row.summary,
      impactLevel: await resolvePreviewImpactLevel(row),
      impactReasons: []
    }, { audience: "public" });
    res.json({
      id: row.id,
      receiptNo,
      corpName: row.corpName,
      corpCode: row.corpCode ?? null,
      stockCode: row.stockCode,
      title: row.title,
      filerName: filerName || null,
      messageHtml
    });
  } catch (err) {
    res.status(500).json({ error: String(err) });
  }
});
var public_default = router;
export {
  public_default as default,
  resolvePreviewImpactLevel,
  toPublicExtracted
};
