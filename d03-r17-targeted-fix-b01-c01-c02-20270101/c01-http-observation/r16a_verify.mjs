// D-03 P2-R16-A — HTTP 검증 (R17-A 교정본: FIN-H27 동시 배치 측정 구간 분리 — 요청 준비 후 전체 측정 시작, performance.now 단조 시계).
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { appendFileSync, writeFileSync } from "node:fs";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const HTTP_LOG = process.env.R2B_HTTP_LOG;
const TAG = process.env.R2B_TAG || "r16a";
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const app = (await import(`file://${TREE}/artifacts/api-server/dist/app.mjs`)).default;

const TOKEN = "r16a-session-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "알투비 사 R16A 검증 법인";
const STOCK = "654330";
const REPORT_DATE = "2099-12-31";
const REASON = "R16-A 검증용 정정 사유 — 원문 대조 확인";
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
const nextReceipt = () => `20991231${String(9_700_000 + ++receiptSeq).padStart(7, "0")}`;
async function q(sql, params = []) { return client.query(sql, params); }
async function seed(receiptNo, fundingAmount) {
  const normalV = { fundingAmount, conversionPrice: 5_000, legacyNote: "R16A 최초" };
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
  const durationMs = Date.now() - started;
  if (HTTP_LOG) appendFileSync(HTTP_LOG, JSON.stringify({ ts: new Date().toISOString(), method, path, status: res.status, durationMs }) + "\n");
  return { status: res.status, json, text, durationMs };
}
const getReport = (id) => httpCall({ method: "GET", path: `/api/admin/reports/${id}`, csrf: false });
const postReport = (id, body, csrfToken) => httpCall({ method: "POST", path: `/api/admin/reports/${id}/extraction-corrections`, body, csrfToken });
async function reportState(id) {
  const got = await getReport(id);
  if (got.status !== 200) throw new Error(`GET report ${id} failed: ${got.status} ${got.text.slice(0, 200)}`);
  return { display: got.json.extracted, version: got.json.extractionVersion };
}
async function reportCorrect(id, mutate, reason = REASON, extra = {}) {
  const st = await reportState(id);
  const body = { previousExtracted: clone(st.display), previousVersion: clone(st.version), extracted: mutate(clone(st.display)), reason, ...extra };
  return { res: await postReport(id, body, csrfTokenGlobal), state: st, body };
}
const conflictWarnings = (res, label) => {
  const conflicts = Array.isArray(res.json?.financialConsistencyConflicts) ? res.json.financialConsistencyConflicts : [];
  const picked = conflicts.filter((x) => (label === undefined ? true : String(x.label).includes(label)));
  return { conflicts, picked, warnings: picked.flatMap((x) => (Array.isArray(x.warnings) ? x.warnings : [])) };
};
const overlap = (warnings) => warnings.find((x) => x.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP");
const fmt = (v) => `${Number(v).toLocaleString("en-US")}원`;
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
    allWarningCodes: conflictWarnings(res, "정정 extracted").warnings.map((w) => w.code),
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
const freeRow = (key, eok, name) => row({ name, allocationRowKey: key, ownership: "GROUP_TOTAL", ownershipRef: undefined, investmentAmount: eok * EOK });
const pairwiseRows = () => [
  ...cellConflict("C1", ["G1", "G2"], 90, "P1"),
  ...cellConflict("C2", ["G2", "G3"], 90, "P2"),
  ...cellConflict("C3", ["G1", "G3"], 90, "P3"),
];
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
const largeDepthRows = () => {
  const rows = [];
  for (let index = 0; index < 200; index += 1) rows.push(...cellConflict(`C${index}`, [`X${index}`, `Y${index}`], 90, "L"));
  return rows;
};

async function finH21() {
  const c = newCase("FIN-H21", "EXT-R15-01 FIN-X15-01 — 제약 2행(90억 G1/G2)+자유 90억 → 실현 최대 270억·POSSIBLE_EXCESS (교정 전 180억·WITHIN)");
  const { id } = await seed(nextReceipt(), 200 * EOK);
  const rows = [...cellConflict("C1", ["G1", "G2"], 90, "X15"), freeRow("ROW-X15F", 90, "자유 행")];
  const res = (await reportCorrect(id, (d) => { d.fundingAmount = 200 * EOK; d.recipientDetails = rows; return d; })).res;
  const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
  const maxProof = w?.feasibleMaximumProof;
  c.add("400 · 실현 최소 90억 · 실현 최대 270억 EXACT · POSSIBLE_EXCESS/FEASIBLE_RANGE_EXCEEDS_FUNDING",
    res.status === 400 && Boolean(w) && w.possibleTotalMin === 90 * EOK && w.feasibleMaximum === 270 * EOK
      && w.feasibleMaximumStatus === "EXACT" && w.fundingComparison === "POSSIBLE_EXCESS"
      && w.fundingComparisonBasis === "FEASIBLE_RANGE_EXCEEDS_FUNDING",
    { status: res.status, min: w?.possibleTotalMin, max: w?.feasibleMaximum, fc: w?.fundingComparison });
  c.add("최대 증거 3단위(제약 G1·G2 90억 + 자유 가상 90억)·3행 배정 · maximumSearchComplete true · 비율 135% EXACT_FEASIBLE_MAXIMUM",
    Boolean(maxProof) && maxProof.feasibleMaximum === 270 * EOK && maxProof.maximumSearchComplete === true
      && maxProof.interpretationArithmeticUnrepresentable === 0
      && maxProof.selectedUnitAmounts?.length === 3 && maxProof.assignmentByRow?.length === 3
      && maxProof.selectedUnitAmounts.some((u) => String(u.unitKey).startsWith("unconstrained-max:9000000000"))
      && w.possibleMaxRatioPercent === 135 && w.possibleMaxRatioPercentKind === "EXACT_FEASIBLE_MAXIMUM"
      && w.feasibleMaximumRatioPercent === 135,
    { maxProof: maxProof ? { units: maxProof.selectedUnitAmounts, n: maxProof.assignmentByRow?.length } : null, pmr: w?.possibleMaxRatioPercent });
  c.add("detail·error 에 가능한 최대 합계 270억 · POSSIBLE_EXCESS 문구 일치",
    String(w?.detail ?? "").includes(`가능한 최대 합계 ${fmt(270 * EOK)}`)
      && String(w?.detail ?? "").includes("POSSIBLE_EXCESS(FEASIBLE_RANGE_EXCEEDS_FUNDING)")
      && String(res.json?.error ?? "").includes(`가능한 최대 합계 ${fmt(270 * EOK)}`)
      && String(res.json?.error ?? "").includes("POSSIBLE_EXCESS"),
    { detail: String(w?.detail ?? "").slice(0, 600) });
  return c.finish();
}

async function finH22() {
  const c = newCase("FIN-H22", "EXT-R15-01 FIN-X15-01 변형 — 자유 40억+50억 → 최소 180억·최대 270억·POSSIBLE_EXCESS");
  const { id } = await seed(nextReceipt(), 200 * EOK);
  const rows = [
    ...cellConflict("C1", ["G1", "G2"], 90, "X15B"),
    freeRow("ROW-X15B-F40", 40, "자유40"), freeRow("ROW-X15B-F50", 50, "자유50"),
  ];
  const res = (await reportCorrect(id, (d) => { d.fundingAmount = 200 * EOK; d.recipientDetails = rows; return d; })).res;
  const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
  const maxProof = w?.feasibleMaximumProof;
  c.add("400 · 최소 180억 · 최대 270억 EXACT · 완화 상한 270억 · POSSIBLE_EXCESS",
    res.status === 400 && Boolean(w) && w.possibleTotalMin === 180 * EOK && w.feasibleMaximum === 270 * EOK
      && w.feasibleMaximumStatus === "EXACT" && w.possibleTotalMax === 270 * EOK
      && w.fundingComparison === "POSSIBLE_EXCESS" && w.fundingComparisonBasis === "FEASIBLE_RANGE_EXCEEDS_FUNDING",
    { status: res.status, min: w?.possibleTotalMin, max: w?.feasibleMaximum, fc: w?.fundingComparison });
  c.add("최대 증거 4단위(G1·G2 90억 + 자유 40·50억)·4행 배정",
    Boolean(maxProof) && maxProof.selectedUnitAmounts?.length === 4 && maxProof.assignmentByRow?.length === 4
      && JSON.stringify(maxProof.selectedUnitAmounts.map((u) => u.amount).sort((a, b) => a - b)) === JSON.stringify([40 * EOK, 50 * EOK, 90 * EOK, 90 * EOK]),
    { units: maxProof?.selectedUnitAmounts });
  return c.finish();
}

async function finH23() {
  const c = newCase("FIN-H23", "EXT-R15-02·03 — 깊이 상한 중단: 실행 가능성 미입증 → UNKNOWN, 완화 비율 36%를 가능한 최대 비율로 표시 금지");
  const { id } = await seed(nextReceipt(), 100000 * EOK);
  const res = (await reportCorrect(id, (d) => { d.fundingAmount = 100000 * EOK; d.recipientDetails = largeDepthRows(); return d; })).res;
  const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
  const proof = w?.feasibleMinProof;
  c.add("400 · CONSERVATIVE_ONLY · RECURSION_DEPTH_EXCEEDED · accepted 0 · NOT_ESTABLISHED/NOT_RUN · UNKNOWN(RANGE_UNCONFIRMED)",
    res.status === 400 && Boolean(w) && proof?.feasibleMinStatus === "CONSERVATIVE_ONLY" && proof?.reason === "RECURSION_DEPTH_EXCEEDED"
      && proof?.acceptedInterpretations === 0 && proof?.feasibilityState === "NOT_ESTABLISHED" && proof?.optimizationState === "NOT_RUN"
      && w.fundingComparison === "UNKNOWN" && w.fundingComparisonBasis === "RANGE_UNCONFIRMED"
      && !String(w?.detail ?? "").includes("DEFINITE_EXCESS") && !String(res.json?.error ?? "").includes("WITHIN(RELAXED"),
    { status: res.status, st: proof?.feasibleMinStatus, reason: proof?.reason, fc: w?.fundingComparison, fState: proof?.feasibilityState });
  c.add("RELAXED_UPPER_BOUND 비율 분리: 실현 최대 비율 null · 완화 비율 36% 별도 라벨 · '· 가능한 최대 비율' 부재",
    w?.feasibleMaximumStatus === "RELAXED_UPPER_BOUND" && w?.feasibleMaximum === null
      && w?.feasibleMaximumRatioPercent === null && w?.possibleMaxRatioPercent === 36
      && w?.possibleMaxRatioPercentKind === "RELAXED_UPPER_BOUND_ESTIMATE" && w?.relaxedUpperBoundRatioPercent === 36
      && String(w?.detail ?? "").includes("실현 가능한 최대 비율 미확정")
      && String(w?.detail ?? "").includes("행 합산 상한(완화) 비율 36.0%")
      && !/[·] 가능한 최대 비율/.test(String(w?.detail ?? ""))
      && !String(w?.detail ?? "").includes("가능한 최대 비율 36.0%"),
    { maxSt: w?.feasibleMaximumStatus, fmr: w?.feasibleMaximumRatioPercent, pmr: w?.possibleMaxRatioPercent, kind: w?.possibleMaxRatioPercentKind, rur: w?.relaxedUpperBoundRatioPercent });
  return c.finish();
}

async function finH24() {
  const c = newCase("FIN-H24", "EXT-R15-03 EXACT 정상 소규모 보존 — pairwise 180~270억·DEFINITE_EXCESS·실현 비율 225%/완화 450% 필드 분리");
  const { id } = await seed(nextReceipt(), 120 * EOK);
  const res = (await reportCorrect(id, (d) => { d.fundingAmount = 120 * EOK; d.recipientDetails = pairwiseRows(); return d; })).res;
  const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
  const maxProof = w?.feasibleMaximumProof;
  c.add("400 · 최소 180억 · 최대 270억 EXACT · 완화 상한 540억 · DEFINITE_EXCESS/FEASIBLE_MINIMUM_EXCEEDS_FUNDING",
    res.status === 400 && Boolean(w) && w.possibleTotalMin === 180 * EOK && w.feasibleMaximum === 270 * EOK
      && w.feasibleMaximumStatus === "EXACT" && w.possibleTotalMax === 540 * EOK && w.relaxedUpperBound === 540 * EOK
      && w.fundingComparison === "DEFINITE_EXCESS" && w.fundingComparisonBasis === "FEASIBLE_MINIMUM_EXCEEDS_FUNDING"
      && maxProof?.maximumSearchComplete === true && maxProof?.selectedUnitAmounts?.length === 3 && maxProof?.assignmentByRow?.length === 6,
    { status: res.status, min: w?.possibleTotalMin, max: w?.feasibleMaximum, fc: w?.fundingComparison });
  c.add("비율 분리: 실현 최대 225% · 완화 450% · possibleMaxRatioPercent 225/EXACT_FEASIBLE_MAXIMUM · 문구 225.0%만 표시(450.0% 부재)",
    w?.feasibleMaximumRatioPercent === 225 && w?.relaxedUpperBoundRatioPercent === 450
      && w?.possibleMaxRatioPercent === 225 && w?.possibleMaxRatioPercentKind === "EXACT_FEASIBLE_MAXIMUM"
      && String(w?.detail ?? "").includes("· 가능한 최대 비율 225.0%")
      && !String(w?.detail ?? "").includes("450.0%")
      && String(w?.detail ?? "").includes(`실현 가능한 최대 합계 ${fmt(270 * EOK)}`)
      && String(w?.detail ?? "").includes(`행 합산 상한(완화) ${fmt(540 * EOK)}`),
    { fmr: w?.feasibleMaximumRatioPercent, rur: w?.relaxedUpperBoundRatioPercent, detail: String(w?.detail ?? "").slice(0, 400) });
  return c.finish();
}

async function finH25() {
  const c = newCase("FIN-H25", "EXT-R15-04 — 혼합 산술 실패 해석: 최대 UNCONFIRMED·proof 상태 일치(교정 전 외부 null+EXACT+내부 9e15 모순)");
  const { id } = await seed(nextReceipt(), 1_000_000_000_000_000);
  const rows = [
    row({ allocationRowKey: "ROW-H-G1", ownershipRef: "G-HUGE", sourceCellId: "CHG1", investmentAmount: 4_500_000_000_000_000 }),
    row({ allocationRowKey: "ROW-H-G2", ownershipRef: "G-HUGE", sourceCellId: "CHG2", investmentAmount: 5_000_000_000_000_000 }),
    row({ allocationRowKey: "ROW-H-A", ownershipRef: "A-HUGE", sourceCellId: "CHA1", investmentAmount: 4_500_000_000_000_000 }),
  ];
  const res = (await reportCorrect(id, (d) => { d.fundingAmount = 1_000_000_000_000_000; d.recipientDetails = rows; return d; })).res;
  const unsafe = conflictWarnings(res, "정정 extracted").warnings.find((x) => x.code === "UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT");
  const proof = unsafe?.feasibleMinProof;
  const maxProof = unsafe?.feasibleMaximumProof;
  c.add("400 · 안전 정수 보류 경고 · 해석 산술 실패 1건 보존(accepted 1 · arithmetic 1)",
    res.status === 400 && Boolean(unsafe) && proof?.acceptedInterpretations === 1 && proof?.arithmeticUnrepresentableInterpretations === 1,
    { status: res.status, acc: proof?.acceptedInterpretations, ar: proof?.arithmeticUnrepresentableInterpretations });
  c.add("최대 상태 일치: 외부 feasibleMaximum null/UNCONFIRMED ↔ proof null/UNCONFIRMED/UNSAFE_INTEGER_SUM · maximumSearchComplete false · interpretationArithmeticUnrepresentable 1",
    unsafe?.feasibleMaximum === null && unsafe?.feasibleMaximumStatus === "UNCONFIRMED"
      && maxProof?.feasibleMaximum === null && maxProof?.feasibleMaximumStatus === "UNCONFIRMED"
      && maxProof?.reason === "UNSAFE_INTEGER_SUM" && maxProof?.maximumSearchComplete === false
      && maxProof?.interpretationArithmeticUnrepresentable === 1
      && Array.isArray(maxProof?.selectedUnitAmounts) && maxProof.selectedUnitAmounts.length === 0
      && Array.isArray(maxProof?.assignmentByRow) && maxProof.assignmentByRow.length === 0,
    { maxSt: unsafe?.feasibleMaximumStatus, maxProof: maxProof ? { st: maxProof.feasibleMaximumStatus, max: maxProof.feasibleMaximum, reason: maxProof.reason, complete: maxProof.maximumSearchComplete, iar: maxProof.interpretationArithmeticUnrepresentable } : null });
  return c.finish();
}

async function finH26() {
  const c = newCase("FIN-H26", "EXT-R15-05 후보 집합 밀집형(100키×100행) — 후보 키 비용 예산 연동·기본 예산에서 CONSERVATIVE_ONLY 안전 강등(500 없음)");
  const { id } = await seed(nextReceipt(), 100000 * EOK);
  const groups = Array.from({ length: 100 }, (_, index) => `K${index}`);
  const rows = cellConflict("DENSE", groups, 90, "DN");
  const correct = await reportCorrect(id, (d) => { d.fundingAmount = 100000 * EOK; d.recipientDetails = rows; return d; });
  const res = correct.res;
  const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
  const proof = w?.feasibleMinProof;
  c.add("400(500 아님) · CONSERVATIVE_ONLY · SEARCH_BUDGET_EXCEEDED · searchSteps 400001 · accepted 1 · PROVEN_FEASIBLE/PARTIAL",
    res.status === 400 && Boolean(w) && proof?.feasibleMinStatus === "CONSERVATIVE_ONLY" && proof?.reason === "SEARCH_BUDGET_EXCEEDED"
      && proof?.searchSteps === 400001 && proof?.acceptedInterpretations === 1
      && proof?.feasibilityState === "PROVEN_FEASIBLE" && proof?.optimizationState === "PARTIAL",
    { status: res.status, st: proof?.feasibleMinStatus, reason: proof?.reason, steps: proof?.searchSteps, acc: proof?.acceptedInterpretations });
  c.add("실현 최대 null/RELAXED_UPPER_BOUND · WITHIN(RELAXED_UPPER_BOUND_WITHIN_FUNDING) · 응답 지연 통제(<10s)",
    w?.feasibleMaximum === null && w?.feasibleMaximumStatus === "RELAXED_UPPER_BOUND"
      && w?.fundingComparison === "WITHIN" && w?.fundingComparisonBasis === "RELAXED_UPPER_BOUND_WITHIN_FUNDING"
      && res.durationMs < 10000,
    { maxSt: w?.feasibleMaximumStatus, fc: w?.fundingComparison, durationMs: res.durationMs });
  return c.finish();
}

function bodyOf(rows, fundingAmount, prevState) {
  return { previousExtracted: clone(prevState.display), previousVersion: clone(prevState.version), extracted: { ...prevState.display, fundingAmount, recipientDetails: rows }, reason: REASON };
}
function utf8Bytes(body) { return Buffer.byteLength(JSON.stringify(body), "utf8"); }
function padRowsToNearLimit(makeRows, fundingAmount, prevState) {
  // 목표 본문 크기(UTF-8 바이트): 485KB 이상 508KB 이하 — 512KB 상한 직전.
  let pad = 0;
  let rows = makeRows(0);
  let bytes = utf8Bytes(bodyOf(rows, fundingAmount, prevState));
  for (let attempt = 0; attempt < 60; attempt += 1) {
    if (bytes >= 485 * 1024 && bytes <= 508 * 1024) break;
    const diff = 495 * 1024 - bytes;
    const perRow = diff / Math.max(rows.length, 1);
    pad = Math.max(0, pad + (diff > 0 ? Math.ceil(perRow) : Math.floor(perRow)));
    if (pad < 0) pad = 0;
    rows = makeRows(pad);
    bytes = utf8Bytes(bodyOf(rows, fundingAmount, prevState));
  }
  return { rows, bytes };
}

async function finH27() {
  const c = newCase("FIN-H27", "EXT-R15-05 본문 512KB 상한 직전 최대 입력 4종 + 동시 5요청 — 500 없음·지연 측정·정상 소규모 보존");
  const shapes = [];
  // (a) 행 수 최대형: 개별 행 다수(근거 없는 개인 행) — 경고 없이 200 처리.
  {
    const funding = 100_000_000_000_000;
    const { id } = await seed(nextReceipt(), funding);
    const st = await reportState(id);
    const built = padRowsToNearLimit((pad) => Array.from({ length: 5200 }, (_, i) => ({ name: `i${i}${pad ? " ".repeat(pad) : ""}`, allocationRowKey: `ROW-M${i}`, investmentAmount: 10_000_000 })), funding, st);
    const body = bodyOf(built.rows, funding, st);
    const bytes = utf8Bytes(body);
    const res = await postReport(id, body, csrfTokenGlobal);
    const w0 = overlap(conflictWarnings(res, "정정 extracted").warnings);
    shapes.push({ shape: "row-count-max", rows: built.rows.length, bytes, status: res.status, durationMs: res.durationMs });
    c.add(`(a) 행 수 최대형 ${built.rows.length}행 ${bytes}B(${(bytes / 1024).toFixed(1)}KB) — 500 아님·응답 ${res.durationMs}ms`,
      bytes <= 512 * 1024 && bytes >= 480 * 1024 && res.status !== 500 && [200, 201, 400].includes(res.status) && res.durationMs < 15000,
      { status: res.status, bytes, durationMs: res.durationMs }, observationOf(res, w0, { bytes }));
  }
  // (b) 후보 집합 밀집형: 한 셀에 1200개 강한 그룹 → 행당 후보 키 1200개.
  {
    const funding = 100000 * EOK;
    const groups = Array.from({ length: 1200 }, (_, i) => `KD${i}`);
    const { id } = await seed(nextReceipt(), funding);
    const st = await reportState(id);
    const built = padRowsToNearLimit((pad) => cellConflict("DENSEMAX", groups, 90, "DM").map((r) => ({ ...r, name: `${r.name}${pad ? " ".repeat(pad) : ""}` })), funding, st);
    const body = bodyOf(built.rows, funding, st);
    const bytes = utf8Bytes(body);
    const res = await postReport(id, body, csrfTokenGlobal);
    const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
    shapes.push({ shape: "dense-candidates", rows: built.rows.length, bytes, status: res.status, durationMs: res.durationMs, feasibleMinStatus: w?.feasibleMinStatus, reason: w?.feasibleMinProof?.reason });
    c.add(`(b) 후보 집합 밀집형 1200키×1200행 ${bytes}B(${(bytes / 1024).toFixed(1)}KB) — 500 아님·CONSERVATIVE_ONLY 강등·${res.durationMs}ms`,
      bytes <= 512 * 1024 && bytes >= 480 * 1024 && res.status === 400 && w?.feasibleMinStatus === "CONSERVATIVE_ONLY"
      && ["SEARCH_BUDGET_EXCEEDED", "RECURSION_DEPTH_EXCEEDED"].includes(w?.feasibleMinProof?.reason) && res.durationMs < 15000,
      { status: res.status, bytes, durationMs: res.durationMs, st: w?.feasibleMinStatus, reason: w?.feasibleMinProof?.reason }, observationOf(res, w, { bytes }));
  }
  // (c) 서로 다른 금액 버킷 최대형: 600개 서로 다른 금액 셀(각 G1/G2 충돌) — 깊이 상한 강등.
  {
    const funding = 100000 * EOK;
    const { id } = await seed(nextReceipt(), funding);
    const st = await reportState(id);
    const built = padRowsToNearLimit((pad) => Array.from({ length: 600 }, (_, i) => {
      const amount = (10 + i) * EOK;
      return ["G1", "G2"].map((g) => ({ name: `BT${i}-${g}${pad ? " ".repeat(pad) : ""}`, allocationRowKey: `ROW-BT${i}${g}`, ownership: "GROUP_TOTAL", ownershipRef: g, sourceCellId: `CBT${i}`, investmentAmount: amount }));
    }).flat(), funding, st);
    const body = bodyOf(built.rows, funding, st);
    const bytes = utf8Bytes(body);
    const res = await postReport(id, body, csrfTokenGlobal);
    const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
    shapes.push({ shape: "distinct-amount-buckets", rows: built.rows.length, bytes, status: res.status, durationMs: res.durationMs, feasibleMinStatus: w?.feasibleMinStatus, reason: w?.feasibleMinProof?.reason });
    c.add(`(c) 서로 다른 금액 버킷 600종 ${bytes}B(${(bytes / 1024).toFixed(1)}KB) — 500 아님·CONSERVATIVE_ONLY 강등·${res.durationMs}ms`,
      bytes <= 512 * 1024 && bytes >= 480 * 1024 && res.status === 400 && w?.feasibleMinStatus === "CONSERVATIVE_ONLY"
      && ["SEARCH_BUDGET_EXCEEDED", "RECURSION_DEPTH_EXCEEDED", "INCONSISTENT_EVIDENCE"].includes(w?.feasibleMinProof?.reason) && res.durationMs < 15000,
      { status: res.status, bytes, durationMs: res.durationMs, st: w?.feasibleMinStatus, reason: w?.feasibleMinProof?.reason }, observationOf(res, w, { bytes }));
  }
  // (d) 중복 이름 최대형: 키 없는 같은 이름 공동 행 대량 — AMBIGUOUS_ROW_IDENTITY.
  {
    const funding = 100 * EOK;
    const { id } = await seed(nextReceipt(), funding);
    const st = await reportState(id);
    const built = padRowsToNearLimit((pad) => Array.from({ length: 1000 }, () => ({ name: `같은이름최대${pad ? " ".repeat(pad) : ""}`, ownership: "GROUP_TOTAL", investmentAmount: 90 * EOK })), funding, st);
    const body = bodyOf(built.rows, funding, st);
    const bytes = utf8Bytes(body);
    const res = await postReport(id, body, csrfTokenGlobal);
    const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
    shapes.push({ shape: "duplicate-names", rows: built.rows.length, bytes, status: res.status, durationMs: res.durationMs, feasibleMinStatus: w?.feasibleMinStatus, reason: w?.feasibleMinProof?.reason, routeError: String(res.json?.error ?? "").slice(0, 120) });
    c.add(`(d) 중복 이름 최대형 1000행 ${bytes}B(${(bytes / 1024).toFixed(1)}KB) — 500 아님·업무 신원 중복 400 거부·${res.durationMs}ms`,
      bytes <= 512 * 1024 && bytes >= 480 * 1024 && res.status === 400 && res.durationMs < 15000
      && (w?.feasibleMinProof?.reason === "AMBIGUOUS_ROW_IDENTITY" || String(res.json?.error ?? "").includes("DUPLICATE_ARRAY_IDENTITY")),
      { status: res.status, bytes, durationMs: res.durationMs, reason: w?.feasibleMinProof?.reason, wcodes: conflictWarnings(res, "정정 extracted").warnings.map((x) => x.code), err: String(res.json?.error ?? "").slice(0, 200) }, observationOf(res, w, { bytes }));
  }
  // 동시 5요청: 밀집형(400) + 소규모 정상(400) 혼합 — EXT-R16-03 교정: 모든 사전 준비(seed·상태 조회·본문 생성)를
  //   끝낸 뒤 performance.now 단조 시계로 전체 측정 시작 → 동시 실행 → 전체 종료. 개별·전체 동일 시계.
  {
    const groups = Array.from({ length: 300 }, (_, i) => `KP${i}`);
    const denseRows = cellConflict("CONC", groups, 90, "CC");
    const prepared = [];
    const prepareDurations = [];
    for (let i = 0; i < 5; i += 1) {
      const p0 = performance.now();
      const { id } = await seed(nextReceipt(), 100000 * EOK);
      const st = await reportState(id);
      const rows = i % 2 === 0 ? denseRows : pairwiseRows();
      const funding = i % 2 === 0 ? 100000 * EOK : 120 * EOK;
      const body = { previousExtracted: clone(st.display), previousVersion: clone(st.version), extracted: { ...st.display, fundingAmount: funding, recipientDetails: rows }, reason: REASON };
      prepared.push({ id, body });
      prepareDurations.push(Math.round((performance.now() - p0) * 1000) / 1000);
    }
    const batchStarted = performance.now();
    const results = await Promise.all(prepared.map(async (request) => {
      const started = performance.now();
      const response = await postReport(request.id, request.body, csrfTokenGlobal);
      const finished = performance.now();
      return { response, started, finished, durationMs: finished - started };
    }));
    const batchFinished = performance.now();
    const wallMs = batchFinished - batchStarted;
    const statuses = results.map((r) => r.response.status);
    const durations = results.map((r) => r.durationMs);
    const maxDuration = Math.max(...durations);
    const pairRes = results[1].response;
    const pairW = overlap(conflictWarnings(pairRes, "정정 extracted").warnings);
    shapes.push({ shape: "concurrent-5", statuses, durations, maxDuration, wallMs, prepareDurations,
      pairwise: pairW ? { min: pairW.possibleTotalMin, max: pairW.feasibleMaximum, st: pairW.feasibleMaximumStatus } : null });
    c.add(`동시 5요청 전건 400(500 없음) · 최대 지연 ${maxDuration.toFixed(1)}ms · 총 ${wallMs.toFixed(1)}ms · 전체≥최대 개별`,
      statuses.every((s) => s === 400) && maxDuration < 15000 && wallMs < 30000 && wallMs + 1 >= maxDuration,
      { statuses, durations, maxDuration, wallMs, prepareDurations }, { statuses, durations, maxDuration, wallMs, prepareDurations });
    c.add("정상 소규모 사례 보존(동시 요청 중 pairwise: 최소 180억·실현 최대 270억 EXACT·DEFINITE_EXCESS) — 최대 입력 이후에도 동일",
      Boolean(pairW) && pairW.possibleTotalMin === 180 * EOK && pairW.feasibleMaximum === 270 * EOK
        && pairW.feasibleMaximumStatus === "EXACT" && pairW.fundingComparison === "DEFINITE_EXCESS",
      pairW ? { min: pairW.possibleTotalMin, max: pairW.feasibleMaximum, fc: pairW.fundingComparison } : null, observationOf(pairRes, pairW));
  }
  return c.finish();
}

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r16a-csrf', $2)", [HASH, new Date("2199-01-01T00:00:00.000Z")]);
  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
  const startedAt = new Date().toISOString();
  try {
    const s = await httpCall({ method: "GET", path: "/api/admin/auth/session", csrf: false });
    csrfTokenGlobal = s.json?.csrfToken;
    if (s.status !== 200 || typeof csrfTokenGlobal !== "string") throw new Error(`session bootstrap failed: ${s.status}`);
    for (const fn of [finH21, finH22, finH23, finH24, finH25, finH26, finH27]) {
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
      expectedCases: 7,
    };
    writeFileSync(`${OUT_DIR}/r16a-verify.json`, JSON.stringify({ summary, cases }, null, 2) + "\n");
    console.log("SUMMARY", JSON.stringify(summary));
    process.exitCode = cases.length === 7 && cases.every((c) => c.pass) ? 0 : 1;
  } finally {
    if (typeof server.closeAllConnections === "function") server.closeAllConnections();
    await new Promise((resolve) => server.close(resolve));
    await client.end();
  }
}
await main().then(() => {
  process.exit(process.exitCode ?? 0);
}).catch((error) => {
  try { writeFileSync(`${OUT_DIR}/r16a-verify.json`, JSON.stringify({ summary: { phase: "post", error: String((error && error.stack) || error) }, cases }, null, 2) + "\n"); } catch { /* ignore */ }
  console.error(error);
  process.exit(2);
});
