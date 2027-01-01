// D-03 P2-R8-B — EXT-R7-06/07/08 · FD-01~16 verification (pre-fix counterexample reproduction + post-fix PASS).
// Real isolated PG18.7 (127.0.0.1:55461) + real HTTP (dist/app.mjs), loopback only, egress preload guard.
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { appendFileSync, writeFileSync } from "node:fs";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const HTTP_LOG = process.env.R2B_HTTP_LOG;
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const app = (await import(`file://${TREE}/artifacts/api-server/dist/app.mjs`)).default;

const TOKEN = "r8b-session-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "알투비 사 검증 법인";
const STOCK = "654322";
const REPORT_DATE = "2099-12-30";
const REASON = "R8-B 검증용 정정 사유 — 원문 대조 확인";
const REASON_ACK = "R8-B 검증용 확인 사유 — 범위 확인 후 저장";

const clone = (v) => JSON.parse(JSON.stringify(v));
function stable(v) {
  if (Array.isArray(v)) return v.map(stable);
  if (v && typeof v === "object") return Object.fromEntries(Object.keys(v).sort().map((k) => [k, stable(v[k])]));
  return v;
}
const canon = (v) => JSON.stringify(stable(v));
const sameJson = (a, b) => canon(a) === canon(b);
const has = (obj, key) => Boolean(obj) && typeof obj === "object" && Object.prototype.hasOwnProperty.call(obj, key);
const recips = (extracted) => (Array.isArray(extracted?.recipientDetails) ? extracted.recipientDetails : []);
const sha256 = (text) => createHash("sha256").update(text, "utf8").digest("hex");

const cases = [];
let baseUrl = "";
let client;

function newCase(caseId, group, title) {
  const c = { caseId, group, title, checks: [], pass: false };
  cases.push(c);
  c.add = (name, pass, detail) => c.checks.push({ name, pass: Boolean(pass), detail: detail === undefined ? null : detail });
  c.finish = () => { c.pass = c.checks.length > 0 && c.checks.every((x) => x.pass); return c; };
  return c;
}

let receiptSeq = 0;
function nextReceipt() {
  receiptSeq += 1;
  return `20991230${String(receiptSeq).padStart(7, "0")}`;
}
async function q(sql, params = []) { return client.query(sql, params); }

async function seedPair(receiptNo, normalV, backfillV, opts = {}) {
  const ins = await q(
    `INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, market_cap, extracted, summary, dart_url, status)
     VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, $5, $6::jsonb, 'summary', $7, 'sent') RETURNING id`,
    [receiptNo, REPORT_DATE, CORP, STOCK, opts.marketCap ?? null, JSON.stringify(normalV), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`]);
  if (backfillV !== undefined) {
    await q(
      `INSERT INTO dart_power_map_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, dart_url)
       VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, $5::jsonb, $6)`,
      [receiptNo, REPORT_DATE, CORP, STOCK, JSON.stringify(backfillV), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`]);
  }
  return { id: ins.rows[0].id, receiptNo };
}
async function dbExtracted(receiptNo) {
  const n = await q("SELECT extracted::text AS t FROM dart_disclosures WHERE receipt_no = $1", [receiptNo]);
  const b = await q("SELECT extracted::text AS t FROM dart_power_map_disclosures WHERE receipt_no = $1", [receiptNo]);
  return {
    normal: n.rows[0]?.t ? JSON.parse(n.rows[0].t) : null,
    backfill: b.rows[0]?.t ? JSON.parse(b.rows[0].t) : null,
    normalText: n.rows[0]?.t ?? null,
    backfillText: b.rows[0]?.t ?? null,
  };
}
async function setStoredNormal(receiptNo, value) {
  await q("UPDATE dart_disclosures SET extracted = $2::jsonb WHERE receipt_no = $1", [receiptNo, JSON.stringify(value)]);
}
async function historyRows(receiptNo) {
  return (await q(
    "SELECT id, previous_extracted, corrected_extracted, reason FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1 ORDER BY id",
    [receiptNo],
  )).rows.map((r) => ({ id: r.id, previousExtracted: r.previous_extracted, correctedExtracted: r.corrected_extracted, reason: r.reason }));
}

async function httpCall({ method = "POST", path, body, csrf = true, csrfToken }) {
  const headers = { cookie: COOKIE };
  if (body !== undefined) headers["content-type"] = "application/json";
  if (csrf && csrfToken) headers["x-csrf-token"] = csrfToken;
  const started = Date.now();
  const res = await fetch(`${baseUrl}${path}`, {
    method, headers, body: body === undefined ? undefined : JSON.stringify(body),
    signal: AbortSignal.timeout(30000),
  });
  const text = await res.text();
  let json = null;
  try { json = text ? JSON.parse(text) : null; } catch { json = null; }
  if (HTTP_LOG) appendFileSync(HTTP_LOG, JSON.stringify({ ts: new Date().toISOString(), method, path, status: res.status, durationMs: Date.now() - started }) + "\n");
  return { status: res.status, json, text };
}
const getReport = (id) => httpCall({ method: "GET", path: `/api/admin/reports/${id}`, csrf: false });
const postReport = (id, body, csrfToken) => httpCall({ method: "POST", path: `/api/admin/reports/${id}/extraction-corrections`, body, csrfToken });
const postPm = (receiptNo, sourceType, body, csrfToken) =>
  httpCall({ method: "POST", path: `/api/admin/power-map/disclosures/${encodeURIComponent(receiptNo)}/extraction-corrections?sourceType=${sourceType}`, body, csrfToken });
const getPmSource = (receiptNo, sourceType) =>
  httpCall({ method: "GET", path: `/api/admin/power-map/disclosures/${encodeURIComponent(receiptNo)}?sourceType=${sourceType}`, csrf: false });

function newClientBody(displayJson, extractionVersion, mutate, reason = REASON, extra = {}) {
  const base = clone(displayJson);
  const draft = mutate(clone(base));
  return { previousExtracted: base, previousVersion: clone(extractionVersion), extracted: draft, reason, ...extra };
}
async function readReportState(id) {
  const got = await getReport(id);
  if (got.status !== 200) throw new Error(`GET report ${id} failed: ${got.status} ${got.text.slice(0, 200)}`);
  return { display: got.json.extracted, version: got.json.extractionVersion, json: got.json };
}
function reportRestoreBody(state, correctionId, reason, extra = {}) {
  return {
    previousExtracted: clone(state.display),
    previousVersion: clone(state.version),
    extracted: clone(state.version),
    restoreCorrectionId: correctionId,
    reason,
    ...extra,
  };
}
const conflictWarnings = (res, label) => {
  const conflicts = Array.isArray(res.json?.financialConsistencyConflicts) ? res.json.financialConsistencyConflicts : [];
  const picked = label === undefined ? conflicts : conflicts.filter((x) => (label === "정정 extracted" ? x.label === "정정 extracted" : String(x.label).includes(label)));
  return { conflicts, picked, warnings: picked.flatMap((x) => (Array.isArray(x.warnings) ? x.warnings : [])) };
};
const ISSUANCE = (over = {}) => ({
  subscriptionCompetitionRate: null, subscriptionShares: null, subscriptionRate: null, subscriptionAmount: null,
  paidAmount: null, plannedAmount: null, issuedAmount: null, plannedShares: null, issuedShares: null,
  resultDate: null, status: null, unissuedTreatment: null, ...over,
});
const parseIdentity = (warning) => { try { return JSON.parse(warning.identity); } catch { return null; } };

