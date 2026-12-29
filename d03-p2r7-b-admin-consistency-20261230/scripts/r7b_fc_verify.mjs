// D-03 P2-R7-B — EXT-R6-09/10/11/FC-01~16 verification (pre-fix FAIL reproduction + post-fix 16/16 PASS).
// Real isolated PG18.7 (127.0.0.1:55453) + real HTTP (dist/app.mjs), loopback only, egress preload guard.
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

const TOKEN = "r7b-session-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "알투비 사 검증 법인";
const STOCK = "654322";
const REPORT_DATE = "2099-12-30";
const REASON = "R7-B FC 검증용 정정 사유 — 원문 대조 확인";
const REASON_ACK = "R7-B FC 검증용 확인 사유 — 범위 확인 후 저장";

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

/** 신규 편집기 요청 모양: previousExtracted = 화면이 본 표시 초안, previousVersion = 저장 원본 버전(extractionVersion). */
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
const row = (over = {}) => ({ name: "대상자", investmentAmount: 1_000_000_000, investmentRatio: 50, ...over });

/* ── FC-01 (EXT-R6-09): 조달액 없음·명시 비율 150% — 분모 없이도 명시 비율 > 100 거부 ── */
async function fc01(csrf) {
  const c = newCase("FC-01", "EXT-R6-09", "조달액 없음·명시 비율 150% — 분모 미확인에도 명시 비율 > 100 독립 거부(INVALID_DECLARED_RATIO)");
  const r = nextReceipt();
  const reportV = { fundingAmount: null, legacyNote: "조달액 미기재", recipientDetails: [{ name: "비율초과조합", allocationRowKey: "ROW-FC01", investmentAmount: null, investmentRatio: 50 }] };
  const copyV = clone(reportV);
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const mutateDeclared150 = (d) => { d.recipientDetails = [{ ...d.recipientDetails[0], investmentRatio: 150 }]; return d; };
  const res = await postReport(id, newClientBody(display, version, mutateDeclared150), csrf);
  c.add("POST 400 · code=FINANCIAL_CONSISTENCY_CONFLICT",
    res.status === 400 && res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT",
    { status: res.status, code: res.json?.code, error: String(res.json?.error ?? "").slice(0, 300) });
  const { warnings } = conflictWarnings(res, "정정 extracted");
  const w = warnings.find((x) => x.code === "DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE");
  c.add("경고 DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE · classification INVALID_DECLARED_RATIO · declaredRatioPercent 150",
    Boolean(w) && w.classification === "INVALID_DECLARED_RATIO" && w.declaredRatioPercent === 150, w);
  c.add("분모 미확인 표시: fundingAmount === null · denominatorSource === null · detail 독립 판정 안내",
    Boolean(w) && w.fundingAmount === null && w.denominatorSource === null && String(w.detail).includes("조달금액 미기재"), w);
  c.add("업무 신원(identity) 문자열 존재", Boolean(w) && typeof w.identity === "string" && w.identity.length > 0, w?.identity);
  const db = await dbExtracted(r);
  c.add("무변경 롤백: 정본·사본 원본 그대로·이력 0",
    sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0);
  const st2 = await readReportState(id);
  const res2 = await postReport(id, newClientBody(st2.display, st2.version, mutateDeclared150, REASON_ACK, { acknowledgeFinancialConflict: true }), csrf);
  const db2 = await dbExtracted(r);
  c.add("ack=true → 200 · ratio 150 그대로 · 서버 표지(ACKNOWLEDGED_CONFLICT · warnings에 DECLARED · fundingAmount null)",
    res2.status === 200 && recips(db2.normal)[0]?.investmentRatio === 150
    && db2.normal.financialConsistency?.status === "ACKNOWLEDGED_CONFLICT"
    && Array.isArray(db2.normal.financialConsistency?.warnings)
    && db2.normal.financialConsistency.warnings.some((x) => x.code === "DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE" && x.fundingAmount === null),
    { status: res2.status, error: res2.json?.error, normal: db2.normal });
  return c.finish();
}

/* ── FC-02 (EXT-R6-09 control): 조달액 없음·정상 명시 비율 70% — 통과 ── */
async function fc02(csrf) {
  const c = newCase("FC-02", "EXT-R6-09", "조달액 없음·정상 명시 비율 70% — 명시 비율 위반 없음 · 금액 비교 불가로 정상 저장(대조군)");
  const r = nextReceipt();
  const reportV = { fundingAmount: null, legacyNote: "미기재 · 정상 비율", recipientDetails: [{ name: "정상비율조합", allocationRowKey: "ROW-FC02", investmentAmount: 700_000_000, investmentRatio: 70 }] };
  const copyV = clone(reportV);
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => ({ ...d, legacyNote: "정상 저장" })), csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("정본·사본: ratio 70·투자 700,000,000·fundingAmount null 그대로 · financialConsistency 표지 0 · 이력 1",
    recips(db.normal)[0]?.investmentRatio === 70 && recips(db.normal)[0]?.investmentAmount === 700_000_000
    && db.normal.fundingAmount === null && !has(db.normal, "financialConsistency") && !has(db.backfill, "financialConsistency")
    && (await historyRows(r)).length === 1,
    db.normal);
  return c.finish();
}

/* ── FC-03 (EXT-R6-10 반례 A): 실제 조달액 0·계획액 양수 — 계획 금액을 분모로 대체하지 않음 ── */
async function fc03(csrf) {
  const c = newCase("FC-03", "EXT-R6-10", "실제 발행 확정 0원·계획 100억 — 계획액을 분모로 조용히 대체하지 않고 UNVERIFIED_SCOPE(시점 불일치)");
  const r = nextReceipt();
  const reportV = { fundingAmount: null, issuanceResult: ISSUANCE({}), legacyNote: "실제 발행 0원", recipientDetails: [] };
  const copyV = clone(reportV);
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => {
    d.issuanceResult = ISSUANCE({ issuedAmount: 0, plannedAmount: 100_000_000_000, status: "발행결과" });
    d.recipientDetails = [{ name: "계획대비투자조합", allocationRowKey: "ROW-FC03", investmentAmount: 50_000_000_000, investmentRatio: 50 }];
    return d;
  }), csrf);
  c.add("POST 400 · code=FINANCIAL_CONSISTENCY_CONFLICT",
    res.status === 400 && res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT",
    { status: res.status, code: res.json?.code, error: String(res.json?.error ?? "").slice(0, 300) });
  const { conflicts, warnings } = conflictWarnings(res, "정정 extracted");
  const w = warnings.find((x) => x.code === "UNVERIFIED_SCOPE_TIMEPOINT_MISMATCH");
  c.add("경고 UNVERIFIED_SCOPE_TIMEPOINT_MISMATCH · classification UNVERIFIED_SCOPE · scopeReason timepoint_actual_zero_vs_positive_plan",
    Boolean(w) && w.classification === "UNVERIFIED_SCOPE" && w.scopeReason === "timepoint_actual_zero_vs_positive_plan", w);
  c.add("증거: fundingAmount 0 · denominatorSource issuanceResult.issuedAmount · plannedAmount 100,000,000,000 · detail에 0원/계획액",
    Boolean(w) && w.fundingAmount === 0 && w.denominatorSource === "issuanceResult.issuedAmount" && w.plannedAmount === 100_000_000_000
    && String(w.detail).includes("100,000,000,000") && String(w.detail).includes("=0원"), w);
  c.add("확정 CONFLICT 분류 경고 0(계획 금액 기준 50억 ≤ 100억으로 통과시키지 않음)",
    conflicts.length > 0 && warnings.every((x) => x.classification !== "CONFLICT"), conflicts);
  const db = await dbExtracted(r);
  c.add("무변경 롤백: 정본·사본 원본 그대로·이력 0",
    sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0);
  return c.finish();
}

