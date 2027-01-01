// D-03 P2-R17-A — HTTP 검증 (격리 PG 18.7 55485):
//   · R16-A 금융 반례 보존(FIN-H21~H26) + EXT-R16-01 분류(F16-05) + EXT-R16-02 비용(F16-08/10/11 HTTP 보존)
//   · EXT-R16-03/F16-15·16: 요청 준비와 실행 분리 · performance.now 단조 시계 · 서버 in-flight 관측 · 동시 소규모 결과 일치
//   · F16-14: 512KB 경계(직전 최대 입력 + 초과 거부)
//   · F16-17: 조달금액 최소·최대 ±1원 독립 판정기 대조
//   · F16-18: 비율 종류 하류 소비(EXACT/RELAXED/UNCONFIRMED)
//   · EXT-R16-06 지원: 모든 검사가 실제로 검사한 필드를 원본 그대로(문자열 절단 없음) 관측 증거에 기록한다.
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { appendFileSync, writeFileSync } from "node:fs";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const HTTP_LOG = process.env.R2B_HTTP_LOG;
const TAG = process.env.R2B_TAG || "r17a";
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const app = (await import(`file://${TREE}/artifacts/api-server/dist/app.mjs`)).default;

const TOKEN = "r17a-session-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "알투비 사 R17A 검증 법인";
const STOCK = "654330";
const REPORT_DATE = "2099-12-31";
const REASON = "R17-A 검증용 정정 사유 — 원문 대조 확인";
const EOK = 100_000_000;
const clone = (v) => JSON.parse(JSON.stringify(v));
const ABSENT = "__ABSENT__";
const cases = [];
let baseUrl = "";
let client;
let csrfTokenGlobal = "";
const inflight = { current: 0, max: 0, events: [] };

