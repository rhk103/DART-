// D-03 P2-R6-B — EXT-R5-08 (저장 원본 비배열 손상 형상 구분) · EXT-R5-09 (관리자 정정 후 금융 정합성) verification.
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

const TOKEN = "r4b-session-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "알투비 사 검증 법인";
const STOCK = "654322";
const REPORT_DATE = "2099-12-29";
const REASON = "R6-B 검증용 정정 사유 — 원문 대조 확인";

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
  return `20991229${String(receiptSeq).padStart(7, "0")}`;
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

/** 렌더러(텔레그램 메시지) 실측 — 저장본 렌더 결과 문자열. */
async function renderTelegram(receiptNo) {
  try {
    const svc = await import(`file://${TREE}/artifacts/api-server/dist/dart-bot/service.mjs`);
    const rowDb = (await q("SELECT * FROM dart_disclosures WHERE receipt_no = $1", [receiptNo])).rows[0];
    const extracted = JSON.parse((await q("SELECT extracted::text AS t FROM dart_disclosures WHERE receipt_no = $1", [receiptNo])).rows[0].t);
    return svc.renderDisclosure({
      receiptNo: rowDb.receipt_no,
      corpCode: rowDb.corp_code ?? null,
      receiptDate: null,
      receiptTime: null,
      reportDate: REPORT_DATE,
      disclosureDate: null,
      title: rowDb.title,
      corpName: rowDb.corp_name,
      stockCode: rowDb.stock_code,
      filerName: rowDb.corp_name,
      reportUrl: rowDb.dart_url,
      dartUrl: rowDb.dart_url,
      category: rowDb.category,
      detailType: null,
      extracted,
      summary: "summary",
      impactLevel: "normal",
      impactReasons: [],
      marketCap: null,
    });
  } catch (error) {
    return `RENDER_ERROR:${String(error && error.stack || error)}`;
  }
}

/* ── EXT-R5-09: BLOCKER 재현 fixture ───────────────────────────────────────────
 * r5b-admin-identity-browser.json 시나리오 ③ 과 동일:
 *   정본 = { fundingAmount 2,000,000,000, legacyNote } (대상자 없음)
 *   사본 = 정본 + recipientDetails [{ name:"테스트 인수인", investmentAmount 2e9, investmentRatio 100, identityEvidence }]
 *   초안 = recipientDetails [{ name:"테스트 인수인", allocationRowKey:"ROW-NEW-1", investmentAmount 3e9, investmentRatio 100 }]
 */
const R5B09_NORMAL = () => ({ fundingAmount: 2_000_000_000, legacyNote: "보고서에 대상자 없음" });
const R5B09_COPY = () => ({
  fundingAmount: 2_000_000_000,
  legacyNote: "보고서에 대상자 없음",
  historicalOnlyField: "보강 메타데이터 보존",
  recipientDetails: [{ name: "테스트 인수인", investmentAmount: 2_000_000_000, investmentRatio: 100, identityEvidence: { source: "원문 관계 확인" } }],
});
const R5B09_DRAFT_ROW = () => ({ name: "테스트 인수인", allocationRowKey: "ROW-NEW-1", investmentAmount: 3_000_000_000, investmentRatio: 100 });