/* ── R8B-01 (EXT-R7-06 / FD-02 · 반례 A): 결정 100억·발행 60억·납입 60억·투자 80억 → 시점 불일치(UNVERIFIED_SCOPE) ── */
async function r8b01(csrf) {
  const c = newCase("R8B-01", "EXT-R7-06/FD-02", "직접 조달액 100억·실제 발행 60억·납입 60억·투자 80억 — 시점 계약 없이 정상 확정 금지(UNVERIFIED_SCOPE 시점 불일치)");
  {
    const r = nextReceipt();
    const reportV = { fundingAmount: null, issuanceResult: ISSUANCE({}), legacyNote: "시점 다름", recipientDetails: [] };
    const copyV = clone(reportV);
    const { id } = await seedPair(r, reportV, copyV);
    const { display, version } = await readReportState(id);
    const mutate = (d) => {
      d.fundingAmount = 100_000_000_000;
      d.issuanceResult = ISSUANCE({ issuedAmount: 60_000_000_000, paidAmount: 60_000_000_000, status: "발행결과" });
      d.recipientDetails = [{ name: "시점투자조합", allocationRowKey: "ROW-R8B01", investmentAmount: 80_000_000_000, investmentRatio: 80 }];
      return d;
    };
    const res = await postReport(id, newClientBody(display, version, mutate), csrf);
    c.add("POST 400 · code=FINANCIAL_CONSISTENCY_CONFLICT", res.status === 400 && res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT",
      { status: res.status, code: res.json?.code, error: String(res.json?.error ?? "").slice(0, 300) });
    const { conflicts, warnings } = conflictWarnings(res, "정정 extracted");
    const w = warnings.find((x) => x.code === "UNVERIFIED_SCOPE_TIMEPOINT_MISMATCH");
    c.add("경고 UNVERIFIED_SCOPE_TIMEPOINT_MISMATCH · classification UNVERIFIED_SCOPE · scopeReason timepoint_amounts_disagree",
      Boolean(w) && w.classification === "UNVERIFIED_SCOPE" && w.scopeReason === "timepoint_amounts_disagree", w);
    const cands = Array.isArray(w?.denominatorCandidates) ? w.denominatorCandidates : [];
    c.add("증거: 후보 3건(fundingAmount 100,000,000,000 · issuedAmount 60,000,000,000 · paidAmount 60,000,000,000) · 단일 분모 미확정(fundingAmount null · denominatorSource null)",
      Boolean(w) && w.fundingAmount === null && w.denominatorSource === null && w.totalInvestmentAmount === 80_000_000_000
      && cands.some((x) => x.source === "fundingAmount" && x.amount === 100_000_000_000 && x.timepoint === "decision")
      && cands.some((x) => x.source === "issuanceResult.issuedAmount" && x.amount === 60_000_000_000 && x.timepoint === "issued_result")
      && cands.some((x) => x.source === "issuanceResult.paidAmount" && x.amount === 60_000_000_000 && x.timepoint === "paid_result"), w);
    c.add("확정 CONFLICT 분류 경고 0 · 상태 UNVERIFIED_SCOPE(80/100=80% 정상 확정 금지)",
      warnings.length === 1 && warnings.every((x) => x.classification !== "CONFLICT") && conflicts[0]?.status === "UNVERIFIED_SCOPE", conflicts);
    const db = await dbExtracted(r);
    c.add("무변경 롤백: 정본·사본 원본 그대로·이력 0",
      sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0);
    const st2 = await readReportState(id);
    const res2 = await postReport(id, newClientBody(st2.display, st2.version, mutate, REASON_ACK, { acknowledgeFinancialConflict: true }), csrf);
    const db2 = await dbExtracted(r);
    const m = db2.normal.financialConsistency;
    c.add("ack=true → 200 · 금액 그대로 · 표지 warnings에 시점 불일치(UNVERIFIED_SCOPE) 보존",
      res2.status === 200 && recips(db2.normal)[0]?.investmentAmount === 80_000_000_000
      && db2.normal.fundingAmount === 100_000_000_000 && db2.normal.issuanceResult?.issuedAmount === 60_000_000_000
      && m?.status === "ACKNOWLEDGED_CONFLICT"
      && Array.isArray(m?.warnings) && m.warnings.length === 1 && m.warnings[0]?.code === "UNVERIFIED_SCOPE_TIMEPOINT_MISMATCH"
      && m.warnings[0]?.scopeReason === "timepoint_amounts_disagree",
      { status: res2.status, error: String(res2.json?.error ?? "").slice(0, 300), marker: m });
  }
  {
    // 대조군: 결정·발행·납입 금액이 같으면 같은 시점으로 입증 → 기존 초과 모순(CONFLICT)으로 판정한다.
    const r = nextReceipt();
    const reportV = { fundingAmount: null, issuanceResult: ISSUANCE({}), legacyNote: "시점 같음", recipientDetails: [] };
    const { id } = await seedPair(r, reportV, clone(reportV));
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => {
      d.fundingAmount = 60_000_000_000;
      d.issuanceResult = ISSUANCE({ issuedAmount: 60_000_000_000, paidAmount: 60_000_000_000 });
      d.recipientDetails = [{ name: "시점같음조합", allocationRowKey: "ROW-R8B01B", investmentAmount: 80_000_000_000, investmentRatio: 133.3 }];
      return d;
    }), csrf);
    const { warnings } = conflictWarnings(res, "정정 extracted");
    const w = warnings.find((x) => x.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING");
    c.add("[대조군 동일 금액] POST 400 · INDIVIDUAL CONFLICT(fundingAmount 60,000,000,000 · 133.3%) — 같은 금액은 같은 시점으로 입증",
      res.status === 400 && Boolean(w) && w.classification === "CONFLICT" && w.fundingAmount === 60_000_000_000 && w.derivedRatioPercent === 133.3
      && warnings.some((x) => x.code === "TOTAL_INVESTMENT_EXCEEDS_FUNDING"), { status: res.status, warnings });
  }
  return c.finish();
}

/* ── R8B-02 (FD-03): 실제 발행 80억·납입 60억 → 발행과 납입 의미 분리(시점 불일치) ── */
async function r8b02(csrf) {
  const c = newCase("R8B-02", "EXT-R7-06/FD-03", "실제 발행 80억·실제 납입 60억 — 실제 발행과 납입 의미를 분리해 시점 불일치로 기록");
  const r = nextReceipt();
  const reportV = { fundingAmount: null, issuanceResult: ISSUANCE({}), legacyNote: "발행·납입 다름", recipientDetails: [] };
  const { id } = await seedPair(r, reportV, clone(reportV));
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => {
    d.issuanceResult = ISSUANCE({ issuedAmount: 80_000_000_000, paidAmount: 60_000_000_000 });
    d.recipientDetails = [{ name: "발행납입조합", allocationRowKey: "ROW-R8B02", investmentAmount: 50_000_000_000, investmentRatio: 83.3 }];
    return d;
  }), csrf);
  const { warnings } = conflictWarnings(res, "정정 extracted");
  const w = warnings.find((x) => x.code === "UNVERIFIED_SCOPE_TIMEPOINT_MISMATCH");
  const cands = Array.isArray(w?.denominatorCandidates) ? w.denominatorCandidates : [];
  c.add("POST 400 · UNVERIFIED_SCOPE_TIMEPOINT_MISMATCH(classification UNVERIFIED_SCOPE) · 후보 issued_result 80억·paid_result 60억",
    res.status === 400 && Boolean(w) && w.classification === "UNVERIFIED_SCOPE" && w.scopeReason === "timepoint_amounts_disagree"
    && cands.some((x) => x.timepoint === "issued_result" && x.amount === 80_000_000_000)
    && cands.some((x) => x.timepoint === "paid_result" && x.amount === 60_000_000_000), w);
  c.add("어느 후보도 단일 분모로 임의 선택하지 않음(fundingAmount null · denominatorSource null · CONFLICT 분류 0)",
    Boolean(w) && w.fundingAmount === null && w.denominatorSource === null && warnings.every((x) => x.classification !== "CONFLICT"), warnings);
  return c.finish();
}

/* ── R8B-03 (FD-04 · 반례 B): 음수 분모 — 명시 0원과 구분 ── */
async function r8b03(csrf) {
  const c = newCase("R8B-03", "EXT-R7-06/FD-04", "음수 분모(-100억) — 확인된 0원과 구분(INVALID_DENOMINATOR_AMOUNT · 초과 모순으로 확정 금지)");
  {
    const r = nextReceipt();
    const reportV = { fundingAmount: null, legacyNote: "음수 분모", recipientDetails: [] };
    const { id } = await seedPair(r, reportV, clone(reportV));
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => {
      d.fundingAmount = -100_000_000_000;
      d.recipientDetails = [{ name: "음수분모조합", allocationRowKey: "ROW-R8B03A", investmentAmount: 50_000_000_000, investmentRatio: 50 }];
      return d;
    }), csrf);
    const { conflicts, warnings } = conflictWarnings(res, "정정 extracted");
    const w = warnings.find((x) => x.code === "INVALID_DENOMINATOR_AMOUNT");
    c.add("POST 400 · 경고 INVALID_DENOMINATOR_AMOUNT · classification INVALID_DENOMINATOR_AMOUNT · 상태 INVALID_DENOMINATOR_AMOUNT",
      res.status === 400 && Boolean(w) && w.classification === "INVALID_DENOMINATOR_AMOUNT" && conflicts[0]?.status === "INVALID_DENOMINATOR_AMOUNT", { warnings, conflicts });
    c.add("증거: fundingAmount -100,000,000,000 그대로 · denominatorSource fundingAmount · detail '음수' 명시 · '확인된 조달금액 0원' 문구 없음",
      Boolean(w) && w.fundingAmount === -100_000_000_000 && w.denominatorSource === "fundingAmount"
      && String(w.detail).includes("음수") && !String(w.detail).includes("확인된 조달금액 0원"), w);
    c.add("개별·합계 초과 모순(INDIVIDUAL·TOTAL) 0 — 음수로 초과 확정하지 않음",
      warnings.every((x) => x.code !== "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING" && x.code !== "TOTAL_INVESTMENT_EXCEEDS_FUNDING"), warnings);
    const db = await dbExtracted(r);
    c.add("무변경 롤백·이력 0", sameJson(db.normal, reportV) && (await historyRows(r)).length === 0);
  }
  {
    // 대조군: 명시 0원 분모는 기존대로 "확인된 0원" 초과 모순(CONFLICT)이다.
    const r = nextReceipt();
    const reportV = { fundingAmount: 0, legacyNote: "영분모", recipientDetails: [] };
    const { id } = await seedPair(r, reportV, clone(reportV));
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => {
      d.recipientDetails = [{ name: "영분모조합", allocationRowKey: "ROW-R8B03B", investmentAmount: 50_000_000_000, investmentRatio: 50 }];
      return d;
    }), csrf);
    const { warnings } = conflictWarnings(res, "정정 extracted");
    const w = warnings.find((x) => x.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING");
    c.add("[대조군 0원] POST 400 · INDIVIDUAL CONFLICT · fundingAmount 0 · detail '확인된 조달금액 0원' — 음수 분모와 구분",
      res.status === 400 && Boolean(w) && w.classification === "CONFLICT" && w.fundingAmount === 0 && String(w.detail).includes("확인된 조달금액 0원"),
      { status: res.status, warnings });
  }
  return c.finish();
}

