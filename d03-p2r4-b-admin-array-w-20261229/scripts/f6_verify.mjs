// D-03 P2-R1-A — F6-01..16 × reports · power-map(disclosure/backfill) real PG18 + HTTP verification.
// Run with env F6_TREE=<tree>, F6_OUT=<json path>, DATABASE_URL=... (see f6_pg.py).
// No operation DB, no external egress (preload guard), no real telegram sends.
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { writeFileSync } from "node:fs";
import { createRequire } from "node:module";

const TREE = process.env.F6_TREE;
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const OUT = process.env.F6_OUT;
const app = (await import(`file://${TREE}/artifacts/api-server/dist/app.mjs`)).default;

// Mock only the primary-market stock list endpoint (same technique as P2G focus verify),
// so 654321 is classified as a company while all other egress stays blocked by the guard.
const originalFetch = globalThis.fetch.bind(globalThis);
globalThis.fetch = async (input, init) => {
  const url = input instanceof URL ? input : new URL(typeof input === "string" ? input : input.url);
  const market = url.pathname.match(/^\/api\/stocks\/marketValue\/(KOSPI|KOSDAQ)$/)?.[1];
  if (market) {
    const codes = market === "KOSPI" ? ["654321"] : ["654322"];
    return new Response(JSON.stringify({ page: 1, pageSize: 100, totalCount: codes.length, stocks: codes.map((itemCode) => ({ itemCode })) }), {
      status: 200, headers: { "content-type": "application/json" },
    });
  }
  return originalFetch(input, init);
};

const TOKEN = "f6-r1a-session";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "에프식스 검증 법인";
const STOCK = "654321";
const REPORT_DATE = "2099-12-27";
const REASON = "F6 검증용 정정 사유 — 원문 대조 확인";

const results = [];
let client;
let baseUrl = "";

const clone = (v) => JSON.parse(JSON.stringify(v));
function stable(v) {
  if (Array.isArray(v)) return v.map(stable);
  if (v && typeof v === "object") {
    return Object.fromEntries(Object.keys(v).sort().map((k) => [k, stable(v[k])]));
  }
  return v;
}
const canon = (v) => JSON.stringify(stable(v));
const sameJson = (a, b) => canon(a) === canon(b);

async function q(sql, params = []) {
  return client.query(sql, params);
}
async function freshQuery(sql, params = []) {
  const c = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await c.connect();
  try { return await c.query(sql, params); } finally { await c.end(); }
}

let receiptCounter = 0;
function nextReceipt(pathIdx) {
  receiptCounter += 1;
  return `20991228${pathIdx}${String(receiptCounter).padStart(3, "0")}`;
}

async function seedFixture(receiptNo, normalExtracted, backfillExtracted) {
  const ins = await q(
    `INSERT INTO dart_disclosures
       (receipt_no, report_date, title, category, corp_name, stock_code, extracted, summary, dart_url, status)
     VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, $5::jsonb, 'summary', $6, 'sent')
     RETURNING id`,
    [receiptNo, REPORT_DATE, CORP, STOCK, JSON.stringify(normalExtracted), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`],
  );
  await q(
    `INSERT INTO dart_power_map_disclosures
       (receipt_no, report_date, title, category, corp_name, stock_code, extracted, dart_url)
     VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, $5::jsonb, $6)`,
    [receiptNo, REPORT_DATE, CORP, STOCK, JSON.stringify(backfillExtracted), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`],
  );
  return { id: ins.rows[0].id, receiptNo };
}

async function fetchExtracted(receiptNo) {
  const n = await q("SELECT extracted FROM dart_disclosures WHERE receipt_no = $1", [receiptNo]);
  const b = await q("SELECT extracted FROM dart_power_map_disclosures WHERE receipt_no = $1", [receiptNo]);
  return { normal: n.rows[0]?.extracted ?? null, backfill: b.rows[0]?.extracted ?? null };
}