/* ── R6B-01: EXT-R5-09 BLOCKER fixture — 개별·합산 초과 모순은 400 FINANCIAL_CONSISTENCY_CONFLICT ── */
async function r6b01(csrf) {
  const c = newCase("R6B-01", "EXT-R5-09", "BLOCKER fixture(조달 20억·신규 투자 30억·ratio 100·사본 동명 2행) — 기본 400 FINANCIAL_CONSISTENCY_CONFLICT, 금액·비율 임의 수정 0, 무변경 롤백");
  const r = nextReceipt();
  const reportV = R5B09_NORMAL();
  const copyV = R5B09_COPY();
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => { d.recipientDetails = [R5B09_DRAFT_ROW()]; return d; }), csrf);
  c.add("POST 400", res.status === 400, { status: res.status, error: res.json?.error });
  c.add("응답 code=FINANCIAL_CONSISTENCY_CONFLICT", res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT", res.json?.code);
  const err = String(res.json?.error ?? "");
  c.add("오류 문구: 코드·개별 초과(3,000,000,000 > 2,000,000,000 · 150.0%)·합산 초과 안내",
    err.includes("FINANCIAL_CONSISTENCY_CONFLICT") && err.includes("3,000,000,000") && err.includes("2,000,000,000") && err.includes("150.0%") && err.includes("합산"), err);
  c.add("오류 문구: 해결 안내(금액 수정 또는 acknowledgeFinancialConflict: true)",
    err.includes("acknowledgeFinancialConflict") && err.includes("금액·비율을 자동으로 깎거나 100%로 자르지 않았습니다"), err.slice(0, 400));
  c.add("오류 문구에 정본·사본 양쪽 라벨([정정 extracted] · [세력지도 사본(...)])",
    err.includes("[정정 extracted]") && err.includes("세력지도 사본(dart_power_map_disclosures)"), err.slice(0, 600));
  const conflicts = Array.isArray(res.json?.financialConsistencyConflicts) ? res.json.financialConsistencyConflicts : [];
  const normalConflict = conflicts.find((x) => x.label === "정정 extracted");
  const copyConflict = conflicts.find((x) => String(x.label).includes("세력지도 사본"));
  c.add("financialConsistencyConflicts: 정본 INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING + warnings 필드(derived 150 · declared 100)",
    Boolean(normalConflict) && normalConflict.warnings.some((w) => w.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING" && w.derivedRatioPercent === 150 && w.declaredRatioPercent === 100 && w.investmentAmount === 3_000_000_000 && w.fundingAmount === 2_000_000_000),
    normalConflict);
  c.add("financialConsistencyConflicts: 사본 INDIVIDUAL + TOTAL(합산 5,000,000,000 · 250.0%)",
    Boolean(copyConflict)
    && copyConflict.warnings.some((w) => w.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING")
    && copyConflict.warnings.some((w) => w.code === "TOTAL_INVESTMENT_EXCEEDS_FUNDING" && w.totalInvestmentAmount === 5_000_000_000 && w.derivedRatioPercent === 250),
    copyConflict);
  const db = await dbExtracted(r);
  c.add("무변경 롤백: 정본·사본 원본 그대로(금액·비율 깎기 0)·이력 0건",
    sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0,
    { normal: db.normal, backfill: db.backfill, hist: (await historyRows(r)).length });
  c.add("정본·사본 어디에도 150 이하로 깎인 금액·100으로 잘린 비율 없음(3e9/100 그대로 보존)",
    !has(db.normal, "recipientDetails") && recips(db.backfill).length === 1 && recips(db.backfill)[0].investmentAmount === 2_000_000_000 && recips(db.backfill)[0].investmentRatio === 100,
    recips(db.backfill));
  return c.finish();
}

/* ── R6B-02: 3개 HTTP 진입점(reports·pm disclosure·pm backfill) 동등 거부 ──────── */
async function r6b02(csrf) {
  const c = newCase("R6B-02", "EXT-R5-09", "3개 HTTP 진입점(reports·power-map disclosure·backfill) — 동일 금융 모순 400 FINANCIAL_CONSISTENCY_CONFLICT 동등 거부·무변경");
  for (const channel of ["reports", "disclosure", "backfill"]) {
    const r = nextReceipt();
    const sourceLacksRow = channel !== "backfill";
    const reportV = sourceLacksRow ? R5B09_NORMAL() : { ...R5B09_NORMAL(), recipientDetails: R5B09_COPY().recipientDetails, historicalOnlyField: "보강 메타데이터 보존" };
    const copyV = sourceLacksRow ? R5B09_COPY() : R5B09_NORMAL();
    const { id } = await seedPair(r, reportV, copyV);
    let baseline; let version;
    if (channel === "reports") {
      const st = await readReportState(id);
      baseline = st.display; version = st.version;
    } else {
      const src = await getPmSource(r, channel);
      if (src.status !== 200) throw new Error(`power-map source GET failed: ${channel} ${src.status}`);
      baseline = src.json.extracted; version = src.json.extracted;
    }
    const body = { previousExtracted: clone(baseline), previousVersion: clone(version), extracted: { ...clone(baseline), recipientDetails: [R5B09_DRAFT_ROW()] }, reason: REASON };
    const res = channel === "reports" ? await postReport(id, body, csrf) : await postPm(r, channel, body, csrf);
    const db = await dbExtracted(r);
    c.add(`[${channel}] 400 FINANCIAL_CONSISTENCY_CONFLICT · 무변경·이력 0`,
      res.status === 400 && res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT"
      && String(res.json?.error ?? "").includes("FINANCIAL_CONSISTENCY_CONFLICT")
      && sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0,
      { status: res.status, code: res.json?.code, error: String(res.json?.error ?? "").slice(0, 200) });
  }
  return c.finish();
}

/* ── R6B-03: 정합 숫자 저장 → 200 · 저장값·파생비율·메시지 50.0% 일치 ──────────── */
async function r6b03(csrf) {
  const c = newCase("R6B-03", "EXT-R5-09", "정합 숫자(조달 20억 · 기존 10억 50% + 신규 10억 50%) → 200 · 저장값·파생비율·메시지 50.0% 일치");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "대상자 없음" };
  const copyV = { fundingAmount: 2_000_000_000, legacyNote: "대상자 없음", siblingOnlyField: "keep", recipientDetails: [{ allocationRowKey: "ROW-EXIST-1", name: "기존투자조합", investmentAmount: 1_000_000_000, investmentRatio: 50, identityEvidence: { source: "기존 근거" } }] };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => {
    d.recipientDetails = [{ name: "신규투자조합", allocationRowKey: "ROW-OK-1", investmentAmount: 1_000_000_000, investmentRatio: 50 }];
    return d;
  }), csrf);
  c.add("POST 200(정합 숫자·모순 0)", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  const nr = recips(db.normal); const sr = recips(db.backfill);
  c.add("정본: 신규투자조합 ROW-OK-1 1,000,000,000 · investmentRatio 50 그대로 저장",
    nr.length === 1 && nr[0].allocationRowKey === "ROW-OK-1" && nr[0].investmentAmount === 1_000_000_000 && nr[0].investmentRatio === 50, nr);
  c.add("사본: 기존(ROW-EXIST-1 10억 50%) + 신규(ROW-OK-1 10억 50%) 2명 · 합산 20억 = 조달액 · 근거 보존",
    sr.length === 2 && sr.some((x) => x.allocationRowKey === "ROW-EXIST-1" && x.investmentAmount === 1_000_000_000 && x.identityEvidence?.source === "기존 근거")
    && sr.some((x) => x.allocationRowKey === "ROW-OK-1" && x.investmentAmount === 1_000_000_000) && db.backfill.siblingOnlyField === "keep", sr);
  c.add("정본·사본에 financialConsistency 메타 없음(모순 0)", !has(db.normal, "financialConsistency") && !has(db.backfill, "financialConsistency"));
  const html = String(res.json?.messageHtml ?? "");
  c.add("메시지: 조달 규모 20.0억 원·투자 10.0억 원·전체 조달규모의 50.0% 일치(저장 비율 50과 파생 비율 50.0% 일치)",
    html.includes("20.0억") && html.includes("투자 10.0억 원") && html.includes("전체 조달규모의 50.0%"), html.slice(0, 700));
  const rendered = await renderTelegram(r);
  c.add("렌더러 실측: 저장본 렌더에도 50.0% (저장 비율·파생 비율·메시지 3자 일치)",
    typeof rendered === "string" && rendered.includes("전체 조달규모의 50.0%") && rendered.includes("10.0억"), String(rendered).slice(0, 500));
  return c.finish();
}