/* ── R8B-04 (FD-06 · 반례 C): 그룹 총액의 개별 비교 — 개인 초과금으로 오인 금지 ── */
async function r8b04(csrf) {
  const c = newCase("R8B-04", "EXT-R7-06/FD-06", "조달 100억·그룹 총액 120억(GROUP_TOTAL) — 개인 초과금(CONFLICT)으로 오인하지 않고 UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP");
  {
    const r = nextReceipt();
    const reportV = { fundingAmount: 10_000_000_000, legacyNote: "그룹 총액", recipientDetails: [] };
    const { id } = await seedPair(r, reportV, clone(reportV));
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => {
      d.recipientDetails = [{ name: "대상자 A", allocationRowKey: "ROW-R8B04G", ownership: "GROUP_TOTAL", investmentAmount: 12_000_000_000, investmentRatio: 120 }];
      return d;
    }), csrf);
    const { conflicts, warnings } = conflictWarnings(res, "정정 extracted");
    const w = warnings.find((x) => x.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP");
    c.add("POST 400 · UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP(UNVERIFIED_SCOPE) · total 12,000,000,000 · 120% · 상태 UNVERIFIED_SCOPE",
      res.status === 400 && Boolean(w) && w.classification === "UNVERIFIED_SCOPE" && w.totalInvestmentAmount === 12_000_000_000
      && w.derivedRatioPercent === 120 && conflicts[0]?.status === "UNVERIFIED_SCOPE", { warnings, conflicts });
    c.add("개별(INDIVIDUAL)·합계(TOTAL) 확정 CONFLICT 경고 0 — 그룹 총액을 개인 초과금으로 확정하지 않음",
      warnings.every((x) => x.code !== "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING" && x.code !== "TOTAL_INVESTMENT_EXCEEDS_FUNDING" && x.classification !== "CONFLICT"), warnings);
    const db = await dbExtracted(r);
    c.add("무변경 롤백·이력 0", sameJson(db.normal, reportV) && (await historyRows(r)).length === 0);
  }
  {
    // 대조군: 소유 표식이 없는 같은 숫자의 행은 개인 투자금액 → INDIVIDUAL CONFLICT
    const r = nextReceipt();
    const reportV = { fundingAmount: 10_000_000_000, legacyNote: "개인 금액", recipientDetails: [] };
    const { id } = await seedPair(r, reportV, clone(reportV));
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => {
      d.recipientDetails = [{ name: "대상자 A", allocationRowKey: "ROW-R8B04I", investmentAmount: 12_000_000_000, investmentRatio: 120 }];
      return d;
    }), csrf);
    const { warnings } = conflictWarnings(res, "정정 extracted");
    c.add("[대조군 개인] 소유 표식 없는 120억 → POST 400 · INDIVIDUAL CONFLICT + TOTAL CONFLICT",
      res.status === 400 && warnings.some((x) => x.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING" && x.classification === "CONFLICT")
      && warnings.some((x) => x.code === "TOTAL_INVESTMENT_EXCEEDS_FUNDING" && x.classification === "CONFLICT"), warnings);
  }
  return c.finish();
}

/* ── R8B-05 (FD-07 · R9-B/EXT-R8-04 갱신): 동일 그룹 총액 반복 — 소유 단위 근거가 있을 때만 1회 집계, 없으면 가능 범위 보류 ── */
async function r8b05(csrf) {
  const c = newCase("R8B-05", "EXT-R7-06/FD-07", "동일 그룹 총액(60억) 두 행 반복 — R9-B(EXT-R8-04) 새 계약: 소유 단위 근거 없으면 90억으로 축약하지 않고 가능 범위(최소 90억~최대 150억) 보류 → 400 · 같은 원문 금액 셀(sourceCellId) 반복은 1회 집계 → 200");
  {
    const r = nextReceipt();
    const reportV = { fundingAmount: 10_000_000_000, legacyNote: "그룹 총액 반복", recipientDetails: [] };
    const { id } = await seedPair(r, reportV, clone(reportV));
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => {
      d.recipientDetails = [
        { name: "그룹 총액", allocationRowKey: "ROW-R8B05G1", ownership: "GROUP_TOTAL", investmentAmount: 6_000_000_000, investmentRatio: 60 },
        { name: "그룹 총액", allocationRowKey: "ROW-R8B05G2", ownership: "GROUP_TOTAL", investmentAmount: 6_000_000_000, investmentRatio: 60 },
        { name: "구성원 A", allocationRowKey: "ROW-R8B05A", investmentAmount: 3_000_000_000, investmentRatio: 30 },
      ];
      return d;
    }), csrf);
    const { warnings } = conflictWarnings(res, "정정 extracted");
    const w = warnings.find((x) => x.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP");
    c.add("소유 단위 근거 없는 반복 그룹 총액(60억×2)+구성원 30억: 90억 확정이 아닌 범위 보류(min 9,000,000,000 · max 15,000,000,000 · UNVERIFIED) → 400",
      res.status === 400 && Boolean(w) && w.ownershipEvidenceStatus === "UNVERIFIED"
      && w.totalInvestmentAmount === 9_000_000_000 && w.possibleTotalMin === 9_000_000_000 && w.possibleTotalMax === 15_000_000_000
      && warnings.every((x) => x.code !== "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING" && x.code !== "TOTAL_INVESTMENT_EXCEEDS_FUNDING"),
      { status: res.status, warnings, error: String(res.json?.error ?? "").slice(0, 300) });
    const db = await dbExtracted(r);
    c.add("거부 시 무변경·이력 0", sameJson(db.normal, reportV) && (await historyRows(r)).length === 0, { status: res.status });
  }
  {
    const r = nextReceipt();
    const reportV = { fundingAmount: 10_000_000_000, legacyNote: "같은 소유 단위 셀", recipientDetails: [] };
    const { id } = await seedPair(r, reportV, clone(reportV));
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => {
      d.recipientDetails = [
        { name: "그룹 총액", allocationRowKey: "ROW-R8B05S1", ownership: "GROUP_TOTAL", sourceCellId: "doc-r8b05:t0:r1:c2", investmentAmount: 6_000_000_000, investmentRatio: 60 },
        { name: "그룹 총액", allocationRowKey: "ROW-R8B05S2", ownership: "GROUP_TOTAL", sourceCellId: "doc-r8b05:t0:r1:c2", investmentAmount: 6_000_000_000, investmentRatio: 60 },
        { name: "구성원 A", allocationRowKey: "ROW-R8B05SA", investmentAmount: 3_000_000_000, investmentRatio: 30 },
      ];
      return d;
    }), csrf);
    const db = await dbExtracted(r);
    c.add("같은 원문 금액 셀(sourceCellId 공유) 60억×2 반복 + 구성원 30억: 소유 단위 1회 집계 90억 ≤ 100억 → 200 저장 · 표지 0",
      res.status === 200 && recips(db.normal).length === 3 && !has(db.normal, "financialConsistency") && (await historyRows(r)).length === 1,
      { status: res.status, error: String(res.json?.error ?? "").slice(0, 300) });
  }
  {
    const r = nextReceipt();
    const reportV = { fundingAmount: 10_000_000_000, legacyNote: "그룹 총액 반복 초과", recipientDetails: [] };
    const { id } = await seedPair(r, reportV, clone(reportV));
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => {
      d.recipientDetails = [
        { name: "그룹 총액", allocationRowKey: "ROW-R8B05H1", ownership: "GROUP_TOTAL", investmentAmount: 12_000_000_000, investmentRatio: 120 },
        { name: "그룹 총액", allocationRowKey: "ROW-R8B05H2", ownership: "GROUP_TOTAL", investmentAmount: 12_000_000_000, investmentRatio: 120 },
      ];
      return d;
    }), csrf);
    const { warnings } = conflictWarnings(res, "정정 extracted");
    const w = warnings.find((x) => x.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP");
    c.add("반복 그룹 총액(120억×2): 범위 하한 120억(120%) · 최대 240억 · UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP · 개별 경고 0",
      res.status === 400 && Boolean(w) && w.totalInvestmentAmount === 12_000_000_000 && w.derivedRatioPercent === 120
      && w.possibleTotalMin === 12_000_000_000 && w.possibleTotalMax === 24_000_000_000 && w.ownershipEvidenceStatus === "UNVERIFIED"
      && warnings.every((x) => x.code !== "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING"), { warnings });
  }
  return c.finish();
}