/* ── FC-04 (EXT-R6-10): 금액 미기재와 실제 0원 구분 ── */
async function fc04(csrf) {
  const c = newCase("FC-04", "EXT-R6-10", "금액 미기재(null)와 실제 0원 구분 — 미기재는 비교 불가(통과), 확인된 0원은 양수 투자액 초과 모순");
  {
    const r = nextReceipt();
    const reportV = { fundingAmount: null, legacyNote: "미기재", recipientDetails: [{ name: "미기재분모", allocationRowKey: "ROW-FC04A", investmentAmount: 5_000_000_000, investmentRatio: 50 }] };
    const { id } = await seedPair(r, reportV, clone(reportV));
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => ({ ...d, legacyNote: "미기재 통과" })), csrf);
    const db = await dbExtracted(r);
    c.add("[미기재] POST 200(분모 부재 — 금액 비교 불가) · 표지 0 · 투자액 그대로",
      res.status === 200 && recips(db.normal)[0]?.investmentAmount === 5_000_000_000 && !has(db.normal, "financialConsistency"),
      { status: res.status, error: res.json?.error, normal: db.normal });
  }
  {
    const r = nextReceipt();
    const reportV = { fundingAmount: 0, legacyNote: "실제 0원", recipientDetails: [] };
    const copyV = clone(reportV);
    const { id } = await seedPair(r, reportV, copyV);
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => {
      d.recipientDetails = [{ name: "실제영분모", allocationRowKey: "ROW-FC04B", investmentAmount: 5_000_000_000, investmentRatio: 50 }];
      return d;
    }), csrf);
    const { warnings } = conflictWarnings(res, "정정 extracted");
    const w = warnings.find((x) => x.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING");
    c.add("[실제 0원] POST 400 FINANCIAL_CONSISTENCY_CONFLICT",
      res.status === 400 && res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT",
      { status: res.status, code: res.json?.code, error: String(res.json?.error ?? "").slice(0, 300) });
    c.add("[실제 0원] 경고 INDIVIDUAL · classification CONFLICT · fundingAmount 0 · denominatorSource fundingAmount · 비율 계산 생략(derivedRatioPercent 없음)",
      Boolean(w) && w.classification === "CONFLICT" && w.fundingAmount === 0 && w.denominatorSource === "fundingAmount" && w.derivedRatioPercent === undefined
      && String(w.detail).includes("0원"), w);
    const db = await dbExtracted(r);
    c.add("[실제 0원] 무변경 롤백: 정본·사본 원본 그대로·이력 0",
      sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0);
  }
  {
    const r = nextReceipt();
    const reportV = { fundingAmount: 0, legacyNote: "0원 · 금액 없음", recipientDetails: [{ name: "영투자", allocationRowKey: "ROW-FC04C", investmentAmount: null, investmentRatio: null }] };
    const { id } = await seedPair(r, reportV, clone(reportV));
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => ({ ...d, legacyNote: "0원 정합" })), csrf);
    c.add("[실제 0원 · 투자금액 없음] POST 200(모순 없음)", res.status === 200, { status: res.status, error: res.json?.error });
  }
  return c.finish();
}

/* ── FC-05 (EXT-R6-11 반례 A): 기존 모순 행의 이름만 변경 — 새 모순 아님 ── */
async function fc05(csrf) {
  const c = newCase("FC-05", "EXT-R6-11", "기존 모순 행의 이름만 변경 — 금융 증거 동일(표현 이름 변경) → 새 모순 아님 · 200");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "기존 모순", recipientDetails: [{ name: "기존이름A", allocationRowKey: "ROW-FC05", investmentAmount: 3_000_000_000, investmentRatio: 100 }] };
  const copyV = { ...clone(reportV), siblingOnlyField: "keep" };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => {
    d.recipientDetails = [{ ...d.recipientDetails[0], name: "새이름B" }];
    return d;
  }), csrf);
  c.add("POST 200(이름만 변경 · 새 금융 모순 0)", res.status === 200, { status: res.status, error: String(res.json?.error ?? "").slice(0, 400) });
  const db = await dbExtracted(r);
  c.add("정본: 이름 새이름B · 금액 3,000,000,000·비율 100 그대로 · financialConsistency 표지 0(미확인 선재 모순은 표지 생성 안 함)",
    recips(db.normal)[0]?.name === "새이름B" && recips(db.normal)[0]?.investmentAmount === 3_000_000_000 && recips(db.normal)[0]?.investmentRatio === 100
    && !has(db.normal, "financialConsistency"), db.normal);
  c.add("사본: 이름 새이름B · siblingOnlyField 보존 · 표지 0 · 이력 1",
    recips(db.backfill)[0]?.name === "새이름B" && db.backfill.siblingOnlyField === "keep" && !has(db.backfill, "financialConsistency")
    && (await historyRows(r)).length === 1, db.backfill);
  return c.finish();
}