async function snapshot(receiptNo) {
  const normal = await q("SELECT to_jsonb(t) AS row FROM dart_disclosures t WHERE receipt_no = $1", [receiptNo]);
  const backfill = await q("SELECT to_jsonb(t) AS row FROM dart_power_map_disclosures t WHERE receipt_no = $1", [receiptNo]);
  const corrections = await q("SELECT count(*)::int AS c FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1", [receiptNo]);
  const edges = await q(
    `SELECT count(*)::int AS c, COALESCE(md5(string_agg(x::text, '|' ORDER BY x::text)), '') AS h
       FROM (SELECT to_jsonb(t) AS x FROM dart_power_map_edges t WHERE receipt_no = $1) s`,
    [receiptNo],
  );
  const events = await q("SELECT count(*)::int AS c FROM dart_events WHERE receipt_no = $1", [receiptNo]);
  const ledger = await q(
    `SELECT (SELECT count(*)::int FROM company_bond_tranches) AS bond_tranches,
            (SELECT count(*)::int FROM company_capital_events) AS capital_events,
            (SELECT count(*)::int FROM company_capital_supplements) AS capital_supplements,
            (SELECT count(*)::int FROM company_equity_baselines) AS equity_baselines,
            (SELECT count(*)::int FROM dart_power_map_graph_snapshots) AS graph_snapshots`,
  );
  return {
    normalRow: normal.rows[0]?.row ?? null,
    backfillRow: backfill.rows[0]?.row ?? null,
    corrections: corrections.rows[0].c,
    edges: edges.rows[0],
    events: events.rows[0].c,
    ledger: ledger.rows[0],
  };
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
  return { status: res.status, json, text, durationMs: Date.now() - started };
}

function correctionRequest(path, fixture, body) {
  if (path === "reports") {
    return { path: `/api/admin/reports/${fixture.id}/extraction-corrections`, body };
  }
  const sourceType = path === "pm-disclosure" ? "disclosure" : "backfill";
  return {
    path: `/api/admin/power-map/disclosures/${encodeURIComponent(fixture.receiptNo)}/extraction-corrections?sourceType=${sourceType}`,
    body,
  };
}

/* ── case definitions: previous (stored primary) · corrected (request) · siblingPatch (sibling copy only) ── */

const INV = "에프식스 투자조합";
const baseNormal = (funding = 1_000_000_000) => ({
  fundingAmount: funding,
  historicalOnlyField: "일반-유지",
  recipientDetails: [{ name: INV, investmentAmount: funding, investmentRatio: 100 }],
});

