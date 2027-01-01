// D-03 R2-B — EXT-R1-07 (legacy admin correction 409) + EXT-R1-03 (non-object sibling copies F6-L01..05).
// Real PG18.7 + real HTTP (dist/app.mjs), loopback only, egress preload guard, no real sends.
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

// Mock only primary-market stock listing (same technique as R1-A F6 harness).
const originalFetch = globalThis.fetch.bind(globalThis);
globalThis.fetch = async (input, init) => {
  let url = null;
  try { url = input instanceof URL ? input : new URL(typeof input === "string" ? input : input.url); } catch {}
  if (url) {
    const market = url.pathname.match(/^\/api\/stocks\/marketValue\/(KOSPI|KOSDAQ)$/)?.[1];
    if (market) {
      const codes = market === "KOSPI" ? ["654321"] : ["654322"];
      return new Response(JSON.stringify({ page: 1, pageSize: 100, totalCount: codes.length, stocks: codes.map((itemCode) => ({ itemCode })) }), {
        status: 200, headers: { "content-type": "application/json" },
      });
    }
  }
  return originalFetch(input, init);
};

const TOKEN = "r2b-session-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "알투비 검증 법인";
const STOCK = "654321";
const REPORT_DATE = "2099-12-27";
const REASON = "R2-B 검증용 정정 사유 — 원문 대조 확인";

const clone = (v) => JSON.parse(JSON.stringify(v));
function stable(v) {
  if (Array.isArray(v)) return v.map(stable);
  if (v && typeof v === "object") return Object.fromEntries(Object.keys(v).sort().map((k) => [k, stable(v[k])]));
  return v;
}
const canon = (v) => JSON.stringify(stable(v));
const sameJson = (a, b) => canon(a) === canon(b);

const cases = [];
let baseUrl = "";
let client;

function newCase(caseId, title) {
  const c = { caseId, title, checks: [], pass: false };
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
async function freshQuery(sql, params = []) {
  const c = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await c.connect();
  try { return await c.query(sql, params); } finally { await c.end(); }
}

/** Seed primary (dart_disclosures) with JSON value normalV, backfill (dart_power_map_disclosures) with backfillV.
 *  Use raw=true to pass SQL NULL instead of JSON. */
async function seedPair(receiptNo, normalV, backfillV, opts = {}) {
  let normalId = null;
  if (opts.normalSqlNull) {
    await q(`INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, summary, dart_url, status)
             VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, NULL, 'summary', $5, 'sent')`,
      [receiptNo, REPORT_DATE, CORP, STOCK, `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`]);
  } else {
    const ins = await q(`INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, summary, dart_url, status)
             VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, $5::jsonb, 'summary', $6, 'sent') RETURNING id`,
      [receiptNo, REPORT_DATE, CORP, STOCK, JSON.stringify(normalV), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`]);
    normalId = ins.rows[0].id;
  }
  if (opts.backfillSqlNull) {
    await q(`INSERT INTO dart_power_map_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, dart_url)
             VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, NULL, $5)`,
      [receiptNo, REPORT_DATE, CORP, STOCK, `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`]);
  } else {
    await q(`INSERT INTO dart_power_map_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, dart_url)
             VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, $5::jsonb, $6)`,
      [receiptNo, REPORT_DATE, CORP, STOCK, JSON.stringify(backfillV), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`]);
  }
  return { id: normalId, receiptNo };
}

async function dbExtracted(receiptNo) {
  const n = await q("SELECT extracted FROM dart_disclosures WHERE receipt_no = $1", [receiptNo]);
  const b = await q("SELECT extracted FROM dart_power_map_disclosures WHERE receipt_no = $1", [receiptNo]);
  const nt = await q("SELECT extracted::text AS t FROM dart_disclosures WHERE receipt_no = $1", [receiptNo]);
  const bt = await q("SELECT extracted::text AS t FROM dart_power_map_disclosures WHERE receipt_no = $1", [receiptNo]);
  return { normal: n.rows[0]?.extracted, backfill: b.rows[0]?.extracted, normalText: nt.rows[0]?.t, backfillText: bt.rows[0]?.t };
}
async function historyCount(receiptNo) {
  return (await q("SELECT count(*)::int AS c FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1", [receiptNo])).rows[0].c;
}
async function historyRows(receiptNo) {
  return (await q("SELECT previous_extracted, corrected_extracted FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1 ORDER BY id", [receiptNo])).rows;
}

