// D-03 P2-R7-B — EXT-R6-M05 verification: 구조화된 오류 code(STORED_ARRAY_SHAPE_CONFLICT·AMBIGUOUS_EXISTING_ITEM)가
// 사용자 메시지 문자열과 별개로 응답 JSON `code`에 일관되게 전달되는지 실 PG18.7(55456)+실 HTTP로 확인한다.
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

const TOKEN = "r7b-m05-session-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "알투비 사 검증 법인";
const STOCK = "654322";
const REPORT_DATE = "2099-12-30";
const REASON = "R7-B M05 검증용 정정 사유 — 오류 코드 확인";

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
function newCase(caseId, group, title) {
  const c = { caseId, group, title, checks: [], pass: false };
  cases.push(c);
  c.add = (name, pass, detail) => c.checks.push({ name, pass: Boolean(pass), detail: detail === undefined ? null : detail });
  c.finish = () => { c.pass = c.checks.length > 0 && c.checks.every((x) => x.pass); return c; };
  return c;
}
let receiptSeq = 0;
function nextReceipt() { receiptSeq += 1; return `20991231${String(receiptSeq).padStart(7, "0")}`; }
async function q(sql, params = []) { return client.query(sql, params); }
async function seedPair(receiptNo, normalV, backfillV) {
  const ins = await q(
    `INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, market_cap, extracted, summary, dart_url, status)
     VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, NULL, $5::jsonb, 'summary', $6, 'sent') RETURNING id`,
    [receiptNo, REPORT_DATE, CORP, STOCK, JSON.stringify(normalV), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`]);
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
  };
}
async function historyCount(receiptNo) {
  const r = await q("SELECT count(*)::int AS n FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1", [receiptNo]);
  return r.rows[0].n;
}
async function httpCall({ method = "POST", path, body, csrf = true, csrfToken }) {
  const headers = { cookie: COOKIE };
  if (body !== undefined) headers["content-type"] = "application/json";
  if (csrf && csrfToken) headers["x-csrf-token"] = csrfToken;
  const started = Date.now();
  const res = await fetch(`${baseUrl}${path}`, { method, headers, body: body === undefined ? undefined : JSON.stringify(body), signal: AbortSignal.timeout(30000) });
  const text = await res.text();
  let json = null;
  try { json = text ? JSON.parse(text) : null; } catch { json = null; }
  if (HTTP_LOG) appendFileSync(HTTP_LOG, JSON.stringify({ ts: new Date().toISOString(), method, path, status: res.status, durationMs: Date.now() - started }) + "\n");
  return { status: res.status, json, text };
}
const getReport = (id) => httpCall({ method: "GET", path: `/api/admin/reports/${id}`, csrf: false });
const postReport = (id, body, csrfToken) => httpCall({ method: "POST", path: `/api/admin/reports/${id}/extraction-corrections`, body, csrfToken });
const postPm = (receiptNo, sourceType, body, csrfToken) => httpCall({ method: "POST", path: `/api/admin/power-map/disclosures/${encodeURIComponent(receiptNo)}/extraction-corrections?sourceType=${sourceType}`, body, csrfToken });
const getPmSource = (receiptNo, sourceType) => httpCall({ method: "GET", path: `/api/admin/power-map/disclosures/${encodeURIComponent(receiptNo)}?sourceType=${sourceType}`, csrf: false });
async function readReportState(id) {
  const got = await getReport(id);
  if (got.status !== 200) throw new Error(`GET report failed: ${got.status}`);
  return { display: got.json.extracted, version: got.json.extractionVersion };
}

/* ── M05-01: reports — 사본 recipientDetails 손상 문자열 → 구조화 code=STORED_ARRAY_SHAPE_CONFLICT ── */
async function m0501(csrf) {
  const c = newCase("M05-01", "EXT-R6-M05", "reports 사본 recipientDetails 손상 문자열 — 응답 JSON code=STORED_ARRAY_SHAPE_CONFLICT(문구 파싱 불필요)·원본 보존");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "대상자 없음" };
  const copyV = { fundingAmount: 2_000_000_000, legacyNote: "대상자 없음", siblingOnlyField: "keep", recipientDetails: "corrupted-string" };
  const { id } = await seedPair(r, reportV, copyV);
  const st = await readReportState(id);
  const draft = clone(st.display);
  draft.recipientDetails = [{ name: "신규투자자", allocationRowKey: "ROW-M05-1", investmentAmount: 1_000_000_000, investmentRatio: 50 }];
  const res = await postReport(id, { previousExtracted: clone(st.display), previousVersion: clone(st.version), extracted: draft, reason: REASON }, csrf);
  c.add("POST 400", res.status === 400, { status: res.status });
  c.add("구조화 code === STORED_ARRAY_SHAPE_CONFLICT" , res.json?.code === "STORED_ARRAY_SHAPE_CONFLICT", { code: res.json?.code });
  c.add("사람용 문구(error)에 코드 라벨·손상 형상(string)·보존 안내 유지 · amountStatusIssues 배열",
    String(res.json?.error ?? "").includes("STORED_ARRAY_SHAPE_CONFLICT") && String(res.json?.error ?? "").includes("string")
    && String(res.json?.error ?? "").includes("보존") && Array.isArray(res.json?.amountStatusIssues),
    res.json?.error);
  const db = await dbExtracted(r);
  c.add("손상 사본 원본 보존·정본 무변경·이력 0", sameJson(db.backfill, copyV) && sameJson(db.normal, reportV) && (await historyCount(r)) === 0);
  return c.finish();
}

/* ── M05-02: power-map disclosure — 사본 손상 문자열 → 구조화 code ── */
async function m0502(csrf) {
  const c = newCase("M05-02", "EXT-R6-M05", "power-map disclosure 사본 recipientDetails 손상 문자열 — 응답 JSON code=STORED_ARRAY_SHAPE_CONFLICT·원본 보존");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "대상자 없음" };
  const copyV = { fundingAmount: 2_000_000_000, legacyNote: "대상자 없음", siblingOnlyField: "keep", recipientDetails: "corrupted-string" };
  await seedPair(r, reportV, copyV);
  const src = await getPmSource(r, "disclosure");
  if (src.status !== 200) throw new Error(`pm GET failed ${src.status}`);
  const draft = clone(src.json.extracted);
  draft.recipientDetails = [{ name: "신규투자자", allocationRowKey: "ROW-M05-2", investmentAmount: 1_000_000_000, investmentRatio: 50 }];
  const res = await postPm(r, "disclosure", { previousExtracted: clone(src.json.extracted), previousVersion: clone(src.json.extracted), extracted: draft, reason: REASON }, csrf);
  c.add("POST 400 · 구조화 code === STORED_ARRAY_SHAPE_CONFLICT · 문구 라벨 유지",
    res.status === 400 && res.json?.code === "STORED_ARRAY_SHAPE_CONFLICT"
    && String(res.json?.error ?? "").includes("STORED_ARRAY_SHAPE_CONFLICT"),
    { status: res.status, code: res.json?.code, error: String(res.json?.error ?? "").slice(0, 300) });
  const db = await dbExtracted(r);
  c.add("손상 사본 원본 보존·정본 무변경·이력 0", sameJson(db.backfill, copyV) && sameJson(db.normal, reportV) && (await historyCount(r)) === 0);
  return c.finish();
}

/* ── M05-03: power-map backfill — 사본 손상 문자열 → 구조화 code ── */
async function m0503(csrf) {
  const c = newCase("M05-03", "EXT-R6-M05", "power-map backfill 사본(정본 disclosure) recipientDetails 손상 문자열 — 응답 JSON code=STORED_ARRAY_SHAPE_CONFLICT");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "대상자 없음", siblingOnlyField: "keep", recipientDetails: "corrupted-string" };
  const copyV = { fundingAmount: 2_000_000_000, legacyNote: "대상자 없음" };
  await seedPair(r, reportV, copyV);
  const src = await getPmSource(r, "backfill");
  if (src.status !== 200) throw new Error(`pm backfill GET failed ${src.status}`);
  const draft = clone(src.json.extracted);
  draft.recipientDetails = [{ name: "신규투자자", allocationRowKey: "ROW-M05-3", investmentAmount: 1_000_000_000, investmentRatio: 50 }];
  const res = await postPm(r, "backfill", { previousExtracted: clone(src.json.extracted), previousVersion: clone(src.json.extracted), extracted: draft, reason: REASON }, csrf);
  c.add("POST 400 · 구조화 code === STORED_ARRAY_SHAPE_CONFLICT · 문구 라벨 유지",
    res.status === 400 && res.json?.code === "STORED_ARRAY_SHAPE_CONFLICT"
    && String(res.json?.error ?? "").includes("STORED_ARRAY_SHAPE_CONFLICT"),
    { status: res.status, code: res.json?.code, error: String(res.json?.error ?? "").slice(0, 300) });
  const db = await dbExtracted(r);
  c.add("손상 정본 원본 보존·사본 무변경·이력 0", sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyCount(r)) === 0);
  return c.finish();
}

/* ── M05-04: 신원 오류(AMBIGUOUS_EXISTING_ITEM)도 구조화 code 로 일관 전달 ── */
async function m0504(csrf) {
  const c = newCase("M05-04", "EXT-R6-M05", "신원 오류 AMBIGUOUS_EXISTING_ITEM — 응답 JSON code·문구 라벨 일치·해결 경로 안내 유지");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "대상자 없음" };
  const copyV = { fundingAmount: 2_000_000_000, legacyNote: "대상자 없음", siblingOnlyField: "keep", recipientDetails: [{ name: "테스트 인수인", investmentAmount: 800_000_000, investmentRatio: 40 }] };
  const { id } = await seedPair(r, reportV, copyV);
  const st = await readReportState(id);
  const draft = clone(st.display);
  draft.recipientDetails = [{ name: "테스트 인수인", investmentAmount: 800_000_000, investmentRatio: 40 }];
  const res = await postReport(id, { previousExtracted: clone(st.display), previousVersion: clone(st.version), extracted: draft, reason: REASON }, csrf);
  c.add("POST 400 · 구조화 code === AMBIGUOUS_EXISTING_ITEM · 문구에 라벨·해결 경로(allocationRowKey) 유지",
    res.status === 400 && res.json?.code === "AMBIGUOUS_EXISTING_ITEM"
    && String(res.json?.error ?? "").includes("AMBIGUOUS_EXISTING_ITEM") && String(res.json?.error ?? "").includes("allocationRowKey"),
    { status: res.status, code: res.json?.code, error: String(res.json?.error ?? "").slice(0, 300) });
  const db = await dbExtracted(r);
  c.add("정본·사본 무변경·이력 0", sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyCount(r)) === 0);
  return c.finish();
}

/* ── M05-05: 정본 손상 형상(ARRAY_CONTRACT_VIOLATION)도 구조화 code 로 전달 ── */
async function m0505(csrf) {
  const c = newCase("M05-05", "EXT-R6-M05", "정본 recipientDetails 손상 객체(ARRAY_CONTRACT_VIOLATION) — 응답 JSON code·문구 라벨 일치·원본 보존");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "손상 정본", recipientDetails: { name: "기존 투자자", investmentAmount: 1_000_000_000 } };
  const copyV = clone(reportV);
  const { id } = await seedPair(r, reportV, copyV);
  const st = await readReportState(id);
  const draft = clone(st.display);
  draft.recipientDetails = [{ name: "신규투자자", allocationRowKey: "ROW-M05-5", investmentAmount: 1_000_000_000, investmentRatio: 50 }];
  const res = await postReport(id, { previousExtracted: clone(st.display), previousVersion: clone(st.version), extracted: draft, reason: REASON }, csrf);
  c.add("POST 400 · 구조화 code === ARRAY_CONTRACT_VIOLATION · 문구 라벨 유지",
    res.status === 400 && res.json?.code === "ARRAY_CONTRACT_VIOLATION"
    && String(res.json?.error ?? "").includes("ARRAY_CONTRACT_VIOLATION"),
    { status: res.status, code: res.json?.code, error: String(res.json?.error ?? "").slice(0, 300) });
  const db = await dbExtracted(r);
  c.add("손상 정본 원본 보존·사본 무변경·이력 0", sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyCount(r)) === 0);
  return c.finish();
}

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r7b-m05-csrf', $2)",
    [HASH, new Date("2199-01-01T00:00:00.000Z")]);
  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
  const startedAt = new Date().toISOString();
  try {
    const s = await httpCall({ method: "GET", path: "/api/admin/auth/session", csrf: false });
    const csrfToken = s.json?.csrfToken;
    if (s.status !== 200 || typeof csrfToken !== "string") throw new Error(`session bootstrap failed: ${s.status}`);
    for (const fn of [m0501, m0502, m0503, m0504, m0505]) {
      const before = cases.length;
      try { await fn(csrfToken); } catch (error) {
        if (cases.length === before) newCase(fn.name.toUpperCase(), "ERROR", "case execution failed");
        const cc = cases[cases.length - 1];
        cc.add("case execution", false, String(error && error.stack || error).slice(0, 800));
        cc.pass = false;
      }
      const cc = cases[cases.length - 1];
      console.log(`${cc.pass ? "PASS" : "FAIL"} ${cc.caseId} [${cc.group}] ${cc.title}` + (cc.pass ? "" : ` ${JSON.stringify(cc.checks.filter((x) => !x.pass)).slice(0, 1200)}`));
    }
    const summary = {
      phase: process.env.R7B_M05_PHASE || "unknown", tree: TREE, startedAt, finishedAt: new Date().toISOString(),
      total: cases.length, pass: cases.filter((x) => x.pass).length, fail: cases.filter((x) => !x.pass).length,
      checks: cases.reduce((n, x) => n + x.checks.length, 0),
      checksPass: cases.reduce((n, x) => n + x.checks.filter((y) => y.pass).length, 0),
      failedCases: cases.filter((x) => !x.pass).map((x) => x.caseId),
    };
    writeFileSync(`${OUT_DIR}/r7b-m05-verify.json`, JSON.stringify({ summary, cases }, null, 2) + "\n");
    console.log("SUMMARY", JSON.stringify(summary));
  } finally {
    if (typeof server.closeAllConnections === "function") server.closeAllConnections();
    await new Promise((resolve, reject) => server.close((err) => (err ? reject(err) : resolve())));
    await client.end();
  }
}
await main().then(() => { process.exit(cases.every((c) => c.pass) ? 0 : 1); }).catch((error) => {
  try { writeFileSync(`${OUT_DIR}/r7b-m05-verify.json`, JSON.stringify({ error: String(error && error.stack || error), cases }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
});
