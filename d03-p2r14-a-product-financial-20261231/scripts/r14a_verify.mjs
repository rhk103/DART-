// D-03 P2-R14-A — 최소 합계 공동 소유권 · 탐색 예산 정확성 · 전역 버킷 검증 (격리 PG 18.7 55474).
//   · FIN-H06 (EXT-R13-02): 세 후보 집합의 쌍별 교집합만 존재(공통 키 없음) → 180억 EXACT · DEFINITE_EXCESS · 배정 증거.
//   · FIN-H07 (EXT-R13-04): 금액이 다른 세 버킷·두 키 → 실제 배정 불가능 → CONSERVATIVE_ONLY(BOUND 강등) · 비율 미확정 금지.
//   · FIN-H08 (EXT-R13-04): 금액이 다른 두 버킷·두 키 → 실제 배정 가능 → 200억 EXACT · 단위 배정 증거.
//   · FIN-H10 (EXT-R12-07 회귀): 근거 없는 미확인 90억(기존 70/90/180억 계약) 유지.
//   · FIN-H09 (EXT-R13-03, R14A_MODE=budget3): 서버 환경변수 DART_OWNERSHIP_COVER_SEARCH_BUDGET=3 으로 내부 탐색 강제 중단
//       → 단일 조합이어도 EXACT 금지 · CONSERVATIVE_ONLY 전파 · 비율 null · 사유 코드·증거.
// env: DATABASE_URL · R2B_TREE · R2B_OUT_DIR · R2B_HTTP_LOG · R2B_TAG · R14A_MODE(default|budget3)
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { appendFileSync, writeFileSync } from "node:fs";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const HTTP_LOG = process.env.R2B_HTTP_LOG;
const TAG = process.env.R2B_TAG || "r14a";
const MODE = process.env.R14A_MODE || "default";
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const app = (await import(`file://${TREE}/artifacts/api-server/dist/app.mjs`)).default;

const TOKEN = "r14a-session-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "알투비 사 R14A 검증 법인";
const STOCK = "654328";
const REPORT_DATE = "2099-12-31";
const REASON = "R14-A 검증용 정정 사유 — 원문 대조 확인";

const EOK = 100_000_000;
const clone = (v) => JSON.parse(JSON.stringify(v));
function stable(v) {
  if (Array.isArray(v)) return v.map(stable);
  if (v && typeof v === "object") return Object.fromEntries(Object.keys(v).sort().map((k) => [k, stable(v[k])]));
  return v;
}
const canon = (v) => JSON.stringify(stable(v));
const sha = (v) => createHash("sha256").update(typeof v === "string" ? v : canon(v)).digest("hex");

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
const nextReceipt = () => `20991231${String(9_500_000 + ++receiptSeq).padStart(7, "0")}`;
async function q(sql, params = []) { return client.query(sql, params); }
const baseShape = (note, fundingAmount = 200 * EOK) => ({ fundingAmount, conversionPrice: 5_000, legacyNote: note });