/* ── R8B-06 (FD-08): 소유권 표식만 바뀌고 금액 동일 → 경고 권한 재평가(새 신원 → 재확인) ── */
async function r8b06(csrf) {
  const c = newCase("R8B-06", "EXT-R7-06/FD-08", "소유권 표식만 변경(개인 → GROUP_TOTAL, 금액 30억 동일) — 경고 권한 재평가 · 새 신원 → 400");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "소유권 표식", recipientDetails: [{ name: "소유권투자조합", allocationRowKey: "ROW-R8B06", investmentAmount: 3_000_000_000, investmentRatio: 100 }] };
  const { id } = await seedPair(r, reportV, clone(reportV));
  let prevMarker;
  {
    const { display, version } = await readReportState(id);
    const ack = await postReport(id, newClientBody(display, version, (d) => ({ ...d, legacyNote: "1차 확인" }), REASON_ACK, { acknowledgeFinancialConflict: true }), csrf);
    prevMarker = (await dbExtracted(r)).normal.financialConsistency;
    c.add("1차 확인 저장 → 200 · 표지 revision 1 · 경고 2건(INDIVIDUAL + TOTAL)",
      ack.status === 200 && prevMarker?.revision === 1 && prevMarker.warnings.length === 2
      && prevMarker.codes.includes("INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING") && prevMarker.codes.includes("TOTAL_INVESTMENT_EXCEEDS_FUNDING"),
      { status: ack.status, marker: prevMarker });
    if (ack.status !== 200) return c.finish();
  }
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => {
    d.recipientDetails = [{ ...d.recipientDetails[0], ownership: "GROUP_TOTAL" }];
    return d;
  }), csrf);
  const { conflicts, warnings } = conflictWarnings(res, "정정 extracted");
  c.add("표식만 GROUP_TOTAL 로 변경(금액 30억 동일) → 400 FINANCIAL_CONSISTENCY_CONFLICT · 새 경고 OWNERSHIP_OVERLAP(UNVERIFIED_SCOPE)",
    res.status === 400 && res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT"
    && warnings.length === 1 && warnings[0]?.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP" && warnings[0]?.classification === "UNVERIFIED_SCOPE"
    && conflicts[0]?.acknowledgementReason === "introduced_conflict", { status: res.status, warnings, conflicts });
  c.add("새 경고 신원은 기존 확인 표지 신원과 다름(자동 승계 0) · 개인 초과 모순은 사라짐",
    !prevMarker.warningIdentities.includes(warnings[0]?.identity)
    && warnings.every((x) => x.code !== "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING"), { identity: warnings[0]?.identity, prev: prevMarker.warningIdentities });
  const db = await dbExtracted(r);
  c.add("거부 시 무변경: 정본 금액 30억·표지 revision 1 유지·이력 1",
    recips(db.normal)[0]?.investmentAmount === 3_000_000_000 && db.normal.financialConsistency?.revision === 1 && (await historyRows(r)).length === 1);
  return c.finish();
}

/* ── R8B-07 (FD-09 · EXT-R7-07): 외화 동일 금액·물리 행 키 전부 변경 → 기존 확인 자동 승계 금지 ── */
async function r8b07(csrf) {
  const c = newCase("R8B-07", "EXT-R7-07/FD-09", "외화 동일 금액·물리 행 키 전부 변경(ROW-A/B→ROW-C/D) — 경고 신원의 행 신원이 달라 자동 승계 0 · 400");
  const r = nextReceipt();
  const reportV = {
    fundingAmount: 2_000_000_000, currency: "USD", foreignAmount: 10_000_000, exchangeRate: 1300, legacyNote: "외화 행키",
    recipientDetails: [
      { name: "가외화조합", allocationRowKey: "ROW-R8B07A", investmentAmount: 1_500_000_000, investmentRatio: 75 },
      { name: "나외화조합", allocationRowKey: "ROW-R8B07B", investmentAmount: 500_000_000, investmentRatio: 25 },
    ],
  };
  const { id } = await seedPair(r, reportV, clone(reportV));
  let prevMarker;
  {
    const { display, version } = await readReportState(id);
    const ack = await postReport(id, newClientBody(display, version, (d) => ({ ...d, legacyNote: "1차 확인" }), REASON_ACK, { acknowledgeFinancialConflict: true }), csrf);
    prevMarker = (await dbExtracted(r)).normal.financialConsistency;
    c.add("1차 확인 저장 → 200 · 표지 경고 CURRENCY_MISMATCH(UNVERIFIED_SCOPE)",
      ack.status === 200 && prevMarker?.warnings?.length === 1 && prevMarker.warnings[0].code === "UNVERIFIED_SCOPE_CURRENCY_MISMATCH",
      { status: ack.status, marker: prevMarker });
    if (ack.status !== 200) return c.finish();
  }
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => {
    d.recipientDetails = [
      { name: "가외화조합", allocationRowKey: "ROW-R8B07C", investmentAmount: 1_500_000_000, investmentRatio: 75 },
      { name: "나외화조합", allocationRowKey: "ROW-R8B07D", investmentAmount: 500_000_000, investmentRatio: 25 },
    ];
    return d;
  }), csrf);
  const { warnings } = conflictWarnings(res, "정정 extracted");
  const w = warnings.find((x) => x.code === "UNVERIFIED_SCOPE_CURRENCY_MISMATCH");
  c.add("금액 [15억, 5억] 동일·행 키만 변경 → 400 · 새 CURRENCY_MISMATCH 신원(기존 표지 신원과 다름)",
    res.status === 400 && Boolean(w) && w.classification === "UNVERIFIED_SCOPE" && !prevMarker.warningIdentities.includes(w.identity)
    && warnings.length === 1, { status: res.status, warnings });
  const idPayload = w ? parseIdentity(w) : null;
  c.add("신원 근거: rows에 물리 행 키(ROW-R8B07C·ROW-R8B07D)와 금액·소유권 포함(금액 배열만으로 비교하지 않음)",
    Array.isArray(idPayload?.rows) && idPayload.rows.length === 2
    && idPayload.rows.some((x) => String(x).includes("key:ROW-R8B07C") && String(x).includes("amt:1500000000"))
    && idPayload.rows.some((x) => String(x).includes("key:ROW-R8B07D") && String(x).includes("amt:500000000")), idPayload);
  const db = await dbExtracted(r);
  c.add("거부 시 무변경: 기존 행 키 A/B 유지·표지 revision 1·이력 1",
    recips(db.normal)[0]?.allocationRowKey === "ROW-R8B07A" && db.normal.financialConsistency?.revision === 1 && (await historyRows(r)).length === 1);
  return c.finish();
}

/* ── R8B-08 (FD-10): 전체 금액 동일·증권 역할 변경 → 경고 신원 재판정 ── */
async function r8b08(csrf) {
  const c = newCase("R8B-08", "EXT-R7-07/FD-10", "전체 금액 동일·증권 역할(equityStockKind) 변경 — 경고 신원의 증권 신원이 달라 400 재판정");
  const r = nextReceipt();
  const reportV = {
    fundingAmount: 2_000_000_000, category: "유상증자", equityStockKind: "보통주", exactIssuanceName: "제1회 신주", legacyNote: "증권 역할",
    recipientDetails: [{ name: "증권역할조합", allocationRowKey: "ROW-R8B08", investmentAmount: 3_000_000_000, investmentRatio: 100 }],
  };
  const { id } = await seedPair(r, reportV, clone(reportV));
  let prevMarker;
  {
    const { display, version } = await readReportState(id);
    const ack = await postReport(id, newClientBody(display, version, (d) => ({ ...d, legacyNote: "1차 확인" }), REASON_ACK, { acknowledgeFinancialConflict: true }), csrf);
    prevMarker = (await dbExtracted(r)).normal.financialConsistency;
    c.add("1차 확인 저장 → 200 · 표지 경고 2건(INDIVIDUAL + TOTAL)", ack.status === 200 && prevMarker?.warnings?.length === 2, prevMarker);
    if (ack.status !== 200) return c.finish();
  }
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => { d.equityStockKind = "우선주"; return d; }), csrf);
  const { warnings } = conflictWarnings(res, "정정 extracted");
  c.add("금액 동일·증권 역할만 변경(보통주 → 우선주) → 400 · 같은 코드라도 신원이 달라 새 모순 2건(INDIVIDUAL + TOTAL)",
    res.status === 400 && warnings.length === 2
    && warnings.some((x) => x.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING")
    && warnings.some((x) => x.code === "TOTAL_INVESTMENT_EXCEEDS_FUNDING")
    && warnings.every((x) => !prevMarker.warningIdentities.includes(x.identity)), { status: res.status, warnings });
  const idPayload = warnings.find((x) => x.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING") ? parseIdentity(warnings.find((x) => x.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING")) : null;
  c.add("신원 근거: factScope.securityRef.equityStockKind === '우선주' · category/exactIssuanceName 포함",
    idPayload?.factScope?.securityRef?.equityStockKind === "우선주" && idPayload?.factScope?.securityRef?.category === "유상증자"
    && idPayload?.factScope?.securityRef?.exactIssuanceName === "제1회 신주", idPayload);
  const db = await dbExtracted(r);
  c.add("거부 시 무변경: equityStockKind 보통주 유지·표지 revision 1·이력 1",
    db.normal.equityStockKind === "보통주" && db.normal.financialConsistency?.revision === 1 && (await historyRows(r)).length === 1);
  return c.finish();
}