const heldState = (candidateAmount) => ({
  fundingAmount: 1_000_000_000,
  recipientDetails: [{ name: "보류투자조합", investmentAmount: null, amountStatus: "HELD", allocationRowKey: "ROW-HELD-1" }],
  amountCandidates: [{ index: 0, name: "보류투자조합", candidateAmount, amountStatus: "HELD", allocationRowKey: "ROW-HELD-1" }],
});
const conflictState = (candidateAmount) => ({
  fundingAmount: 1_000_000_000,
  recipientDetails: [{ name: "충돌투자자", investmentAmount: null, amountStatus: "CONFLICT", allocationRowKey: "ROW-CONF-1" }],
  amountCandidates: [{ index: 0, name: "충돌투자자", candidateAmount, amountStatus: "CONFLICT", ownership: "INDIVIDUAL", allocationRowKey: "ROW-CONF-1" }],
});
const conflictWithAmount = () => ({
  fundingAmount: 1_000_000_000,
  recipientDetails: [{ name: "충돌금액투자자", investmentAmount: 100, amountStatus: "CONFLICT", allocationRowKey: "ROW-CONF-100" }],
  amountCandidates: [{ index: 0, name: "충돌금액투자자", candidateAmount: 100, amountStatus: "CONFLICT", ownership: "INDIVIDUAL", allocationRowKey: "ROW-CONF-100" }],
});
const heldWithAmount = () => ({
  fundingAmount: 1_000_000_000,
  recipientDetails: [{ name: "보류금액투자자", investmentAmount: 100, amountStatus: "HELD", allocationRowKey: "ROW-HELD-100" }],
  amountCandidates: [{ index: 0, name: "보류금액투자자", candidateAmount: 100, amountStatus: "HELD", allocationRowKey: "ROW-HELD-100" }],
});
const heldNoEvidence = () => ({
  fundingAmount: 1_000_000_000,
  recipientDetails: [{ name: "근거누락투자자", investmentAmount: null, amountStatus: "HELD", allocationRowKey: "ROW-NOCAND" }],
});
const unsupportedStatus = () => ({
  fundingAmount: 1_000_000_000,
  recipientDetails: [{ name: "상태오류투자자", investmentAmount: null, amountStatus: "PENDING", allocationRowKey: "ROW-PENDING" }],
  amountCandidates: [{ index: 0, name: "상태오류투자자", candidateAmount: 100, amountStatus: "HELD", allocationRowKey: "ROW-PENDING" }],
});
const keyMismatch = () => ({
  fundingAmount: 1_000_000_000,
  recipientDetails: [{ name: "키불일치투자자", amountStatus: "HELD", investmentAmount: null, allocationRowKey: "ROW-CURRENT-001" }],
  amountCandidates: [{ index: 0, name: "키불일치투자자", candidateAmount: 10_000_000_000, amountStatus: "HELD", allocationRowKey: "ROW-HISTORICAL-999" }],
});
const keyDuplicate = () => ({
  fundingAmount: 1_000_000_000,
  recipientDetails: [
    { name: "중복키투자자A", amountStatus: "HELD", investmentAmount: null, allocationRowKey: "ROW-DUP-1" },
    { name: "중복키투자자B", amountStatus: "HELD", investmentAmount: null, allocationRowKey: "ROW-DUP-1" },
  ],
  amountCandidates: [
    { index: 0, name: "중복키투자자A", candidateAmount: 100, amountStatus: "HELD", allocationRowKey: "ROW-DUP-1" },
    { index: 1, name: "중복키투자자B", candidateAmount: 200, amountStatus: "HELD", allocationRowKey: "ROW-DUP-1" },
  ],
});
const legacyRecord = () => ({
  fundingAmount: 150_000_000,
  legacyNote: "과거 노트",
  recipientDetails: [{ name: "과거 투자자", investmentAmount: 150_000_000, investmentRatio: 10, relationship: "계열회사" }],
});
const legacyCorrected = () => {
  const p = legacyRecord();
  return {
    ...p,
    legacyNote: "정정 노트",
    recipientDetails: [{ ...p.recipientDetails[0], relationship: "특수관계인" }],
  };
};
// F6-X: 입력은 정합(레거시 키 없는 HELD)이지만, 병합된 반대 사본이 물리 키를 되살려 최종 저장본이 위반이 된다.
const mergeKeylessHeld = (cand) => ({
  fundingAmount: 1_000_000_000,
  recipientDetails: [{ name: "병합신원 투자자", amountStatus: "HELD", investmentAmount: null }],
  amountCandidates: [{ index: 0, name: "병합신원 투자자", candidateAmount: cand, amountStatus: "HELD" }],
});
const mergeSiblingPatch = () => ({
  recipientDetails: [{ name: "병합신원 투자자", amountStatus: "HELD", investmentAmount: null, allocationRowKey: "ROW-SIBLING-KEY-1" }],
  amountCandidates: [{ index: 0, name: "병합신원 투자자", candidateAmount: 100, amountStatus: "HELD", allocationRowKey: "ROW-SIBLING-KEY-1" }],
});