/* ── R6B-04: acknowledgeFinancialConflict: true → 200 + 원본 금액·비율 무수정 + 충돌 근거 보존 ── */
async function r6b04(csrf) {
  const c = newCase("R6B-04", "EXT-R5-09", "acknowledgeFinancialConflict: true — 모순 저장 허용·금액/비율 원본 유지(깎기·절단 0)·정본·사본에 충돌 근거 메타 보존");
  const r = nextReceipt();
  const reportV = R5B09_NORMAL();
  const copyV = R5B09_COPY();
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => { d.recipientDetails = [R5B09_DRAFT_ROW()]; return d; }, REASON, { acknowledgeFinancialConflict: true }), csrf);
  c.add("POST 200(명시 확인)", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  const nr = recips(db.normal); const sr = recips(db.backfill);
  c.add("정본: 신규 ROW-NEW-1 3,000,000,000(원본 그대로·깎기 0)·investmentRatio 100(절단 0)",
    nr.length === 1 && nr[0].allocationRowKey === "ROW-NEW-1" && nr[0].investmentAmount === 3_000_000_000 && nr[0].investmentRatio === 100, nr);
  c.add("사본: 동명 2행 유지(기존 20억 100% + 신규 30억 100% = 합산 50억) · 기존 행 근거·historicalOnlyField 보존",
    sr.length === 2 && sr.some((x) => x.allocationRowKey === undefined && x.investmentAmount === 2_000_000_000 && x.identityEvidence?.source === "원문 관계 확인")
    && sr.some((x) => x.allocationRowKey === "ROW-NEW-1" && x.investmentAmount === 3_000_000_000) && db.backfill.historicalOnlyField === "보강 메타데이터 보존", sr);
  const nm = db.normal.financialConsistency;
  c.add("정본 financialConsistency: status ACKNOWLEDGED_CONFLICT · basis · codes(INDIVIDUAL·TOTAL) · warnings(150.0%·3e9·2e9·declared 100)",
    Boolean(nm) && nm.status === "ACKNOWLEDGED_CONFLICT" && nm.basis === "admin_correction_acknowledgement"
    && Array.isArray(nm.codes) && nm.codes.includes("INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING") && nm.codes.includes("TOTAL_INVESTMENT_EXCEEDS_FUNDING")
    && Array.isArray(nm.warnings) && nm.warnings.some((w) => w.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING" && w.derivedRatioPercent === 150 && w.declaredRatioPercent === 100 && w.investmentAmount === 3_000_000_000 && w.fundingAmount === 2_000_000_000), nm);
  const cm = db.backfill.financialConsistency;
  c.add("사본 financialConsistency: status ACKNOWLEDGED_CONFLICT · TOTAL 합산 5,000,000,000·250.0% 근거",
    Boolean(cm) && cm.status === "ACKNOWLEDGED_CONFLICT"
    && cm.warnings.some((w) => w.code === "TOTAL_INVESTMENT_EXCEEDS_FUNDING" && w.totalInvestmentAmount === 5_000_000_000 && w.derivedRatioPercent === 250), cm);
  c.add("이력 1건", (await historyRows(r)).length === 1, (await historyRows(r)).length);
  const html = String(res.json?.messageHtml ?? "");
  c.add("메시지도 금액 그대로(투자 30.0억 원 · 150.0% — 조용히 100%로 자르지 않음)",
    html.includes("투자 30.0억 원") && html.includes("150.0%") && html.includes("20.0억"), html.slice(0, 600));
  return c.finish();
}

/* ── R6B-05: 확인된 모순 해소 시 financialConsistency 표지 제거 ──────────────── */
async function r6b05(csrf) {
  const c = newCase("R6B-05", "EXT-R5-09", "확인 저장된 모순을 해소하는 정정(조달 20억→50억) → 200 · 합산 50억=조달액 · 이전 ACKNOWLEDGED_CONFLICT 표지 제거");
  const r = nextReceipt();
  const reportV = {
    fundingAmount: 2_000_000_000,
    legacyNote: "확인 상태",
    financialConsistency: { status: "ACKNOWLEDGED_CONFLICT", basis: "admin_correction_acknowledgement", codes: ["INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING"], warnings: [] },
    recipientDetails: [{ name: "테스트 인수인", allocationRowKey: "ROW-NEW-1", investmentAmount: 3_000_000_000, investmentRatio: 100 }],
  };
  const copyV = {
    fundingAmount: 2_000_000_000,
    legacyNote: "확인 상태",
    financialConsistency: { status: "ACKNOWLEDGED_CONFLICT", basis: "admin_correction_acknowledgement", codes: ["TOTAL_INVESTMENT_EXCEEDS_FUNDING"], warnings: [] },
    recipientDetails: [
      { name: "테스트 인수인", allocationRowKey: "ROW-NEW-1", investmentAmount: 3_000_000_000, investmentRatio: 100 },
      { name: "테스트 인수인", investmentAmount: 2_000_000_000, investmentRatio: 100, identityEvidence: { source: "원문 관계 확인" } },
    ],
  };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => { d.fundingAmount = 5_000_000_000; return d; }), csrf);
  c.add("POST 200(조달 20억→50억 · 모순 해소 · ack 없이 통과)", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("정본: fundingAmount 5,000,000,000 · investmentAmount 3,000,000,000 유지 · financialConsistency 표지 제거",
    db.normal.fundingAmount === 5_000_000_000 && recips(db.normal)[0]?.investmentAmount === 3_000_000_000 && !has(db.normal, "financialConsistency"), { funding: db.normal.fundingAmount, keys: Object.keys(db.normal) });
  c.add("사본: 합산 5,000,000,000 = 조달액 · 표지 제거",
    db.backfill.fundingAmount === 5_000_000_000 && recips(db.backfill).length === 2 && !has(db.backfill, "financialConsistency"), { funding: db.backfill.fundingAmount, keys: Object.keys(db.backfill) });
  return c.finish();
}

/* ── R6B-06: 명시 investmentRatio > 100(금액 없음) → 400 DECLARED… / ack → 200 ── */
async function r6b06(csrf) {
  const c = newCase("R6B-06", "EXT-R5-09", "명시 investmentRatio 150(금액 없음) → 400 DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE · ack 시 200 + 근거 보존");
  {
    const r = nextReceipt();
    const reportV = { fundingAmount: 2_000_000_000, legacyNote: "비율만" };
    const copyV = { ...clone(reportV), siblingOnlyField: "keep" };
    const { id } = await seedPair(r, reportV, copyV);
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => {
      d.recipientDetails = [{ name: "비율초과투자조합", investmentAmount: null, investmentRatio: 150 }];
      return d;
    }), csrf);
    c.add("[거부] 400 FINANCIAL_CONSISTENCY_CONFLICT", res.status === 400 && res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT", { status: res.status, code: res.json?.code, error: String(res.json?.error ?? "").slice(0, 300) });
    const conflicts = Array.isArray(res.json?.financialConsistencyConflicts) ? res.json.financialConsistencyConflicts : [];
    c.add("[거부] 코드 DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE · declaredRatioPercent 150",
      conflicts.some((x) => x.warnings.some((w) => w.code === "DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE" && w.declaredRatioPercent === 150)), conflicts);
    const db = await dbExtracted(r);
    c.add("[거부] 정본·사본 무변경·이력 0", sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0);
  }
  {
    const r = nextReceipt();
    const reportV = { fundingAmount: 2_000_000_000, legacyNote: "비율만" };
    const copyV = { ...clone(reportV), siblingOnlyField: "keep" };
    const { id } = await seedPair(r, reportV, copyV);
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => {
      d.recipientDetails = [{ name: "비율초과투자조합", investmentAmount: null, investmentRatio: 150 }];
      return d;
    }, REASON, { acknowledgeFinancialConflict: true }), csrf);
    const db = await dbExtracted(r);
    c.add("[ack] 200 · investmentRatio 150 그대로(절단 0) · 정본·사본 표지 보존",
      res.status === 200 && recips(db.normal)[0]?.investmentRatio === 150 && db.normal.financialConsistency?.status === "ACKNOWLEDGED_CONFLICT"
      && db.backfill.financialConsistency?.status === "ACKNOWLEDGED_CONFLICT",
      { status: res.status, error: res.json?.error, normal: db.normal });
  }
  return c.finish();
}