/* ── FC-06 (EXT-R6-11 반례 B): 기존 모순 행의 순서만 변경 — 새 모순 아님 ── */
async function fc06(csrf) {
  const c = newCase("FC-06", "EXT-R6-11", "기존 모순 행의 순서만 변경 — 배열 위치(index) 변경은 표현 · 업무 신원 동일 → 새 모순 아님 · 200");
  const r = nextReceipt();
  const reportV = {
    fundingAmount: 2_000_000_000,
    legacyNote: "순서 변경",
    recipientDetails: [
      { name: "가투자조합", allocationRowKey: "ROW-FC06A", investmentAmount: 3_000_000_000, investmentRatio: 100 },
      { name: "나투자조합", allocationRowKey: "ROW-FC06B", investmentAmount: 500_000_000, investmentRatio: 25 },
    ],
  };
  const copyV = { ...clone(reportV), siblingOnlyField: "keep" };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => {
    d.recipientDetails = [
      { ...clone(d.recipientDetails[1]) },
      { ...clone(d.recipientDetails[0]) },
    ];
    return d;
  }), csrf);
  c.add("POST 200(순서 교환만 · 새 금융 모순 0)", res.status === 200, { status: res.status, error: String(res.json?.error ?? "").slice(0, 400) });
  const db = await dbExtracted(r);
  c.add("정본: 순서 [ROW-FC06B, ROW-FC06A] · 각 금액 유지(5억·30억) · 표지 0",
    recips(db.normal).length === 2 && recips(db.normal)[0]?.allocationRowKey === "ROW-FC06B" && recips(db.normal)[0]?.investmentAmount === 500_000_000
    && recips(db.normal)[1]?.allocationRowKey === "ROW-FC06A" && recips(db.normal)[1]?.investmentAmount === 3_000_000_000
    && !has(db.normal, "financialConsistency"), recips(db.normal));
  c.add("사본도 동일 순서·각 금액 유지·siblingOnlyField 보존 · 이력 1",
    recips(db.backfill)[0]?.allocationRowKey === "ROW-FC06B" && recips(db.backfill)[1]?.investmentAmount === 3_000_000_000
    && db.backfill.siblingOnlyField === "keep" && (await historyRows(r)).length === 1, recips(db.backfill));
  return c.finish();
}

/* ── FC-07 (EXT-R6-11 반례 C): 총합 동일·대상자별 구성 변경 — 새 모순 ── */
async function fc07(csrf) {
  const c = newCase("FC-07", "EXT-R6-11", "총합 30억 동일·대상자별 구성 변경(15+15 → 12+18) — 합계 경고 업무 신원의 구성 변경 → 새 모순 400");
  const r = nextReceipt();
  const reportV = {
    fundingAmount: 2_000_000_000,
    legacyNote: "총합 모순",
    recipientDetails: [
      { name: "에이조합", allocationRowKey: "ROW-FC07A", investmentAmount: 1_500_000_000, investmentRatio: 75 },
      { name: "비조합", allocationRowKey: "ROW-FC07B", investmentAmount: 1_500_000_000, investmentRatio: 75 },
    ],
  };
  const copyV = { ...clone(reportV), siblingOnlyField: "keep" };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => {
    d.recipientDetails = [
      { name: "에이조합", allocationRowKey: "ROW-FC07A", investmentAmount: 1_200_000_000, investmentRatio: 60 },
      { name: "비조합", allocationRowKey: "ROW-FC07B", investmentAmount: 1_800_000_000, investmentRatio: 90 },
    ];
    return d;
  }), csrf);
  c.add("POST 400 · code=FINANCIAL_CONSISTENCY_CONFLICT(총합 30억 동일하지만 구성 변경을 새 모순으로 판정)",
    res.status === 400 && res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT",
    { status: res.status, code: res.json?.code, error: String(res.json?.error ?? "").slice(0, 300) });
  const { warnings } = conflictWarnings(res, "정정 extracted");
  const w = warnings.find((x) => x.code === "TOTAL_INVESTMENT_EXCEEDS_FUNDING");
  const comp = Array.isArray(w?.components) ? w.components : [];
  c.add("경고 TOTAL · classification CONFLICT · total 3,000,000,000 · derived 150 · components에 12억(A)·18억(B) 업무 신원",
    Boolean(w) && w.classification === "CONFLICT" && w.totalInvestmentAmount === 3_000_000_000 && w.derivedRatioPercent === 150
    && comp.some((x) => x.allocationRowKey === "ROW-FC07A" && x.investmentAmount === 1_200_000_000)
    && comp.some((x) => x.allocationRowKey === "ROW-FC07B" && x.investmentAmount === 1_800_000_000), w);
  const db = await dbExtracted(r);
  c.add("무변경 롤백: 정본·사본 원본 그대로·이력 0",
    sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0);
  return c.finish();
}

/* ── FC-08 (EXT-R6-11 §13.2): 기존 확인 모순 중 일부만 해소 — 남은 경고만으로 확인 근거 재구성 ── */
async function fc08(csrf) {
  const c = newCase("FC-08", "EXT-R6-11", "기존 확인 모순 중 일부만 해소(에이조합 ratio 150→50) — 남은 경고만으로 표지 재구성·해소된 경고 제거·개정 증가");
  const r = nextReceipt();
  const reportV = {
    fundingAmount: 2_000_000_000,
    legacyNote: "확인 대상",
    recipientDetails: [
      { name: "에이조합", allocationRowKey: "ROW-FC08A", investmentAmount: 500_000_000, investmentRatio: 150 },
      { name: "비조합", allocationRowKey: "ROW-FC08B", investmentAmount: 2_500_000_000, investmentRatio: 100 },
    ],
  };
  const copyV = { ...clone(reportV), siblingOnlyField: "keep" };
  const { id } = await seedPair(r, reportV, copyV);
  {
    const { display, version } = await readReportState(id);
    const ack = await postReport(id, newClientBody(display, version, (d) => ({ ...d, legacyNote: "1차 확인 저장" }), REASON_ACK, { acknowledgeFinancialConflict: true }), csrf);
    c.add("1차 확인 저장 → 200 · 정본 표지 revision 1 · 경고 3건(DECLARED A + INDIVIDUAL B + TOTAL) · 서버 생성 필드",
      ack.status === 200 && dbExtractedCheck(await dbExtracted(r), (db) => {
        const m = db.normal.financialConsistency;
        return m?.status === "ACKNOWLEDGED_CONFLICT" && m.revision === 1 && m.generatedBy === "server_financial_consistency_guard"
          && m.warnings.length === 3 && m.warningIdentities.length === 3
          && m.codes.includes("DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE") && m.codes.includes("INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING") && m.codes.includes("TOTAL_INVESTMENT_EXCEEDS_FUNDING")
          && m.evidenceSha256 === sha256(JSON.stringify([...m.warningIdentities].sort()));
      }), { status: ack.status, error: String(ack.json?.error ?? "").slice(0, 300), marker: (await dbExtracted(r)).normal.financialConsistency });
    if (ack.status !== 200) return c.finish();
  }
  const before = await dbExtracted(r);
  const oldMarker = clone(before.normal.financialConsistency);
  const declaredIdentity = oldMarker.warnings.find((x) => x.code === "DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE")?.identity;
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => {
    d.recipientDetails[0] = { ...d.recipientDetails[0], investmentRatio: 50 };
    return d;
  }, REASON), csrf);
  c.add("2차 정정(에이조합 ratio 150→50, 금액 불변) → 200(남은 경고는 기존 확인 범위 — 새 모순 0)",
    res.status === 200, { status: res.status, error: String(res.json?.error ?? "").slice(0, 400) });
  const db = await dbExtracted(r);
  const m = db.normal.financialConsistency;
  c.add("정본 표지: revision 2 · warnings 2건(INDIVIDUAL B + TOTAL) · DECLARED 경고 제거 · codes에서 DECLARED 제거",
    m?.status === "ACKNOWLEDGED_CONFLICT" && m.revision === 2 && m.warnings.length === 2
    && m.warnings.every((x) => x.code !== "DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE")
    && m.codes.includes("INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING") && m.codes.includes("TOTAL_INVESTMENT_EXCEEDS_FUNDING")
    && !m.codes.includes("DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE"), m);
  c.add("정본 표지: warningIdentities 2건·resolvedWarningIdentities에 해소된 DECLARED 신원 보존 · evidenceSha256 재계산 일치",
    m?.warningIdentities?.length === 2 && Array.isArray(m.resolvedWarningIdentities)
    && m.resolvedWarningIdentities.length === 1 && m.resolvedWarningIdentities[0] === declaredIdentity
    && m.evidenceSha256 === sha256(JSON.stringify([...m.warningIdentities].sort())), m);
  c.add("사본 표지도 동일 재구성(revision 2 · 경고 2건 · resolved 1건) · 이력 2건 · 저장 ratio 50",
    db.backfill.financialConsistency?.revision === 2 && db.backfill.financialConsistency?.warnings?.length === 2
    && db.backfill.financialConsistency?.resolvedWarningIdentities?.length === 1
    && recips(db.normal)[0]?.investmentRatio === 50 && recips(db.backfill)[0]?.investmentRatio === 50
    && (await historyRows(r)).length === 2, db.backfill.financialConsistency);
  return c.finish();
}
function dbExtractedCheck(db, fn) { try { return Boolean(fn(db)); } catch { return false; } }