/* ── R8B-09 (FD-11): 행 키 없음·독립 대상자 교체 → 명시적 호환 계약(이름) 적용 ── */
async function r8b09(csrf) {
  const c = newCase("R8B-09", "EXT-R7-07/FD-11", "행 키 없는 행의 독립 대상자 교체(가/나→다/라, 금액 동일) — 명시적 호환 계약(이름) 적용으로 새 신원 400");
  const r = nextReceipt();
  const reportV = {
    fundingAmount: 2_000_000_000, currency: "USD", foreignAmount: 10_000_000, exchangeRate: 1300, legacyNote: "키 없는 행",
    recipientDetails: [
      { name: "가투자조합", investmentAmount: 1_500_000_000, investmentRatio: 75 },
      { name: "나투자조합", investmentAmount: 500_000_000, investmentRatio: 25 },
    ],
  };
  const { id } = await seedPair(r, reportV, clone(reportV));
  let prevMarker;
  {
    const { display, version } = await readReportState(id);
    const ack = await postReport(id, newClientBody(display, version, (d) => ({ ...d, legacyNote: "1차 확인" }), REASON_ACK, { acknowledgeFinancialConflict: true }), csrf);
    prevMarker = (await dbExtracted(r)).normal.financialConsistency;
    c.add("1차 확인 저장 → 200 · 표지 CURRENCY_MISMATCH", ack.status === 200 && prevMarker?.warnings?.length === 1
      && prevMarker.warnings[0].code === "UNVERIFIED_SCOPE_CURRENCY_MISMATCH", { status: ack.status, error: String(ack.json?.error ?? "").slice(0, 200), marker: prevMarker });
    if (ack.status !== 200) return c.finish();
  }
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => {
    d.recipientDetails = [
      { name: "다투자조합", investmentAmount: 1_500_000_000, investmentRatio: 75 },
      { name: "라투자조합", investmentAmount: 500_000_000, investmentRatio: 25 },
    ];
    return d;
  }), csrf);
  const { warnings } = conflictWarnings(res, "정정 extracted");
  const w = warnings.find((x) => x.code === "UNVERIFIED_SCOPE_CURRENCY_MISMATCH");
  c.add("금액 동일·키 없는 대상자 교체 → 400 · 새 CURRENCY_MISMATCH 신원(이름 호환 계약 name:다투자조합·name:라투자조합)",
    res.status === 400 && Boolean(w) && warnings.length === 1 && !prevMarker.warningIdentities.includes(w.identity), { status: res.status, warnings: warnings.slice(0, 2) });
  const idPayload = w ? parseIdentity(w) : null;
  c.add("신원 rows가 이름 대체 신원 포함(key 없음 → name:다투자조합, name:라투자조합)",
    Array.isArray(idPayload?.rows) && idPayload.rows.some((x) => String(x).includes("name:다투자조합"))
    && idPayload.rows.some((x) => String(x).includes("name:라투자조합")), idPayload);
  return c.finish();
}

/* ── R8B-10 (EXT-R7-07): 업무 신원 구조 — 사건·증권·행·소유권·분모 역할·시점 포함, 표현·순서·키 있는 이름 변경 불변 ── */
async function r8b10(csrf) {
  const c = newCase("R8B-10", "EXT-R7-07", "업무 신원 구조(사건 receiptNo·증권·물리 행 키·소유권·분모 역할·시점) 포함 · 키 있는 행 이름/순서 변경은 신원 불변");
  const r = nextReceipt();
  const reportV = { receiptNo: r, fundingAmount: 2_000_000_000, legacyNote: "신원 구조", recipientDetails: [] };
  const { id } = await seedPair(r, reportV, clone(reportV));
  const { display, version } = await readReportState(id);
  const mutate = (d) => {
    d.recipientDetails = [
      { name: "에이투자조합", allocationRowKey: "ROW-R8B10A", investmentAmount: 3_000_000_000, investmentRatio: 100 },
      { name: "비투자조합", allocationRowKey: "ROW-R8B10B", investmentAmount: 500_000_000, investmentRatio: 25 },
    ];
    return d;
  };
  const res = await postReport(id, newClientBody(display, version, mutate), csrf);
  const { warnings } = conflictWarnings(res, "정정 extracted");
  const ind = warnings.find((x) => x.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING");
  const tot = warnings.find((x) => x.code === "TOTAL_INVESTMENT_EXCEEDS_FUNDING");
  const indPayload = ind ? parseIdentity(ind) : null;
  const totPayload = tot ? parseIdentity(tot) : null;
  c.add("INDIVIDUAL 신원: code · factScope(eventRef=receiptNo·securityRef) · rowRef(key:ROW-R8B10A) · ownership · amount · fundingAmount · denominatorRole · ratios",
    indPayload?.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING" && indPayload?.factScope?.eventRef === r
    && indPayload?.factScope?.securityRef !== undefined && indPayload?.rowRef === "key:ROW-R8B10A"
    && indPayload?.ownership === "UNSPECIFIED" && indPayload?.investmentAmount === 3_000_000_000 && indPayload?.fundingAmount === 2_000_000_000
    && indPayload?.denominatorRole === "fundingAmount" && indPayload?.derivedRatioPercent === 150 && indPayload?.declaredRatioPercent === 100, indPayload);
  c.add("표현(target·name)이 신원 JSON에 없음 · TOTAL 신원: composition(행 토큰 2건)·denominatorRole·total",
    indPayload !== null && !has(indPayload, "target") && !has(indPayload, "name") && !has(indPayload, "detail")
    && Array.isArray(totPayload?.composition) && totPayload.composition.length === 2
    && totPayload.composition.every((x) => String(x).includes("|amt:") && String(x).includes("|own:"))
    && totPayload?.denominatorRole === "fundingAmount" && totPayload?.totalInvestmentAmount === 3_500_000_000, totPayload);
  // ack 후 키 있는 행 이름 변경 + 순서 교환 — 표현 변경은 새 모순 아님(신원 불변)
  const st = await readReportState(id);
  const ack = await postReport(id, newClientBody(st.display, st.version, mutate, REASON_ACK, { acknowledgeFinancialConflict: true }), csrf);
  const marker1 = (await dbExtracted(r)).normal.financialConsistency;
  const st2 = await readReportState(id);
  const res2 = await postReport(id, newClientBody(st2.display, st2.version, (d) => {
    d.recipientDetails = [
      { ...d.recipientDetails[1], name: "비투자조합개명" },
      { ...d.recipientDetails[0], name: "에이투자조합개명" },
    ];
    return d;
  }), csrf);
  const db2 = await dbExtracted(r);
  const m2 = db2.normal.financialConsistency;
  c.add("ack → 200(rev 1) 뒤 키 있는 행 이름 변경+순서 교환 → 200 · 표지 revision 1 유지 · 신원 목록 동일 · 이름만 반영",
    ack.status === 200 && res2.status === 200 && m2?.revision === 1
    && sameJson(m2?.warningIdentities, marker1?.warningIdentities)
    && recips(db2.normal)[0]?.name === "비투자조합개명" && recips(db2.normal)[1]?.name === "에이투자조합개명",
    { status: res2.status, error: String(res2.json?.error ?? "").slice(0, 300), m1: marker1?.warningIdentities, m2: m2?.warningIdentities });
  return c.finish();
}

/* ── R8B-11 (EXT-R7-08 / FD-12): 경고 신원 없는 레거시 표지 — 자동 승계 금지·명시 재확인 ── */
async function r8b11(csrf) {
  const c = newCase("R8B-11", "EXT-R7-08/FD-12", "기존 표지에 경고 신원 없음(R6-B 레거시 status+basis) — 자동 승계 금지(UNVERIFIED_LEGACY_ACKNOWLEDGEMENT) · 명시 확인 시 검증 표지 신규 발급");
  const r = nextReceipt();
  const reportV = {
    fundingAmount: 2_000_000_000, legacyNote: "레거시 확인",
    financialConsistency: { status: "ACKNOWLEDGED_CONFLICT", basis: "admin_correction_acknowledgement", codes: ["INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING"], warnings: [] },
    recipientDetails: [{ name: "레거시투자조합", allocationRowKey: "ROW-R8B11", investmentAmount: 3_000_000_000, investmentRatio: 100 }],
  };
  const { id } = await seedPair(r, reportV, clone(reportV));
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => ({ ...d, legacyNote: "레거시 표지 승계 시도" })), csrf);
  const { conflicts, warnings } = conflictWarnings(res, "정정 extracted");
  c.add("레거시 표지(경고 신원 없음) 보유 레코드 무확인 저장 → 400 FINANCIAL_CONSISTENCY_CONFLICT",
    res.status === 400 && res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT", { status: res.status, error: String(res.json?.error ?? "").slice(0, 300) });
  c.add("사유: acknowledgementReason unverified_legacy_acknowledgement · trust baseline UNVERIFIED_LEGACY_ACKNOWLEDGEMENT · introducedWarningIdentities [] · 현재 경고 2건",
    conflicts[0]?.acknowledgementReason === "unverified_legacy_acknowledgement"
    && conflicts[0]?.acknowledgementTrust?.baseline === "UNVERIFIED_LEGACY_ACKNOWLEDGEMENT"
    && Array.isArray(conflicts[0]?.introducedWarningIdentities) && conflicts[0].introducedWarningIdentities.length === 0
    && warnings.length === 2 && warnings.some((x) => x.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING") && warnings.some((x) => x.code === "TOTAL_INVESTMENT_EXCEEDS_FUNDING"),
    conflicts);
  c.add("안내 문구: 승계 불가 사유 라벨 · acknowledgeFinancialConflict · FINANCIAL_CONSISTENCY_CONFLICT 유지",
    typeof res.json?.error === "string" && res.json.error.includes("FINANCIAL_CONSISTENCY_CONFLICT")
    && res.json.error.includes("unverified_legacy_acknowledgement") && res.json.error.includes("acknowledgeFinancialConflict"), String(res.json?.error ?? "").slice(0, 400));
  const db = await dbExtracted(r);
  c.add("거부 시 무변경: 레거시 표지 그대로·이력 0", sameJson(db.normal, reportV) && sameJson(db.backfill, reportV) && (await historyRows(r)).length === 0);
  const st2 = await readReportState(id);
  const res2 = await postReport(id, newClientBody(st2.display, st2.version, (d) => ({ ...d, legacyNote: "레거시 명시 재확인" }), REASON_ACK, { acknowledgeFinancialConflict: true }), csrf);
  const db2 = await dbExtracted(r);
  const m = db2.normal.financialConsistency;
  c.add("ack=true → 200 · 신규 검증 표지(generatedBy server · revision 1 · warnings 2 · warningIdentities 2 · evidenceSha256 일치) — 레거시와 구분",
    res2.status === 200 && m?.status === "ACKNOWLEDGED_CONFLICT" && m.generatedBy === "server_financial_consistency_guard"
    && m.revision === 1 && m.warnings?.length === 2 && m.warningIdentities?.length === 2
    && m.evidenceSha256 === sha256(JSON.stringify([...m.warningIdentities].sort()))
    && db2.backfill.financialConsistency?.generatedBy === "server_financial_consistency_guard",
    { status: res2.status, error: String(res2.json?.error ?? "").slice(0, 300), marker: m });
  return c.finish();
}

/* ── R8B-12 (EXT-R7-08 / FD-13): 기존 표지의 경고 목록과 실제 저장 모순 불일치 → 신뢰 수준 분리 ── */
async function r8b12(csrf) {
  const c = newCase("R8B-12", "EXT-R7-08/FD-13", "기존 표지의 경고 목록·실제 저장 모순 불일치(범위 불일치·해시 손상·목록 손상) — 신뢰 수준 분리로 자동 승계 금지");
  {
    // (a) 범위 불일치 — 검증 해시는 맞지만 현재 경고 일부만 덮는 표지(저장본이 표지 발급 뒤 바뀐 상태)
    const r = nextReceipt();
    const reportV = { fundingAmount: 2_000_000_000, legacyNote: "범위 불일치", recipientDetails: [{ name: "에이조합", allocationRowKey: "ROW-R8B12A", investmentAmount: 2_500_000_000, investmentRatio: 100 }] };
    const { id } = await seedPair(r, reportV, clone(reportV));
    {
      const { display, version } = await readReportState(id);
      const ack = await postReport(id, newClientBody(display, version, (d) => {
        d.recipientDetails = [...d.recipientDetails, { name: "비조합", allocationRowKey: "ROW-R8B12B", investmentAmount: 3_000_000_000, investmentRatio: 100 }];
        return d;
      }, REASON_ACK, { acknowledgeFinancialConflict: true }), csrf);
      if (ack.status !== 200) throw new Error(`R8B-12a setup ack failed: ${ack.status} ${ack.text.slice(0, 200)}`);
    }
    const stored = (await dbExtracted(r)).normal;
    // 저장본만 표지 발급 뒤로 변경(비조합 금액 30억 → 31억) — 표지 해시·목록은 그대로 유효하지만 현재 경고 신원을 다 덮지 못한다.
    const tampered = clone(stored);
    tampered.recipientDetails[1].investmentAmount = 3_100_000_000;
    await setStoredNormal(r, tampered);
    const st = await readReportState(id);
    const res = await postReport(id, newClientBody(st.display, st.version, (d) => ({ ...d, legacyNote: "범위 불일치 저장 시도" })), csrf);
    const { conflicts, warnings } = conflictWarnings(res, "정정 extracted");
    c.add("[범위 불일치] 무확인 저장 → 400 · acknowledgementReason acknowledgement_scope_mismatch · trust baseline VERIFIED_SERVER · introduced []",
      res.status === 400 && res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT"
      && conflicts[0]?.acknowledgementReason === "acknowledgement_scope_mismatch"
      && conflicts[0]?.acknowledgementTrust?.baseline === "VERIFIED_SERVER"
      && conflicts[0]?.introducedWarningIdentities?.length === 0
      && warnings.some((x) => x.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING" && x.investmentAmount === 3_100_000_000),
      { status: res.status, conflicts, warnings: warnings.slice(0, 3) });
  }
  {
    // (b) 해시 손상 — 표지의 evidenceSha256 이 신원 목록과 불일치
    const r = nextReceipt();
    const reportV = {
      fundingAmount: 2_000_000_000, legacyNote: "해시 손상",
      financialConsistency: {
        status: "ACKNOWLEDGED_CONFLICT", basis: "admin_correction_acknowledgement", generatedBy: "server_financial_consistency_guard",
        codes: ["INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING"], classifications: ["CONFLICT"], warnings: [{ code: "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING", identity: "tampered-identity" }],
        warningIdentities: ["tampered-identity"],
        resolvedWarningIdentities: [], revision: 1, acknowledgedAt: "2026-12-30T00:00:00.000Z", acknowledgedReason: "손상", evidenceSha256: "0".repeat(64),
      },
      recipientDetails: [{ name: "손상투자조합", allocationRowKey: "ROW-R8B12C", investmentAmount: 3_000_000_000, investmentRatio: 100 }],
    };
    const { id } = await seedPair(r, reportV, clone(reportV));
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => ({ ...d, legacyNote: "손상 표지 승계 시도" })), csrf);
    const { conflicts } = conflictWarnings(res, "정정 extracted");
    c.add("[해시 손상] 400 · acknowledgementReason damaged_acknowledgement · trust baseline DAMAGED_ACKNOWLEDGEMENT",
      res.status === 400 && res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT"
      && conflicts[0]?.acknowledgementReason === "damaged_acknowledgement"
      && conflicts[0]?.acknowledgementTrust?.baseline === "DAMAGED_ACKNOWLEDGEMENT",
      { status: res.status, conflicts: conflicts[0] });
  }
  {
    // (c) 경고 목록 손상 — warningIdentities 와 warnings[].identity 목록 불일치
    const r = nextReceipt();
    const reportV = {
      fundingAmount: 2_000_000_000, legacyNote: "목록 손상",
      financialConsistency: {
        status: "ACKNOWLEDGED_CONFLICT", basis: "admin_correction_acknowledgement", generatedBy: "server_financial_consistency_guard",
        codes: ["INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING"], classifications: ["CONFLICT"], warnings: [{ code: "X", identity: "other-identity" }],
        warningIdentities: ["first-identity", "second-identity"], resolvedWarningIdentities: [], revision: 1,
        acknowledgedAt: "2026-12-30T00:00:00.000Z", acknowledgedReason: "손상", evidenceSha256: sha256(JSON.stringify(["first-identity", "second-identity"])),
      },
      recipientDetails: [{ name: "목록손상조합", allocationRowKey: "ROW-R8B12D", investmentAmount: 3_000_000_000, investmentRatio: 100 }],
    };
    const { id } = await seedPair(r, reportV, clone(reportV));
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => ({ ...d, legacyNote: "목록 손상 표지 승계 시도" })), csrf);
    const { conflicts } = conflictWarnings(res, "정정 extracted");
    c.add("[목록 손상] 400 · acknowledgementReason damaged_acknowledgement · trust baseline DAMAGED_ACKNOWLEDGEMENT",
      res.status === 400 && res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT"
      && conflicts[0]?.acknowledgementReason === "damaged_acknowledgement"
      && conflicts[0]?.acknowledgementTrust?.baseline === "DAMAGED_ACKNOWLEDGEMENT",
      { status: res.status, conflicts: conflicts[0] });
  }
  return c.finish();
}

