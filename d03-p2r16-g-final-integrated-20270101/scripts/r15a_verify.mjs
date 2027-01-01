// D-03 P2-R15-A — HTTP 검증 (격리 PG 18.7 55477): F14-01·05~10·17·18 반례 실측.
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { appendFileSync, writeFileSync } from "node:fs";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const HTTP_LOG = process.env.R2B_HTTP_LOG;
const TAG = process.env.R2B_TAG || "r15a";
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const app = (await import(`file://${TREE}/artifacts/api-server/dist/app.mjs`)).default;

const TOKEN = "r15a-session-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "알투비 사 R15A 검증 법인";
const STOCK = "654329";
const REPORT_DATE = "2099-12-31";
const REASON = "R15-A 검증용 정정 사유 — 원문 대조 확인";
const REASON_ACK = "R15-A 검증용 확인 저장 — 원문 대조 후 승인";
const EOK = 100_000_000;
const clone = (v) => JSON.parse(JSON.stringify(v));
const cases = [];
let baseUrl = "";
let client;
let csrfTokenGlobal = "";
function newCase(caseId, title) {
  const c = { caseId, title, checks: [], pass: false };
  cases.push(c);
  c.add = (name, pass, detail) => c.checks.push({ name, pass: Boolean(pass), detail: detail === undefined ? null : detail });
  c.finish = () => { c.pass = c.checks.length > 0 && c.checks.every((x) => x.pass); return c; };
  return c;
}
let receiptSeq = 0;
const nextReceipt = () => `20991231${String(9_600_000 + ++receiptSeq).padStart(7, "0")}`;
async function q(sql, params = []) { return client.query(sql, params); }
async function seed(receiptNo, fundingAmount) {
  const normalV = { fundingAmount, conversionPrice: 5_000, legacyNote: "R15A 최초" };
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
async function reportCorrect(id, mutate, reason = REASON, extra = {}) {
  const got = await getReport(id);
  if (got.status !== 200) throw new Error(`GET report ${id} failed: ${got.status} ${got.text.slice(0, 200)}`);
  const st = { display: got.json.extracted, version: got.json.extractionVersion };
  const body = { previousExtracted: clone(st.display), previousVersion: clone(st.version), extracted: mutate(clone(st.display)), reason, ...extra };
  return { res: await postReport(id, body, csrfTokenGlobal), state: st };
}
const conflictWarnings = (res, label) => {
  const conflicts = Array.isArray(res.json?.financialConsistencyConflicts) ? res.json.financialConsistencyConflicts : [];
  const picked = conflicts.filter((x) => (label === undefined ? true : String(x.label).includes(label)));
  return { conflicts, picked, warnings: picked.flatMap((x) => (Array.isArray(x.warnings) ? x.warnings : [])) };
};
const overlap = (warnings) => warnings.find((x) => x.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP");
const fmt = (v) => `${Number(v).toLocaleString("en-US")}원`;

const pairwiseRows = () => [
  { name: "셀1 G1", allocationRowKey: "ROW-R15P1A", ownership: "GROUP_TOTAL", ownershipRef: "G-R15G1", sourceCellId: "C-R15C1", investmentAmount: 90 * EOK },
  { name: "셀1 G2", allocationRowKey: "ROW-R15P1B", ownership: "GROUP_TOTAL", ownershipRef: "G-R15G2", sourceCellId: "C-R15C1", investmentAmount: 90 * EOK },
  { name: "셀2 G2", allocationRowKey: "ROW-R15P2A", ownership: "GROUP_TOTAL", ownershipRef: "G-R15G2", sourceCellId: "C-R15C2", investmentAmount: 90 * EOK },
  { name: "셀2 G3", allocationRowKey: "ROW-R15P2B", ownership: "GROUP_TOTAL", ownershipRef: "G-R15G3", sourceCellId: "C-R15C2", investmentAmount: 90 * EOK },
  { name: "셀3 G1", allocationRowKey: "ROW-R15P3A", ownership: "GROUP_TOTAL", ownershipRef: "G-R15G1", sourceCellId: "C-R15C3", investmentAmount: 90 * EOK },
  { name: "셀3 G3", allocationRowKey: "ROW-R15P3B", ownership: "GROUP_TOTAL", ownershipRef: "G-R15G3", sourceCellId: "C-R15C3", investmentAmount: 90 * EOK },
];
const twoBucketRows = () => [
  { name: "90억 G1", allocationRowKey: "ROW-R15D90A", ownership: "GROUP_TOTAL", ownershipRef: "G-R15DG1", sourceCellId: "C-R15D90", investmentAmount: 90 * EOK },
  { name: "90억 G2", allocationRowKey: "ROW-R15D90B", ownership: "GROUP_TOTAL", ownershipRef: "G-R15DG2", sourceCellId: "C-R15D90", investmentAmount: 90 * EOK },
  { name: "110억 G1", allocationRowKey: "ROW-R15D110A", ownership: "GROUP_TOTAL", ownershipRef: "G-R15DG1", sourceCellId: "C-R15D110", investmentAmount: 110 * EOK },
  { name: "110억 G2", allocationRowKey: "ROW-R15D110B", ownership: "GROUP_TOTAL", ownershipRef: "G-R15DG2", sourceCellId: "C-R15D110", investmentAmount: 110 * EOK },
];
const threeBucketRows = () => [
  { name: "70억 G1", allocationRowKey: "ROW-R15B70A", ownership: "GROUP_TOTAL", ownershipRef: "G-R15BG1", sourceCellId: "C-R15B70", investmentAmount: 70 * EOK },
  { name: "70억 G2", allocationRowKey: "ROW-R15B70B", ownership: "GROUP_TOTAL", ownershipRef: "G-R15BG2", sourceCellId: "C-R15B70", investmentAmount: 70 * EOK },
  { name: "90억 G1", allocationRowKey: "ROW-R15B90A", ownership: "GROUP_TOTAL", ownershipRef: "G-R15BG1", sourceCellId: "C-R15B90", investmentAmount: 90 * EOK },
  { name: "90억 G2", allocationRowKey: "ROW-R15B90B", ownership: "GROUP_TOTAL", ownershipRef: "G-R15BG2", sourceCellId: "C-R15B90", investmentAmount: 90 * EOK },
  { name: "110억 G1", allocationRowKey: "ROW-R15B110A", ownership: "GROUP_TOTAL", ownershipRef: "G-R15BG1", sourceCellId: "C-R15B110", investmentAmount: 110 * EOK },
  { name: "110억 G2", allocationRowKey: "ROW-R15B110B", ownership: "GROUP_TOTAL", ownershipRef: "G-R15BG2", sourceCellId: "C-R15B110", investmentAmount: 110 * EOK },
];
const conflictGH = () => [
  { name: "G70", allocationRowKey: "ROW-R15G70", ownership: "GROUP_TOTAL", ownershipRef: "G-R15", sourceCellId: "C-R15G70", investmentAmount: 70 * EOK },
  { name: "G90", allocationRowKey: "ROW-R15G90", ownership: "GROUP_TOTAL", ownershipRef: "G-R15", sourceCellId: "C-R15G90", investmentAmount: 90 * EOK },
  { name: "H70", allocationRowKey: "ROW-R15H70", ownership: "GROUP_TOTAL", ownershipRef: "H-R15", sourceCellId: "C-R15H70", investmentAmount: 70 * EOK },
  { name: "H90", allocationRowKey: "ROW-R15H90", ownership: "GROUP_TOTAL", ownershipRef: "H-R15", sourceCellId: "C-R15H90", investmentAmount: 90 * EOK },
  { name: "C3 G", allocationRowKey: "ROW-R15C3G", ownership: "GROUP_TOTAL", ownershipRef: "G-R15", sourceCellId: "C-R15C3", investmentAmount: 90 * EOK },
  { name: "C3 H", allocationRowKey: "ROW-R15C3H", ownership: "GROUP_TOTAL", ownershipRef: "H-R15", sourceCellId: "C-R15C3", investmentAmount: 90 * EOK },
];

async function finH11() {
  const c = newCase("FIN-H11", "R15-A F14-05 — FIN-H06 실현 최대 270억 vs 행 합산 상한 540억 분리");
  const { id } = await seed(nextReceipt(), 120 * EOK);
  const res = (await reportCorrect(id, (d) => { d.fundingAmount = 120 * EOK; d.recipientDetails = pairwiseRows(); return d; })).res;
  const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
  const maxProof = w?.feasibleMaximumProof;
  c.add("400 · possibleTotalMin 180억 · feasibleMaximum 270억 EXACT · possibleTotalMax 540억 RELAXED_ROW_SUM_UPPER_BOUND",
    res.status === 400 && Boolean(w) && w.possibleTotalMin === 180 * EOK && w.feasibleMaximum === 270 * EOK
      && w.feasibleMaximumStatus === "EXACT" && w.possibleTotalMax === 540 * EOK
      && w.possibleTotalMaxKind === "RELAXED_ROW_SUM_UPPER_BOUND" && w.relaxedUpperBound === 540 * EOK,
    { status: res.status, min: w?.possibleTotalMin, max: w?.feasibleMaximum, maxSt: w?.feasibleMaximumStatus, legacyMax: w?.possibleTotalMax });
  c.add("최대 증거: 3단위×90억 · 6행 배정 · 가능한 최대 비율 225.0%(실현 최대 기준)",
    Boolean(maxProof) && maxProof.feasibleMaximumStatus === "EXACT" && maxProof.selectedUnitAmounts?.length === 3
      && maxProof.assignmentByRow?.length === 6 && w?.possibleMaxRatioPercent === 225,
    { maxProof: maxProof ? { units: maxProof.selectedUnitAmounts, n: maxProof.assignmentByRow?.length } : null, pmr: w?.possibleMaxRatioPercent });
  c.add("detail·error 에 실현 가능한 최대 합계 270억 · 행 합산 상한(완화) 540억 문구 일치",
    String(w?.detail ?? "").includes(`실현 가능한 최대 합계 ${fmt(270 * EOK)}`)
      && String(w?.detail ?? "").includes(`행 합산 상한(완화) ${fmt(540 * EOK)}`)
      && String(res.json?.error ?? "").includes(`실현 가능한 최대 합계 ${fmt(270 * EOK)}`)
      && String(res.json?.error ?? "").includes(`행 합산 상한(완화) ${fmt(540 * EOK)}`),
    { detail: String(w?.detail ?? "").slice(0, 700) });
  return c.finish();
}

async function finH12() {
  const c = newCase("FIN-H12", "R15-A F14-06 — FIN-H08 조달 300억: 행 합산 상한 400억만으로 POSSIBLE_EXCESS 금지 → WITHIN");
  const { id } = await seed(nextReceipt(), 300 * EOK);
  const res = (await reportCorrect(id, (d) => { d.fundingAmount = 300 * EOK; d.recipientDetails = twoBucketRows(); return d; })).res;
  const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
  c.add("400 · 실현 최소 200억 · 실현 최대 200억 EXACT · 완화 상한 400억",
    res.status === 400 && Boolean(w) && w.possibleTotalMin === 200 * EOK && w.feasibleMaximum === 200 * EOK
      && w.feasibleMaximumStatus === "EXACT" && w.possibleTotalMax === 400 * EOK,
    { status: res.status, min: w?.possibleTotalMin, max: w?.feasibleMaximum, maxSt: w?.feasibleMaximumStatus, legacyMax: w?.possibleTotalMax });
  c.add("fundingComparison WITHIN · basis FEASIBLE_MAXIMUM_WITHIN_FUNDING · detail/error 에 POSSIBLE_EXCESS 부재",
    w?.fundingComparison === "WITHIN" && w?.fundingComparisonBasis === "FEASIBLE_MAXIMUM_WITHIN_FUNDING"
      && !String(w?.detail ?? "").includes("POSSIBLE_EXCESS") && !String(res.json?.error ?? "").includes("POSSIBLE_EXCESS"),
    { fc: w?.fundingComparison, basis: w?.fundingComparisonBasis });
  return c.finish();
}

async function finH13() {
  const c = newCase("FIN-H13", "R15-A F14-07 — FIN-H08 조달 200억 경계값: 실현 최대=조달액 → WITHIN 정확 처리");
  const { id } = await seed(nextReceipt(), 200 * EOK);
  const res = (await reportCorrect(id, (d) => { d.fundingAmount = 200 * EOK; d.recipientDetails = twoBucketRows(); return d; })).res;
  const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
  c.add("min 200억 · max 200억 · WITHIN · 실현 최소 비율 100 · 최대 비율 100 · DEFINITE/POSSIBLE 부재",
    res.status === 400 && Boolean(w) && w.possibleTotalMin === 200 * EOK && w.feasibleMaximum === 200 * EOK
      && w.fundingComparison === "WITHIN" && w.feasibleMinRatioPercent === 100 && w.possibleMaxRatioPercent === 100
      && !String(w?.detail ?? "").includes("EXCESS"),
    { fc: w?.fundingComparison, fr: w?.feasibleMinRatioPercent, pmr: w?.possibleMaxRatioPercent, detail: String(w?.detail ?? "").slice(0, 400) });
  return c.finish();
}

async function finH14() {
  const c = newCase("FIN-H14", "R15-A F14-08 — FIN-H08 조달 199억: 실현 최소 200억 > 199억 → DEFINITE_EXCESS");
  const { id } = await seed(nextReceipt(), 199 * EOK);
  const res = (await reportCorrect(id, (d) => { d.fundingAmount = 199 * EOK; d.recipientDetails = twoBucketRows(); return d; })).res;
  const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
  c.add("min 200억 · max 200억 · DEFINITE_EXCESS · basis FEASIBLE_MINIMUM_EXCEEDS_FUNDING · 실현 최소 비율 100.5",
    res.status === 400 && Boolean(w) && w.possibleTotalMin === 200 * EOK && w.feasibleMaximum === 200 * EOK
      && w.fundingComparison === "DEFINITE_EXCESS" && w.fundingComparisonBasis === "FEASIBLE_MINIMUM_EXCEEDS_FUNDING"
      && w.feasibleMinRatioPercent === 100.5,
    { fc: w?.fundingComparison, basis: w?.fundingComparisonBasis, fr: w?.feasibleMinRatioPercent });
  return c.finish();
}

async function finH15() {
  const c = newCase("FIN-H15", "R15-A F14-09 — 실행 가능 배정 0건: DEFINITE_EXCESS·가능한 최대 금액 표현 차단, UNKNOWN 강등");
  const { id } = await seed(nextReceipt(), 200 * EOK);
  const res = (await reportCorrect(id, (d) => { d.fundingAmount = 200 * EOK; d.recipientDetails = threeBucketRows(); return d; })).res;
  const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
  const proof = w?.feasibleMinProof;
  c.add("400 · CONSERVATIVE_ONLY · INCONSISTENT_EVIDENCE · accepted 0 · feasibleMaximum null/UNCONFIRMED",
    res.status === 400 && Boolean(w) && w.feasibleMinStatus === "CONSERVATIVE_ONLY"
      && proof?.reason === "INCONSISTENT_EVIDENCE" && proof?.acceptedInterpretations === 0
      && w.feasibleMaximum === null && w.feasibleMaximumStatus === "UNCONFIRMED" && w.feasibleMaximumProof?.feasibleMaximum === null,
    { status: res.status, st: w?.feasibleMinStatus, reason: proof?.reason, max: w?.feasibleMaximum, maxSt: w?.feasibleMaximumStatus });
  c.add("fundingComparison UNKNOWN · basis INCONSISTENT_OWNERSHIP_EVIDENCE · possibleMaxRatioPercent null · 코드 분리",
    w?.fundingComparison === "UNKNOWN" && w?.fundingComparisonBasis === "INCONSISTENT_OWNERSHIP_EVIDENCE"
      && w?.possibleMaxRatioPercent === null && Array.isArray(w?.ownershipAmbiguityCodes)
      && w.ownershipAmbiguityCodes.includes("OWNERSHIP_UNIT_CAPACITY_CONFLICT"),
    { fc: w?.fundingComparison, basis: w?.fundingComparisonBasis, pmr: w?.possibleMaxRatioPercent, codes: w?.ownershipAmbiguityCodes });
  c.add("detail·error 에 DEFINITE_EXCESS·540억·가능한 최대 합계 540억 부재 · 실현 가능한 최대 합계 미확정 문구",
    !String(w?.detail ?? "").includes("DEFINITE_EXCESS") && !String(w?.detail ?? "").includes(fmt(540 * EOK))
      && !String(res.json?.error ?? "").includes("DEFINITE_EXCESS")
      && String(w?.detail ?? "").includes("실현 가능한 최대 합계 미확정")
      && String(w?.detail ?? "").includes("INCONSISTENT_OWNERSHIP_EVIDENCE"),
    { detail: String(w?.detail ?? "").slice(0, 700) });
  return c.finish();
}

async function finH16() {
  const c = newCase("FIN-H16", "R15-A F14-01·10·17·18 — 원본 금액·선택 해석 분리 + 확인 저장 후 재조회 역덮어쓰기 금지");
  const { id } = await seed(nextReceipt(), 120 * EOK);
  const rows = conflictGH();
  const first = await reportCorrect(id, (d) => { d.fundingAmount = 120 * EOK; d.recipientDetails = rows; return d; });
  const res = first.res;
  const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
  const proof = w?.feasibleMinProof;
  c.add("400 · EXACT 160억 · accepted 3 · infeasible 1 · feasibleMaximum 180억 EXACT",
    res.status === 400 && Boolean(w) && w.feasibleMinStatus === "EXACT" && w.possibleTotalMin === 160 * EOK
      && proof?.acceptedInterpretations === 3 && proof?.infeasibleInterpretations === 1
      && w.feasibleMaximum === 180 * EOK && w.feasibleMaximumStatus === "EXACT",
    { status: res.status, min: w?.possibleTotalMin, max: w?.feasibleMaximum, acc: proof?.acceptedInterpretations, inf: proof?.infeasibleInterpretations });
  const byRef = new Map((proof?.assignmentByRow ?? []).map((entry) => [entry.rowRef, entry]));
  const g70 = byRef.get("key:ROW-R15G70");
  const g90 = byRef.get("key:ROW-R15G90");
  const h70 = byRef.get("key:ROW-R15H70");
  const h90 = byRef.get("key:ROW-R15H90");
  c.add("배정 증거: 원문 금액 rawRowAmount 70/90·70/90 보존 · selectedInterpretationAmount 분리 · 상충 상태 표시",
    Boolean(g70 && g90 && h70 && h90)
      && g70.rawRowAmount === 70 * EOK && g90.rawRowAmount === 90 * EOK && h70.rawRowAmount === 70 * EOK && h90.rawRowAmount === 90 * EOK
      && typeof g70.selectedInterpretationAmount === "number" && g70.selectedInterpretationAmount === g90.selectedInterpretationAmount
      && ["MATCH", "DIFFERENT"].includes(g70.amountAgreement) && ["MATCH", "DIFFERENT"].includes(g90.amountAgreement)
      && g70.amountAgreement !== g90.amountAgreement
      && (proof?.unitAmountClaims ?? []).length >= 2,
    { g70, g90, h70, h90, claims: proof?.unitAmountClaims });
  c.add("F14-17 문구 일치: detail 과 error 모두 하한 70/140억 · 실현 최소 160억 · 실현 최대 180억 · 완화 상한 360억",
    String(w?.detail ?? "").includes(`보수적 하한 ${fmt(140 * EOK)}`)
      && String(w?.detail ?? "").includes(`실현 가능한 최소 합계 ${fmt(160 * EOK)}`)
      && String(w?.detail ?? "").includes(`실현 가능한 최대 합계 ${fmt(180 * EOK)}`)
      && String(w?.detail ?? "").includes(`행 합산 상한(완화) ${fmt(360 * EOK)}`)
      && String(res.json?.error ?? "").includes(`실현 가능한 최소 합계 ${fmt(160 * EOK)}`)
      && String(res.json?.error ?? "").includes(`실현 가능한 최대 합계 ${fmt(180 * EOK)}`),
    { detail: String(w?.detail ?? "").slice(0, 700) });
  // F14-18: 확인 저장 후 재조회 — 원본 금액 역덮어쓰기 금지
  const acked = await reportCorrect(id, (d) => {
    d.fundingAmount = 120 * EOK; d.recipientDetails = rows; return d;
  }, REASON_ACK, { acknowledgeFinancialConflict: true });
  c.add("확인 저장(acknowledgeFinancialConflict:true) 200/201 · 재조회 recipientDetails 원문 금액 70/90·70/90 유지",
    [200, 201].includes(acked.res.status),
    { status: acked.res.status, code: acked.res.json?.code, error: String(acked.res.json?.error ?? "").slice(0, 300) });
  const after = await getReport(id);
  const savedRows = Array.isArray(after.json?.extracted?.recipientDetails) ? after.json.extracted.recipientDetails : [];
  const savedAmounts = savedRows.map((row) => row.investmentAmount);
  c.add("재조회 원본 금액 = [70억,90억,70억,90억] (선택 해석 금액으로 역덮어쓰기 없음) · 행 키 순서 보존",
    after.status === 200 && savedRows.length === 6
      && savedAmounts.slice(0, 4).join(",") === [70 * EOK, 90 * EOK, 70 * EOK, 90 * EOK].join(",")
      && savedRows[0]?.allocationRowKey === "ROW-R15G70" && savedRows[1]?.allocationRowKey === "ROW-R15G90",
    { status: after.status, amounts: savedAmounts, keys: savedRows.map((row) => row.allocationRowKey) });
  return c.finish();
}

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r15a-csrf', $2)", [HASH, new Date("2199-01-01T00:00:00.000Z")]);
  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
  const startedAt = new Date().toISOString();
  try {
    const s = await httpCall({ method: "GET", path: "/api/admin/auth/session", csrf: false });
    csrfTokenGlobal = s.json?.csrfToken;
    if (s.status !== 200 || typeof csrfTokenGlobal !== "string") throw new Error(`session bootstrap failed: ${s.status}`);
    for (const fn of [finH11, finH12, finH13, finH14, finH15, finH16]) {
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
      phase: "post", tag: TAG, tree: TREE, startedAt, finishedAt: new Date().toISOString(),
      total: cases.length, pass: cases.filter((c) => c.pass).length, fail: cases.filter((c) => !c.pass).length,
      checks: cases.reduce((n, c) => n + c.checks.length, 0),
      checksPass: cases.reduce((n, c) => n + c.checks.filter((x) => x.pass).length, 0),
      failedCases: cases.filter((c) => !c.pass).map((c) => c.caseId),
      passedCases: cases.filter((c) => c.pass).map((c) => c.caseId),
      expectedCases: 6,
    };
    writeFileSync(`${OUT_DIR}/r15a-verify.json`, JSON.stringify({ summary, cases }, null, 2) + "\n");
    console.log("SUMMARY", JSON.stringify(summary));
    process.exitCode = cases.length === 6 && cases.every((c) => c.pass) ? 0 : 1;
  } finally {
    if (typeof server.closeAllConnections === "function") server.closeAllConnections();
    await new Promise((resolve) => server.close(resolve));
    await client.end();
  }
}
await main().then(() => {
  process.exit(process.exitCode ?? 0);
}).catch((error) => {
  try { writeFileSync(`${OUT_DIR}/r15a-verify.json`, JSON.stringify({ summary: { phase: "post", error: String((error && error.stack) || error) }, cases }, null, 2) + "\n"); } catch { /* ignore */ }
  console.error(error);
  process.exit(2);
});