function caseDefs() {
  const normal2 = baseNormal(1_000_000_000);
  const normal2b = {
    ...normal2,
    fundingAmount: 2_000_000_000,
    recipientDetails: [{ name: INV, investmentAmount: 2_000_000_000, investmentRatio: 100 }],
  };
  const zero = {
    ...baseNormal(1_000_000_000),
    fundingAmount: 0,
    recipientDetails: [{ name: INV, investmentAmount: 0, investmentRatio: 0 }],
  };
  const valid14 = {
    ...baseNormal(1_000_000_000),
    fundingAmount: 2_500_000_000,
    recipientDetails: [{ name: INV, investmentAmount: 2_500_000_000, investmentRatio: 100 }],
  };
  return [
    { caseId: "F6-01", title: "확정 정상(200)", previous: normal2, corrected: normal2b, expected: 200 },
    { caseId: "F6-02", title: "실제 0원(200, 0 보존)", previous: normal2, corrected: zero, expected: 200 },
    { caseId: "F6-03", title: "정합 HELD(200)", previous: heldState(500_000_000), corrected: heldState(600_000_000), expected: 200 },
    { caseId: "F6-04", title: "정합 CONFLICT(200)", previous: conflictState(100_000_000), corrected: conflictState(150_000_000), expected: 200 },
    { caseId: "F6-05", title: "HELD+100(400)", previous: normal2, corrected: heldWithAmount(), expected: 400 },
    { caseId: "F6-06", title: "CONFLICT+100(400)", previous: normal2, corrected: conflictWithAmount(), expected: 400 },
    { caseId: "F6-07", title: "HELD+근거 누락(400)", previous: normal2, corrected: heldNoEvidence(), expected: 400 },
    { caseId: "F6-08", title: "미지원 상태(400)", previous: normal2, corrected: unsupportedStatus(), expected: 400 },
    { caseId: "F6-09", title: "후보 물리 행 키 불일치(400)", previous: normal2, corrected: keyMismatch(), expected: 400 },
    { caseId: "F6-10", title: "키 중복/모호성(400)", previous: normal2, corrected: keyDuplicate(), expected: 400 },
    { caseId: "F6-11", title: "과거 데이터 비금액 필드 정정(200)", previous: legacyRecord(), corrected: legacyCorrected(), expected: 200 },
    { caseId: "F6-12", title: "실패 후 공시/backfill 변경 0", previous: normal2, corrected: heldWithAmount(), expected: 400, snapshotCase: true },
    { caseId: "F6-13", title: "실패 후 이력/파생 신규 변경 0", previous: normal2, corrected: keyMismatch(), expected: 400, snapshotCase: true },
    { caseId: "F6-14", title: "유효 정정 후 실제 DB 재조회 일치", previous: normal2, corrected: valid14, expected: 200, rereadCase: true },
    {
      caseId: "F6-15", title: "stale(409)", previous: normal2,
      stale: true,
      corrected: { ...normal2b },
      expected: 409,
    },
    { caseId: "F6-16", title: "인증/CSRF(401/403)", previous: normal2, corrected: normal2b, expected: "401/403/403", authCase: true },
    { caseId: "F6-X", title: "병합 후 최종 저장 객체 재검증(400)", previous: mergeKeylessHeld(100), corrected: mergeKeylessHeld(250), siblingPatch: mergeSiblingPatch(), expected: 400, finalPhase: true },
  ];
}

function pathVerify({ path, c, fixture, res, checks, previous, corrected }) {
  const add = (name, pass, detail) => checks.push({ name, pass: Boolean(pass), detail: detail === undefined ? null : detail });
  if (c.authCase) {
    add("F6-16 status set", res.authStatuses.join(",") === "401,403,403", res.authStatuses);
    return;
  }
  if (c.stale) {
    add("stale 409", res.status === 409, res.status);
    return;
  }
  add(`HTTP ${c.expected}`, res.status === c.expected, res.status);
  if (c.expected === 400) {
    if (c.finalPhase) {
      add("final phase message", typeof res.json?.error === "string" && res.json.error.includes("최종 저장값"), res.json?.error?.slice(0, 200));
      add("issue mentions physical key", Array.isArray(res.json?.amountStatusIssues)
        && res.json.amountStatusIssues.some((m) => m.includes("allocationRowKey") || m.includes("물리 키")), res.json?.amountStatusIssues);
    } else {
      add("amountStatusIssues non-empty", Array.isArray(res.json?.amountStatusIssues) && res.json.amountStatusIssues.length > 0,
        Array.isArray(res.json?.amountStatusIssues) ? res.json.amountStatusIssues.slice(0, 3) : null);
      add("input-phase message", typeof res.json?.error === "string"
        && res.json.error.startsWith("금액 상태 일관성 오류:")
        && !res.json.error.includes("최종 저장값"), res.json?.error?.slice(0, 160));
    }
  }
}