/* ── R8B-13 (EXT-R7-08 / FD-14): 복원 대상의 과거 확인 표지 유입 — 현재 변경 승인으로 자동 승격 금지 ── */
async function r8b13(csrf) {
  const c = newCase("R8B-13", "EXT-R7-08/FD-14", "현재 저장본에 미확인 경고 + 복원 스냅샷에 과거 확인 표지 — 복원 무확인 400(자동 승격 금지) · ack 복원 200(rev 2)");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "복원 표지", recipientDetails: [{ name: "복원투자조합", allocationRowKey: "ROW-R8B13A", investmentAmount: 1_000_000_000, investmentRatio: 50 }] };
  const { id } = await seedPair(r, reportV, clone(reportV));
  let historyId;
  let snapshotMarker;
  {
    const { display, version } = await readReportState(id);
    const c1 = await postReport(id, newClientBody(display, version, (d) => {
      d.recipientDetails = [{ ...d.recipientDetails[0], investmentAmount: 3_000_000_000, investmentRatio: 100 }];
      return d;
    }, "FD-14 최초 모순 확인 저장", { acknowledgeFinancialConflict: true }), csrf);
    const db1 = await dbExtracted(r);
    snapshotMarker = db1.normal.financialConsistency;
    historyId = (await historyRows(r))[0]?.id;
    c.add("1차 정정(30억 · ack=true) → 200 · 표지 revision 1 · 이력 ID 확보(스냅샷에 과거 확인 표지 포함)",
      c1.status === 200 && snapshotMarker?.revision === 1 && typeof historyId === "number"
      && recips(db1.normal)[0]?.investmentAmount === 3_000_000_000,
      { status: c1.status, error: String(c1.json?.error ?? "").slice(0, 300), marker: snapshotMarker });
    if (c1.status !== 200 || typeof historyId !== "number") return c.finish();
  }
  {
    // 현재 저장본: 같은 경고(30억 > 20억)가 있으나 확인 표지는 없는 미확인 상태로 만든다(직접 저장 상태 갱신).
    const stored = (await dbExtracted(r)).normal;
    const withoutMarker = clone(stored);
    delete withoutMarker.financialConsistency;
    await setStoredNormal(r, withoutMarker);
  }
  {
    const state = await readReportState(id);
    const res = await postReport(id, reportRestoreBody(state, historyId, "FD-14 과거 표지 복원 시도"), csrf);
    const { conflicts, warnings } = conflictWarnings(res, "정정 extracted");
    c.add("과거 확인 표지가 든 스냅샷 무확인 복원 → 400 FINANCIAL_CONSISTENCY_CONFLICT(신규 경고 유입 0이어도 과거 표지 자동 승격 금지)",
      res.status === 400 && res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT", { status: res.status, error: String(res.json?.error ?? "").slice(0, 300) });
    c.add("사유: acknowledgementReason acknowledgement_not_in_current_baseline · trust baseline ABSENT·carried VERIFIED_SERVER · introduced [] · 경고 2건",
      conflicts.length === 1 && conflicts[0]?.label === "정정 extracted"
      && conflicts[0]?.acknowledgementReason === "acknowledgement_not_in_current_baseline"
      && conflicts[0]?.acknowledgementTrust?.baseline === "ABSENT" && conflicts[0]?.acknowledgementTrust?.carried === "VERIFIED_SERVER"
      && conflicts[0]?.introducedWarningIdentities?.length === 0
      && warnings.some((x) => x.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING" && x.investmentAmount === 3_000_000_000),
      conflicts);
    const db = await dbExtracted(r);
    c.add("거부 시 무변경: 현재 저장본(표지 없음) 유지·이력 1",
      !has(db.normal, "financialConsistency") && recips(db.normal)[0]?.investmentAmount === 3_000_000_000 && (await historyRows(r)).length === 1,
      db.normal);
  }
  {
    const state = await readReportState(id);
    const res = await postReport(id, reportRestoreBody(state, historyId, "FD-14 과거 표지 복원 명시 확인", { acknowledgeFinancialConflict: true }), csrf);
    const db = await dbExtracted(r);
    const m = db.normal.financialConsistency;
    const hist = await historyRows(r);
    const last = hist[hist.length - 1];
    c.add("ack=true 복원 → 200 · 30억 복원 · 서버 표지 revision 2(과거 rev1 계보) · 사유 연결 · warnings 2건",
      res.status === 200 && recips(db.normal)[0]?.investmentAmount === 3_000_000_000
      && m?.status === "ACKNOWLEDGED_CONFLICT" && m.generatedBy === "server_financial_consistency_guard" && m.revision === 2
      && m.acknowledgedReason === "FD-14 과거 표지 복원 명시 확인" && m.warnings?.length === 2
      && m.evidenceSha256 === sha256(JSON.stringify([...m.warningIdentities].sort())),
      { status: res.status, error: String(res.json?.error ?? "").slice(0, 300), marker: m });
    c.add("복원 이력 2번째: 봉투 operation RESTORE · restoreOfCorrectionId 원복 대상 · afterStored에 서버 표지 보존",
      hist.length === 2 && last?.correctedExtracted?.operation === "RESTORE" && last?.correctedExtracted?.restoreOfCorrectionId === historyId
      && last?.correctedExtracted?.afterStored?.financialConsistency?.status === "ACKNOWLEDGED_CONFLICT"
      && last?.correctedExtracted?.afterStored?.financialConsistency?.revision === 2,
      { history: last?.correctedExtracted ? Object.keys(last.correctedExtracted) : null, reason: last?.reason });
  }
  return c.finish();
}

/* ── R8B-14 (EXT-R7-08 / FD-16): 기존 경고 2건 중 1건 해소 후 재발 → 새 위험 재확인·이력 보존 ── */
async function r8b14(csrf) {
  const c = newCase("R8B-14", "EXT-R7-08/FD-16", "기존 경고 2건(DECLARED A·B) 중 A만 해소(rev2·resolved 보존) 뒤 A 재발 — 새 위험으로 400 재확인 · ack 시 rev3·이력 보존");
  const r = nextReceipt();
  const reportV = {
    fundingAmount: 20_000_000_000, legacyNote: "이중 경고",
    recipientDetails: [
      { name: "에이조합", allocationRowKey: "ROW-R8B14A", investmentAmount: 1_000_000_000, investmentRatio: 150 },
      { name: "비조합", allocationRowKey: "ROW-R8B14B", investmentAmount: 1_000_000_000, investmentRatio: 150 },
    ],
  };
  const { id } = await seedPair(r, reportV, clone(reportV));
  let declaredA;
  {
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => ({ ...d, legacyNote: "1차 확인 — 경고 2건" }), REASON_ACK, { acknowledgeFinancialConflict: true }), csrf);
    const m = (await dbExtracted(r)).normal.financialConsistency;
    declaredA = m?.warnings?.find((x) => x.code === "DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE" && x.allocationRowKey === "ROW-R8B14A")?.identity;
    c.add("1차 확인 저장 → 200 · 표지 revision 1 · 경고 2건(DECLARED A·B) · A 신원 확보",
      res.status === 200 && m?.revision === 1 && m.warnings?.length === 2 && typeof declaredA === "string", { status: res.status, marker: m });
    if (res.status !== 200 || typeof declaredA !== "string") return c.finish();
  }
  {
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => {
      d.recipientDetails[0] = { ...d.recipientDetails[0], investmentRatio: 50 };
      return d;
    }, "FD-16 A 해소"), csrf);
    const m = (await dbExtracted(r)).normal.financialConsistency;
    c.add("A만 해소(ratio 150→50) → 200 · 표지 revision 2 · 경고 1건(B) · resolvedWarningIdentities에 A 보존",
      res.status === 200 && m?.revision === 2 && m.warnings?.length === 1
      && m.warnings[0].code === "DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE" && m.warnings[0].allocationRowKey === "ROW-R8B14B"
      && Array.isArray(m.resolvedWarningIdentities) && m.resolvedWarningIdentities.length === 1 && m.resolvedWarningIdentities[0] === declaredA,
      { status: res.status, error: String(res.json?.error ?? "").slice(0, 300), marker: m });
    if (res.status !== 200) return c.finish();
  }
  {
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => {
      d.recipientDetails[0] = { ...d.recipientDetails[0], investmentRatio: 150 };
      return d;
    }, "FD-16 A 재발"), csrf);
    const { conflicts, warnings } = conflictWarnings(res, "정정 extracted");
    c.add("A 재발(ratio 50→150) → 400 FINANCIAL_CONSISTENCY_CONFLICT · 새 경고 1건(DECLARED A) · introducedWarningIdentities [A] · reason introduced_conflict",
      res.status === 400 && res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT"
      && warnings.length === 1 && warnings[0]?.code === "DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE" && warnings[0]?.allocationRowKey === "ROW-R8B14A"
      && conflicts[0]?.acknowledgementReason === "introduced_conflict"
      && Array.isArray(conflicts[0]?.introducedWarningIdentities) && conflicts[0].introducedWarningIdentities.includes(declaredA),
      { status: res.status, conflicts: conflicts[0] });
    const db = await dbExtracted(r);
    c.add("재발 거부 시 무변경: ratio 50 유지·표지 revision 2 유지·이력 2건(기존 확인 이력 보존)",
      recips(db.normal)[0]?.investmentRatio === 50 && db.normal.financialConsistency?.revision === 2 && (await historyRows(r)).length === 2);
  }
  {
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => {
      d.recipientDetails[0] = { ...d.recipientDetails[0], investmentRatio: 150 };
      return d;
    }, "FD-16 A 재발 재확인", { acknowledgeFinancialConflict: true }), csrf);
    const db = await dbExtracted(r);
    const m = db.normal.financialConsistency;
    c.add("ack=true 재확인 → 200 · 표지 revision 3 · 경고 2건(A·B) · resolved에서 A 제거 · 이력 3건 보존",
      res.status === 200 && m?.revision === 3 && m.warnings?.length === 2
      && m.warningIdentities?.includes(declaredA) && Array.isArray(m.resolvedWarningIdentities) && m.resolvedWarningIdentities.length === 0
      && (await historyRows(r)).length === 3, { status: res.status, error: String(res.json?.error ?? "").slice(0, 300), marker: m });
  }
  return c.finish();
}