/* ── FC-09: 기존 확인 모순 전체 해소 — 표지 제거 ── */
async function fc09(csrf) {
  const c = newCase("FC-09", "EXT-R6-11", "기존 확인 모순 전체 해소(조달 20억→50억) — 표지 제거(회귀 대조군)");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "전체 해소", recipientDetails: [{ name: "해소조합", allocationRowKey: "ROW-FC09", investmentAmount: 3_000_000_000, investmentRatio: 100 }] };
  const { id } = await seedPair(r, reportV, { ...clone(reportV), siblingOnlyField: "keep" });
  {
    const { display, version } = await readReportState(id);
    const ack = await postReport(id, newClientBody(display, version, (d) => ({ ...d, legacyNote: "확인 저장" }), REASON_ACK, { acknowledgeFinancialConflict: true }), csrf);
    c.add("1차 확인 저장 → 200 · 정본·사본 표지 ACKNOWLEDGED_CONFLICT", ack.status === 200
      && (await dbExtracted(r)).normal.financialConsistency?.status === "ACKNOWLEDGED_CONFLICT"
      && (await dbExtracted(r)).backfill.financialConsistency?.status === "ACKNOWLEDGED_CONFLICT", { status: ack.status });
    if (ack.status !== 200) return c.finish();
  }
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => ({ ...d, fundingAmount: 5_000_000_000 }), REASON), csrf);
  const db = await dbExtracted(r);
  c.add("2차 정정(조달 50억 · 합산 30억 ≤ 50억) → 200 · 정본·사본 표지 제거 · 금액 그대로 · 이력 2",
    res.status === 200 && db.normal.fundingAmount === 5_000_000_000 && recips(db.normal)[0]?.investmentAmount === 3_000_000_000
    && !has(db.normal, "financialConsistency") && !has(db.backfill, "financialConsistency") && (await historyRows(r)).length === 2,
    { status: res.status, error: String(res.json?.error ?? "").slice(0, 300), normal: db.normal });
  return c.finish();
}

