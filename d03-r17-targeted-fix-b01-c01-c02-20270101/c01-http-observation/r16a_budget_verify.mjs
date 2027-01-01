// D-03 P2-R16-A — 예산 강제 모드 HTTP 검증 (실 PG 18.7 55480).
// DART_OWNERSHIP_COVER_SEARCH_BUDGET=3 → FIN-H28 (EXT-R15-02 극소 예산 UNKNOWN 강등)
// DART_OWNERSHIP_COVER_SEARCH_BUDGET=4 → FIN-H29·H30 (EXT-R15-02 PROVEN_FEASIBLE+PARTIAL 제한 판정)
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { appendFileSync, writeFileSync } from "node:fs";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const HTTP_LOG = process.env.R2B_HTTP_LOG;
const TAG = process.env.R2B_TAG || "r16a-budget";
const BUDGET = process.env.DART_OWNERSHIP_COVER_SEARCH_BUDGET;
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const app = (await import(`file://${TREE}/artifacts/api-server/dist/app.mjs`)).default;

const TOKEN = "r16a-budget-session-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "알투비 사 R16A 예산 검증 법인";
const STOCK = "654331";
const REPORT_DATE = "2099-12-31";
const REASON = "R16-A 예산 모드 검증용 정정 사유";
const EOK = 100_000_000;
const clone = (v) => JSON.parse(JSON.stringify(v));
const cases = [];
let baseUrl = "";
let client;
let csrfTokenGlobal = "";
function newCase(caseId, title) {
  const c = { caseId, title, checks: [], pass: false };
  cases.push(c);
  c.add = (name, pass, detail, observation) => c.checks.push({ name, pass: Boolean(pass), detail: detail === undefined ? null : detail,
    ...(observation !== undefined ? { observation } : {}) });
  c.finish = () => { c.pass = c.checks.length > 0 && c.checks.every((x) => x.pass); return c; };
  return c;
}
let receiptSeq = 0;
const nextReceipt = () => `20991231${String(9_800_000 + ++receiptSeq).padStart(7, "0")}`;
async function q(sql, params = []) { return client.query(sql, params); }
async function seed(receiptNo, fundingAmount) {
  const normalV = { fundingAmount, conversionPrice: 5_000, legacyNote: "R16A 예산 최초" };
  const ins = await q(
    `INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, market_cap, extracted, summary, dart_url, status)
     VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, $5, $6::jsonb, 'summary', $7, 'sent') RETURNING id`,
    [receiptNo, REPORT_DATE, CORP, STOCK, null, JSON.stringify(normalV), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`]);
  return { id: ins.rows[0].id, receiptNo };
}
async function httpCall({ method = "POST", path, body, csrf = true, csrfToken }) {
  const headers = { cookie: COOKIE };
  if (body !== undefined) headers["content-type"] = "application/json";
  if (csrf && csrfToken) headers["x-csrf-token"] = csrfToken;
  const started = Date.now();
  const res = await fetch(`${baseUrl}${path}`, { method, headers, body: body === undefined ? undefined : JSON.stringify(body), signal: AbortSignal.timeout(60000) });
  const text = await res.text();
  let json = null;
  try { json = text ? JSON.parse(text) : null; } catch { json = null; }
  if (HTTP_LOG) appendFileSync(HTTP_LOG, JSON.stringify({ ts: new Date().toISOString(), method, path, status: res.status, durationMs: Date.now() - started }) + "\n");
  return { status: res.status, json, text };
}
const getReport = (id) => httpCall({ method: "GET", path: `/api/admin/reports/${id}`, csrf: false });
const postReport = (id, body, csrfToken) => httpCall({ method: "POST", path: `/api/admin/reports/${id}/extraction-corrections`, body, csrfToken });
async function reportCorrect(id, mutate, reason = REASON) {
  const got = await getReport(id);
  if (got.status !== 200) throw new Error(`GET report ${id} failed: ${got.status}`);
  const st = { display: got.json.extracted, version: got.json.extractionVersion };
  const body = { previousExtracted: clone(st.display), previousVersion: clone(st.version), extracted: mutate(clone(st.display)), reason };
  return { res: await postReport(id, body, csrfTokenGlobal) };
}
const conflictWarnings = (res) => {
  const conflicts = Array.isArray(res.json?.financialConsistencyConflicts) ? res.json.financialConsistencyConflicts : [];
  const picked = conflicts.filter((x) => String(x.label).includes("정정 extracted"));
  return picked.flatMap((x) => (Array.isArray(x.warnings) ? x.warnings : []));
};
const overlap = (warnings) => warnings.find((x) => x.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP");
const FINANCIAL_FIELDS = [
  "code", "classification", "scopeReason", "possibleTotalMin", "possibleTotalMax", "conservativeLowerBound",
  "feasibleMaximum", "feasibleMaximumStatus", "feasibleMinStatus", "feasibilityState", "optimizationState",
  "fundingComparison", "fundingComparisonBasis", "finality", "relaxedUpperBound",
  "feasibleMinRatioPercent", "feasibleMinRatioKind", "derivedRatioPercent", "derivedRatioPercentKind",
  "possibleMaxRatioPercent", "possibleMaxRatioPercentKind", "feasibleMaximumRatioPercent", "relaxedUpperBoundRatioPercent",
  "possibleTotalMaxKind", "totalInvestmentAmountKind", "ownershipEvidenceStatus", "ownershipAmbiguityCodes",
  "feasibleMinProof", "feasibleMaximumProof", "rowIdentityBasis", "target", "detail",
];
const ABSENT = "__ABSENT__";
/* EXT-R17-C01: R17-A 관측 레코드 모양(check.observation)을 그대로 재사용해 금융 구조를 원문 그대로 보존한다. */
function financialObservation(w) {
  if (!w) return null;
  const present = {};
  const value = {};
  for (const key of FINANCIAL_FIELDS) {
    const has = Object.prototype.hasOwnProperty.call(w, key);
    present[key] = has;
    value[key] = has ? (w[key] === undefined ? ABSENT : w[key]) : ABSENT;
  }
  return { fieldPresence: present, fields: value };
}
function observationOf(res, warning, extra = {}) {
  return {
    status: res.status,
    durationMs: res.durationMs ?? null,
    financial: financialObservation(warning),
    allWarningCodes: conflictWarnings(res).map((w) => w.code),
    messages: {
      detail: warning && Object.prototype.hasOwnProperty.call(warning, "detail") ? warning.detail : ABSENT,
      error: res.json && Object.prototype.hasOwnProperty.call(res.json, "error") ? res.json.error : ABSENT,
    },
    ...extra,
  };
}
const row = (over = {}) => ({ name: "그룹 G", allocationRowKey: "ROW-A", ownership: "GROUP_TOTAL", investmentAmount: 70 * EOK, ...over });
const cellConflict = (cellId, groups, eok, tag = "C") => groups.map((group) => row({
  allocationRowKey: `ROW-${tag}-${cellId}-${group}`, ownershipRef: group, sourceCellId: cellId, investmentAmount: eok * EOK, name: `${cellId} ${group}`,
}));
const threeBucketRows = () => [
  ...cellConflict("B70", ["G1", "G2"], 70, "B"),
  ...cellConflict("B90", ["G1", "G2"], 90, "B"),
  ...cellConflict("B110", ["G1", "G2"], 110, "B"),
];
const legacyRows = () => [
  row({ allocationRowKey: "ROW-L1", ownershipRef: "G-L", investmentAmount: 70 * EOK }),
  row({ allocationRowKey: "ROW-L2", ownershipRef: "G-L", investmentAmount: 90 * EOK }),
  row({ allocationRowKey: "ROW-LU", ownershipRef: undefined, investmentAmount: 90 * EOK }),
];

async function finH28() {
  const c = newCase("FIN-H28", "EXT-R15-02·03 예산 3(F14-09 불가능 입력) — DEFINITE_EXCESS 금지·UNKNOWN(RANGE_UNCONFIRMED)·완화 비율 분리");
  const { id } = await seed(nextReceipt(), 200 * EOK);
  const res = (await reportCorrect(id, (d) => { d.fundingAmount = 200 * EOK; d.recipientDetails = threeBucketRows(); return d; })).res;
  const w = overlap(conflictWarnings(res));
  const proof = w?.feasibleMinProof;
  c.add("400 · CONSERVATIVE_ONLY·SEARCH_BUDGET_EXCEEDED·searchBudget 3/searchSteps 4·accepted 0·NOT_ESTABLISHED/NOT_RUN",
    res.status === 400 && Boolean(w) && proof?.feasibleMinStatus === "CONSERVATIVE_ONLY" && proof?.reason === "SEARCH_BUDGET_EXCEEDED"
      && proof?.searchBudget === 3 && proof?.searchSteps === 4 && proof?.acceptedInterpretations === 0
      && proof?.feasibilityState === "NOT_ESTABLISHED" && proof?.optimizationState === "NOT_RUN",
    { status: res.status, budget: proof?.searchBudget, steps: proof?.searchSteps, acc: proof?.acceptedInterpretations, fState: proof?.feasibilityState }, observationOf(res, w));
  c.add("보수 하한 270억 > 조달 200억이지만 UNKNOWN(RANGE_UNCONFIRMED) · DEFINITE_EXCESS 부재(교정 전 DEFINITE_EXCESS)",
    w?.conservativeLowerBound === 270 * EOK && w?.fundingComparison === "UNKNOWN" && w?.fundingComparisonBasis === "RANGE_UNCONFIRMED"
      && !String(w?.detail ?? "").includes("DEFINITE_EXCESS") && !String(res.json?.error ?? "").includes("DEFINITE_EXCESS")
      && String(w?.detail ?? "").includes("UNKNOWN(RANGE_UNCONFIRMED)"),
    { fc: w?.fundingComparison, basis: w?.fundingComparisonBasis }, observationOf(res, w));
  c.add("RELAXED_UPPER_BOUND 비율 분리: 실현 최대 비율 null·완화 비율 270% 별도 라벨·'· 가능한 최대 비율' 부재",
    w?.feasibleMaximumStatus === "RELAXED_UPPER_BOUND" && w?.feasibleMaximum === null && w?.feasibleMaximumRatioPercent === null
      && w?.possibleMaxRatioPercent === 270 && w?.possibleMaxRatioPercentKind === "RELAXED_UPPER_BOUND_ESTIMATE"
      && w?.relaxedUpperBoundRatioPercent === 270
      && String(w?.detail ?? "").includes("실현 가능한 최대 비율 미확정 · 행 합산 상한(완화) 비율 270.0%")
      && !/[·] 가능한 최대 비율/.test(String(w?.detail ?? "")),
    { maxSt: w?.feasibleMaximumStatus, pmr: w?.possibleMaxRatioPercent, kind: w?.possibleMaxRatioPercentKind, rur: w?.relaxedUpperBoundRatioPercent }, observationOf(res, w));
  return c.finish();
}

async function finH29() {
  const c = newCase("FIN-H29", "EXT-R15-02 예산 4(legacyRows) — PROVEN_FEASIBLE+PARTIAL: 증명된 하한 초과로 DEFINITE_EXCESS 유지(조달 60억)");
  const { id } = await seed(nextReceipt(), 60 * EOK);
  const res = (await reportCorrect(id, (d) => { d.fundingAmount = 60 * EOK; d.recipientDetails = legacyRows(); return d; })).res;
  const w = overlap(conflictWarnings(res));
  const proof = w?.feasibleMinProof;
  c.add("400 · CONSERVATIVE_ONLY·SEARCH_BUDGET_EXCEEDED·searchBudget 4/searchSteps 5·accepted 1·PROVEN_FEASIBLE/PARTIAL",
    res.status === 400 && Boolean(w) && proof?.feasibleMinStatus === "CONSERVATIVE_ONLY" && proof?.reason === "SEARCH_BUDGET_EXCEEDED"
      && proof?.searchBudget === 4 && proof?.searchSteps === 5 && proof?.acceptedInterpretations === 1
      && proof?.feasibilityState === "PROVEN_FEASIBLE" && proof?.optimizationState === "PARTIAL",
    { status: res.status, steps: proof?.searchSteps, acc: proof?.acceptedInterpretations, fState: proof?.feasibilityState, oState: proof?.optimizationState }, observationOf(res, w));
  c.add("DEFINITE_EXCESS/LOWER_BOUND_EXCEEDS_FUNDING(보수 하한 70억 > 60억) · 상세·오류 문구 일치 · 완화 비율 300% 분리",
    w?.fundingComparison === "DEFINITE_EXCESS" && w?.fundingComparisonBasis === "LOWER_BOUND_EXCEEDS_FUNDING"
      && String(w?.detail ?? "").includes("DEFINITE_EXCESS(LOWER_BOUND_EXCEEDS_FUNDING)")
      && String(res.json?.error ?? "").includes("DEFINITE_EXCESS")
      && w?.feasibleMaximumRatioPercent === null && w?.possibleMaxRatioPercentKind === "RELAXED_UPPER_BOUND_ESTIMATE"
      && w?.relaxedUpperBoundRatioPercent === 300 && !/[·] 가능한 최대 비율/.test(String(w?.detail ?? "")),
    { fc: w?.fundingComparison, basis: w?.fundingComparisonBasis, rur: w?.relaxedUpperBoundRatioPercent }, observationOf(res, w));
  return c.finish();
}

async function finH30() {
  const c = newCase("FIN-H30", "EXT-R15-02 예산 4(legacyRows) — PROVEN_FEASIBLE+PARTIAL: 완화 상한 180억 ≤ 조달 300억 → WITHIN");
  const { id } = await seed(nextReceipt(), 300 * EOK);
  const res = (await reportCorrect(id, (d) => { d.fundingAmount = 300 * EOK; d.recipientDetails = legacyRows(); return d; })).res;
  const w = overlap(conflictWarnings(res));
  const proof = w?.feasibleMinProof;
  c.add("400 · PROVEN_FEASIBLE/PARTIAL + WITHIN(RELAXED_UPPER_BOUND_WITHIN_FUNDING) · 완화 상한 180억",
    res.status === 400 && Boolean(w) && proof?.feasibilityState === "PROVEN_FEASIBLE" && proof?.optimizationState === "PARTIAL"
      && w?.possibleTotalMax === 180 * EOK && w?.fundingComparison === "WITHIN"
      && w?.fundingComparisonBasis === "RELAXED_UPPER_BOUND_WITHIN_FUNDING"
      && String(w?.detail ?? "").includes("WITHIN(RELAXED_UPPER_BOUND_WITHIN_FUNDING)"),
    { status: res.status, fc: w?.fundingComparison, basis: w?.fundingComparisonBasis, max: w?.possibleTotalMax }, observationOf(res, w));
  return c.finish();
}

async function main() {
  const plan = BUDGET === "3" ? [finH28] : (BUDGET === "4" ? [finH29, finH30] : null);
  if (!plan) throw new Error(`DART_OWNERSHIP_COVER_SEARCH_BUDGET must be 3 or 4 (got ${JSON.stringify(BUDGET)})`);
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r16a-budget-csrf', $2)", [HASH, new Date("2199-01-01T00:00:00.000Z")]);
  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
  const startedAt = new Date().toISOString();
  try {
    const s = await httpCall({ method: "GET", path: "/api/admin/auth/session", csrf: false });
    csrfTokenGlobal = s.json?.csrfToken;
    if (s.status !== 200 || typeof csrfTokenGlobal !== "string") throw new Error(`session bootstrap failed: ${s.status}`);
    for (const fn of plan) {
      try { await fn(); } catch (error) {
        let c = cases[cases.length - 1];
        if (!c) c = newCase((fn.name || "case").toUpperCase(), "case execution");
        c.add("case execution", false, String((error && error.stack) || error).slice(0, 1400));
        c.pass = false;
      }
      const c = cases[cases.length - 1];
      console.log(`${c.pass ? "PASS" : "FAIL"} ${c.caseId} ${c.title}` + (c.pass ? "" : ` ${JSON.stringify(c.checks.filter((x) => !x.pass)).slice(0, 1800)}`));
    }
    const summary = {
      phase: "post", tag: TAG, budget: BUDGET, tree: TREE, startedAt, finishedAt: new Date().toISOString(),
      total: cases.length, pass: cases.filter((c) => c.pass).length, fail: cases.filter((c) => !c.pass).length,
      checks: cases.reduce((n, c) => n + c.checks.length, 0),
      checksPass: cases.reduce((n, c) => n + c.checks.filter((x) => x.pass).length, 0),
      failedCases: cases.filter((c) => !c.pass).map((c) => c.caseId),
      passedCases: cases.filter((c) => c.pass).map((c) => c.caseId),
      expectedCases: plan.length,
    };
    writeFileSync(`${OUT_DIR}/r16a-budget-verify.json`, JSON.stringify({ summary, cases }, null, 2) + "\n");
    console.log("SUMMARY", JSON.stringify(summary));
    process.exitCode = cases.length === plan.length && cases.every((c) => c.pass) ? 0 : 1;
  } finally {
    if (typeof server.closeAllConnections === "function") server.closeAllConnections();
    await new Promise((resolve) => server.close(resolve));
    await client.end();
  }
}
await main().then(() => {
  process.exit(process.exitCode ?? 0);
}).catch((error) => {
  try { writeFileSync(`${OUT_DIR}/r16a-budget-verify.json`, JSON.stringify({ summary: { phase: "post", error: String((error && error.stack) || error) }, cases }, null, 2) + "\n"); } catch { /* ignore */ }
  console.error(error);
  process.exit(2);
});