/* ── R6B-07: 합산 초과(개별 ≤ 조달) → TOTAL만 ───────────────────────────────── */
async function r6b07(csrf) {
  const c = newCase("R6B-07", "EXT-R5-09", "합산 투자액 > 조달액(개별은 모두 ≤ 조달) → 400 TOTAL_INVESTMENT_EXCEEDS_FUNDING만, 개별 초과 경고 0");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, recipientDetails: [{ name: "가투자조합", allocationRowKey: "ROW-A", investmentAmount: 1_000_000_000, investmentRatio: 50 }] };
  const copyV = { ...clone(reportV), siblingOnlyField: "keep" };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => {
    d.recipientDetails = [
      { name: "가투자조합", allocationRowKey: "ROW-A", investmentAmount: 1_200_000_000, investmentRatio: 60 },
      { name: "나투자조합", allocationRowKey: "ROW-B", investmentAmount: 1_000_000_000, investmentRatio: 50 },
    ];
    return d;
  }), csrf);
  c.add("POST 400 FINANCIAL_CONSISTENCY_CONFLICT", res.status === 400 && res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT", { status: res.status, error: String(res.json?.error ?? "").slice(0, 400) });
  const conflicts = Array.isArray(res.json?.financialConsistencyConflicts) ? res.json.financialConsistencyConflicts : [];
  c.add("정본 충돌: TOTAL(2,200,000,000 · 110.0%)만 · INDIVIDUAL 경고 0",
    conflicts.some((x) => x.label === "정정 extracted" && x.warnings.length === 1
      && x.warnings[0].code === "TOTAL_INVESTMENT_EXCEEDS_FUNDING" && x.warnings[0].totalInvestmentAmount === 2_200_000_000 && x.warnings[0].derivedRatioPercent === 110),
    conflicts);
  const db = await dbExtracted(r);
  c.add("무변경 롤백·이력 0", sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0);
  return c.finish();
}