async function seed(receiptNo, normalV) {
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
  const res = await fetch(`${baseUrl}${path}`, {
    method, headers, body: body === undefined ? undefined : JSON.stringify(body), signal: AbortSignal.timeout(30000),
  });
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
  if (got.status !== 200) throw new Error(`GET report ${id} failed: ${got.status} ${got.text.slice(0, 200)}`);
  const st = { display: got.json.extracted, version: got.json.extractionVersion };
  const body = { previousExtracted: clone(st.display), previousVersion: clone(st.version), extracted: mutate(clone(st.display)), reason };
  return { res: await postReport(id, body, csrfTokenGlobal) };
}
const conflictWarnings = (res, label) => {
  const conflicts = Array.isArray(res.json?.financialConsistencyConflicts) ? res.json.financialConsistencyConflicts : [];
  const picked = label === undefined ? conflicts : conflicts.filter((x) => (label === "정정 extracted" ? x.label === "정정 extracted" : String(x.label).includes(label)));
  return { conflicts, picked, warnings: picked.flatMap((x) => (Array.isArray(x.warnings) ? x.warnings : [])) };
};
const overlap = (warnings) => warnings.find((x) => x.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP");
const fmt = (v) => `${Number(v).toLocaleString("en-US")}원`;

/* ── 시나리오 행 ── */

// EXT-R13-02 반례: C1={G1,G2}, C2={G2,G3}, C3={G1,G3} — 쌍별 교집합은 있으나 전체 공통 키 없음(각 90억).
const pairwiseRows = () => [
  { name: "셀1 G1", allocationRowKey: "ROW-R14P1A", ownership: "GROUP_TOTAL", ownershipRef: "G-R14G1", sourceCellId: "C-R14C1", investmentAmount: 90 * EOK },
  { name: "셀1 G2", allocationRowKey: "ROW-R14P1B", ownership: "GROUP_TOTAL", ownershipRef: "G-R14G2", sourceCellId: "C-R14C1", investmentAmount: 90 * EOK },
  { name: "셀2 G2", allocationRowKey: "ROW-R14P2A", ownership: "GROUP_TOTAL", ownershipRef: "G-R14G2", sourceCellId: "C-R14C2", investmentAmount: 90 * EOK },
  { name: "셀2 G3", allocationRowKey: "ROW-R14P2B", ownership: "GROUP_TOTAL", ownershipRef: "G-R14G3", sourceCellId: "C-R14C2", investmentAmount: 90 * EOK },
  { name: "셀3 G1", allocationRowKey: "ROW-R14P3A", ownership: "GROUP_TOTAL", ownershipRef: "G-R14G1", sourceCellId: "C-R14C3", investmentAmount: 90 * EOK },
  { name: "셀3 G3", allocationRowKey: "ROW-R14P3B", ownership: "GROUP_TOTAL", ownershipRef: "G-R14G3", sourceCellId: "C-R14C3", investmentAmount: 90 * EOK },
];
// EXT-R13-04 반례: 금액이 다른 세 버킷(70/90/110억)·두 키 {G1,G2}.
const threeBucketRows = () => [
  { name: "70억 G1", allocationRowKey: "ROW-R14B70A", ownership: "GROUP_TOTAL", ownershipRef: "G-R14BG1", sourceCellId: "C-R14B70", investmentAmount: 70 * EOK },
  { name: "70억 G2", allocationRowKey: "ROW-R14B70B", ownership: "GROUP_TOTAL", ownershipRef: "G-R14BG2", sourceCellId: "C-R14B70", investmentAmount: 70 * EOK },
  { name: "90억 G1", allocationRowKey: "ROW-R14B90A", ownership: "GROUP_TOTAL", ownershipRef: "G-R14BG1", sourceCellId: "C-R14B90", investmentAmount: 90 * EOK },
  { name: "90억 G2", allocationRowKey: "ROW-R14B90B", ownership: "GROUP_TOTAL", ownershipRef: "G-R14BG2", sourceCellId: "C-R14B90", investmentAmount: 90 * EOK },
  { name: "110억 G1", allocationRowKey: "ROW-R14B110A", ownership: "GROUP_TOTAL", ownershipRef: "G-R14BG1", sourceCellId: "C-R14B110", investmentAmount: 110 * EOK },
  { name: "110억 G2", allocationRowKey: "ROW-R14B110B", ownership: "GROUP_TOTAL", ownershipRef: "G-R14BG2", sourceCellId: "C-R14B110", investmentAmount: 110 * EOK },
];
// EXT-R13-04 방어: 금액이 다른 두 버킷(90/110억)·두 키 → 서로 다른 키로 실제 배정 가능.
const twoBucketRows = () => [
  { name: "90억 G1", allocationRowKey: "ROW-R14D90A", ownership: "GROUP_TOTAL", ownershipRef: "G-R14DG1", sourceCellId: "C-R14D90", investmentAmount: 90 * EOK },
  { name: "90억 G2", allocationRowKey: "ROW-R14D90B", ownership: "GROUP_TOTAL", ownershipRef: "G-R14DG2", sourceCellId: "C-R14D90", investmentAmount: 90 * EOK },
  { name: "110억 G1", allocationRowKey: "ROW-R14D110A", ownership: "GROUP_TOTAL", ownershipRef: "G-R14DG1", sourceCellId: "C-R14D110", investmentAmount: 110 * EOK },
  { name: "110억 G2", allocationRowKey: "ROW-R14D110B", ownership: "GROUP_TOTAL", ownershipRef: "G-R14DG2", sourceCellId: "C-R14D110", investmentAmount: 110 * EOK },
];
// 회귀(EXT-R12-07 기존 계약): 그룹 {70억,90억} + 근거 없는 90억.
const legacyRows = () => [
  { name: "충돌 그룹", allocationRowKey: "ROW-R14L1", ownership: "GROUP_TOTAL", ownershipRef: "G-R14L", investmentAmount: 70 * EOK },
  { name: "충돌 그룹", allocationRowKey: "ROW-R14L2", ownership: "GROUP_TOTAL", ownershipRef: "G-R14L", investmentAmount: 90 * EOK },
  { name: "미확인", allocationRowKey: "ROW-R14LU", ownership: "GROUP_TOTAL", investmentAmount: 90 * EOK },
];

/* ── FIN-H06 (EXT-R13-02) ── */
async function finH06() {
  const c = newCase("FIN-H06", "R14-A EXT-R13-02 — 쌍별 교집합만 있는 세 후보 집합: 실제 공동 배정 최소 2단위 → 180억 EXACT");
  const r = nextReceipt();
  const { id } = await seed(r, baseShape("R14H06 최초", 120 * EOK));
  const out = await reportCorrect(id, (d) => { d.fundingAmount = 120 * EOK; d.recipientDetails = pairwiseRows(); return d; });
  const res = out.res;
  const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
  const proof = w?.feasibleMinProof;
  c.add("400 · conservativeLowerBound 90억 · possibleTotalMin 180억(교정 전 90억) · possibleTotalMax 540억 · EXACT",
    res.status === 400 && Boolean(w) && w.conservativeLowerBound === 90 * EOK && w.possibleTotalMin === 180 * EOK
      && w.possibleTotalMax === 540 * EOK && w.feasibleMinStatus === "EXACT",
    { status: res.status, code: res.json?.code, lower: w?.conservativeLowerBound, min: w?.possibleTotalMin, max: w?.possibleTotalMax, st: w?.feasibleMinStatus });
  c.add("조달 120억 < 180억 → DEFINITE_EXCESS(교정 전 POSSIBLE_EXCESS) · feasibleMinRatioPercent 150",
    w?.fundingComparison === "DEFINITE_EXCESS" && w?.feasibleMinRatioPercent === 150,
    { fc: w?.fundingComparison, fr: w?.feasibleMinRatioPercent });
  c.add("배정 증거(EXACT): selectedUnitKeys 2개 서로 다른 키 · assignmentByRow 6행 · unassignedRows [] · exactnessProven/feasibilityVerified true",
    Boolean(proof) && proof.feasibleMinStatus === "EXACT" && proof.exactnessProven === true && proof.feasibilityVerified === true
      && proof.searchComplete === true && proof.reason === null
      && Array.isArray(proof.selectedUnitKeys) && proof.selectedUnitKeys.length === 2 && new Set(proof.selectedUnitKeys).size === 2
      && Array.isArray(proof.assignmentByRow) && proof.assignmentByRow.length === 6
      && proof.assignmentByRow.every((row) => typeof row.unitKey === "string" && proof.selectedUnitKeys.includes(row.unitKey) && row.bucketAmount === 90 * EOK)
      && Array.isArray(proof.unassignedRows) && proof.unassignedRows.length === 0,
    { proof: proof ? { st: proof.feasibleMinStatus, exact: proof.exactnessProven, feas: proof.feasibilityVerified, keys: proof.selectedUnitKeys, n: proof.assignmentByRow?.length, un: proof.unassignedRows } : null });
  const detail = String(w?.detail ?? "");
  c.add("detail: 실현 가능한 최소 합계 180억 · 조달 120억 대비 DEFINITE_EXCESS · SAME_CELL_GROUP_CONFLICT",
    detail.includes(`실현 가능한 최소 합계 ${fmt(180 * EOK)}`) && detail.includes(`조달금액 ${fmt(120 * EOK)} 대비 DEFINITE_EXCESS`)
      && detail.includes("SAME_CELL_GROUP_CONFLICT"),
    { detail: detail.slice(0, 1200) });
  c.add("하류 오류 문구(error)도 180억 사용", String(res.json?.error ?? "").includes(`실현 가능한 최소 합계 ${fmt(180 * EOK)}`),
    { error: String(res.json?.error ?? "").slice(0, 600) });
  return c.finish();
}

/* ── FIN-H07 (EXT-R13-04 — 실제 배정 불가능) ── */
async function finH07() {
  const c = newCase("FIN-H07", "R14-A EXT-R13-04 — 금액 다른 세 버킷(70/90/110억)·두 키: 실제 공동 배정 불가 → CONSERVATIVE_ONLY 강등");
  const r = nextReceipt();
  const { id } = await seed(r, baseShape("R14H07 최초", 200 * EOK));
  const res = (await reportCorrect(id, (d) => { d.fundingAmount = 200 * EOK; d.recipientDetails = threeBucketRows(); return d; })).res;
  const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
  const proof = w?.feasibleMinProof;
  c.add("400 · feasibleMinStatus CONSERVATIVE_ONLY(교정 전 EXACT) · possibleTotalMin = conservativeLowerBound 270억 · possibleTotalMax 540억",
    res.status === 400 && Boolean(w) && w.feasibleMinStatus === "CONSERVATIVE_ONLY"
      && w.possibleTotalMin === 270 * EOK && w.conservativeLowerBound === 270 * EOK && w.possibleTotalMax === 540 * EOK,
    { status: res.status, st: w?.feasibleMinStatus, min: w?.possibleTotalMin, lower: w?.conservativeLowerBound, max: w?.possibleTotalMax });
  c.add("확정 비율 금지: feasibleMinRatioPercent null · feasibleMinRatioKind UNCONFIRMED_CONSERVATIVE_ONLY",
    w?.feasibleMinRatioPercent === null && w?.feasibleMinRatioKind === "UNCONFIRMED_CONSERVATIVE_ONLY",
    { fr: w?.feasibleMinRatioPercent, frk: w?.feasibleMinRatioKind });
  c.add("증거: reason INCONSISTENT_EVIDENCE · exactnessProven/feasibilityVerified false · searchComplete true · selectedUnitKeys [] · unassignedRows 6",
    Boolean(proof) && proof.feasibleMinStatus === "CONSERVATIVE_ONLY" && proof.reason === "INCONSISTENT_EVIDENCE"
      && proof.exactnessProven === false && proof.feasibilityVerified === false && proof.searchComplete === true
      && proof.selectedUnitKeys.length === 0 && proof.assignmentByRow.length === 0 && proof.unassignedRows.length === 6
      && proof.acceptedInterpretations === 0 && proof.infeasibleInterpretations >= 1,
    { proof: proof ? { reason: proof.reason, exact: proof.exactnessProven, feas: proof.feasibilityVerified, complete: proof.searchComplete, n: proof.unassignedRows?.length, acc: proof.acceptedInterpretations, inf: proof.infeasibleInterpretations } : null });
  c.add("모호 사유 코드 OWNERSHIP_UNIT_CAPACITY_CONFLICT · detail '실현 가능한 최소 합계 미확정(보수적 하한값만 제공)'·'실현 가능한 최소 비율 미확정'",
    Array.isArray(w?.ownershipAmbiguityCodes) && w.ownershipAmbiguityCodes.includes("OWNERSHIP_UNIT_CAPACITY_CONFLICT")
      && String(w?.detail ?? "").includes("실현 가능한 최소 합계 미확정(보수적 하한값만 제공)")
      && String(w?.detail ?? "").includes("실현 가능한 최소 비율 미확정"),
    { codes: w?.ownershipAmbiguityCodes, detail: String(w?.detail ?? "").slice(0, 400) });
  return c.finish();
}

/* ── FIN-H08 (EXT-R13-04 방어 — 실제 배정 가능) ── */
async function finH08() {
  const c = newCase("FIN-H08", "R14-A EXT-R13-04 — 금액 다른 두 버킷(90/110억)·두 키: 서로 다른 키로 실제 배정 가능 → 200억 EXACT");
  const r = nextReceipt();
  const { id } = await seed(r, baseShape("R14H08 최초", 150 * EOK));
  const res = (await reportCorrect(id, (d) => { d.fundingAmount = 150 * EOK; d.recipientDetails = twoBucketRows(); return d; })).res;
  const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
  const proof = w?.feasibleMinProof;
  c.add("400 · possibleTotalMin 200억 · conservativeLowerBound 200억 · possibleTotalMax 400억 · EXACT · DEFINITE_EXCESS · feasibleMinRatioPercent 133.3",
    res.status === 400 && Boolean(w) && w.possibleTotalMin === 200 * EOK && w.conservativeLowerBound === 200 * EOK
      && w.possibleTotalMax === 400 * EOK && w.feasibleMinStatus === "EXACT" && w.fundingComparison === "DEFINITE_EXCESS"
      && w.feasibleMinRatioPercent === 133.3,
    { status: res.status, min: w?.possibleTotalMin, lower: w?.conservativeLowerBound, max: w?.possibleTotalMax, st: w?.feasibleMinStatus, fc: w?.fundingComparison, fr: w?.feasibleMinRatioPercent });
  c.add("배정 증거: 한 키는 90억, 다른 키는 110억 · 행 4개 배정 · acceptedInterpretations 1 · infeasible 0",
    Boolean(proof) && proof.exactnessProven === true && proof.feasibilityVerified === true
      && proof.selectedUnitAmounts.length === 2 && new Set(proof.selectedUnitAmounts.map((u) => u.unitKey)).size === 2
      && proof.selectedUnitAmounts.some((u) => u.amount === 90 * EOK) && proof.selectedUnitAmounts.some((u) => u.amount === 110 * EOK)
      && proof.assignmentByRow.length === 4 && proof.unassignedRows.length === 0
      && proof.acceptedInterpretations === 1 && proof.infeasibleInterpretations === 0,
    { proof: proof ? { units: proof.selectedUnitAmounts, n: proof.assignmentByRow?.length, acc: proof.acceptedInterpretations, inf: proof.infeasibleInterpretations } : null });
  return c.finish();
}

/* ── FIN-H10 (회귀 — 기존 70/90/180억 계약) ── */
async function finH10() {
  const c = newCase("FIN-H10", "R14-A 회귀(EXT-R12-07) — 그룹 {70억,90억} + 근거 없는 90억: 70/90/180억 계약 유지");
  const r = nextReceipt();
  const { id } = await seed(r, baseShape("R14H10 최초", 200 * EOK));
  const res = (await reportCorrect(id, (d) => { d.recipientDetails = legacyRows(); return d; })).res;
  const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
  c.add("400 · conservativeLowerBound 70억 · possibleTotalMin 90억 · possibleTotalMax 180억 · WITHIN · EXACT · proof accepted 2",
    res.status === 400 && Boolean(w) && w.conservativeLowerBound === 70 * EOK && w.possibleTotalMin === 90 * EOK
      && w.possibleTotalMax === 180 * EOK && w.fundingComparison === "WITHIN" && w.feasibleMinStatus === "EXACT"
      && w.feasibleMinProof?.exactnessProven === true && w.feasibleMinProof?.acceptedInterpretations === 2,
    { status: res.status, min: w?.possibleTotalMin, max: w?.possibleTotalMax, lower: w?.conservativeLowerBound, fc: w?.fundingComparison, acc: w?.feasibleMinProof?.acceptedInterpretations });
  return c.finish();
}

/* ── FIN-H09 (EXT-R13-03 — 서버 탐색 예산 강제 소진, R14A_MODE=budget3 서버 프로세스) ── */
async function finH09() {
  const c = newCase("FIN-H09", "R14-A EXT-R13-03 — 서버 예산 DART_OWNERSHIP_COVER_SEARCH_BUDGET=3: 상위 조합 1개·내부 탐색 중단 → EXACT 금지");
  const r = nextReceipt();
  const { id } = await seed(r, baseShape("R14H09 최초", 120 * EOK));
  const res = (await reportCorrect(id, (d) => { d.fundingAmount = 120 * EOK; d.recipientDetails = pairwiseRows(); return d; })).res;
  const w = overlap(conflictWarnings(res, "정정 extracted").warnings);
  const proof = w?.feasibleMinProof;
  c.add("400 · feasibleMinStatus CONSERVATIVE_ONLY · possibleTotalMin = conservativeLowerBound 90억(보수 하한)",
    res.status === 400 && Boolean(w) && w.feasibleMinStatus === "CONSERVATIVE_ONLY"
      && w.possibleTotalMin === 90 * EOK && w.conservativeLowerBound === 90 * EOK,
    { status: res.status, st: w?.feasibleMinStatus, min: w?.possibleTotalMin, lower: w?.conservativeLowerBound });
  c.add("예산 소진 증거: reason SEARCH_BUDGET_EXCEEDED · searchComplete false · exactnessProven/feasibilityVerified false · searchBudget 3 · steps 4 · unassignedRows 6 · selectedUnitKeys []",
    Boolean(proof) && proof.reason === "SEARCH_BUDGET_EXCEEDED" && proof.searchComplete === false
      && proof.exactnessProven === false && proof.feasibilityVerified === false && proof.searchBudget === 3
      && proof.searchSteps === 4 && proof.unassignedRows.length === 6 && proof.selectedUnitKeys.length === 0 && proof.assignmentByRow.length === 0,
    { proof: proof ? { reason: proof.reason, complete: proof.searchComplete, exact: proof.exactnessProven, steps: proof.searchSteps, budget: proof.searchBudget, un: proof.unassignedRows?.length } : null });
  c.add("확정 비율 금지: feasibleMinRatioPercent null · feasibleMinRatioKind UNCONFIRMED_CONSERVATIVE_ONLY · 사유 코드 OWNERSHIP_COVER_SEARCH_BUDGET_EXCEEDED",
    w?.feasibleMinRatioPercent === null && w?.feasibleMinRatioKind === "UNCONFIRMED_CONSERVATIVE_ONLY"
      && Array.isArray(w?.ownershipAmbiguityCodes) && w.ownershipAmbiguityCodes.includes("OWNERSHIP_COVER_SEARCH_BUDGET_EXCEEDED"),
    { fr: w?.feasibleMinRatioPercent, frk: w?.feasibleMinRatioKind, codes: w?.ownershipAmbiguityCodes });
  c.add("detail·error 문구: '실현 가능한 최소 합계 미확정(보수적 하한값만 제공)' 포함 · 숫자 180억을 실현 최소로 표기하지 않음",
    String(w?.detail ?? "").includes("실현 가능한 최소 합계 미확정(보수적 하한값만 제공)")
      && !String(w?.detail ?? "").includes(`실현 가능한 최소 합계 ${fmt(180 * EOK)}`)
      && String(res.json?.error ?? "").includes("실현 가능한 최소 합계 미확정"),
    { detail: String(w?.detail ?? "").slice(0, 500), error: String(res.json?.error ?? "").slice(0, 300) });
  return c.finish();
}

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r14a-csrf', $2)",
    [HASH, new Date("2199-01-01T00:00:00.000Z")]);
  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
  const startedAt = new Date().toISOString();
  try {
    const s = await httpCall({ method: "GET", path: "/api/admin/auth/session", csrf: false });
    csrfTokenGlobal = s.json?.csrfToken;
    if (s.status !== 200 || typeof csrfTokenGlobal !== "string") throw new Error(`session bootstrap failed: ${s.status}`);
    const fns = MODE === "budget3" ? [finH09] : [finH06, finH07, finH08, finH10];
    for (const fn of fns) {
      try { await fn(); } catch (error) {
        let c = cases[cases.length - 1];
        if (!c) c = newCase((fn.name || "case").toUpperCase(), "case execution");
        c.add("case execution", false, String((error && error.stack) || error).slice(0, 1200));
        c.pass = false;
      }
      const c = cases[cases.length - 1];
      console.log(`${c.pass ? "PASS" : "FAIL"} ${c.caseId} ${c.title}` + (c.pass ? "" : ` ${JSON.stringify(c.checks.filter((x) => !x.pass)).slice(0, 1400)}`));
    }
    const expected = MODE === "budget3" ? 1 : 4;
    const summary = {
      phase: "post", tag: TAG, mode: MODE, tree: TREE, startedAt, finishedAt: new Date().toISOString(),
      total: cases.length, pass: cases.filter((c) => c.pass).length, fail: cases.filter((c) => !c.pass).length,
      checks: cases.reduce((n, c) => n + c.checks.length, 0),
      checksPass: cases.reduce((n, c) => n + c.checks.filter((x) => x.pass).length, 0),
      failedCases: cases.filter((c) => !c.pass).map((c) => c.caseId),
      passedCases: cases.filter((c) => c.pass).map((c) => c.caseId),
      expectedCases: expected,
    };
    writeFileSync(`${OUT_DIR}/r14a-verify-${MODE}.json`, JSON.stringify({ summary, cases }, null, 2) + "\n");
    console.log("SUMMARY", JSON.stringify(summary));
    process.exitCode = cases.length === expected && cases.every((c) => c.pass) ? 0 : 1;
  } finally {
    if (typeof server.closeAllConnections === "function") server.closeAllConnections();
    await new Promise((resolve, reject) => server.close((err) => (err ? reject(err) : resolve())));
    await client.end();
  }
}
await main().then(() => {
  // keep-alive 풀·소켓이 남아도 결과 기록 뒤 즉시 종료한다(기록은 main 의 finally 에서 완료).
  process.exit(process.exitCode ?? 0);
}).catch((error) => {
  try { writeFileSync(`${OUT_DIR}/r14a-verify-${MODE}.json`, JSON.stringify({ summary: { phase: "post", mode: MODE, error: String((error && error.stack) || error) }, cases }, null, 2) + "\n"); } catch { /* ignore */ }
  console.error(error);
  process.exit(2);
});