/* ── R8B-15 (FD-01): 분모 없음·명시 비율 101% → 독립 범위 경고 ── */
async function r8b15(csrf) {
  const c = newCase("R8B-15", "EXT-R7-06/FD-01", "분모 없음·명시 비율 101% — 분모 미확인에도 명시 비율 범위 위반을 독립 경고(INVALID_DECLARED_RATIO)");
  const r = nextReceipt();
  const reportV = { fundingAmount: null, legacyNote: "분모 없음 101%", recipientDetails: [] };
  const { id } = await seedPair(r, reportV, clone(reportV));
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => {
    d.recipientDetails = [{ name: "비율101조합", allocationRowKey: "ROW-R8B15", investmentAmount: null, investmentRatio: 101 }];
    return d;
  }), csrf);
  const { conflicts, warnings } = conflictWarnings(res, "정정 extracted");
  const w = warnings.find((x) => x.code === "DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE");
  c.add("POST 400 · DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE(INVALID_DECLARED_RATIO) · declaredRatioPercent 101 · fundingAmount null · 상태 INVALID_DECLARED_RATIO",
    res.status === 400 && Boolean(w) && w.classification === "INVALID_DECLARED_RATIO" && w.declaredRatioPercent === 101
    && w.fundingAmount === null && w.denominatorSource === null && conflicts[0]?.status === "INVALID_DECLARED_RATIO", { status: res.status, warnings, conflicts });
  return c.finish();
}