/* ── R6B-08: 사본 병합 후에만 생기는 합산 초과(정본은 정합) ───────────────────── */
async function r6b08(csrf) {
  const c = newCase("R6B-08", "EXT-R5-09", "정본은 정합(1.5e9 ≤ 2e9)이지만 사본 병합(숨김 행 ROW-H 보존) 후 합산 2.5e9 > 2e9 → 400 사본 라벨 TOTAL 단독");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, recipientDetails: [{ name: "가투자조합", investmentAmount: 1_000_000_000, investmentRatio: 50 }] };
  const copyV = {
    fundingAmount: 2_000_000_000,
    siblingOnlyField: "keep",
    recipientDetails: [
      { allocationRowKey: "ROW-A", name: "가투자조합", investmentAmount: 1_000_000_000, investmentRatio: 50, identityEvidence: { source: "A근거" } },
      { allocationRowKey: "ROW-H", name: "숨김투자조합", investmentAmount: 1_000_000_000, investmentRatio: 50, identityEvidence: { source: "H근거" } },
    ],
  };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => {
    d.recipientDetails = [
      { name: "가투자조합", investmentAmount: 1_000_000_000, investmentRatio: 50 },
      { name: "나투자조합", allocationRowKey: "ROW-B", investmentAmount: 500_000_000, investmentRatio: 25 },
    ];
    return d;
  }), csrf);
  c.add("POST 400 FINANCIAL_CONSISTENCY_CONFLICT", res.status === 400 && res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT", { status: res.status, error: String(res.json?.error ?? "").slice(0, 400) });
  const conflicts = Array.isArray(res.json?.financialConsistencyConflicts) ? res.json.financialConsistencyConflicts : [];
  const copyConflict = conflicts.find((x) => String(x.label).includes("세력지도 사본"));
  c.add("정본 충돌 0 · 사본 라벨에 TOTAL(2,500,000,000 · 125.0%)만",
    conflicts.length === 1 && Boolean(copyConflict) && copyConflict.warnings.length === 1
    && copyConflict.warnings[0].code === "TOTAL_INVESTMENT_EXCEEDS_FUNDING" && copyConflict.warnings[0].totalInvestmentAmount === 2_500_000_000 && copyConflict.warnings[0].derivedRatioPercent === 125,
    conflicts);
  const db = await dbExtracted(r);
  c.add("무변경 롤백(정본·사본 원본 그대로)·이력 0", sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0);
  return c.finish();
}

/* ── R6B-09: 기존 계약 유지 — 조달금만 변경(투자액 ≤ 조달) → 200 · 저장 ratio 100 · 렌더 87.0% ── */
async function r6b09(csrf) {
  const c = newCase("R6B-09", "EXT-R5-09", "기존 계약(W-13) 유지: 조달금 2.0B→2.3B(투자 2.0B ≤ 조달) → 200 · 저장 investmentRatio 100 보존 · 렌더 파생 87.0% · 충돌 메타 0");
  const r = nextReceipt();
  const S0 = { fundingAmount: 2_000_000_000, legacyNote: "비율 계약", recipientDetails: [{ name: "비율투자조합", investmentAmount: 2_000_000_000, investmentRatio: 100 }] };
  const { id } = await seedPair(r, S0, { ...clone(S0), siblingOnlyField: "keep" });
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => ({ ...d, fundingAmount: 2_300_000_000 })), csrf);
  c.add("POST 200(투자액 ≤ 조달액 → 금융 모순 아님)", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  const row = recips(db.normal)[0];
  c.add("정본: funding 2,300,000,000 · investmentAmount 2,000,000,000 유지 · 저장 investmentRatio 100 보존(자동 재산출·삭제 금지)",
    db.normal.fundingAmount === 2_300_000_000 && row?.investmentAmount === 2_000_000_000 && row?.investmentRatio === 100, db.normal);
  c.add("정본·사본에 financialConsistency 메타 0",
    !has(db.normal, "financialConsistency") && !has(db.backfill, "financialConsistency"));
  const rendered = await renderTelegram(r);
  c.add("렌더러: 전체 조달규모(2.3B) 대비 파생 비율 87.0% 재계산 유지",
    typeof rendered === "string" && rendered.includes("전체 조달규모의 87.0%"), String(rendered).slice(0, 500));
  return c.finish();
}

/* ── R6B-10: 선재 모순은 이 정정이 새로 유입하지 않으면 기존 동작 유지(r3b 레거시 fixture) ── */
async function r6b10(csrf) {
  const c = newCase("R6B-10", "EXT-R5-09", "선재 모순(조달 7억·레거시 대상자 20억)을 건드리지 않는 비금액 정정 → 새로 유입 아님 · 200 · 금액·비율 무변경 · 메타 0");
  const r = nextReceipt();
  const S0 = { fundingAmount: 700_000_000, legacyNote: "선재 모순", recipientDetails: [{ name: "레거시투자조합", investmentAmount: 2_000_000_000, investmentRatio: 100, relationship: "계열회사" }] };
  const { id } = await seedPair(r, S0, { ...clone(S0), siblingOnlyField: "keep" });
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => ({ ...d, legacyNote: "비금액 정정" })), csrf);
  c.add("POST 200(선재 모순 새로 유입 0)", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("정본: 금액·비율 무변경·legacyNote 갱신·메타 0",
    db.normal.fundingAmount === 700_000_000 && recips(db.normal)[0]?.investmentAmount === 2_000_000_000 && recips(db.normal)[0]?.investmentRatio === 100 && db.normal.legacyNote === "비금액 정정" && !has(db.normal, "financialConsistency"), db.normal);
  c.add("사본: 동일 반영·siblingOnlyField 보존·메타 0", db.backfill.legacyNote === "비금액 정정" && db.backfill.siblingOnlyField === "keep" && !has(db.backfill, "financialConsistency"), db.backfill);
  return c.finish();
}