async function httpCall({ method = "POST", path, body, auth = true, csrf = true, csrfToken }) {
  const headers = {};
  if (auth) headers.cookie = COOKIE;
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
  const durationMs = Date.now() - started;
  appendFileSync(HTTP_LOG, JSON.stringify({ ts: new Date().toISOString(), method, path, status: res.status, durationMs }) + "\n");
  return { status: res.status, json, text, durationMs };
}

async function getReport(id) {
  return httpCall({ method: "GET", path: `/api/admin/reports/${id}`, csrf: false });
}
async function postReport(id, body, csrfToken) {
  return httpCall({ method: "POST", path: `/api/admin/reports/${id}/extraction-corrections`, body, csrfToken });
}
async function postPm(receiptNo, sourceType, body, csrfToken) {
  return httpCall({ method: "POST", path: `/api/admin/power-map/disclosures/${encodeURIComponent(receiptNo)}/extraction-corrections?sourceType=${sourceType}`, body, csrfToken });
}

/* ── fixtures ─────────────────────────────────────────────────────────── */

const legacy = () => ({
  fundingAmount: 2_000_000_000,
  legacyNote: "과거 노트",
  recipientDetails: [{ name: "레거시투자조합", investmentAmount: 2_000_000_000, investmentRatio: 100, relationship: "계열회사" }],
});
const explicitNull = () => ({ ...legacy(), lowestAdjustmentPrice: null });
const numeric = () => ({
  ...legacy(),
  conversionPrice: 5_000,
  lowestAdjustmentPrice: 3_000,
  issuePrice: 5_000,
  recipientDetails: [{ name: "숫자투자조합", investmentAmount: 2_000_000_000, investmentRatio: 100, relationship: "계열회사" }],
});
const legacyRecord = () => ({
  fundingAmount: 150_000_000,
  legacyNote: "과거 노트",
  recipientDetails: [{ name: "과거 투자자", investmentAmount: 150_000_000, investmentRatio: 10, relationship: "계열회사" }],
});
const legacyCorrected = () => {
  const p = legacyRecord();
  return { ...p, legacyNote: "정정 노트", recipientDetails: [{ ...p.recipientDetails[0], relationship: "특수관계인" }] };
};

/* ── EXT-R1-07 ────────────────────────────────────────────────────────── */