async function runOne(path, pathIdx, c, csrfToken) {
  const receiptNo = nextReceipt(pathIdx);
  const previous = clone(c.previous);
  const corrected = clone(c.corrected);
  const siblingPatch = c.siblingPatch ? clone(c.siblingPatch) : null;
  // sibling copy: carries an extra field that must survive merges; may carry a newer physical identity (F6-X).
  const sibling = { ...clone(previous), siblingOnlyField: "keep-sibling", ...(siblingPatch || {}) };
  // reports·pm-disclosure: primary = normal, sibling = backfill. pm-backfill: primary = backfill, sibling = normal.
  const normalExtracted = path === "pm-backfill" ? sibling : previous;
  const backfillExtracted = path === "pm-backfill" ? previous : sibling;
  const fixture = await seedFixture(receiptNo, normalExtracted, backfillExtracted);

  const checks = [];
  const add = (name, pass, detail) => checks.push({ name, pass: Boolean(pass), detail: detail === undefined ? null : detail });
  const req = correctionRequest(path, fixture, { previousExtracted: previous, extracted: corrected, reason: REASON });
  let entry = { path, caseId: c.caseId, title: c.title, expectedStatus: c.expected, receiptNo };

  if (c.authCase) {
    const authStatuses = [];
    const r1 = await httpCall({ path: req.path, body: req.body, auth: false, csrf: false });
    const r2 = await httpCall({ path: req.path, body: req.body, auth: true, csrf: false });
    const r3 = await httpCall({ path: req.path, body: req.body, auth: true, csrf: true, csrfToken: "invalid-csrf-token" });
    authStatuses.push(r1.status, r2.status, r3.status);
    const res = { authStatuses, statuses: [r1.status, r2.status, r3.status] };
    pathVerify({ path, c, fixture, res, checks, previous, corrected });
    const ex = await fetchExtracted(receiptNo);
    add("DB unchanged after 401/403", sameJson(ex.normal, normalExtracted) && sameJson(ex.backfill, backfillExtracted), null);
    const hist = await q("SELECT count(*)::int AS c FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1", [receiptNo]);
    add("history unchanged", hist.rows[0].c === 0, hist.rows[0].c);
    entry = { ...entry, status: authStatuses.join("/"), checks, pass: checks.every((x) => x.pass), durationMs: r1.durationMs + r2.durationMs + r3.durationMs };
    return entry;
  }

  let body = req.body;
  if (c.stale) {
    body = { ...req.body, previousExtracted: { ...previous, fundingAmount: 999 } };
  }
  let before = null;
  if (c.snapshotCase) {
    await new Promise((r) => setTimeout(r, 350));
    before = await snapshot(receiptNo);
  }
  const res = await httpCall({ path: req.path, body, auth: true, csrf: true, csrfToken });
  const rec = {
    status: res.status,
    durationMs: res.durationMs,
    error: typeof res.json?.error === "string" ? res.json.error.slice(0, 400) : null,
    amountStatusIssues: Array.isArray(res.json?.amountStatusIssues) ? res.json.amountStatusIssues.slice(0, 6) : null,
  };
  pathVerify({ path, c, fixture, res: { ...rec, status: res.status, json: res.json }, checks, previous, corrected });

  if (c.expected === 400 || c.expected === 409) {
    const ex = await fetchExtracted(receiptNo);
    const hist = await q("SELECT count(*)::int AS c FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1", [receiptNo]);
    add("no history written", hist.rows[0].c === 0, hist.rows[0].c);
    add("disclosure/backfill unchanged", sameJson(ex.normal, normalExtracted) && sameJson(ex.backfill, backfillExtracted), null);
    if (c.snapshotCase) {
      const after = await snapshot(receiptNo);
      add("F6-12/13 snapshot identical (rows, corrections, edges, events, ledger)",
        canon(before) === canon(after),
        { before: summarizeSnapshot(before), after: summarizeSnapshot(after) });
    }
  }

  const primaryOf = (ex) => (path === "pm-backfill" ? ex.backfill : ex.normal);
  const siblingOf = (ex) => (path === "pm-backfill" ? ex.normal : ex.backfill);
  if (c.caseId === "F6-01") {
    const ex = await fetchExtracted(receiptNo);
    const pr = primaryOf(ex); const sb = siblingOf(ex);
    add("DB primary fundingAmount 2B", pr.fundingAmount === 2_000_000_000, pr.fundingAmount);
    add("DB primary recipient 2B", pr.recipientDetails?.[0]?.investmentAmount === 2_000_000_000, pr.recipientDetails?.[0]);
    add("DB sibling fundingAmount 2B", sb.fundingAmount === 2_000_000_000, sb.fundingAmount);
    add("DB sibling extra field kept", sb.siblingOnlyField === "keep-sibling", sb.siblingOnlyField);
  }
  if (c.caseId === "F6-02") {
    const ex = await fetchExtracted(receiptNo);
    add("DB normal 0 preserved", ex.normal.fundingAmount === 0 && ex.normal.recipientDetails?.[0]?.investmentAmount === 0,
      { fundingAmount: ex.normal.fundingAmount, inv: ex.normal.recipientDetails?.[0]?.investmentAmount });
    add("DB backfill 0 preserved", ex.backfill.fundingAmount === 0 && ex.backfill.recipientDetails?.[0]?.investmentAmount === 0,
      { fundingAmount: ex.backfill.fundingAmount, inv: ex.backfill.recipientDetails?.[0]?.investmentAmount });
    add("DB 0 not null", ex.normal.recipientDetails?.[0]?.investmentAmount !== null && ex.normal.recipientDetails?.[0]?.investmentAmount !== undefined, null);
  }
  if (c.caseId === "F6-03") {
    const ex = await fetchExtracted(receiptNo);
    const pr = primaryOf(ex); const sb = siblingOf(ex);
    add("DB primary HELD consistent", pr.recipientDetails?.[0]?.amountStatus === "HELD"
      && pr.recipientDetails?.[0]?.investmentAmount === null
      && pr.amountCandidates?.[0]?.candidateAmount === 600_000_000,
      { row: pr.recipientDetails?.[0], candidates: pr.amountCandidates });
    add("DB sibling HELD consistent", sb.recipientDetails?.[0]?.amountStatus === "HELD"
      && sb.recipientDetails?.[0]?.investmentAmount === null
      && sb.amountCandidates?.[0]?.candidateAmount === 600_000_000
      && sb.siblingOnlyField === "keep-sibling",
      { row: sb.recipientDetails?.[0], candidates: sb.amountCandidates, extra: sb.siblingOnlyField });
  }
  if (c.caseId === "F6-04") {
    const ex = await fetchExtracted(receiptNo);
    const pr = primaryOf(ex); const sb = siblingOf(ex);
    add("DB primary CONFLICT consistent", pr.recipientDetails?.[0]?.amountStatus === "CONFLICT"
      && pr.recipientDetails?.[0]?.investmentAmount === null
      && pr.amountCandidates?.[0]?.amountStatus === "CONFLICT"
      && pr.amountCandidates?.[0]?.candidateAmount === 150_000_000,
      { row: pr.recipientDetails?.[0], candidates: pr.amountCandidates });
    add("DB sibling CONFLICT consistent", sb.recipientDetails?.[0]?.amountStatus === "CONFLICT"
      && sb.recipientDetails?.[0]?.investmentAmount === null
      && sb.amountCandidates?.[0]?.candidateAmount === 150_000_000,
      { row: sb.recipientDetails?.[0], candidates: sb.amountCandidates });
  }
  if (c.caseId === "F6-11") {
    const ex = await fetchExtracted(receiptNo);
    const pr = primaryOf(ex); const sb = siblingOf(ex);
    add("DB primary legacy non-amount updated", pr.legacyNote === "정정 노트"
      && pr.recipientDetails?.[0]?.relationship === "특수관계인"
      && pr.recipientDetails?.[0]?.investmentAmount === 150_000_000,
      { legacyNote: pr.legacyNote, row: pr.recipientDetails?.[0] });
    add("DB sibling legacy non-amount updated", sb.legacyNote === "정정 노트"
      && sb.recipientDetails?.[0]?.relationship === "특수관계인"
      && sb.recipientDetails?.[0]?.investmentAmount === 150_000_000
      && sb.siblingOnlyField === "keep-sibling",
      { legacyNote: sb.legacyNote, row: sb.recipientDetails?.[0] });
  }
  if (c.rereadCase) {
    // 신규 연결(다른 세션)로 실제 DB 재조회 — 응답 객체가 아닌 커밋 저장본을 확인한다.
    const n = await freshQuery("SELECT extracted FROM dart_disclosures WHERE receipt_no = $1", [receiptNo]);
    const b = await freshQuery("SELECT extracted FROM dart_power_map_disclosures WHERE receipt_no = $1", [receiptNo]);
    const freshNormal = n.rows[0]?.extracted;
    const freshBackfill = b.rows[0]?.extracted;
    const expectedPrimary = corrected;
    const expectedSibling = { ...clone(corrected), siblingOnlyField: "keep-sibling" };
    if (path === "pm-backfill") {
      add("fresh DB backfill==corrected", sameJson(freshBackfill, expectedPrimary), null);
      add("fresh DB normal==merged", sameJson(freshNormal, expectedSibling), { got: freshNormal, want: expectedSibling });
      add("fresh DB amounts", freshBackfill.fundingAmount === 2_500_000_000 && freshNormal.fundingAmount === 2_500_000_000
        && freshNormal.recipientDetails?.[0]?.investmentAmount === 2_500_000_000, null);
    } else {
      add("fresh DB normal==corrected", sameJson(freshNormal, expectedPrimary), null);
      add("fresh DB backfill==merged", sameJson(freshBackfill, expectedSibling), { got: freshBackfill, want: expectedSibling });
      add("fresh DB amounts", freshNormal.fundingAmount === 2_500_000_000 && freshBackfill.fundingAmount === 2_500_000_000
        && freshBackfill.recipientDetails?.[0]?.investmentAmount === 2_500_000_000, null);
    }
    const histPath = path === "reports"
      ? `/api/admin/reports/${fixture.id}/extraction-corrections`
      : `/api/admin/power-map/disclosures/${encodeURIComponent(receiptNo)}/extraction-corrections`;
    const h = await httpCall({ method: "GET", path: histPath, auth: true, csrf: false, csrfToken });
    const rows = Array.isArray(h.json) ? h.json : [];
    add("history GET 200 with 1 row", h.status === 200 && rows.length === 1, { status: h.status, length: rows.length });
    add("history previous/corrected/reason match", rows.length === 1
      && sameJson(rows[0].previousExtracted, previous)
      && sameJson(rows[0].correctedExtracted, corrected)
      && rows[0].reason === REASON, rows[0] ? { reason: rows[0].reason } : null);
    add("response extracted amount matches", res.status === 200 && res.json?.extracted?.fundingAmount === 2_500_000_000,
      res.json?.extracted?.fundingAmount ?? null);
  }

  entry = { ...entry, status: res.status, durationMs: res.durationMs, response: rec, checks, pass: checks.every((x) => x.pass) };
  return entry;
}