/* ── R6B-11: EXT-R5-08 사본 recipientDetails 손상 객체 → 400 STORED_ARRAY_SHAPE_CONFLICT(빈 배열 치환 0) ── */
async function r6b11(csrf) {
  const c = newCase("R6B-11", "EXT-R5-08", "사본 recipientDetails가 객체(손상 형상)인데 초안이 배열 공급 → 400 STORED_ARRAY_SHAPE_CONFLICT · 사본 손상 원본 보존·정본 무변경·이력 0");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "대상자 없음" };
  const copyV = { fundingAmount: 2_000_000_000, legacyNote: "대상자 없음", siblingOnlyField: "keep", recipientDetails: { name: "기존 투자자", investmentAmount: 2_000_000_000 } };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => {
    d.recipientDetails = [{ name: "신규투자자", allocationRowKey: "ROW-N-1", investmentAmount: 1_000_000_000, investmentRatio: 50 }];
    return d;
  }), csrf);
  c.add("POST 400", res.status === 400, { status: res.status, error: String(res.json?.error ?? "").slice(0, 400) });
  c.add("오류에 STORED_ARRAY_SHAPE_CONFLICT · 손상 형상(object) · 원본 보존 안내",
    String(res.json?.error ?? "").includes("STORED_ARRAY_SHAPE_CONFLICT") && String(res.json?.error ?? "").includes("object") && String(res.json?.error ?? "").includes("보존"), res.json?.error);
  const db = await dbExtracted(r);
  c.add("사본의 손상 객체가 빈 배열·초안으로 치환되지 않고 원본 그대로 보존", sameJson(db.backfill, copyV) && !Array.isArray(db.backfill.recipientDetails), db.backfill);
  c.add("정본 무변경·이력 0건", sameJson(db.normal, reportV) && (await historyRows(r)).length === 0);
  return c.finish();
}

/* ── R6B-12: EXT-R5-08 사본 recipientDetails 손상 문자열 → 400 ─────────────────── */
async function r6b12(csrf) {
  const c = newCase("R6B-12", "EXT-R5-08", "사본 recipientDetails가 문자열(손상 형상) → 400 STORED_ARRAY_SHAPE_CONFLICT · 사본 원본 보존");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "대상자 없음" };
  const copyV = { fundingAmount: 2_000_000_000, legacyNote: "대상자 없음", siblingOnlyField: "keep", recipientDetails: "corrupted-string" };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => {
    d.recipientDetails = [{ name: "신규투자자", allocationRowKey: "ROW-N-2", investmentAmount: 1_000_000_000, investmentRatio: 50 }];
    return d;
  }), csrf);
  c.add("POST 400 · STORED_ARRAY_SHAPE_CONFLICT · 손상 형상(string)",
    res.status === 400 && String(res.json?.error ?? "").includes("STORED_ARRAY_SHAPE_CONFLICT") && String(res.json?.error ?? "").includes("string"),
    { status: res.status, error: String(res.json?.error ?? "").slice(0, 400) });
  const db = await dbExtracted(r);
  c.add("사본 문자열 원본 그대로 보존·정본 무변경·이력 0",
    sameJson(db.backfill, copyV) && sameJson(db.normal, reportV) && (await historyRows(r)).length === 0, db.backfill);
  return c.finish();
}

/* ── R6B-13: EXT-R5-08 사본 amountCandidates 손상 객체 + 초안이 amountCandidates 공급 → 400 ── */
async function r6b13(csrf) {
  const c = newCase("R6B-13", "EXT-R5-08", "사본 amountCandidates가 객체(손상 형상)인데 초안이 amountCandidates 배열 공급 → 400 STORED_ARRAY_SHAPE_CONFLICT · 손상 사본 보존");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "후보 없음" };
  const copyV = { fundingAmount: 2_000_000_000, legacyNote: "후보 없음", siblingOnlyField: "keep", amountCandidates: { name: "손상 후보", candidateAmount: 1 } };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => { d.amountCandidates = []; return d; }), csrf);
  c.add("POST 400 · STORED_ARRAY_SHAPE_CONFLICT · 손상 형상(object)",
    res.status === 400 && String(res.json?.error ?? "").includes("STORED_ARRAY_SHAPE_CONFLICT") && String(res.json?.error ?? "").includes("object"),
    { status: res.status, error: String(res.json?.error ?? "").slice(0, 400) });
  const db = await dbExtracted(r);
  c.add("사본 손상 객체 그대로 보존·정본 무변경·이력 0",
    sameJson(db.backfill, copyV) && sameJson(db.normal, reportV) && (await historyRows(r)).length === 0, db.backfill);
  return c.finish();
}