/* ── FC-10: 확인 이후 새로운 모순 발생 ── */
async function fc10(csrf) {
  const c = newCase("FC-10", "EXT-R6-11", "확인 이후 새로운 모순 발생(기존 B 25억 확인 뒤 신규 C 30억 추가) — 신규만 거부 · 재확인 시 표지 개정");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "기존 확인 모순", recipientDetails: [{ name: "비조합", allocationRowKey: "ROW-FC10B", investmentAmount: 2_500_000_000, investmentRatio: 100 }] };
  const { id } = await seedPair(r, reportV, { ...clone(reportV), siblingOnlyField: "keep" });
  let bIdentity;
  {
    const { display, version } = await readReportState(id);
    const ack = await postReport(id, newClientBody(display, version, (d) => ({ ...d, legacyNote: "기존 확인" }), REASON_ACK, { acknowledgeFinancialConflict: true }), csrf);
    const db = await dbExtracted(r);
    const m = db.normal.financialConsistency;
    bIdentity = m?.warnings?.find((x) => x.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING")?.identity;
    c.add("1차 확인 저장 → 200 · 표지 revision 1 · 경고 2건(B INDIVIDUAL + TOTAL) · B 신원 확보",
      ack.status === 200 && m?.status === "ACKNOWLEDGED_CONFLICT" && m.revision === 1 && m.warnings.length === 2
      && typeof bIdentity === "string" && bIdentity.length > 0, { status: ack.status, marker: m });
    if (ack.status !== 200) return c.finish();
  }
  const { display, version } = await readReportState(id);
  const mutateAdd = (d) => {
    d.recipientDetails = [
      ...clone(d.recipientDetails),
      { name: "신규시조합", allocationRowKey: "ROW-FC10C", investmentAmount: 3_000_000_000, investmentRatio: 100 },
    ];
    return d;
  };
  const res = await postReport(id, newClientBody(display, version, mutateAdd), csrf);
  const { conflicts, warnings } = conflictWarnings(res, "정정 extracted");
  c.add("2차 정정(신규 C 30억 추가) → 400 FINANCIAL_CONSISTENCY_CONFLICT",
    res.status === 400 && res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT",
    { status: res.status, code: res.json?.code, error: String(res.json?.error ?? "").slice(0, 300) });
  c.add("거부 근거: 신규 C INDIVIDUAL(classification CONFLICT) + 새 TOTAL 포함 · 기존 B INDIVIDUAL 신원은 새 모순에서 제외",
    warnings.some((x) => x.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING" && x.allocationRowKey === "ROW-FC10C" && x.classification === "CONFLICT")
    && warnings.some((x) => x.code === "TOTAL_INVESTMENT_EXCEEDS_FUNDING" && x.classification === "CONFLICT" && x.totalInvestmentAmount === 5_500_000_000)
    && warnings.every((x) => x.identity !== bIdentity)
    && conflicts.every((x) => Array.isArray(x.introducedWarningIdentities) && x.introducedWarningIdentities.length > 0),
    conflicts);
  const dbAfterReject = await dbExtracted(r);
  c.add("거부 시 무변경(정본 B 1명 그대로 · 표지 revision 1 유지 · 이력 1)",
    recips(dbAfterReject.normal).length === 1 && dbAfterReject.normal.financialConsistency?.revision === 1 && (await historyRows(r)).length === 1);
  const res2 = await postReport(id, newClientBody(display, version, mutateAdd, "신규 모순 명시 확인", { acknowledgeFinancialConflict: true }), csrf);
  const db2 = await dbExtracted(r);
  const m2 = db2.normal.financialConsistency;
  c.add("3차 정정(ack=true) → 200 · 정본 B+C 2명 · 표지 revision 2 · 경고 3건(B INDIVIDUAL+C INDIVIDUAL+TOTAL) · 사유 연결",
    res2.status === 200 && recips(db2.normal).length === 2
    && m2?.status === "ACKNOWLEDGED_CONFLICT" && m2.revision === 2 && m2.warnings.length === 3
    && m2.acknowledgedReason === "신규 모순 명시 확인" && m2.evidenceSha256 === sha256(JSON.stringify([...m2.warningIdentities].sort()))
    && (await historyRows(r)).length === 2,
    { status: res2.status, error: String(res2.json?.error ?? "").slice(0, 300), marker: m2 });
  return c.finish();
}

/* ── FC-11: 정본 정상·사본만 모순 ── */
async function fc11(csrf) {
  const c = newCase("FC-11", "EXT-R6-11", "정본 정상·사본만 모순(사본 숨김 행 H 병합 후 합산 25억 초과) — 사본 라벨만 TOTAL CONFLICT 400");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "정본 정상", recipientDetails: [{ name: "가투자조합", allocationRowKey: "ROW-FC11A", investmentAmount: 1_000_000_000, investmentRatio: 50 }] };
  const copyV = {
    fundingAmount: 2_000_000_000, siblingOnlyField: "keep",
    recipientDetails: [
      { name: "가투자조합", allocationRowKey: "ROW-FC11A", investmentAmount: 1_000_000_000, investmentRatio: 50, identityEvidence: { source: "기존 근거" } },
      { name: "숨김투자조합", allocationRowKey: "ROW-FC11H", investmentAmount: 500_000_000, investmentRatio: 25, identityEvidence: { source: "숨김 근거" } },
    ],
  };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => {
    d.recipientDetails = [
      { name: "가투자조합", allocationRowKey: "ROW-FC11A", investmentAmount: 1_500_000_000, investmentRatio: 75 },
      { name: "나투자조합", allocationRowKey: "ROW-FC11B", investmentAmount: 500_000_000, investmentRatio: 25 },
    ];
    return d;
  }), csrf);
  c.add("POST 400 FINANCIAL_CONSISTENCY_CONFLICT", res.status === 400 && res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT", { status: res.status, error: String(res.json?.error ?? "").slice(0, 300) });
  const { conflicts, warnings } = conflictWarnings(res, "세력지도 사본");
  const w = warnings.find((x) => x.code === "TOTAL_INVESTMENT_EXCEEDS_FUNDING");
  c.add("충돌 라벨은 사본 1건만 · 정본 라벨 0 · 사본 TOTAL classification CONFLICT · 2,500,000,000 · 125%",
    conflicts.length === 1 && String(conflicts[0]?.label).includes("세력지도 사본") && Boolean(w)
    && w.classification === "CONFLICT" && w.totalInvestmentAmount === 2_500_000_000 && w.derivedRatioPercent === 125, conflicts);
  const db = await dbExtracted(r);
  c.add("무변경 롤백: 정본·사본 원본 그대로·이력 0", sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0);
  return c.finish();
}

/* ── FC-12: 정본만 모순·사본 정상 ── */
async function fc12(csrf) {
  const c = newCase("FC-12", "EXT-R6-11", "정본만 모순(정본 합산 25억)·사본 정상(병합 합산 20억) — 정본 라벨만 TOTAL CONFLICT 400");
  const r = nextReceipt();
  const reportV = {
    fundingAmount: 2_000_000_000, legacyNote: "정본만 모순",
    recipientDetails: [
      { name: "가투자조합", allocationRowKey: "ROW-FC12A", investmentAmount: 1_000_000_000, investmentRatio: 50 },
      { name: "나투자조합", allocationRowKey: "ROW-FC12B", investmentAmount: 500_000_000, investmentRatio: 25 },
    ],
  };
  const copyV = {
    // 사본은 자체 조달금액 30억(정본 20억과 다른 사본 고유값 — 델타 미변경으로 보존) → 병합 후 합산 25억 ≤ 30억으로 정상.
    fundingAmount: 3_000_000_000, siblingOnlyField: "keep",
    recipientDetails: [
      { name: "가투자조합", allocationRowKey: "ROW-FC12A", investmentAmount: 1_000_000_000, investmentRatio: 50, identityEvidence: { source: "기존 근거" } },
      { name: "나투자조합", allocationRowKey: "ROW-FC12B", investmentAmount: 500_000_000, investmentRatio: 25, identityEvidence: { source: "기존 근거" } },
    ],
  };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => {
    d.recipientDetails = [
      { name: "가투자조합", allocationRowKey: "ROW-FC12A", investmentAmount: 1_500_000_000, investmentRatio: 75 },
      { name: "나투자조합", allocationRowKey: "ROW-FC12B", investmentAmount: 500_000_000, investmentRatio: 25 },
      { name: "다투자조합", allocationRowKey: "ROW-FC12C", investmentAmount: 500_000_000, investmentRatio: 25 },
    ];
    return d;
  }), csrf);
  c.add("POST 400 FINANCIAL_CONSISTENCY_CONFLICT", res.status === 400 && res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT", { status: res.status, error: String(res.json?.error ?? "").slice(0, 300) });
  const { conflicts, warnings } = conflictWarnings(res, "정정 extracted");
  const w = warnings.find((x) => x.code === "TOTAL_INVESTMENT_EXCEEDS_FUNDING");
  c.add("충돌 라벨은 정본 1건만 · 사본 라벨 0 · TOTAL classification CONFLICT · 2,500,000,000 · 125%",
    conflicts.length === 1 && conflicts[0]?.label === "정정 extracted" && Boolean(w)
    && w.classification === "CONFLICT" && w.totalInvestmentAmount === 2_500_000_000 && w.derivedRatioPercent === 125
    && w.components.some((x) => x.allocationRowKey === "ROW-FC12C" && x.investmentAmount === 500_000_000), conflicts);
  const db = await dbExtracted(r);
  c.add("무변경 롤백: 정본·사본 원본 그대로·이력 0", sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0);
  return c.finish();
}