/* ── R8B-16 (FD-05): 양수 계획액·실제 0원 — 기존 미확인 경고 유지(증거 필드 불변) ── */
async function r8b16(csrf) {
  const c = newCase("R8B-16", "EXT-R7-06/FD-05", "양수 계획액(100억)·실제 발행 0원 — 기존 시점 불일치 미확인 경고(증거 필드) 유지");
  const r = nextReceipt();
  const reportV = { fundingAmount: null, issuanceResult: ISSUANCE({}), legacyNote: "계획만", recipientDetails: [] };
  const { id } = await seedPair(r, reportV, clone(reportV));
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => {
    d.issuanceResult = ISSUANCE({ issuedAmount: 0, plannedAmount: 100_000_000_000, status: "발행결과" });
    d.recipientDetails = [{ name: "계획대비조합", allocationRowKey: "ROW-R8B16", investmentAmount: 50_000_000_000, investmentRatio: 50 }];
    return d;
  }), csrf);
  const { warnings } = conflictWarnings(res, "정정 extracted");
  const w = warnings.find((x) => x.code === "UNVERIFIED_SCOPE_TIMEPOINT_MISMATCH");
  c.add("POST 400 · UNVERIFIED_SCOPE_TIMEPOINT_MISMATCH · scopeReason timepoint_actual_zero_vs_positive_plan · fundingAmount 0 · denominatorSource issuanceResult.issuedAmount · plannedAmount 100,000,000,000 · plannedSource issuanceResult.plannedAmount",
    res.status === 400 && Boolean(w) && w.classification === "UNVERIFIED_SCOPE" && w.scopeReason === "timepoint_actual_zero_vs_positive_plan"
    && w.fundingAmount === 0 && w.denominatorSource === "issuanceResult.issuedAmount" && w.plannedAmount === 100_000_000_000
    && w.plannedSource === "issuanceResult.plannedAmount" && warnings.every((x) => x.classification !== "CONFLICT"), w);
  return c.finish();
}

/* ── R8B-17 (FD-15): 복수 사본 중 하나만 신규 모순 발생 → 해당 경로만 검출 ── */
async function r8b17(csrf) {
  const c = newCase("R8B-17", "EXT-R7-06/FD-15", "복수 사본 중 사본만 신규 모순(숨김 행 병합 후 합산 25억>20억) — 사본 라벨만 검출");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "정본 정상", recipientDetails: [{ name: "가투자조합", allocationRowKey: "ROW-R8B17A", investmentAmount: 1_000_000_000, investmentRatio: 50 }] };
  const copyV = {
    fundingAmount: 2_000_000_000, siblingOnlyField: "keep",
    recipientDetails: [
      { name: "가투자조합", allocationRowKey: "ROW-R8B17A", investmentAmount: 1_000_000_000, investmentRatio: 50, identityEvidence: { source: "기존 근거" } },
      { name: "숨김투자조합", allocationRowKey: "ROW-R8B17H", investmentAmount: 500_000_000, investmentRatio: 25, identityEvidence: { source: "숨김 근거" } },
    ],
  };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => {
    d.recipientDetails = [
      { name: "가투자조합", allocationRowKey: "ROW-R8B17A", investmentAmount: 1_500_000_000, investmentRatio: 75 },
      { name: "나투자조합", allocationRowKey: "ROW-R8B17B", investmentAmount: 500_000_000, investmentRatio: 25 },
    ];
    return d;
  }), csrf);
  const { conflicts, warnings } = conflictWarnings(res, "세력지도 사본");
  const w = warnings.find((x) => x.code === "TOTAL_INVESTMENT_EXCEEDS_FUNDING");
  c.add("POST 400 · 정본 라벨 0 · 사본 라벨 1건 · 사본 TOTAL CONFLICT 2,500,000,000 · 125%",
    res.status === 400 && conflicts.length === 1 && String(conflicts[0]?.label).includes("세력지도 사본")
    && Boolean(w) && w.classification === "CONFLICT" && w.totalInvestmentAmount === 2_500_000_000 && w.derivedRatioPercent === 125, conflicts);
  const db = await dbExtracted(r);
  c.add("무변경 롤백: 정본·사본 원본 그대로·이력 0", sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0);
  return c.finish();
}

/* ── R8B-18 (경로 대칭): power-map(disclosure) 경로도 같은 시점·레거시 표지 계약을 적용한다 ── */
async function r8b18(csrf) {
  const c = newCase("R8B-18", "EXT-R7-06/08", "power-map(disclosure) 경로 — 시점 불일치 400 · 레거시 표지 자동 승계 금지 400(경로 대칭)");
  {
    const r = nextReceipt();
    const S0 = { fundingAmount: null, issuanceResult: ISSUANCE({}), legacyNote: "pm 시점", recipientDetails: [] };
    await seedPair(r, S0, clone(S0));
    const src = await getPmSource(r, "disclosure");
    const draft = clone(src.json.extracted);
    draft.fundingAmount = 100_000_000_000;
    draft.issuanceResult = ISSUANCE({ issuedAmount: 60_000_000_000, paidAmount: 60_000_000_000 });
    draft.recipientDetails = [{ name: "피엠시점조합", allocationRowKey: "ROW-R8B18A", investmentAmount: 80_000_000_000, investmentRatio: 80 }];
    const res = await postPm(r, "disclosure", { previousExtracted: clone(src.json.extracted), previousVersion: clone(src.json.extracted), extracted: draft, reason: REASON }, csrf);
    const { warnings } = conflictWarnings(res, "정정 extracted");
    c.add("[pm 시점] POST 400 · UNVERIFIED_SCOPE_TIMEPOINT_MISMATCH(timepoint_amounts_disagree)", res.status === 400
      && warnings.some((x) => x.code === "UNVERIFIED_SCOPE_TIMEPOINT_MISMATCH" && x.scopeReason === "timepoint_amounts_disagree"), { status: res.status, warnings });
  }
  {
    const r = nextReceipt();
    const S0 = {
      fundingAmount: 2_000_000_000, legacyNote: "pm 레거시",
      financialConsistency: { status: "ACKNOWLEDGED_CONFLICT", basis: "admin_correction_acknowledgement", codes: ["INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING"], warnings: [] },
      recipientDetails: [{ name: "피엠레거시조합", allocationRowKey: "ROW-R8B18B", investmentAmount: 3_000_000_000, investmentRatio: 100 }],
    };
    await seedPair(r, S0, clone(S0));
    const src = await getPmSource(r, "disclosure");
    const draft = clone(src.json.extracted);
    draft.legacyNote = "pm 레거시 승계 시도";
    const res = await postPm(r, "disclosure", { previousExtracted: clone(src.json.extracted), previousVersion: clone(src.json.extracted), extracted: draft, reason: REASON }, csrf);
    const { conflicts } = conflictWarnings(res, "정정 extracted");
    c.add("[pm 레거시] POST 400 · acknowledgementReason unverified_legacy_acknowledgement", res.status === 400
      && res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT" && conflicts[0]?.acknowledgementReason === "unverified_legacy_acknowledgement",
      { status: res.status, conflicts: conflicts[0] });
  }
  return c.finish();
}

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r8b-csrf', $2)",
    [HASH, new Date("2199-01-01T00:00:00.000Z")]);
  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
  const startedAt = new Date().toISOString();
  try {
    const s = await httpCall({ method: "GET", path: "/api/admin/auth/session", csrf: false });
    const csrfToken = s.json?.csrfToken;
    if (s.status !== 200 || typeof csrfToken !== "string") throw new Error(`session bootstrap failed: ${s.status}`);
    const fns = [r8b01, r8b02, r8b03, r8b04, r8b05, r8b06, r8b07, r8b08, r8b09, r8b10, r8b11, r8b12, r8b13, r8b14, r8b15, r8b16, r8b17, r8b18];
    for (const fn of fns) {
      const before = cases.length;
      try {
        await fn(csrfToken);
      } catch (error) {
        if (cases.length === before) newCase(fn.name.toUpperCase(), "ERROR", "case execution failed");
        const c = cases[cases.length - 1];
        c.add("case execution", false, String(error && error.stack || error).slice(0, 800));
        c.pass = false;
      }
      const c = cases[cases.length - 1];
      console.log(`${c.pass ? "PASS" : "FAIL"} ${c.caseId} [${c.group}] ${c.title}` + (c.pass ? "" : ` ${JSON.stringify(c.checks.filter((x) => !x.pass)).slice(0, 1200)}`));
    }
    const summary = {
      phase: process.env.R8B_PHASE || "unknown", tree: TREE, startedAt, finishedAt: new Date().toISOString(),
      total: cases.length,
      pass: cases.filter((c) => c.pass).length,
      fail: cases.filter((c) => !c.pass).length,
      checks: cases.reduce((n, c) => n + c.checks.length, 0),
      checksPass: cases.reduce((n, c) => n + c.checks.filter((x) => x.pass).length, 0),
      failedCases: cases.filter((c) => !c.pass).map((c) => c.caseId),
      passedCases: cases.filter((c) => c.pass).map((c) => c.caseId),
    };
    writeFileSync(`${OUT_DIR}/r8b-verify.json`, JSON.stringify({ summary, cases }, null, 2) + "\n");
    console.log("SUMMARY", JSON.stringify(summary));
  } finally {
    if (typeof server.closeAllConnections === "function") server.closeAllConnections();
    await new Promise((resolve, reject) => server.close((err) => (err ? reject(err) : resolve())));
    await client.end();
  }
}

await main().then(() => {
  process.exit(cases.every((c) => c.pass) ? 0 : 1);
}).catch((error) => {
  try { writeFileSync(`${OUT_DIR}/r8b-verify.json`, JSON.stringify({ error: String(error && error.stack || error), cases }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
});