/* ── R6B-14: EXT-R5-08 정본 recipientDetails 손상 객체 + 초안 배열 → 기존 계약대로 400 · 원본 보존 ── */
async function r6b14(csrf) {
  const c = newCase("R6B-14", "EXT-R5-08", "정본 recipientDetails가 객체(손상 형상) · 편집 기준선도 같은 형상 → 400(ARRAY_CONTRACT_VIOLATION, 빈 배열 치환 0) · 정본·사본 원본 보존");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "손상 정본", recipientDetails: { name: "기존 투자자", investmentAmount: 2_000_000_000 } };
  const copyV = { fundingAmount: 2_000_000_000, legacyNote: "손상 정본", recipientDetails: { name: "기존 투자자", investmentAmount: 2_000_000_000 } };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  c.add("사전: 표시 extracted·extractionVersion 모두 손상 객체 그대로(조용히 배열로 바뀌지 않음)",
    !Array.isArray(display.recipientDetails) && !Array.isArray(version.recipientDetails), { display: display.recipientDetails });
  const res = await postReport(id, newClientBody(display, version, (d) => {
    d.recipientDetails = [{ name: "신규투자자", allocationRowKey: "ROW-N-3", investmentAmount: 1_000_000_000, investmentRatio: 50 }];
    return d;
  }), csrf);
  c.add("POST 400 · ARRAY_CONTRACT_VIOLATION(편집 기준선 값이 객체 배열이 아님)",
    res.status === 400 && String(res.json?.error ?? "").includes("ARRAY_CONTRACT_VIOLATION"), { status: res.status, error: String(res.json?.error ?? "").slice(0, 400) });
  const db = await dbExtracted(r);
  c.add("정본·사본 손상 객체 원본 보존(빈 배열 치환·덮어쓰기 0)·이력 0",
    sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0, { normal: db.normal, backfill: db.backfill });
  return c.finish();
}

/* ── R6B-15: EXT-R5-08 키 없음 → 신규 배열 생성 허용(200) ───────────────────── */
async function r6b15(csrf) {
  const c = newCase("R6B-15", "EXT-R5-08", "저장 원본에 recipientDetails 키 없음(정본·사본) → 신규 배열 생성 허용(200)");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "키 없음" };
  const copyV = { fundingAmount: 2_000_000_000, legacyNote: "키 없음", siblingOnlyField: "keep" };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  c.add("사전: 정본·사본에 recipientDetails 키 없음", !has(version, "recipientDetails"));
  const res = await postReport(id, newClientBody(display, version, (d) => {
    d.recipientDetails = [{ name: "신규투자조합", allocationRowKey: "ROW-NEWKEY", investmentAmount: 1_000_000_000, investmentRatio: 50 }];
    return d;
  }), csrf);
  c.add("POST 200(키 없음 → 신규 배열 생성)", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("정본·사본 각 1명 ROW-NEWKEY 1,000,000,000 저장",
    recips(db.normal).length === 1 && recips(db.normal)[0].allocationRowKey === "ROW-NEWKEY" && recips(db.backfill).length === 1, { normal: recips(db.normal), backfill: recips(db.backfill) });
  return c.finish();
}

/* ── R6B-16: EXT-R5-08 빈 배열 → 정상 신규 추가(200) ──────────────────────────── */
async function r6b16(csrf) {
  const c = newCase("R6B-16", "EXT-R5-08", "저장 원본 recipientDetails 빈 배열(정본·사본) → 정상 신규 추가(200)");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "빈 배열", recipientDetails: [] };
  const copyV = { fundingAmount: 2_000_000_000, legacyNote: "빈 배열", siblingOnlyField: "keep", recipientDetails: [] };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => {
    d.recipientDetails = [{ name: "신규투자조합", allocationRowKey: "ROW-EMPTY", investmentAmount: 500_000_000, investmentRatio: 25 }];
    return d;
  }), csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("정본·사본 각 1명 ROW-EMPTY 500,000,000·비율 25",
    recips(db.normal).length === 1 && recips(db.normal)[0].investmentAmount === 500_000_000 && recips(db.backfill).length === 1 && db.backfill.siblingOnlyField === "keep",
    { normal: recips(db.normal), backfill: recips(db.backfill) });
  return c.finish();
}

/* ── R6B-17: EXT-R5-08 사본 명시적 null → 호환(배열 없음) 200 ─────────────────── */
async function r6b17(csrf) {
  const c = newCase("R6B-17", "EXT-R5-08", "사본 recipientDetails 명시적 null(값 없는 호환 형상) · 정본 기준선에 키 없음 → 초안 배열로 신규 생성 200");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "사본 null" };
  const copyV = { fundingAmount: 2_000_000_000, legacyNote: "사본 null", siblingOnlyField: "keep", recipientDetails: null };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => {
    d.recipientDetails = [{ name: "신규투자조합", allocationRowKey: "ROW-NULLCOPY", investmentAmount: 500_000_000, investmentRatio: 25 }];
    return d;
  }), csrf);
  c.add("POST 200(사본 null → 배열 없음 호환 · 신규 배열 생성)", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("정본·사본 각 1명 ROW-NULLCOPY · 사본 null이 배열로 대체(데이터 없는 호환 형상)",
    recips(db.normal).length === 1 && recips(db.backfill).length === 1 && recips(db.backfill)[0].allocationRowKey === "ROW-NULLCOPY", { normal: recips(db.normal), backfill: recips(db.backfill) });
  return c.finish();
}