async function caseC1a(csrfToken) {
  const c = newCase("R2B-07-01a", "키 누락 레거시 행 + GET → extractionVersion으로 비금액 수정 → 200");
  const receiptNo = nextReceipt();
  const { id } = await seedPair(receiptNo, legacy(), { ...legacy(), siblingOnlyField: "keep-sibling" });
  const got = await getReport(id);
  c.add("GET 200", got.status === 200, got.status);
  c.add("GET 표시 extracted에 lowestAdjustmentPrice: null 추가(정규화)", got.json?.extracted?.lowestAdjustmentPrice === null && "lowestAdjustmentPrice" in (got.json?.extracted ?? {}), got.json?.extracted?.lowestAdjustmentPrice);
  c.add("GET extractionVersion은 저장 원본 그대로(키 없음)", sameJson(got.json?.extractionVersion, legacy()) && !("lowestAdjustmentPrice" in (got.json?.extractionVersion ?? {})), { keys: Object.keys(got.json?.extractionVersion ?? {}) });
  const corrected = { ...got.json.extracted, legacyNote: "정정됨" };
  const res = await postReport(id, { previousExtracted: got.json.extractionVersion, extracted: corrected, reason: REASON }, csrfToken);
  c.add("POST(previous=extractionVersion) 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(receiptNo);
  c.add("DB 정본 legacyNote 갱신·금액 유지", db.normal.legacyNote === "정정됨" && db.normal.fundingAmount === 2_000_000_000, db.normal);
  c.add("DB 사본 갱신 + siblingOnlyField 보존", db.backfill.legacyNote === "정정됨" && db.backfill.siblingOnlyField === "keep-sibling", db.backfill);
  const hist = await historyRows(receiptNo);
  const env0 = hist[0]?.corrected_extracted;
  const env0Ok = Boolean(env0) && env0.__d03CorrectionHistory === 2 && env0.operation === "EDIT" && env0.source === "disclosure"
    && env0.restoreOfCorrectionId === null && sameJson(env0.submittedDraft, corrected) && sameJson(env0.afterStored, db.normal);
  c.add("이력 1행: previous=저장 원본(키 누락), DB 봉투 v2 submittedDraft=요청본·afterStored=저장 직후 정본 [R5-G 계약 갱신]", hist.length === 1 && sameJson(hist[0].previous_extracted, legacy()) && env0Ok, env0Ok);
  return c.finish();
}

async function caseC1b(csrfToken) {
  const c = newCase("R2B-07-01b", "키 누락 레거시 행 + GET 표시 extracted를 previousExtracted로 보내는 호환 경로 → 200");
  const receiptNo = nextReceipt();
  const { id } = await seedPair(receiptNo, legacy(), { ...legacy(), siblingOnlyField: "keep-sibling" });
  const got = await getReport(id);
  const corrected = { ...got.json.extracted, legacyNote: "표시객체호환" };
  const res = await postReport(id, { previousExtracted: got.json.extracted, extracted: corrected, reason: REASON }, csrfToken);
  c.add("POST(previous=GET.extracted) 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(receiptNo);
  c.add("DB 정본 legacyNote 갱신", db.normal.legacyNote === "표시객체호환", db.normal.legacyNote);
  return c.finish();
}

async function caseC2(csrfToken) {
  const c = newCase("R2B-07-02", "명시적 null 상태 정상 정정 → 200");
  const receiptNo = nextReceipt();
  const { id } = await seedPair(receiptNo, explicitNull(), { ...explicitNull(), siblingOnlyField: "keep-sibling" });
  const got = await getReport(id);
  c.add("GET extractionVersion에 lowestAdjustmentPrice: null 명시", got.json?.extractionVersion?.lowestAdjustmentPrice === null && "lowestAdjustmentPrice" in (got.json?.extractionVersion ?? {}), got.json?.extractionVersion);
  const corrected = { ...got.json.extracted, legacyNote: "명시널정정" };
  const res = await postReport(id, { previousExtracted: got.json.extractionVersion, extracted: corrected, reason: REASON }, csrfToken);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(receiptNo);
  c.add("DB 명시 null 유지 + 정정 반영", db.normal.lowestAdjustmentPrice === null && db.normal.legacyNote === "명시널정정", db.normal);
  return c.finish();
}

async function caseC3(csrfToken) {
  const c = newCase("R2B-07-03", "실제 숫자 상태 정상 정정 → 200");
  const receiptNo = nextReceipt();
  const { id } = await seedPair(receiptNo, numeric(), { ...numeric(), siblingOnlyField: "keep-sibling" });
  const got = await getReport(id);
  c.add("GET extractionVersion/표시 모두 lowestAdjustmentPrice 3000", got.json?.extractionVersion?.lowestAdjustmentPrice === 3000 && got.json?.extracted?.lowestAdjustmentPrice === 3000, { v: got.json?.extractionVersion?.lowestAdjustmentPrice, d: got.json?.extracted?.lowestAdjustmentPrice });
  const corrected = { ...got.json.extracted, fundingAmount: 2_500_000_000 };
  const res = await postReport(id, { previousExtracted: got.json.extractionVersion, extracted: corrected, reason: REASON }, csrfToken);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(receiptNo);
  c.add("DB 숫자 보존 + 정정 반영", db.normal.lowestAdjustmentPrice === 3000 && db.normal.conversionPrice === 5000 && db.normal.fundingAmount === 2_500_000_000, db.normal);
  return c.finish();
}

async function caseC4(csrfToken) {
  const c = newCase("R2B-07-04", "GET 이후 타 사용자 수정 → 409 (원본 버전·표시 객체 모두)");
  const receiptNo = nextReceipt();
  const { id } = await seedPair(receiptNo, legacy(), { ...legacy(), siblingOnlyField: "keep-sibling" });
  const got = await getReport(id);
  const version = got.json.extractionVersion;
  const other = await postReport(id, { previousExtracted: version, extracted: { ...legacy(), legacyNote: "타인수정" }, reason: "다른 사용자 선행 정정" }, csrfToken);
  c.add("타 사용자 수정 200", other.status === 200, { status: other.status, error: other.json?.error });
  const mine = await postReport(id, { previousExtracted: version, extracted: { ...legacy(), legacyNote: "내수정" }, reason: REASON }, csrfToken);
  c.add("원본 버전 previous로 내 정정 409", mine.status === 409, { status: mine.status, error: mine.json?.error });
  // 옛 클라이언트: 표시 객체를 previous로 보낸 경우도 실제 변경이 있으므로 409
  const mineDisplay = await postReport(id, { previousExtracted: got.json.extracted, extracted: { ...got.json.extracted, legacyNote: "내수정2" }, reason: REASON }, csrfToken);
  c.add("표시 객체 previous로 내 정정 409", mineDisplay.status === 409, { status: mineDisplay.status, error: mineDisplay.json?.error });
  const db = await dbExtracted(receiptNo);
  c.add("DB 타 사용자 값 유지(덮어쓰기 0)", db.normal.legacyNote === "타인수정", db.normal.legacyNote);
  c.add("이력 1건", (await historyCount(receiptNo)) === 1, await historyCount(receiptNo));
  return c.finish();
}

async function caseC5(csrfToken) {
  const c = newCase("R2B-07-05", "GET 이후 다른 경로(power-map)에서 금액 상태 변경 → 409");
  const stored = () => ({
    fundingAmount: 1_000_000_000,
    lowestAdjustmentPrice: null,
    recipientDetails: [{ name: "상태투자조합", investmentAmount: 1_000_000_000, investmentRatio: 100, relationship: "계열회사" }],
  });
  const receiptNo = nextReceipt();
  const { id } = await seedPair(receiptNo, stored(), stored());
  const got = await getReport(id);
  const version = got.json.extractionVersion;
  const held = {
    fundingAmount: 1_000_000_000,
    lowestAdjustmentPrice: null,
    recipientDetails: [{ name: "상태투자조합", investmentAmount: null, amountStatus: "HELD", allocationRowKey: "ROW-HELD-1", relationship: "계열회사" }],
    amountCandidates: [{ index: 0, name: "상태투자조합", candidateAmount: 800_000_000, amountStatus: "HELD", allocationRowKey: "ROW-HELD-1" }],
  };
  const pm = await postPm(receiptNo, "disclosure", { previousExtracted: version, extracted: held, reason: "다른 경로(세력지도) 금액 보류 지정" }, csrfToken);
  c.add("타 경로 power-map 정정 200", pm.status === 200, { status: pm.status, error: pm.json?.error });
  const mine = await postReport(id, { previousExtracted: version, extracted: { ...got.json.extracted, fundingAmount: 1_200_000_000 }, reason: REASON }, csrfToken);
  c.add("stale reports 정정 409", mine.status === 409, { status: mine.status, error: mine.json?.error });
  const db = await dbExtracted(receiptNo);
  c.add("DB HELD 상태 유지", db.normal.recipientDetails?.[0]?.amountStatus === "HELD" && db.normal.recipientDetails?.[0]?.investmentAmount === null, db.normal.recipientDetails?.[0]);
  return c.finish();
}

async function caseC6(csrfToken) {
  const c = newCase("R2B-07-06", "동일 요청 재시도 → 409");
  const receiptNo = nextReceipt();
  const { id } = await seedPair(receiptNo, explicitNull(), { ...explicitNull(), siblingOnlyField: "keep-sibling" });
  const got = await getReport(id);
  const version = got.json.extractionVersion;
  const corrected = { ...got.json.extracted, legacyNote: "재시도" };
  const body = { previousExtracted: version, extracted: corrected, reason: REASON };
  const first = await postReport(id, body, csrfToken);
  c.add("첫 요청 200", first.status === 200, { status: first.status, error: first.json?.error });
  const second = await postReport(id, body, csrfToken);
  c.add("동일 요청 재시도 409", second.status === 409, { status: second.status, error: second.json?.error });
  c.add("이력 1건 유지", (await historyCount(receiptNo)) === 1, await historyCount(receiptNo));
  const db = await dbExtracted(receiptNo);
  c.add("DB 값 1회 반영 유지", db.normal.legacyNote === "재시도", db.normal.legacyNote);
  return c.finish();
}

async function caseC7(csrfToken) {
  const c = newCase("R2B-07-07", "reports ↔ power-map(disclosure) 동등 판정 (3상황)");
  // S1: 레거시(키 누락) + 표시 정규화 previous → 둘 다 200
  for (const path of ["reports", "pm-disclosure"]) {
    const receiptNo = nextReceipt();
    const { id } = await seedPair(receiptNo, legacy(), { ...legacy(), siblingOnlyField: "keep-sibling" });
    const previous = { ...legacy(), lowestAdjustmentPrice: null }; // reports GET 표시 정규화 객체
    const corrected = { ...previous, legacyNote: "동등200" };
    const res = path === "reports"
      ? await postReport(id, { previousExtracted: previous, extracted: corrected, reason: REASON }, csrfToken)
      : await postPm(receiptNo, "disclosure", { previousExtracted: previous, extracted: corrected, reason: REASON }, csrfToken);
    c.add(`S1 ${path} 200`, res.status === 200, { status: res.status, error: res.json?.error });
  }
  // S2: 명시 null + 원본 previous → 둘 다 200
  for (const path of ["reports", "pm-disclosure"]) {
    const receiptNo = nextReceipt();
    const { id } = await seedPair(receiptNo, explicitNull(), { ...explicitNull(), siblingOnlyField: "keep-sibling" });
    const previous = explicitNull();
    const corrected = { ...previous, legacyNote: "동등200b" };
    const res = path === "reports"
      ? await postReport(id, { previousExtracted: previous, extracted: corrected, reason: REASON }, csrfToken)
      : await postPm(receiptNo, "disclosure", { previousExtracted: previous, extracted: corrected, reason: REASON }, csrfToken);
    c.add(`S2 ${path} 200`, res.status === 200, { status: res.status, error: res.json?.error });
  }
  // S3: stale previous → 둘 다 409
  for (const path of ["reports", "pm-disclosure"]) {
    const receiptNo = nextReceipt();
    const { id } = await seedPair(receiptNo, legacy(), { ...legacy(), siblingOnlyField: "keep-sibling" });
    const previous = legacy();
    await q("UPDATE dart_disclosures SET extracted = $2::jsonb WHERE receipt_no = $1", [receiptNo, JSON.stringify({ ...legacy(), legacyNote: "선점수정" })]);
    const corrected = { ...previous, legacyNote: "동등409" };
    const res = path === "reports"
      ? await postReport(id, { previousExtracted: previous, extracted: corrected, reason: REASON }, csrfToken)
      : await postPm(receiptNo, "disclosure", { previousExtracted: previous, extracted: corrected, reason: REASON }, csrfToken);
    c.add(`S3 ${path} 409`, res.status === 409, { status: res.status, error: res.json?.error });
  }
  return c.finish();
}

/* ── EXT-R1-03 (F6-L01..05) ───────────────────────────────────────────── */

async function runSiblingCase(path, caseId, title, siblingSetup, expected) {
  const c = newCase(`${caseId}:${path}`, `${title} [${path}]`);
  const receiptNo = nextReceipt();
  const previous = legacyRecord();
  const corrected = legacyCorrected();
  let id = null;
  let seedError = null;
  let siblingRawSqlNull = false;
  try {
    if (path === "pm-backfill") {
      // primary = backfill (legacyRecord), sibling = normal (shape under test)
      if (siblingSetup.sqlNull) {
        const r = await seedPair(receiptNo, null, previous, { normalSqlNull: true });
        siblingRawSqlNull = true; id = r.id;
      } else {
        const r = await seedPair(receiptNo, siblingSetup.value, previous);
        id = r.id;
      }
    } else {
      // primary = normal legacyRecord, sibling = backfill (shape under test)
      if (siblingSetup.sqlNull) {
        const r = await seedPair(receiptNo, previous, null, { backfillSqlNull: true });
        id = r.id;
      } else {
        const r = await seedPair(receiptNo, previous, siblingSetup.value);
        id = r.id;
      }
    }
  } catch (e) { seedError = e; }

  if (expected.seedBlocked) {
    c.add("SQL NULL 저장 시 23502 not-null 위반(도달 불가)", Boolean(seedError) && seedError.code === "23502", { code: seedError?.code, message: String(seedError?.message).slice(0, 160) });
    const col = await q("SELECT is_nullable FROM information_schema.columns WHERE table_name = $1 AND column_name = 'extracted'", [path === "pm-backfill" ? "dart_disclosures" : "dart_power_map_disclosures"]);
    c.add("extracted 컬럼 NOT NULL 스키마", col.rows[0]?.is_nullable === "NO", col.rows[0]);
    return c.finish();
  }
  if (seedError) { c.add("seed ok", false, String(seedError?.message).slice(0, 300)); return c.finish(); }

  const siblingTable = path === "pm-backfill" ? "dart_disclosures" : "dart_power_map_disclosures";
  const primaryTable = path === "pm-backfill" ? "dart_power_map_disclosures" : "dart_disclosures";
  const beforeS = (await q(`SELECT extracted::text AS t FROM ${siblingTable} WHERE receipt_no = $1`, [receiptNo])).rows[0].t;
  const beforeP = (await q(`SELECT extracted::text AS t FROM ${primaryTable} WHERE receipt_no = $1`, [receiptNo])).rows[0].t;

  const res = path === "reports"
    ? await postReport(id, { previousExtracted: previous, extracted: corrected, reason: REASON }, csrfTokenGlobal)
    : await postPm(receiptNo, path === "pm-disclosure" ? "disclosure" : "backfill", { previousExtracted: previous, extracted: corrected, reason: REASON }, csrfTokenGlobal);

  c.add(`HTTP ${expected.status}`, res.status === expected.status, { status: res.status, error: res.json?.error, issues: res.json?.amountStatusIssues });
  if (expected.status === 400) {
    c.add("형식 오류 메시지에 동반 사본 덮어쓰기 거부 명시", typeof res.json?.error === "string" && res.json.error.includes("동반 저장 사본 형식 오류") && res.json.error.includes(expected.shapeText), res.json?.error);
    const afterS = (await q(`SELECT extracted::text AS t FROM ${siblingTable} WHERE receipt_no = $1`, [receiptNo])).rows[0].t;
    const afterP = (await q(`SELECT extracted::text AS t FROM ${primaryTable} WHERE receipt_no = $1`, [receiptNo])).rows[0].t;
    c.add("사본 원문 보존(jsonb text 동일)", afterS === beforeS, { before: beforeS, after: afterS });
    c.add("정본 무변경", afterP === beforeP, null);
    c.add("이력 0건", (await historyCount(receiptNo)) === 0, await historyCount(receiptNo));
  }
  if (expected.status === 200) {
    const db = await dbExtracted(receiptNo);
    const primary = path === "pm-backfill" ? db.backfill : db.normal;
    const sibling = path === "pm-backfill" ? db.normal : db.backfill;
    c.add("정본 정정 반영", primary.legacyNote === "정정 노트" && primary.recipientDetails?.[0]?.relationship === "특수관계인", primary);
    if (expected.siblingFullCopy) {
      c.add("빈 사본 = 정정본 전체 사본(부분 델타 아님)", sameJson(sibling, corrected), { got: sibling, want: corrected });
      c.add("사본에 미변경 필드 fundingAmount·investmentAmount 포함", sibling.fundingAmount === 150_000_000 && sibling.recipientDetails?.[0]?.investmentAmount === 150_000_000, sibling);
    } else {
      c.add("사본 정정 반영 + siblingOnlyField 보존 + 미변경 필드 유지",
        sibling.legacyNote === "정정 노트" && sibling.siblingOnlyField === "keep-sibling"
        && sibling.fundingAmount === 150_000_000 && sibling.recipientDetails?.[0]?.relationship === "특수관계인",
        sibling);
    }
    c.add("이력 1건", (await historyCount(receiptNo)) === 1, await historyCount(receiptNo));
  }
  return c.finish();
}

let csrfTokenGlobal = "";

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r2b-csrf', $2)",
    [HASH, new Date("2199-01-01T00:00:00.000Z")]);
  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
  const startedAt = new Date().toISOString();
  try {
    const s = await httpCall({ method: "GET", path: "/api/admin/auth/session", csrf: false });
    const csrfToken = s.json?.csrfToken;
    if (s.status !== 200 || typeof csrfToken !== "string") throw new Error(`session bootstrap failed: ${s.status}`);
    csrfTokenGlobal = csrfToken;

    // EXT-R1-07 cases
    for (const fn of [caseC1a, caseC1b, caseC2, caseC3, caseC4, caseC5, caseC6, caseC7]) {
      const c = await fn(csrfToken);
      console.log(`${c.pass ? "PASS" : "FAIL"} ${c.caseId} ${c.title}` + (c.pass ? "" : ` ${JSON.stringify(c.checks.filter((x) => !x.pass))}`));
    }

    // EXT-R1-03 cases × 3 paths
    const paths = ["reports", "pm-disclosure", "pm-backfill"];
    for (const path of paths) {
      await runSiblingCase(path, "F6-L01", "SQL NULL(도달 불가·NOT NULL)", { sqlNull: true }, { status: null, seedBlocked: true });
      await runSiblingCase(path, "F6-L01b", "미추출 빈 객체 {} → 정정본 전체 사본", { value: {} }, { status: 200, siblingFullCopy: true });
      await runSiblingCase(path, "F6-L02", "JSON null → 덮어쓰기 거부(400)", { value: null }, { status: 400, shapeText: "JSON null" });
      await runSiblingCase(path, "F6-L03", "배열 → 덮어쓰기 거부(400)", { value: [1, 2, 3] }, { status: 400, shapeText: "배열" });
      await runSiblingCase(path, "F6-L04", "문자열 → 증거 보존(400)", { value: "손상증거-레거시-문자열" }, { status: 400, shapeText: "string" });
      await runSiblingCase(path, "F6-L05", "정상 객체 → 델타 병합·정상 필드 유지(200)", { value: { ...legacyRecord(), siblingOnlyField: "keep-sibling" } }, { status: 200 });
      for (const c of cases.slice(-6)) console.log(`${c.pass ? "PASS" : "FAIL"} ${c.caseId} ${c.title}` + (c.pass ? "" : ` ${JSON.stringify(c.checks.filter((x) => !x.pass))}`));
    }

    const summary = {
      total: cases.length,
      pass: cases.filter((c) => c.pass).length,
      fail: cases.filter((c) => !c.pass).length,
      checks: cases.reduce((n, c) => n + c.checks.length, 0),
      checksPass: cases.reduce((n, c) => n + c.checks.filter((x) => x.pass).length, 0),
    };
    writeFileSync(`${OUT_DIR}/r2b-api.json`, JSON.stringify({ tree: TREE, startedAt, finishedAt: new Date().toISOString(), summary, cases }, null, 2) + "\n");
    console.log("SUMMARY", JSON.stringify(summary));
  } finally {
    if (typeof server.closeAllConnections === "function") server.closeAllConnections();
    await new Promise((resolve, reject) => server.close((err) => (err ? reject(err) : resolve())));
    await client.end();
  }
}

await main().then(() => {
  process.exit(cases.some((c) => !c.pass) ? 1 : 0);
}).catch((error) => {
  try { writeFileSync(`${OUT_DIR}/r2b-api.json`, JSON.stringify({ error: String(error && error.stack || error), cases }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
});