/* ── FC-13: 통화·시점 불일치 — 확정 모순이 아니라 UNVERIFIED_SCOPE ── */
async function fc13(csrf) {
  const c = newCase("FC-13", "EXT-R6-10", "통화·시점 불일치(외화 USD · 발행결과 0원 vs 결정 20억) — 확정 CONFLICT가 아닌 UNVERIFIED_SCOPE로 기록");
  {
    const r = nextReceipt();
    const reportV = {
      fundingAmount: 2_000_000_000, currency: "USD", foreignAmount: 10_000_000, exchangeRate: 1300,
      legacyNote: "외화 통화 범위", recipientDetails: [],
    };
    const copyV = clone(reportV);
    const { id } = await seedPair(r, reportV, copyV);
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => {
      d.recipientDetails = [{ name: "외화투자조합", allocationRowKey: "ROW-FC13A", investmentAmount: 3_000_000_000, investmentRatio: 100 }];
      return d;
    }), csrf);
    const { warnings } = conflictWarnings(res, "정정 extracted");
    const w = warnings.find((x) => x.code === "UNVERIFIED_SCOPE_CURRENCY_MISMATCH");
    c.add("[통화] POST 400 FINANCIAL_CONSISTENCY_CONFLICT · 경고 UNVERIFIED_SCOPE_CURRENCY_MISMATCH · classification UNVERIFIED_SCOPE",
      res.status === 400 && res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT" && Boolean(w)
      && w.classification === "UNVERIFIED_SCOPE" && w.scopeReason === "currency_scope_unverified", { status: res.status, warnings });
    c.add("[통화] 증거: currency USD · exchangeRate 1300 · foreignAmount 10,000,000 · fundingAmount 2,000,000,000 · 확정 CONFLICT 분류 경고 0",
      Boolean(w) && w.currency === "USD" && w.exchangeRate === 1300 && w.foreignAmount === 10_000_000 && w.fundingAmount === 2_000_000_000
      && warnings.every((x) => x.classification !== "CONFLICT"), w);
    const db = await dbExtracted(r);
    c.add("[통화] 무변경 롤백: 정본·사본 원본 그대로·이력 0", sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0);
  }
  {
    const r = nextReceipt();
    const reportV = {
      fundingAmount: 2_000_000_000,
      issuanceResult: ISSUANCE({ issuedAmount: 0, plannedAmount: 2_000_000_000 }),
      legacyNote: "시점 불일치",
      recipientDetails: [],
    };
    const copyV = clone(reportV);
    const { id } = await seedPair(r, reportV, copyV);
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => {
      d.recipientDetails = [{ name: "시점투자조합", allocationRowKey: "ROW-FC13B", investmentAmount: 3_000_000_000, investmentRatio: 100 }];
      return d;
    }), csrf);
    const { warnings } = conflictWarnings(res, "정정 extracted");
    const w = warnings.find((x) => x.code === "UNVERIFIED_SCOPE_TIMEPOINT_MISMATCH");
    c.add("[시점] POST 400 FINANCIAL_CONSISTENCY_CONFLICT · 경고 UNVERIFIED_SCOPE_TIMEPOINT_MISMATCH · classification UNVERIFIED_SCOPE · 확정 CONFLICT 0",
      res.status === 400 && res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT" && Boolean(w)
      && w.classification === "UNVERIFIED_SCOPE" && w.denominatorSource === "issuanceResult.issuedAmount" && w.fundingAmount === 0
      && warnings.every((x) => x.classification !== "CONFLICT"), { status: res.status, warnings });
    const db = await dbExtracted(r);
    c.add("[시점] 무변경 롤백: 정본·사본 원본 그대로·이력 0", sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0);
  }
  return c.finish();
}