/* ── R6B-18: EXT-R5-08 정본 명시적 null → 편집 기준선 null → 기존 ARRAY_CONTRACT_VIOLATION 400 ── */
async function r6b18(csrf) {
  const c = newCase("R6B-18", "EXT-R5-08", "정본 recipientDetails 명시적 null · 편집 기준선에도 null → 400 ARRAY_CONTRACT_VIOLATION(원본 null 보존)");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "정본 null", recipientDetails: null };
  const copyV = { fundingAmount: 2_000_000_000, legacyNote: "정본 null", recipientDetails: null };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  c.add("사전: 표시·원본 모두 recipientDetails null 그대로", display.recipientDetails === null && version.recipientDetails === null);
  const res = await postReport(id, newClientBody(display, version, (d) => {
    d.recipientDetails = [{ name: "신규투자조합", allocationRowKey: "ROW-NULLNORM", investmentAmount: 500_000_000, investmentRatio: 25 }];
    return d;
  }), csrf);
  c.add("POST 400 · ARRAY_CONTRACT_VIOLATION(편집 기준선 값이 객체 배열이 아님)",
    res.status === 400 && String(res.json?.error ?? "").includes("ARRAY_CONTRACT_VIOLATION"), { status: res.status, error: String(res.json?.error ?? "").slice(0, 300) });
  const db = await dbExtracted(r);
  c.add("정본·사본 null 원본 보존·이력 0", sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0);
  return c.finish();
}

/* ── R6B-19: EXT-R5-08 건드리지 않은 손상 저장본은 그대로 보존(200) ──────────── */
async function r6b19(csrf) {
  const c = newCase("R6B-19", "EXT-R5-08", "정본 recipientDetails 손상 문자열을 건드리지 않는 비금액 정정 → 200 · 손상 원본 빈 배열 치환 0 그대로 보존");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "손상 정본", recipientDetails: "damaged-array-string" };
  const copyV = { fundingAmount: 2_000_000_000, legacyNote: "손상 정본", recipientDetails: "damaged-array-string", siblingOnlyField: "keep" };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => ({ ...d, legacyNote: "비금액 정정" })), csrf);
  c.add("POST 200(손상 필드를 건드리지 않음)", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("정본·사본 손상 문자열 그대로 보존(빈 배열 치환 0)·legacyNote 갱신",
    db.normal.recipientDetails === "damaged-array-string" && db.backfill.recipientDetails === "damaged-array-string" && db.normal.legacyNote === "비금액 정정" && db.backfill.siblingOnlyField === "keep",
    { normal: db.normal, backfill: db.backfill });
  return c.finish();
}

/* ── R6B-20: EXT-R5-08 사본의 일반 배열 키(conversionPriceHistory) 손상 문자열 + 초안 배열 → 400 ── */
async function r6b20(csrf) {
  const c = newCase("R6B-20", "EXT-R5-08", "사본 conversionPriceHistory가 문자열(손상 형상)인데 초안이 배열 공급 → 400 STORED_ARRAY_SHAPE_CONFLICT · 사본 손상 원본 보존");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "전환가 이력 없음" };
  const copyV = { fundingAmount: 2_000_000_000, legacyNote: "전환가 이력 없음", siblingOnlyField: "keep", conversionPriceHistory: "corrupted-history" };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const res = await postReport(id, newClientBody(display, version, (d) => { d.conversionPriceHistory = [1000, 900]; return d; }), csrf);
  c.add("POST 400 · STORED_ARRAY_SHAPE_CONFLICT · 손상 형상(string)",
    res.status === 400 && String(res.json?.error ?? "").includes("STORED_ARRAY_SHAPE_CONFLICT") && String(res.json?.error ?? "").includes("string"),
    { status: res.status, error: String(res.json?.error ?? "").slice(0, 400) });
  const db = await dbExtracted(r);
  c.add("사본 손상 문자열 원본 그대로 보존·정본 무변경·이력 0",
    sameJson(db.backfill, copyV) && sameJson(db.normal, reportV) && (await historyRows(r)).length === 0, db.backfill);
  return c.finish();
}

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r4b-csrf', $2)",
    [HASH, new Date("2199-01-01T00:00:00.000Z")]);
  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
  const startedAt = new Date().toISOString();
  try {
    const s = await httpCall({ method: "GET", path: "/api/admin/auth/session", csrf: false });
    const csrfToken = s.json?.csrfToken;
    if (s.status !== 200 || typeof csrfToken !== "string") throw new Error(`session bootstrap failed: ${s.status}`);
    const fns = [r6b01, r6b02, r6b03, r6b04, r6b05, r6b06, r6b07, r6b08, r6b09, r6b10,
      r6b11, r6b12, r6b13, r6b14, r6b15, r6b16, r6b17, r6b18, r6b19, r6b20];
    for (const fn of fns) {
      try {
        await fn(csrfToken);
      } catch (error) {
        const c = cases[cases.length - 1];
        c.add("case execution", false, String(error && error.stack || error).slice(0, 800));
        c.pass = false;
      }
      const c = cases[cases.length - 1];
      console.log(`${c.pass ? "PASS" : "FAIL"} ${c.caseId} [${c.group}] ${c.title}` + (c.pass ? "" : ` ${JSON.stringify(c.checks.filter((x) => !x.pass)).slice(0, 1200)}`));
    }
    const summary = {
      phase: "post", tree: TREE, startedAt, finishedAt: new Date().toISOString(),
      total: cases.length,
      pass: cases.filter((c) => c.pass).length,
      fail: cases.filter((c) => !c.pass).length,
      checks: cases.reduce((n, c) => n + c.checks.length, 0),
      checksPass: cases.reduce((n, c) => n + c.checks.filter((x) => x.pass).length, 0),
      failedCases: cases.filter((c) => !c.pass).map((c) => c.caseId),
    };
    writeFileSync(`${OUT_DIR}/r6b-verify.json`, JSON.stringify({ summary, cases }, null, 2) + "\n");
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
  try { writeFileSync(`${OUT_DIR}/r6b-verify.json`, JSON.stringify({ error: String(error && error.stack || error), cases }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
});