function newCase(caseId, title, f16) {
  const c = { caseId, f16: f16 ?? null, title, checks: [], pass: false, primaryObservation: null };
  cases.push(c);
  c.add = (name, pass, observation, fieldsChecked) => c.checks.push({
    name, pass: Boolean(pass), fieldsChecked: fieldsChecked ?? [], observation: observation === undefined ? null : observation,
  });
  c.finish = () => { c.pass = c.checks.length > 0 && c.checks.every((x) => x.pass); return c; };
  return c;
}
let receiptSeq = 0;
const nextReceipt = () => `20991231${String(9_800_000 + ++receiptSeq).padStart(7, "0")}`;
async function q(sql, params = []) { return client.query(sql, params); }
async function seed(receiptNo, fundingAmount) {
  const normalV = { fundingAmount, conversionPrice: 5_000, legacyNote: "R17A 최초" };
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
  const started = performance.now();
  const res = await fetch(`${baseUrl}${path}`, { method, headers, body: body === undefined ? undefined : JSON.stringify(body), signal: AbortSignal.timeout(60000) });
  const text = await res.text();
  let json = null;
  try { json = text ? JSON.parse(text) : null; } catch { json = null; }
  const durationMs = Math.round((performance.now() - started) * 1000) / 1000;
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
const financialWarningsOf = (res) => {
  const conflicts = Array.isArray(res.json?.financialConsistencyConflicts) ? res.json.financialConsistencyConflicts : [];
  return conflicts.flatMap((x) => (Array.isArray(x.warnings) ? x.warnings : []));
};
const conflictWarnings = (res, label) => {
  const conflicts = Array.isArray(res.json?.financialConsistencyConflicts) ? res.json.financialConsistencyConflicts : [];
  const picked = conflicts.filter((x) => (label === undefined ? true : String(x.label).includes(label)));
  return { conflicts, picked, warnings: picked.flatMap((x) => (Array.isArray(x.warnings) ? x.warnings : [])) };
};
const overlap = (warnings) => warnings.find((x) => x.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP");
const unsafe = (warnings) => warnings.find((x) => x.code === "UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT");
const fmt = (v) => `${Number(v).toLocaleString("en-US")}원`;

/* EXT-R16-06: 검사에 쓰는 관측 필드를 원본 그대로 보존한다(문자열 절단·축약 금지, 누락과 null 구분). */
const FINANCIAL_FIELDS = [
  "code", "classification", "scopeReason", "possibleTotalMin", "possibleTotalMax", "conservativeLowerBound",
  "feasibleMaximum", "feasibleMaximumStatus", "feasibleMinStatus", "feasibilityState", "optimizationState",
  "fundingComparison", "fundingComparisonBasis", "finality", "relaxedUpperBound",
  "feasibleMinRatioPercent", "feasibleMinRatioKind", "derivedRatioPercent", "derivedRatioPercentKind",
  "possibleMaxRatioPercent", "possibleMaxRatioPercentKind", "feasibleMaximumRatioPercent", "relaxedUpperBoundRatioPercent",
  "possibleTotalMaxKind", "totalInvestmentAmountKind", "ownershipEvidenceStatus", "ownershipAmbiguityCodes",
  "feasibleMinProof", "feasibleMaximumProof", "rowIdentityBasis", "target", "detail",
];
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
    allWarningCodes: financialWarningsOf(res).map((w) => w.code),
    messages: {
      detail: warning && Object.prototype.hasOwnProperty.call(warning, "detail") ? warning.detail : ABSENT,
      error: res.json && Object.prototype.hasOwnProperty.call(res.json, "error") ? res.json.error : ABSENT,
    },
    ...extra,
  };
}
function fieldValue(observation, dotted) {
  let cur = observation;
  for (const part of dotted.split(".")) {
    if (cur === null || cur === undefined || !Object.prototype.hasOwnProperty.call(cur, part)) return undefined;
    cur = cur[part];
  }
  return cur;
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
const largeDepthRows = () => {
  const rows = [];
  for (let index = 0; index < 200; index += 1) rows.push(...cellConflict(`C${index}`, [`X${index}`, `Y${index}`], 90, "L"));
  return rows;
};

async function finH21(c) {
  const { id } = await seed(nextReceipt(), 200 * EOK);
  const rows = [...cellConflict("C1", ["G1", "G2"], 90, "X15"),
    freeRow("ROW-X15F", 90, "자유 행")];
  const correct = await reportCorrect(id, (d) => { d.fundingAmount = 200 * EOK; d.recipientDetails = rows; return d; });
  const res = correct.res;
  const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
  const maxProof = w?.feasibleMaximumProof;
  const obs = observationOf(res, w);
  c.primaryObservation = obs;
  c.add("400 · 실현 최소 90억 · 실현 최대 270억 EXACT · POSSIBLE_EXCESS/FEASIBLE_RANGE_EXCEEDS_FUNDING",
    res.status === 400 && Boolean(w) && w.possibleTotalMin === 90 * EOK && w.feasibleMaximum === 270 * EOK
      && w.feasibleMaximumStatus === "EXACT" && w.fundingComparison === "POSSIBLE_EXCESS"
      && w.fundingComparisonBasis === "FEASIBLE_RANGE_EXCEEDS_FUNDING",
    obs, ["status", "financial.fields.possibleTotalMin", "financial.fields.feasibleMaximum", "financial.fields.feasibleMaximumStatus",
      "financial.fields.fundingComparison", "financial.fields.fundingComparisonBasis"]);
  c.add("최대 증거 3단위·3행 배정 · maximumSearchComplete true · 산술 제외 0 · 최소 EXACT 근거 NO_ARITHMETIC_EXCLUSION · 비율 135% EXACT_FEASIBLE_MAXIMUM",
    Boolean(maxProof) && maxProof.feasibleMaximum === 270 * EOK && maxProof.maximumSearchComplete === true
      && maxProof.interpretationArithmeticUnrepresentable === 0
      && maxProof.selectedUnitAmounts?.length === 3 && maxProof.assignmentByRow?.length === 3
      && maxProof.selectedUnitAmounts.some((u) => String(u.unitKey).startsWith("unconstrained-max:9000000000"))
      && w.possibleMaxRatioPercent === 135 && w.possibleMaxRatioPercentKind === "EXACT_FEASIBLE_MAXIMUM" && w.feasibleMaximumRatioPercent === 135
      && w.feasibleMinProof?.feasibleMinStatus === "EXACT" && w.feasibleMinProof?.minimumExactnessBasis === "NO_ARITHMETIC_EXCLUSION"
      && w.feasibleMinProof?.arithmeticExclusionDispositions?.PROVEN_ABOVE_SAFE_MINIMUM === 0
      && w.feasibleMinProof?.unprovenArithmeticExclusionCount === 0,
    obs, ["financial.fields.feasibleMaximumProof.feasibleMaximum", "financial.fields.feasibleMaximumProof.maximumSearchComplete",
      "financial.fields.feasibleMaximumProof.interpretationArithmeticUnrepresentable", "financial.fields.feasibleMaximumProof.selectedUnitAmounts",
      "financial.fields.feasibleMaximumProof.assignmentByRow", "financial.fields.possibleMaxRatioPercent",
      "financial.fields.possibleMaxRatioPercentKind", "financial.fields.feasibleMaximumRatioPercent",
      "financial.fields.feasibleMinProof.feasibleMinStatus", "financial.fields.feasibleMinProof.minimumExactnessBasis",
      "financial.fields.feasibleMinProof.arithmeticExclusionDispositions"]);
  c.add("detail·error 에 가능한 최대 합계 270억 · POSSIBLE_EXCESS 문구 일치(원문 전체 보존)",
    String(w?.detail ?? "").includes(`가능한 최대 합계 ${fmt(270 * EOK)}`)
      && String(w?.detail ?? "").includes("POSSIBLE_EXCESS(FEASIBLE_RANGE_EXCEEDS_FUNDING)")
      && String(res.json?.error ?? "").includes(`가능한 최대 합계 ${fmt(270 * EOK)}`)
      && String(res.json?.error ?? "").includes("POSSIBLE_EXCESS"),
    obs, ["messages.detail", "messages.error"]);
  return c.finish();
}

async function finH22(c) {
  const { id } = await seed(nextReceipt(), 200 * EOK);
  const rows = [...cellConflict("C1", ["G1", "G2"], 90, "X15B"), freeRow("ROW-X15B-F40", 40, "자유40"), freeRow("ROW-X15B-F50", 50, "자유50")];
  const res = (await reportCorrect(id, (d) => { d.fundingAmount = 200 * EOK; d.recipientDetails = rows; return d; })).res;
  const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
  const maxProof = w?.feasibleMaximumProof;
  const obs = observationOf(res, w);
  c.primaryObservation = obs;
  c.add("400 · 최소 180억 · 최대 270억 EXACT · 완화 상한 270억 · POSSIBLE_EXCESS · 최소 근거 NO_ARITHMETIC_EXCLUSION",
    res.status === 400 && Boolean(w) && w.possibleTotalMin === 180 * EOK && w.feasibleMaximum === 270 * EOK
      && w.feasibleMaximumStatus === "EXACT" && w.possibleTotalMax === 270 * EOK
      && w.fundingComparison === "POSSIBLE_EXCESS" && w.fundingComparisonBasis === "FEASIBLE_RANGE_EXCEEDS_FUNDING"
      && w.feasibleMinProof?.minimumExactnessBasis === "NO_ARITHMETIC_EXCLUSION",
    obs, ["status", "financial.fields.possibleTotalMin", "financial.fields.feasibleMaximum", "financial.fields.feasibleMaximumStatus",
      "financial.fields.possibleTotalMax", "financial.fields.fundingComparison", "financial.fields.fundingComparisonBasis",
      "financial.fields.feasibleMinProof.minimumExactnessBasis"]);
  c.add("최대 증거 4단위(G1·G2 90억 + 자유 40·50억)·4행 배정 · maximumSearchComplete true",
    Boolean(maxProof) && maxProof.selectedUnitAmounts?.length === 4 && maxProof.assignmentByRow?.length === 4
      && maxProof.maximumSearchComplete === true
      && JSON.stringify(maxProof.selectedUnitAmounts.map((u) => u.amount).sort((a, b) => a - b)) === JSON.stringify([40 * EOK, 50 * EOK, 90 * EOK, 90 * EOK]),
    obs, ["financial.fields.feasibleMaximumProof.selectedUnitAmounts", "financial.fields.feasibleMaximumProof.assignmentByRow",
      "financial.fields.feasibleMaximumProof.maximumSearchComplete"]);
  return c.finish();
}

async function finH23(c) {
  const { id } = await seed(nextReceipt(), 100000 * EOK);
  const res = (await reportCorrect(id, (d) => { d.fundingAmount = 100000 * EOK; d.recipientDetails = largeDepthRows(); return d; })).res;
  const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
  const proof = w?.feasibleMinProof;
  const obs = observationOf(res, w);
  c.primaryObservation = obs;
  c.add("400 · CONSERVATIVE_ONLY · RECURSION_DEPTH_EXCEEDED · accepted 0 · NOT_ESTABLISHED/NOT_RUN · UNKNOWN(RANGE_UNCONFIRMED)",
    res.status === 400 && Boolean(w) && proof?.feasibleMinStatus === "CONSERVATIVE_ONLY" && proof?.reason === "RECURSION_DEPTH_EXCEEDED"
      && proof?.acceptedInterpretations === 0 && proof?.feasibilityState === "NOT_ESTABLISHED" && proof?.optimizationState === "NOT_RUN"
      && w.fundingComparison === "UNKNOWN" && w.fundingComparisonBasis === "RANGE_UNCONFIRMED"
      && !String(w?.detail ?? "").includes("DEFINITE_EXCESS") && !String(res.json?.error ?? "").includes("WITHIN(RELAXED"),
    obs, ["status", "financial.fields.feasibleMinProof.feasibleMinStatus", "financial.fields.feasibleMinProof.reason",
      "financial.fields.feasibleMinProof.acceptedInterpretations", "financial.fields.feasibleMinProof.feasibilityState",
      "financial.fields.feasibleMinProof.optimizationState", "financial.fields.fundingComparison",
      "financial.fields.fundingComparisonBasis", "messages.detail", "messages.error"]);
  c.add("RELAXED_UPPER_BOUND 비율 분리: 실현 최대 비율 null · 완화 비율 36% 별도 라벨 · '· 가능한 최대 비율' 부재",
    w?.feasibleMaximumStatus === "RELAXED_UPPER_BOUND" && w?.feasibleMaximum === null
      && w?.feasibleMaximumRatioPercent === null && w?.possibleMaxRatioPercent === 36
      && w?.possibleMaxRatioPercentKind === "RELAXED_UPPER_BOUND_ESTIMATE" && w?.relaxedUpperBoundRatioPercent === 36
      && String(w?.detail ?? "").includes("실현 가능한 최대 비율 미확정")
      && String(w?.detail ?? "").includes("행 합산 상한(완화) 비율 36.0%")
      && !/[·] 가능한 최대 비율/.test(String(w?.detail ?? ""))
      && !String(w?.detail ?? "").includes("가능한 최대 비율 36.0%"),
    obs, ["financial.fields.feasibleMaximumStatus", "financial.fields.feasibleMaximum", "financial.fields.feasibleMaximumRatioPercent",
      "financial.fields.possibleMaxRatioPercent", "financial.fields.possibleMaxRatioPercentKind",
      "financial.fields.relaxedUpperBoundRatioPercent", "messages.detail"]);
  return c.finish();
}

async function finH24(c) {
  const { id } = await seed(nextReceipt(), 120 * EOK);
  const res = (await reportCorrect(id, (d) => { d.fundingAmount = 120 * EOK; d.recipientDetails = pairwiseRows(); return d; })).res;
  const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
  const maxProof = w?.feasibleMaximumProof;
  const obs = observationOf(res, w);
  c.primaryObservation = obs;
  c.add("400 · 최소 180억 · 최대 270억 EXACT · 완화 상한 540억 · DEFINITE_EXCESS/FEASIBLE_MINIMUM_EXCEEDS_FUNDING",
    res.status === 400 && Boolean(w) && w.possibleTotalMin === 180 * EOK && w.feasibleMaximum === 270 * EOK
      && w.feasibleMaximumStatus === "EXACT" && w.possibleTotalMax === 540 * EOK && w.relaxedUpperBound === 540 * EOK
      && w.fundingComparison === "DEFINITE_EXCESS" && w.fundingComparisonBasis === "FEASIBLE_MINIMUM_EXCEEDS_FUNDING"
      && maxProof?.maximumSearchComplete === true && maxProof?.selectedUnitAmounts?.length === 3 && maxProof?.assignmentByRow?.length === 6,
    obs, ["status", "financial.fields.possibleTotalMin", "financial.fields.feasibleMaximum", "financial.fields.feasibleMaximumStatus",
      "financial.fields.possibleTotalMax", "financial.fields.relaxedUpperBound", "financial.fields.fundingComparison",
      "financial.fields.fundingComparisonBasis", "financial.fields.feasibleMaximumProof.maximumSearchComplete",
      "financial.fields.feasibleMaximumProof.selectedUnitAmounts", "financial.fields.feasibleMaximumProof.assignmentByRow"]);
  c.add("비율 분리: 실현 최대 225% · 완화 450% · possibleMaxRatioPercent 225/EXACT_FEASIBLE_MAXIMUM · 문구 225.0%만 표시(450.0% 부재)",
    w?.feasibleMaximumRatioPercent === 225 && w?.relaxedUpperBoundRatioPercent === 450
      && w?.possibleMaxRatioPercent === 225 && w?.possibleMaxRatioPercentKind === "EXACT_FEASIBLE_MAXIMUM"
      && String(w?.detail ?? "").includes("· 가능한 최대 비율 225.0%")
      && !String(w?.detail ?? "").includes("450.0%")
      && String(w?.detail ?? "").includes(`실현 가능한 최대 합계 ${fmt(270 * EOK)}`)
      && String(w?.detail ?? "").includes(`행 합산 상한(완화) ${fmt(540 * EOK)}`),
    obs, ["financial.fields.feasibleMaximumRatioPercent", "financial.fields.relaxedUpperBoundRatioPercent",
      "financial.fields.possibleMaxRatioPercent", "financial.fields.possibleMaxRatioPercentKind", "messages.detail"]);
  return c.finish();
}

async function finH25(c) {
  const { id } = await seed(nextReceipt(), 1_000_000_000_000_000);
  const rows = [
    row({ allocationRowKey: "ROW-H-G1", ownershipRef: "G-HUGE", sourceCellId: "CHG1", investmentAmount: 4_500_000_000_000_000 }),
    row({ allocationRowKey: "ROW-H-G2", ownershipRef: "G-HUGE", sourceCellId: "CHG2", investmentAmount: 5_000_000_000_000_000 }),
    row({ allocationRowKey: "ROW-H-A", ownershipRef: "A-HUGE", sourceCellId: "CHA1", investmentAmount: 4_500_000_000_000_000 }),
  ];
  const res = (await reportCorrect(id, (d) => { d.fundingAmount = 1_000_000_000_000_000; d.recipientDetails = rows; return d; })).res;
  const w = unsafe(conflictWarnings(res, "정정 extracted").warnings);
  const proof = w?.feasibleMinProof;
  const maxProof = w?.feasibleMaximumProof;
  const obs = observationOf(res, w);
  c.primaryObservation = obs;
  c.add("400 · 안전 정수 보류 경고 · 해석 산술 실패 1건 보존(accepted 1 · arithmetic 1) · 최소 EXACT 유지 + 제외 사유 PROVEN_ABOVE_SAFE_MINIMUM 1",
    res.status === 400 && Boolean(w) && proof?.acceptedInterpretations === 1 && proof?.arithmeticUnrepresentableInterpretations === 1
      && proof?.feasibleMinStatus === "EXACT"
      && proof?.arithmeticExclusionDispositions?.PROVEN_ABOVE_SAFE_MINIMUM === 1
      && proof?.arithmeticExclusionDispositions?.INPUT_PRECISION_UNVERIFIED === 0
      && proof?.unprovenArithmeticExclusionCount === 0
      && proof?.minimumExactnessBasis === "ALL_EXCLUDED_PROVEN_ABOVE_SAFE_MINIMUM",
    obs, ["status", "financial.fields.feasibleMinProof.acceptedInterpretations",
      "financial.fields.feasibleMinProof.arithmeticUnrepresentableInterpretations", "financial.fields.feasibleMinProof.feasibleMinStatus",
      "financial.fields.feasibleMinProof.arithmeticExclusionDispositions", "financial.fields.feasibleMinProof.unprovenArithmeticExclusionCount",
      "financial.fields.feasibleMinProof.minimumExactnessBasis"]);
  c.add("최대 상태 일치: 외부 feasibleMaximum null/UNCONFIRMED ↔ proof null/UNCONFIRMED/UNSAFE_INTEGER_SUM · maximumSearchComplete false · interpretationArithmeticUnrepresentable 1",
    w?.feasibleMaximum === null && w?.feasibleMaximumStatus === "UNCONFIRMED"
      && maxProof?.feasibleMaximum === null && maxProof?.feasibleMaximumStatus === "UNCONFIRMED"
      && maxProof?.reason === "UNSAFE_INTEGER_SUM" && maxProof?.maximumSearchComplete === false
      && maxProof?.interpretationArithmeticUnrepresentable === 1
      && Array.isArray(maxProof?.selectedUnitAmounts) && maxProof.selectedUnitAmounts.length === 0
      && Array.isArray(maxProof?.assignmentByRow) && maxProof.assignmentByRow.length === 0,
    obs, ["financial.fields.feasibleMaximum", "financial.fields.feasibleMaximumStatus",
      "financial.fields.feasibleMaximumProof.feasibleMaximum", "financial.fields.feasibleMaximumProof.feasibleMaximumStatus",
      "financial.fields.feasibleMaximumProof.reason", "financial.fields.feasibleMaximumProof.maximumSearchComplete",
      "financial.fields.feasibleMaximumProof.interpretationArithmeticUnrepresentable",
      "financial.fields.feasibleMaximumProof.selectedUnitAmounts", "financial.fields.feasibleMaximumProof.assignmentByRow"]);
  return c.finish();
}

async function finH25B(c) {
  // EXT-R16-01/F16-05: 비정수 선택 금액 100.5 — 제외 정당성 미입증 → EXACT 금지(CONSERVATIVE_ONLY)
  const { id } = await seed(nextReceipt(), 150);
  const rows = [
    row({ allocationRowKey: "ROW-F05-A", ownershipRef: "G1", sourceCellId: "CF05-A", investmentAmount: 100 }),
    row({ allocationRowKey: "ROW-F05-B", ownershipRef: "G1", sourceCellId: "CF05-B", investmentAmount: 100.5 }),
    row({ allocationRowKey: "ROW-F05-C", ownershipRef: "G1", sourceCellId: "CF05-C", investmentAmount: 200 }),
  ];
  const res = (await reportCorrect(id, (d) => { d.fundingAmount = 150; d.recipientDetails = rows; return d; })).res;
  const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
  const proof = w?.feasibleMinProof;
  const obs = observationOf(res, w);
  c.primaryObservation = obs;
  c.add("F16-05 HTTP · 비정수 입력 제외는 입증 아님 → 최소 CONSERVATIVE_ONLY·UNSAFE_INTEGER_SUM·INPUT_PRECISION_UNVERIFIED 1·UNPROVEN_EXCLUSION_BLOCKED_EXACT·DEFINITE_EXCESS 아님",
    res.status === 400 && Boolean(w) && proof?.feasibleMinStatus === "CONSERVATIVE_ONLY" && proof?.exactnessProven === false
      && proof?.reason === "UNSAFE_INTEGER_SUM" && proof?.acceptedInterpretations === 2
      && proof?.arithmeticUnrepresentableInterpretations === 1
      && proof?.arithmeticExclusionDispositions?.INPUT_PRECISION_UNVERIFIED === 1
      && proof?.arithmeticExclusionDispositions?.PROVEN_ABOVE_SAFE_MINIMUM === 0
      && proof?.unprovenArithmeticExclusionCount === 1
      && proof?.minimumExactnessBasis === "UNPROVEN_EXCLUSION_BLOCKED_EXACT"
      && w.fundingComparison === "UNKNOWN" && w.fundingComparisonBasis === "RANGE_UNCONFIRMED"
      && w.fundingComparison === "DEFINITE_EXCESS" === false,
    obs, ["status", "financial.fields.feasibleMinProof.feasibleMinStatus", "financial.fields.feasibleMinProof.exactnessProven",
      "financial.fields.feasibleMinProof.reason", "financial.fields.feasibleMinProof.acceptedInterpretations",
      "financial.fields.feasibleMinProof.arithmeticUnrepresentableInterpretations",
      "financial.fields.feasibleMinProof.arithmeticExclusionDispositions", "financial.fields.feasibleMinProof.unprovenArithmeticExclusionCount",
      "financial.fields.feasibleMinProof.minimumExactnessBasis", "financial.fields.fundingComparison", "financial.fields.fundingComparisonBasis"]);
  return c.finish();
}

async function finH26(c) {
  const { id } = await seed(nextReceipt(), 100000 * EOK);
  const groups = Array.from({ length: 100 }, (_, index) => `K${index}`);
  const rows = cellConflict("DENSE", groups, 90, "DN");
  const correct = await reportCorrect(id, (d) => { d.fundingAmount = 100000 * EOK; d.recipientDetails = rows; return d; });
  const res = correct.res;
  const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
  const proof = w?.feasibleMinProof;
  const obs = observationOf(res, w);
  c.primaryObservation = obs;
  c.add("400(500 아님) · CONSERVATIVE_ONLY · SEARCH_BUDGET_EXCEEDED · searchSteps 400001 · accepted 1 · PROVEN_FEASIBLE/PARTIAL",
    res.status === 400 && Boolean(w) && proof?.feasibleMinStatus === "CONSERVATIVE_ONLY" && proof?.reason === "SEARCH_BUDGET_EXCEEDED"
      && proof?.searchSteps === 400001 && proof?.acceptedInterpretations === 1
      && proof?.feasibilityState === "PROVEN_FEASIBLE" && proof?.optimizationState === "PARTIAL",
    obs, ["status", "financial.fields.feasibleMinProof.feasibleMinStatus", "financial.fields.feasibleMinProof.reason",
      "financial.fields.feasibleMinProof.searchSteps", "financial.fields.feasibleMinProof.acceptedInterpretations",
      "financial.fields.feasibleMinProof.feasibilityState", "financial.fields.feasibleMinProof.optimizationState"]);
  c.add("실현 최대 null/RELAXED_UPPER_BOUND · WITHIN(RELAXED_UPPER_BOUND_WITHIN_FUNDING) · 응답 지연 통제(<10s) · 비용 계측 필드 기록",
    w?.feasibleMaximum === null && w?.feasibleMaximumStatus === "RELAXED_UPPER_BOUND"
      && w?.fundingComparison === "WITHIN" && w?.fundingComparisonBasis === "RELAXED_UPPER_BOUND_WITHIN_FUNDING"
      && res.durationMs < 10000
      && typeof proof?.candidateKeyCanonicalizationEntryCount === "number" && proof.candidateKeyCanonicalizationEntryCount > 0
      && typeof proof?.sameAmountCandidateProbeCount === "number",
    obs, ["financial.fields.feasibleMaximum", "financial.fields.feasibleMaximumStatus", "financial.fields.fundingComparison",
      "financial.fields.fundingComparisonBasis", "durationMs"]);
  return c.finish();
}

function bodyOf(rows, fundingAmount, prevState) {
  return { previousExtracted: clone(prevState.display), previousVersion: clone(prevState.version), extracted: { ...prevState.display, fundingAmount, recipientDetails: rows }, reason: REASON };
}
function utf8Bytes(body) { return Buffer.byteLength(JSON.stringify(body), "utf8"); }
function padRowsToNearLimit(makeRows, fundingAmount, prevState) {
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

async function f16_14(c) {
  // F16-14: 512KB 경계 — 상한 직전(495KB대) 최대 입력 정상 처리(500 없음), 상한 초과 본문은 내부 오류 없는 정상 거부.
  const shapes = [];
  // (a) 행 수 최대형
  {
    const funding = 100_000_000_000_000;
    const { id } = await seed(nextReceipt(), funding);
    const st = await reportState(id);
    const built = padRowsToNearLimit((pad) => Array.from({ length: 5200 }, (_, i) => ({ name: `i${i}${pad ? " ".repeat(pad) : ""}`, allocationRowKey: `ROW-M${i}`, investmentAmount: 10_000_000 })), funding, st);
    const body = bodyOf(built.rows, funding, st);
    const bytes = utf8Bytes(body);
    const res = await postReport(id, body, csrfTokenGlobal);
    shapes.push({ shape: "row-count-max", rows: built.rows.length, bytes, status: res.status, durationMs: res.durationMs });
    c.add(`F16-14 (a) 행 수 최대형 ${built.rows.length}행 ${bytes}B(${(bytes / 1024).toFixed(1)}KB) — 500 아님·응답 ${res.durationMs}ms`,
      bytes <= 512 * 1024 && bytes >= 480 * 1024 && res.status !== 500 && [200, 201, 400].includes(res.status) && res.durationMs < 15000,
      observationOf(res, null, { bytes, rows: built.rows.length }), ["status", "durationMs"]);
  }
  // (b) 후보 집합 밀집형 1200키×1200행 — 후보 키 정규화 비용 예산 연동(CONSERVATIVE_ONLY 강등)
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
    shapes.push({ shape: "dense-candidates", rows: built.rows.length, bytes, status: res.status, durationMs: res.durationMs,
      feasibleMinStatus: w?.feasibleMinStatus, reason: w?.feasibleMinProof?.reason, searchSteps: w?.feasibleMinProof?.searchSteps,
      candidateKeyCanonicalizationEntryCount: w?.feasibleMinProof?.candidateKeyCanonicalizationEntryCount });
    const obs = observationOf(res, w, { bytes, rows: built.rows.length });
    c.primaryObservation = obs;
    c.add(`F16-14 (b) 후보 집합 밀집형 1200키×1200행 ${bytes}B(${(bytes / 1024).toFixed(1)}KB) — 500 아님·CONSERVATIVE_ONLY 강등·${res.durationMs}ms`,
      bytes <= 512 * 1024 && bytes >= 480 * 1024 && res.status === 400 && w?.feasibleMinStatus === "CONSERVATIVE_ONLY"
        && ["SEARCH_BUDGET_EXCEEDED", "RECURSION_DEPTH_EXCEEDED"].includes(w?.feasibleMinProof?.reason) && res.durationMs < 15000,
      obs, ["status", "financial.fields.feasibleMinProof.feasibleMinStatus", "financial.fields.feasibleMinProof.reason", "durationMs"]);
  }
  // (c) 상한 초과 본문(524,288B 초과): 500 내부 오류 없이 413/400 정상 거부
  {
    const funding = 100000 * EOK;
    const { id } = await seed(nextReceipt(), funding);
    const st = await reportState(id);
    const rows = Array.from({ length: 5600 }, (_, i) => ({ name: `over${i}`, allocationRowKey: `ROW-OV${i}`, investmentAmount: 10_000_000, note: "x".repeat(12) }));
    const body = bodyOf(rows, funding, st);
    const bytes = utf8Bytes(body);
    const res = await postReport(id, body, csrfTokenGlobal);
    shapes.push({ shape: "over-limit", rows: rows.length, bytes, status: res.status, durationMs: res.durationMs, error: String(res.json?.error ?? "").slice(0, 200) });
    c.add(`F16-14 (c) 상한 초과 ${bytes}B(${(bytes / 1024).toFixed(1)}KB) — 내부 오류(500) 없이 정상 거부(${res.status})·${res.durationMs}ms`,
      bytes > 512 * 1024 && [400, 413].includes(res.status) && res.durationMs < 15000,
      observationOf(res, null, { bytes, rows: rows.length }), ["status", "durationMs", "messages.error"]);
  }
  c.add("F16-14 요약: 512KB 직전 2종 정상 처리 + 초과 1종 정상 거부, 500 내부 오류 0건",
    shapes.filter((s) => s.shape !== "over-limit").every((s) => s.status !== 500 && s.bytes <= 512 * 1024)
      && shapes.some((s) => s.shape === "over-limit" && s.status !== 500),
    { shapes }, ["shapes.0.status", "shapes.1.status", "shapes.2.status"]);
  c.primaryObservation = { ...(c.primaryObservation ?? {}), shapes };
  return c.finish();
}

async function f16_15_16(c15, c16) {
  // EXT-R16-03/F16-15·16: 모든 사전 준비(seed·상태 조회·본문 생성)를 끝낸 뒤 전체 측정 시작 → 동시 실행.
  const prepared = [];
  const prepareDurations = [];
  for (let i = 0; i < 5; i += 1) {
    const p0 = performance.now();
    const { id } = await seed(nextReceipt(), i % 2 === 0 ? 100000 * EOK : 120 * EOK);
    const st = await reportState(id);
    const rows = i % 2 === 0 ? cellConflict("CONC", Array.from({ length: 300 }, (_, k) => `KP${k}`), 90, "CC") : pairwiseRows();
    const body = bodyOf(rows, i % 2 === 0 ? 100000 * EOK : 120 * EOK, st);
    prepared.push({ index: i, id, body, kind: i % 2 === 0 ? "dense" : "pairwise" });
    prepareDurations.push(Math.round((performance.now() - p0) * 1000) / 1000);
  }
  const standalonePair = (await reportCorrect(await seed(nextReceipt(), 120 * EOK).then((s) => s.id), (d) => {
    d.fundingAmount = 120 * EOK; d.recipientDetails = pairwiseRows(); return d;
  })).res;
  const standaloneW = overlap(conflictWarnings(standalonePair, "정정 extracted").warnings);
  const standaloneObs = observationOf(standalonePair, standaloneW, { durationMs: standalonePair.durationMs });

  const eventMarker = inflight.events.length;
  const batchStarted = performance.now();
  const results = await Promise.all(prepared.map(async (request) => {
    const started = performance.now();
    const response = await postReport(request.id, request.body, csrfTokenGlobal);
    const finished = performance.now();
    return { index: request.index, kind: request.kind, response, started, finished, durationMs: finished - started };
  }));
  const batchFinished = performance.now();
  const wallMs = batchFinished - batchStarted;
  const durations = results.map((r) => r.durationMs);
  const maxDuration = Math.max(...durations);
  const minDuration = Math.min(...durations);
  const startSpreadMs = Math.max(...results.map((r) => r.started)) - Math.min(...results.map((r) => r.started));
  const statuses = results.map((r) => r.response.status);
  // 서버 측 in-flight 관측: 이번 배치에 해당하는 요청들의 [진입, 종료] 구간으로 실제 동시 점유를 계산한다.
  const batchEvents = inflight.events.slice(eventMarker).filter((ev) => ev.url.includes("/extraction-corrections"));
  const serverEntered = batchEvents.length;
  const points = [];
  for (const ev of batchEvents) { points.push({ t: ev.enter, d: 1 }); if (ev.finish !== null) points.push({ t: ev.finish, d: -1 }); }
  points.sort((a, b) => (a.t === b.t ? a.d - b.d : a.t - b.t));
  let cur = 0; let maxOverlap = 0;
  for (const point of points) { cur += point.d; if (cur > maxOverlap) maxOverlap = cur; }
  const serverOverlap = batchEvents.map((ev) => ({ enter: Math.round((ev.enter - batchStarted) * 1000) / 1000, finish: ev.finish === null ? null : Math.round((ev.finish - batchStarted) * 1000) / 1000, status: ev.status }));
  const pairResults = results.filter((r) => r.kind === "pairwise");
  const pairWarnings = pairResults.map((r) => overlap(conflictWarnings(r.response, "정정 extracted").warnings));
  const pairObservation = pairResults.map((r, idx) => observationOf(r.response, pairWarnings[idx], { durationMs: Math.round(r.durationMs * 1000) / 1000, serverDuration: null }));
  const measurement = {
    preparedCount: prepared.length,
    prepareDurationsMs: prepareDurations,
    totalPrepareMs: Math.round(prepareDurations.reduce((a, b) => a + b, 0) * 1000) / 1000,
    clock: "performance.now (monotonic)",
    batchStartedOffsetMs: 0,
    wallMs: Math.round(wallMs * 1000) / 1000,
    durationsMs: durations.map((d) => Math.round(d * 1000) / 1000),
    maxDurationMs: Math.round(maxDuration * 1000) / 1000,
    minDurationMs: Math.round(minDuration * 1000) / 1000,
    startSpreadMs: Math.round(startSpreadMs * 1000) / 1000,
    statuses,
    serverEntered,
    serverMaxInFlight: maxOverlap,
    serverOverlap,
    priorR16GReported: { reported_max_request_ms: 54, reported_batch_wall_ms: 39, contradiction: "39 < 54" },
  };
  c15.primaryObservation = measurement;
  c15.add("F16-15 사전 준비 분리: 5건 모두 준비 완료 후 performance.now 로 전체 측정 시작(준비 시간은 측정 제외)",
    prepared.length === 5 && startSpreadMs < Math.max(50, maxDuration) && measurement.totalPrepareMs > 0,
    measurement, ["wallMs", "durationsMs", "maxDurationMs", "startSpreadMs"]);
  c15.add("F16-15 전체 시간 ≥ 최대 개별 시간(동일 단조 시계) — 39ms < 54ms 모순 제거",
    wallMs + 1 >= maxDuration && statuses.every((s) => s === 400) && maxDuration < 15000 && wallMs < 30000,
    measurement, ["wallMs", "maxDurationMs", "statuses"]);
  c15.add("F16-15 서버 측 동시 처리 관측: 5건 진입·서버 in-flight 최대 ≥ 2(실제 동시 점유) — 동시 시작과 서버 동시 처리 구분",
    serverEntered === 5 && maxOverlap >= 2,
    measurement, ["serverEntered", "serverMaxInFlight", "serverOverlap"]);
  c15.finish();
  c16.primaryObservation = { standalone: standaloneObs, concurrent: pairObservation };
  c16.add("F16-16 동시 요청 중 정상 소규모 입력 보존: pairwise 최소 180억·최대 270억 EXACT·DEFINITE_EXCESS (동시 실행 각각)",
    pairWarnings.every((w) => w && w.possibleTotalMin === 180 * EOK && w.feasibleMaximum === 270 * EOK
      && w.feasibleMaximumStatus === "EXACT" && w.fundingComparison === "DEFINITE_EXCESS"
      && w.fundingComparisonBasis === "FEASIBLE_MINIMUM_EXCEEDS_FUNDING"),
    { concurrent: pairObservation }, [
      "concurrent.0.financial.fields.possibleTotalMin", "concurrent.0.financial.fields.feasibleMaximum",
      "concurrent.0.financial.fields.feasibleMaximumStatus", "concurrent.0.financial.fields.fundingComparison",
      "concurrent.0.financial.fields.fundingComparisonBasis",
      "concurrent.1.financial.fields.possibleTotalMin", "concurrent.1.financial.fields.feasibleMaximum",
      "concurrent.1.financial.fields.feasibleMaximumStatus", "concurrent.1.financial.fields.fundingComparison",
      "concurrent.1.financial.fields.fundingComparisonBasis"]);
  c16.add("F16-16 동시 요청 결과 = 단독 요청 결과: 업무 필드 전체 일치(최소·최대·상태·근거·비율·증명 요약)",
    pairWarnings.every((w) => {
      if (!w) return false;
      const a = financialObservation(w).fields;
      const b = financialObservation(standaloneW).fields;
      // searchSteps 등 요청별 비결정/부수 값이 아니라 업무 판정 필드 전부를 비교한다.
      return a.possibleTotalMin === b.possibleTotalMin && a.possibleTotalMax === b.possibleTotalMax
        && a.feasibleMaximum === b.feasibleMaximum && a.feasibleMaximumStatus === b.feasibleMaximumStatus
        && a.feasibleMinStatus === b.feasibleMinStatus && a.fundingComparison === b.fundingComparison
        && a.fundingComparisonBasis === b.fundingComparisonBasis
        && a.feasibleMaximumRatioPercent === b.feasibleMaximumRatioPercent
        && a.relaxedUpperBoundRatioPercent === b.relaxedUpperBoundRatioPercent
        && a.possibleMaxRatioPercentKind === b.possibleMaxRatioPercentKind
        && a.feasibleMinProof?.minimumExactnessBasis === b.feasibleMinProof?.minimumExactnessBasis
        && JSON.stringify(a.feasibleMinProof?.assignmentByRow) === JSON.stringify(b.feasibleMinProof?.assignmentByRow);
    }),
    { standalone: standaloneObs, concurrent: pairObservation }, [
      "standalone.financial.fields", "standalone.financial.fields.feasibleMinProof", "standalone.financial.fields.feasibleMaximumProof",
      "concurrent.0.financial.fields", "concurrent.0.financial.fields.feasibleMinProof", "concurrent.0.financial.fields.feasibleMaximumProof"]);
  c16.finish();
}

async function f16_17(c) {
  // F16-17: 조달금액 최소·최대 ±1원 — 독립 판정기와 일치.
  const MIN = 180 * EOK; // 삼각형 pairwise 최소 피복 = 2단위×90억
  const MAX = 270 * EOK; // 실현 최대 = 3단위×90억
  const oracle = (limit) => {
    if (MIN > limit) return { fundingComparison: "DEFINITE_EXCESS", fundingComparisonBasis: "FEASIBLE_MINIMUM_EXCEEDS_FUNDING" };
    if (MAX > limit) return { fundingComparison: "POSSIBLE_EXCESS", fundingComparisonBasis: "FEASIBLE_RANGE_EXCEEDS_FUNDING" };
    return { fundingComparison: "WITHIN", fundingComparisonBasis: "FEASIBLE_MAXIMUM_WITHIN_FUNDING" };
  };
  const limits = [MIN - 1, MIN, MIN + 1, MAX - 1, MAX, MAX + 1];
  const rowsOut = [];
  let allPass = true;
  for (const limit of limits) {
    const { id } = await seed(nextReceipt(), limit);
    const res = (await reportCorrect(id, (d) => { d.fundingAmount = limit; d.recipientDetails = pairwiseRows(); return d; })).res;
    const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
    const expected = oracle(limit);
    const pass = res.status === 400 && Boolean(w) && w.possibleTotalMin === MIN && w.feasibleMaximum === MAX
      && w.fundingComparison === expected.fundingComparison && w.fundingComparisonBasis === expected.fundingComparisonBasis;
    if (!pass) allPass = false;
    rowsOut.push({ limit, offsetFrom: limit < MIN ? "MIN-1" : limit === MIN ? "MIN" : limit === MIN + 1 ? "MIN+1" : limit === MAX - 1 ? "MAX-1" : limit === MAX ? "MAX" : "MAX+1",
      expected, pass, observation: observationOf(res, w) });
  }
  c.primaryObservation = { independentOracle: { min: MIN, max: MAX, rule: "min>limit→DEFINITE_EXCESS/FEASIBLE_MINIMUM_EXCEEDS_FUNDING; max>limit→POSSIBLE_EXCESS/FEASIBLE_RANGE_EXCEEDS_FUNDING; else WITHIN/FEASIBLE_MAXIMUM_WITHIN_FUNDING" }, cases: rowsOut };
  const f17Fields = [];
  for (let i = 0; i < rowsOut.length; i += 1) {
    for (const f of ["status", "financial.fields.possibleTotalMin", "financial.fields.feasibleMaximum",
      "financial.fields.fundingComparison", "financial.fields.fundingComparisonBasis"]) f17Fields.push(`cases.${i}.observation.${f}`);
  }
  c.add("F16-17 조달금액 최소·최대 ±1원 6값 — 독립 판정기(범위 MIN..MAX)와 fundingComparison·basis 전건 일치",
    allPass && rowsOut.every((x) => x.pass),
    c.primaryObservation, f17Fields);
  return c.finish();
}

async function f16_18(c) {
  // F16-18: 비율 종류 하류 소비 — 완화·미확정을 실현 최대 비율로 오표시 0(HTTP 관측).
  const { id: idExact } = await seed(nextReceipt(), 120 * EOK);
  const exactRes = (await reportCorrect(idExact, (d) => { d.fundingAmount = 120 * EOK; d.recipientDetails = pairwiseRows(); return d; })).res;
  const wExact = overlap(conflictWarnings(exactRes, "정정 extracted").warnings);
  const { id: idRelaxed } = await seed(nextReceipt(), 100000 * EOK);
  const relaxedRes = (await reportCorrect(idRelaxed, (d) => { d.fundingAmount = 100000 * EOK; d.recipientDetails = largeDepthRows(); return d; })).res;
  const wRelaxed = overlap(conflictWarnings(relaxedRes, "정정 extracted").warnings);
  const { id: idUnconf } = await seed(nextReceipt(), 120 * EOK);
  const unconfRes = (await reportCorrect(idUnconf, (d) => { d.fundingAmount = 120 * EOK; d.recipientDetails = threeBucketRows(); return d; })).res;
  const wUnconf = overlap(conflictWarnings(unconfRes, "정정 extracted").warnings);
  const observations = { exact: observationOf(exactRes, wExact), relaxed: observationOf(relaxedRes, wRelaxed), unconfirmed: observationOf(unconfRes, wUnconf) };
  c.primaryObservation = observations;
  c.add("F16-18 EXACT: 실현 최대 비율 225%·EXACT_FEASIBLE_MAXIMUM·완화 450% 별도 필드·문구 450.0% 부재",
    wExact?.feasibleMaximumRatioPercent === 225 && wExact?.possibleMaxRatioPercentKind === "EXACT_FEASIBLE_MAXIMUM"
      && wExact?.relaxedUpperBoundRatioPercent === 450 && !String(wExact?.detail ?? "").includes("450.0%"),
    observations.exact, ["financial.fields.feasibleMaximumRatioPercent", "financial.fields.possibleMaxRatioPercentKind",
      "financial.fields.relaxedUpperBoundRatioPercent", "messages.detail"]);
  c.add("F16-18 RELAXED: 실현 최대 비율 null·RELAXED_UPPER_BOUND_ESTIMATE·'· 가능한 최대 비율' 부재·완화 36% 별도 라벨",
    wRelaxed?.feasibleMaximumStatus === "RELAXED_UPPER_BOUND" && wRelaxed?.feasibleMaximumRatioPercent === null
      && wRelaxed?.possibleMaxRatioPercentKind === "RELAXED_UPPER_BOUND_ESTIMATE" && wRelaxed?.relaxedUpperBoundRatioPercent === 36
      && !/[·] 가능한 최대 비율/.test(String(wRelaxed?.detail ?? ""))
      && String(wRelaxed?.detail ?? "").includes("행 합산 상한(완화) 비율 36.0%"),
    observations.relaxed, ["financial.fields.feasibleMaximumStatus", "financial.fields.feasibleMaximumRatioPercent",
      "financial.fields.possibleMaxRatioPercentKind", "financial.fields.relaxedUpperBoundRatioPercent", "messages.detail"]);
  c.add("F16-18 UNCONFIRMED: 실현 최대·완화 비율 모두 null·종류 null·문구 숫자 억제(540.0% 부재)",
    wUnconf?.feasibleMaximumStatus === "UNCONFIRMED" && wUnconf?.feasibleMaximumRatioPercent === null
      && wUnconf?.relaxedUpperBoundRatioPercent === null && wUnconf?.possibleMaxRatioPercent === null
      && wUnconf?.possibleMaxRatioPercentKind === null
      && !String(wUnconf?.detail ?? "").includes("540.0%") && String(wUnconf?.detail ?? "").includes("실현 가능한 최대 비율 미확정"),
    observations.unconfirmed, ["financial.fields.feasibleMaximumStatus", "financial.fields.feasibleMaximumRatioPercent",
      "financial.fields.relaxedUpperBoundRatioPercent", "financial.fields.possibleMaxRatioPercent",
      "financial.fields.possibleMaxRatioPercentKind", "messages.detail"]);
  return c.finish();
}

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r17a-csrf', $2)", [HASH, new Date("2199-01-01T00:00:00.000Z")]);
  const server = createServer((req, res) => {
    const enter = performance.now();
    inflight.current += 1;
    if (inflight.current > inflight.max) inflight.max = inflight.current;
    const rec = { id: inflight.events.length + 1, method: req.method, url: req.url, enter, finish: null, status: null };
    inflight.events.push(rec);
    let closed = false;
    const close = () => { if (closed) return; closed = true; rec.finish = performance.now(); rec.status = res.statusCode; inflight.current -= 1; };
    res.on("finish", close);
    res.on("close", close);
    app(req, res);
  });
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
  const startedAt = new Date().toISOString();
  try {
    const s = await httpCall({ method: "GET", path: "/api/admin/auth/session", csrf: false });
    csrfTokenGlobal = s.json?.csrfToken;
    if (s.status !== 200 || typeof csrfTokenGlobal !== "string") throw new Error(`session bootstrap failed: ${s.status}`);
    const plan = [
      ["FIN-H21", finH21, "F16-01"], ["FIN-H22", finH22, "F16-02"], ["FIN-H23", finH23, "F16-04/18"],
      ["FIN-H24", finH24, "F16-18"], ["FIN-H25", finH25, "F16-05"], ["FIN-H25B", finH25B, "F16-05"],
      ["FIN-H26", finH26, "F16-08/10"], ["F16-14", f16_14, "F16-14"], ["F16-17", f16_17, "F16-17"], ["F16-18", f16_18, "F16-18"],
    ];
    for (const [caseId, fn, f16] of plan) {
      const c = newCase(caseId, `${caseId} HTTP 검증`, f16);
      try { await fn(c); } catch (error) {
        c.add("case execution", false, { error: String((error && error.stack) || error).slice(0, 2000) }, []);
        c.pass = false;
      }
      console.log(`${c.pass ? "PASS" : "FAIL"} ${c.caseId}` + (c.pass ? "" : ` ${JSON.stringify(c.checks.filter((x) => !x.pass).map((x) => x.name)).slice(0, 800)}`));
    }
    // 동시 요청 묶음(F16-15·16) — 준비와 실행 분리 측정
    const c15 = newCase("F16-15", "동시 요청 5건 올바른 측정 구간·서버 동시 처리 관측", "F16-15");
    const c16 = newCase("F16-16", "동시 요청 중 정상 소규모 입력 결과 일치", "F16-16");
    try { await f16_15_16(c15, c16); } catch (error) {
      c15.add("case execution", false, { error: String((error && error.stack) || error).slice(0, 2000) }, []); c15.pass = false;
      c16.add("case execution", false, { error: String((error && error.stack) || error).slice(0, 2000) }, []); c16.pass = false;
    }
    for (const c of [c15, c16]) console.log(`${c.pass ? "PASS" : "FAIL"} ${c.caseId}`);

    // EXT-R16-06 지원: 검사 필드 ↔ 관측 증거 대응 누락 매트릭스
    const coverage = cases.map((c) => ({
      caseId: c.caseId, f16: c.f16, pass: c.pass,
      checks: c.checks.map((chk) => {
        const missing = chk.fieldsChecked.filter((f) => fieldValue(chk.observation, f) === undefined);
        return { name: chk.name, pass: chk.pass, fieldsChecked: chk.fieldsChecked, missingFields: missing };
      }),
    }));
    const coverageSummary = {
      schema: "d03-r17a-http-observation-coverage-v1",
      totalChecks: cases.reduce((n, c) => n + c.checks.length, 0),
      missingFieldCount: coverage.reduce((n, c) => n + c.checks.reduce((m, chk) => m + chk.missingFields.length, 0), 0),
      cases: coverage,
    };
    writeFileSync(`${OUT_DIR}/r17a-observation-coverage.json`, JSON.stringify(coverageSummary, null, 2) + "\n");

    const summary = {
      phase: "post", tag: TAG, tree: TREE, startedAt, finishedAt: new Date().toISOString(),
      total: cases.length, pass: cases.filter((c) => c.pass).length, fail: cases.filter((c) => !c.pass).length,
      checks: cases.reduce((n, c) => n + c.checks.length, 0),
      checksPass: cases.reduce((n, c) => n + c.checks.filter((x) => x.pass).length, 0),
      failedCases: cases.filter((c) => !c.pass).map((c) => c.caseId),
      passedCases: cases.filter((c) => c.pass).map((c) => c.caseId),
      expectedCases: 12,
      observationCoverage: { totalChecks: coverageSummary.totalChecks, missingFieldCount: coverageSummary.missingFieldCount },
    };
    writeFileSync(`${OUT_DIR}/r17a-verify.json`, JSON.stringify({ summary, cases }, null, 2) + "\n");
    console.log("SUMMARY", JSON.stringify(summary));
    process.exitCode = cases.length === 12 && cases.every((c) => c.pass) ? 0 : 1;
  } finally {
    if (typeof server.closeAllConnections === "function") server.closeAllConnections();
    await new Promise((resolve) => server.close(resolve));
    await client.end();
  }
}
await main().then(() => {
  process.exit(process.exitCode ?? 0);
}).catch((error) => {
  try { writeFileSync(`${OUT_DIR}/r17a-verify.json`, JSON.stringify({ summary: { phase: "post", error: String((error && error.stack) || error) }, cases }, null, 2) + "\n"); } catch { /* ignore */ }
  console.error(error);
  process.exit(2);
});