/* ── FC-14: 공동 금액의 중복 귀속 — 확정 합계 모순이 아니라 UNVERIFIED_SCOPE ── */
async function fc14(csrf) {
  const c = newCase("FC-14", "EXT-R6-10", "공동 금액의 중복 귀속(그룹 총액 100억 + 구성원 A·B 각 100억) — 단순 합계 300억을 확정 모순이 아닌 UNVERIFIED_SCOPE(소유권)로 기록");
  const r = nextReceipt();
  const reportV = {
    fundingAmount: 10_000_000_000,
    legacyNote: "공동 투자자",
    recipientDetails: [
      { name: "구성원 A", allocationRowKey: "ROW-FC14A", investmentAmount: 10_000_000_000, investmentRatio: 100 },
    ],
  };
  const copyV = { ...clone(reportV), siblingOnlyField: "keep" };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const mutateJointRows = (d) => {
    d.recipientDetails = [
      { name: "공동 투자자 그룹", allocationRowKey: "ROW-FC14G", ownership: "GROUP_TOTAL", investmentAmount: 10_000_000_000, investmentRatio: 100 },
      { name: "구성원 A", allocationRowKey: "ROW-FC14A", investmentAmount: 10_000_000_000, investmentRatio: 100 },
      { name: "구성원 B", allocationRowKey: "ROW-FC14B", investmentAmount: 10_000_000_000, investmentRatio: 100 },
    ];
    return d;
  };
  const res = await postReport(id, newClientBody(display, version, mutateJointRows), csrf);
  c.add("POST 400 FINANCIAL_CONSISTENCY_CONFLICT", res.status === 400 && res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT", { status: res.status, error: String(res.json?.error ?? "").slice(0, 300) });
  const { warnings } = conflictWarnings(res, "정정 extracted");
  const w = warnings.find((x) => x.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP");
  c.add("경고 UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP · classification UNVERIFIED_SCOPE · scopeReason joint_or_duplicate_ownership · total 30,000,000,000 · 300%",
    Boolean(w) && w.classification === "UNVERIFIED_SCOPE" && w.scopeReason === "joint_or_duplicate_ownership"
    && w.totalInvestmentAmount === 30_000_000_000 && w.fundingAmount === 10_000_000_000 && w.derivedRatioPercent === 300, w);
  c.add("확정 TOTAL_INVESTMENT_EXCEEDS_FUNDING·INDIVIDUAL 경고 0(중복 귀속을 단순 합계 모순으로 확정하지 않음)",
    warnings.length > 0 && warnings.every((x) => x.code !== "TOTAL_INVESTMENT_EXCEEDS_FUNDING" && x.code !== "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING"), warnings);
  const db = await dbExtracted(r);
  c.add("무변경 롤백: 정본·사본 원본 그대로·이력 0", sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0);
  const st2 = await readReportState(id);
  const res2 = await postReport(id, newClientBody(st2.display, st2.version, mutateJointRows, REASON_ACK, { acknowledgeFinancialConflict: true }), csrf);
  const db2 = await dbExtracted(r);
  const m = db2.normal.financialConsistency;
  c.add("ack=true → 200 · 세 행 금액 100억 그대로 · 표지 warnings에 UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP(classification UNVERIFIED_SCOPE)",
    res2.status === 200 && recips(db2.normal).length === 3 && recips(db2.normal).every((x) => x.investmentAmount === 10_000_000_000)
    && m?.status === "ACKNOWLEDGED_CONFLICT"
    && m.warnings.some((x) => x.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP" && x.classification === "UNVERIFIED_SCOPE"),
    { status: res2.status, error: String(res2.json?.error ?? "").slice(0, 300), marker: m });
  return c.finish();
}

/* ── FC-15: 서버 생성 확인 메타의 소유권 ── */
async function fc15(csrf) {
  const c = newCase("FC-15", "EXT-R6-11", "서버 생성 확인 메타의 소유권 — 클라이언트 위조 표지 저장 차단(제거)·기존 표지 변조 무시(서버가 실제 경고로 재생성)");
  {
    const r = nextReceipt();
    const reportV = { fundingAmount: 2_000_000_000, legacyNote: "원본", recipientDetails: [{ name: "정상투자조합", allocationRowKey: "ROW-FC15A", investmentAmount: 1_000_000_000, investmentRatio: 50 }] };
    const { id } = await seedPair(r, reportV, { ...clone(reportV), siblingOnlyField: "keep" });
    const { display, version } = await readReportState(id);
    const forged = {
      status: "ACKNOWLEDGED_CONFLICT", basis: "admin_correction_acknowledgement", generatedBy: "client_forged",
      codes: ["FORGED"], warnings: [{ code: "FORGED" }], warningIdentities: ["forged"], revision: 99,
      acknowledgedAt: "2000-01-01T00:00:00.000Z", acknowledgedReason: "forged", evidenceSha256: "forged",
    };
    const res = await postReport(id, newClientBody(display, version, (d) => ({ ...d, legacyNote: "위조 시도", financialConsistency: forged })), csrf);
    const db = await dbExtracted(r);
    c.add("[위조] 모순 없는 정정에 위조 표지 첨부 → 200 · legacyNote만 저장 · 정본·사본에 financialConsistency 없음(클라이언트 표지 제거)",
      res.status === 200 && db.normal.legacyNote === "위조 시도" && !has(db.normal, "financialConsistency") && !has(db.backfill, "financialConsistency")
      && db.backfill.siblingOnlyField === "keep" && (await historyRows(r)).length === 1,
      { status: res.status, error: String(res.json?.error ?? "").slice(0, 300), normal: db.normal, backfill: db.backfill });
  }
  {
    const r = nextReceipt();
    const reportV = { fundingAmount: 2_000_000_000, legacyNote: "위조 대상 모순", recipientDetails: [{ name: "모순투자조합", allocationRowKey: "ROW-FC15B", investmentAmount: 3_000_000_000, investmentRatio: 100 }] };
    const { id } = await seedPair(r, reportV, { ...clone(reportV), siblingOnlyField: "keep" });
    let originalMarker;
    {
      const { display, version } = await readReportState(id);
      const ack = await postReport(id, newClientBody(display, version, (d) => ({ ...d, legacyNote: "기존 확인" }), REASON_ACK, { acknowledgeFinancialConflict: true }), csrf);
      originalMarker = (await dbExtracted(r)).normal.financialConsistency;
      c.add("[변조] 1차 확인 저장 → 200 · 서버 표지(revision 1 · 경고 2건 · generatedBy server · evidenceSha256 64hex)",
        ack.status === 200 && originalMarker?.status === "ACKNOWLEDGED_CONFLICT" && originalMarker.revision === 1
        && originalMarker.warnings.length === 2 && originalMarker.generatedBy === "server_financial_consistency_guard"
        && originalMarker.evidenceSha256 === sha256(JSON.stringify([...originalMarker.warningIdentities].sort())),
        { status: ack.status, marker: originalMarker });
      if (ack.status !== 200) return c.finish();
    }
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => {
      d.legacyNote = "표지 변조 시도";
      d.financialConsistency = { ...clone(d.financialConsistency), warnings: [], codes: ["FORGED"], revision: 50, evidenceSha256: "forged", warnings2: "x" };
      return d;
    }), csrf);
    const db = await dbExtracted(r);
    const m = db.normal.financialConsistency;
    c.add("[변조] 표지(warnings []·codes FORGED·revision 50·evidence forged)를 바꿔 재저장 → 200 · 서버가 실제 경고 2건으로 재생성",
      res.status === 200 && db.normal.legacyNote === "표지 변조 시도" && m?.status === "ACKNOWLEDGED_CONFLICT"
      && m.revision === 1 && m.warnings.length === 2 && m.warnings.some((x) => x.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING")
      && m.warnings.some((x) => x.code === "TOTAL_INVESTMENT_EXCEEDS_FUNDING") && !m.codes.includes("FORGED")
      && m.generatedBy === "server_financial_consistency_guard", { status: res.status, error: String(res.json?.error ?? "").slice(0, 300), marker: m });
    c.add("[변조] 표지도 사본까지 동일 재생성 · 기존 확인 사유·근거 해시 보존 · 이력 2",
      db.backfill.financialConsistency?.warnings?.length === 2
      && m?.acknowledgedReason === REASON_ACK && m?.evidenceSha256 === sha256(JSON.stringify([...m.warningIdentities].sort()))
      && (await historyRows(r)).length === 2, { normalMarker: m, backfillMarker: db.backfill.financialConsistency });
  }
  return c.finish();
}

/* ── FC-16: 이력 복원 요청과 확인 저장의 상호작용 ── */
async function fc16(csrf) {
  const c = newCase("FC-16", "EXT-R6-11", "이력 복원과 확인 저장 — 현재 저장본 대비 새 모순 유입 판정 · 무확인 복원 400 · 확인 복원 200·표지 개정·이력 봉투 RESTORE");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "복원 상호작용", recipientDetails: [{ name: "복원투자조합", allocationRowKey: "ROW-FC16A", investmentAmount: 1_000_000_000, investmentRatio: 50 }] };
  const { id } = await seedPair(r, reportV, { ...clone(reportV), siblingOnlyField: "keep" });
  let historyId;
  {
    const { display, version } = await readReportState(id);
    const c1 = await postReport(id, newClientBody(display, version, (d) => {
      d.recipientDetails = [{ ...d.recipientDetails[0], investmentAmount: 3_000_000_000, investmentRatio: 100 }];
      return d;
    }, "FC-16 최초 모순 확인 저장", { acknowledgeFinancialConflict: true }), csrf);
    const db1 = await dbExtracted(r);
    historyId = (await historyRows(r))[0]?.id;
    c.add("1차 정정(30억 · ack=true) → 200 · 표지 revision 1 · 이력 ID 확보",
      c1.status === 200 && db1.normal.financialConsistency?.revision === 1 && typeof historyId === "number"
      && recips(db1.normal)[0]?.investmentAmount === 3_000_000_000, { status: c1.status, error: String(c1.json?.error ?? "").slice(0, 300), marker: db1.normal.financialConsistency });
    if (c1.status !== 200 || typeof historyId !== "number") return c.finish();
  }
  {
    const { display, version } = await readReportState(id);
    const c2 = await postReport(id, newClientBody(display, version, (d) => {
      d.recipientDetails = [{ ...d.recipientDetails[0], investmentAmount: 1_000_000_000, investmentRatio: 50 }];
      return d;
    }, "FC-16 모순 해소 저장"), csrf);
    const db2 = await dbExtracted(r);
    c.add("2차 정정(10억 · 모순 해소) → 200 · 표지 제거 · 이력 2",
      c2.status === 200 && recips(db2.normal)[0]?.investmentAmount === 1_000_000_000 && !has(db2.normal, "financialConsistency")
      && (await historyRows(r)).length === 2, { status: c2.status, error: String(c2.json?.error ?? "").slice(0, 300) });
    if (c2.status !== 200) return c.finish();
  }
  // ⑴ 무확인 복원 — 현재 저장본은 정상인데 스냅샷은 모순 → 새 모순 유입 → 400
  {
    const state = await readReportState(id);
    const res = await postReport(id, reportRestoreBody(state, historyId, "FC-16 무확인 복원 시도"), csrf);
    const db = await dbExtracted(r);
    c.add("3차: 모순 스냅샷 복원(ack 없음) → 400 FINANCIAL_CONSISTENCY_CONFLICT",
      res.status === 400 && res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT",
      { status: res.status, code: res.json?.code, error: String(res.json?.error ?? "").slice(0, 300) });
    const { warnings } = conflictWarnings(res, "정정 extracted");
    c.add("복원 거부 근거: INDIVIDUAL·TOTAL classification CONFLICT(30억 > 20억) · 무변경(10억·표지 0·이력 2)",
      warnings.some((x) => x.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING" && x.classification === "CONFLICT" && x.investmentAmount === 3_000_000_000)
      && warnings.some((x) => x.code === "TOTAL_INVESTMENT_EXCEEDS_FUNDING" && x.classification === "CONFLICT")
      && recips(db.normal)[0]?.investmentAmount === 1_000_000_000 && !has(db.normal, "financialConsistency") && (await historyRows(r)).length === 2,
      { warnings, normal: db.normal });
  }
  // ⑵ 확인 복원 — 200 · 서버가 새 표지 생성 · 이력 봉투 RESTORE
  {
    const state = await readReportState(id);
    const res = await postReport(id, reportRestoreBody(state, historyId, "FC-16 복원 모순 명시 확인", { acknowledgeFinancialConflict: true }), csrf);
    const db = await dbExtracted(r);
    const m = db.normal.financialConsistency;
    c.add("4차: 모순 스냅샷 복원(ack=true) → 200 · 30억 복원 · 서버 표지 revision 2 · 사유 'FC-16 복원 모순 명시 확인' 연결",
      res.status === 200 && recips(db.normal)[0]?.investmentAmount === 3_000_000_000
      && m?.status === "ACKNOWLEDGED_CONFLICT" && m.generatedBy === "server_financial_consistency_guard" && m.revision === 2
      && m.acknowledgedReason === "FC-16 복원 모순 명시 확인"
      && m.warnings.some((x) => x.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING" && x.classification === "CONFLICT")
      && m.warnings.some((x) => x.code === "TOTAL_INVESTMENT_EXCEEDS_FUNDING" && x.classification === "CONFLICT")
      && m.evidenceSha256 === sha256(JSON.stringify([...m.warningIdentities].sort())),
      { status: res.status, error: String(res.json?.error ?? "").slice(0, 300), marker: m });
    const hist = await historyRows(r);
    const last = hist[hist.length - 1];
    c.add("복원 이력 3번째: 봉투 operation RESTORE · restoreOfCorrectionId 원복 대상 · afterStored에 서버 표지 보존 · 사본도 복원",
      hist.length === 3 && last.correctedExtracted?.operation === "RESTORE" && last.correctedExtracted?.restoreOfCorrectionId === historyId
      && last.correctedExtracted?.afterStored?.financialConsistency?.status === "ACKNOWLEDGED_CONFLICT"
      && last.reason === "FC-16 복원 모순 명시 확인"
      && recips(db.backfill)[0]?.investmentAmount === 3_000_000_000 && db.backfill.financialConsistency?.status === "ACKNOWLEDGED_CONFLICT",
      { history: last, backfillMarker: db.backfill.financialConsistency, backfillRows: recips(db.backfill) });
  }
  return c.finish();
}

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r7b-csrf', $2)",
    [HASH, new Date("2199-01-01T00:00:00.000Z")]);
  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
  const startedAt = new Date().toISOString();
  try {
    const s = await httpCall({ method: "GET", path: "/api/admin/auth/session", csrf: false });
    const csrfToken = s.json?.csrfToken;
    if (s.status !== 200 || typeof csrfToken !== "string") throw new Error(`session bootstrap failed: ${s.status}`);
    const fns = [fc01, fc02, fc03, fc04, fc05, fc06, fc07, fc08, fc09, fc10, fc11, fc12, fc13, fc14, fc15, fc16];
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
      phase: process.env.R7B_FC_PHASE || "unknown", tree: TREE, startedAt, finishedAt: new Date().toISOString(),
      total: cases.length,
      pass: cases.filter((c) => c.pass).length,
      fail: cases.filter((c) => !c.pass).length,
      checks: cases.reduce((n, c) => n + c.checks.length, 0),
      checksPass: cases.reduce((n, c) => n + c.checks.filter((x) => x.pass).length, 0),
      failedCases: cases.filter((c) => !c.pass).map((c) => c.caseId),
      passedCases: cases.filter((c) => c.pass).map((c) => c.caseId),
    };
    writeFileSync(`${OUT_DIR}/r7b-fc-verify.json`, JSON.stringify({ summary, cases }, null, 2) + "\n");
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
  try { writeFileSync(`${OUT_DIR}/r7b-fc-verify.json`, JSON.stringify({ error: String(error && error.stack || error), cases }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
});