function summarizeSnapshot(s) {
  return {
    corrections: s.corrections,
    edges: s.edges,
    events: s.events,
    ledger: s.ledger,
    normalRowHash: createHash("sha256").update(canon(s.normalRow)).digest("hex").slice(0, 16),
    backfillRowHash: createHash("sha256").update(canon(s.backfillRow)).digest("hex").slice(0, 16),
  };
}

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q(
    "INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'f6-csrf', $2)",
    [HASH, new Date("2199-01-01T00:00:00.000Z")],
  );
  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
  const startedAt = new Date().toISOString();
  try {
    const s = await httpCall({ method: "GET", path: "/api/admin/auth/session", auth: true, csrf: false });
    const csrfToken = s.json?.csrfToken;
    if (s.status !== 200 || typeof csrfToken !== "string") throw new Error(`session bootstrap failed: ${s.status} ${s.text.slice(0, 200)}`);
    const paths = [
      { path: "reports", idx: "1" },
      { path: "pm-disclosure", idx: "2" },
      { path: "pm-backfill", idx: "3" },
    ];
    for (const { path, idx } of paths) {
      for (const c of caseDefs()) {
        const entry = await runOne(path, idx, c, csrfToken);
        results.push(entry);
        console.log(`${entry.pass ? "PASS" : "FAIL"} ${path} ${entry.caseId} ${entry.title} → ${entry.status} (${entry.durationMs}ms)` +
          (entry.pass ? "" : ` checks=${JSON.stringify(entry.checks.filter((x) => !x.pass))}`));
      }
    }
  } finally {
    if (typeof server.closeAllConnections === "function") server.closeAllConnections();
    await new Promise((resolve, reject) => server.close((err) => (err ? reject(err) : resolve())));
    await client.end();
    const summary = {
      total: results.length,
      pass: results.filter((r) => r.pass).length,
      fail: results.filter((r) => !r.pass).length,
      byPath: Object.fromEntries(["reports", "pm-disclosure", "pm-backfill"].map((p) => [
        p,
        { total: results.filter((r) => r.path === p).length, pass: results.filter((r) => r.path === p && r.pass).length },
      ])),
    };
    writeFileSync(OUT, JSON.stringify({ tree: TREE, startedAt, finishedAt: new Date().toISOString(), summary, results }, null, 2) + "\n");
    console.log("SUMMARY", JSON.stringify(summary));
  }
}

await main().then(() => {
  const failed = results.some((r) => !r.pass);
  process.exit(failed ? 1 : 0);
}).catch((error) => {
  try {
    writeFileSync(OUT, JSON.stringify({ tree: TREE, error: String(error && error.stack || error), results }, null, 2) + "\n");
  } catch {}
  console.error(error);
  process.exit(2);
});
