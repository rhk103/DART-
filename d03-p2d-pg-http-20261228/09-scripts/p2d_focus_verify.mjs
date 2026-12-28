// P2-D focused real PG18 + HTTP verification for admin-correction & power-map.
// Run with cwd = <tree>/artifacts/api-server, env P2D_TREE=<tree>, P2D_FOCUS_OUT=<path>.
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { writeFileSync } from "node:fs";
import { createRequire } from "node:module";

const TREE = process.env.P2D_TREE;
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const OUT = process.env.P2D_FOCUS_OUT;
const app = (await import(`file://${TREE}/artifacts/api-server/dist/app.mjs`)).default;
// Mock only the primary-market stock list endpoint (same technique as admin-power-map-api.test.mjs),
// so 654321 is classified as a company while all egress stays blocked by the guard.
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

const TOKEN = "p2d-focus-session";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const RECEIPT_1 = "20991231focus-normal-1";
const RECEIPT_2 = "20991231focus-normal-2";
const RECEIPT_PM_ONLY = "20991231focus-pm-only";
const BASE_DATE = "2099-12-30";
const results = [];
let client;

function stamp(started) { return Date.now() - started; }

async function call(label, { method = "GET", path, body, auth = true, csrf = true, csrfToken }) {
  const headers = {};
  if (auth) headers.cookie = COOKIE;
  if (body !== undefined) headers["content-type"] = "application/json";
  if (csrf && csrfToken) headers["x-csrf-token"] = csrfToken;
  const started = Date.now();
  let status = null, json = null, text = "";
  try {
    const res = await fetch(`${baseUrl}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    status = res.status;
    text = await res.text();
    try { json = text ? JSON.parse(text) : null; } catch { json = null; }
    results.push({
      label, method, path, status, durationMs: stamp(started),
      requestKeys: body && typeof body === "object" ? Object.keys(body) : undefined,
      responseSummary: summarize(json, text),
    });
    return { status, json, text };
  } catch (error) {
    results.push({ label, method, path, status: null, durationMs: stamp(started), error: String(error && error.message || error) });
    throw error;
  }
}

function summarize(json, text) {
  if (!json || typeof json !== "object") return text.slice(0, 300);
  const out = {};
  for (const key of ["error", "message", "amountStatusIssues", "fundingAmount", "id", "receiptNo", "status", "totalConnections"]) {
    if (json[key] !== undefined) out[key] = json[key];
  }
  if (json.extracted && typeof json.extracted === "object") {
    out.extracted = {
      fundingAmount: json.extracted.fundingAmount ?? null,
      recipientDetails: Array.isArray(json.extracted.recipientDetails)
        ? json.extracted.recipientDetails.map((r) => ({
          name: r?.name ?? null, investmentAmount: r?.investmentAmount ?? null,
          amountStatus: r?.amountStatus ?? undefined, allocationRowKey: r?.allocationRowKey ?? undefined,
        }))
        : null,
      historicalOnlyField: json.extracted.historicalOnlyField ?? undefined,
      historicalBackfill: json.extracted.historicalBackfill ?? undefined,
      amountCandidates: Array.isArray(json.extracted.amountCandidates) ? json.extracted.amountCandidates.length : undefined,
    };
  }
  if (Array.isArray(json)) out.length = json.length;
  if (Array.isArray(json.nodes)) out.nodeNames = json.nodes.map((n) => n.name).slice(0, 12);
  if (Array.isArray(json.edges)) out.edgeCount = json.edges.length;
  return out;
}

let baseUrl = "";

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await client.query(
    "INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'p2d-focus-csrf', $2)",
    [HASH, new Date("2199-01-01T00:00:00.000Z")],
  );
  const initial1 = {
    fundingAmount: 1000000,
    historicalOnlyField: "keep-report",
    recipientDetails: [{ name: "포커스 인수인", investmentAmount: 1000000, investmentRatio: 100 }],
  };
  const initial2 = {
    fundingAmount: 5000000,
    recipientDetails: [{ name: "두번째 인수인", investmentAmount: 5000000 }],
  };
  const ins1 = await client.query(
    `INSERT INTO dart_disclosures
       (receipt_no, report_date, title, category, corp_name, stock_code, extracted, summary, dart_url, status)
     VALUES ($1, $2, '유상증자 결정', '유상증자', 'P2D 포커스 검증 법인', '654321', $3::jsonb, 'summary', $4, 'sent')
     RETURNING id`,
    [RECEIPT_1, BASE_DATE, JSON.stringify(initial1), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${RECEIPT_1}`],
  );
  const id1 = ins1.rows[0].id;
  const ins2 = await client.query(
    `INSERT INTO dart_disclosures
       (receipt_no, report_date, title, category, corp_name, stock_code, extracted, summary, dart_url, status)
     VALUES ($1, $2, '유상증자 결정', '유상증자', 'P2D 포커스 검증 법인', '654321', $3::jsonb, 'summary', $4, 'sent')
     RETURNING id`,
    [RECEIPT_2, BASE_DATE, JSON.stringify(initial2), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${RECEIPT_2}`],
  );
  const id2 = ins2.rows[0].id;
  await client.query(
    `INSERT INTO dart_power_map_disclosures
       (receipt_no, report_date, title, category, corp_name, stock_code, extracted, dart_url)
     VALUES ($1, $2, '유상증자 결정', '유상증자', 'P2D 포커스 검증 법인', '654321', $3::jsonb, $4)`,
    [RECEIPT_1, BASE_DATE, JSON.stringify({ ...initial1, historicalBackfill: "keep-backfill" }), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${RECEIPT_1}`],
  );
  await client.query(
    `INSERT INTO dart_power_map_disclosures
       (receipt_no, report_date, title, category, corp_name, stock_code, extracted, dart_url)
     VALUES ($1, $2, '유상증자 결정', '유상증자', 'P2D 포커스 검증 법인', '654321', $3::jsonb, $4)`,
    [RECEIPT_2, BASE_DATE, JSON.stringify({ ...initial2, historicalBackfill: "keep-backfill-2" }), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${RECEIPT_2}`],
  );
  await client.query(
    `INSERT INTO dart_power_map_disclosures
       (receipt_no, report_date, title, category, corp_name, stock_code, extracted, dart_url)
     VALUES ($1, $2, '유상증자 결정', '유상증자', 'P2D 포커스 백필 법인', '654321', $3::jsonb, $4)`,
    [RECEIPT_PM_ONLY, BASE_DATE, JSON.stringify({ recipientDetails: [{ name: "백필 투자자", investmentAmount: 500000 }] }), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${RECEIPT_PM_ONLY}`],
  );

  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  const addr = server.address();
  baseUrl = `http://127.0.0.1:${addr.port}`;
  try {
    const sessionRes = await fetch(`${baseUrl}/api/admin/auth/session`, { headers: { cookie: COOKIE } });
    const session = await sessionRes.json();
    const csrfToken = session.csrfToken;
    results.push({ label: "session", status: sessionRes.status, csrfTokenPresent: typeof csrfToken === "string" });

    const reportPath = (id) => `/api/admin/reports/${id}/extraction-corrections`;
    const pmPath = (receipt, sourceType = "disclosure") =>
      `/api/admin/power-map/disclosures/${encodeURIComponent(receipt)}/extraction-corrections?sourceType=${sourceType}`;

    // --- 1) admin reports correction route ---
    const valid1 = {
      ...initial1,
      fundingAmount: 2000000,
      recipientDetails: [{ name: "포커스 인수인", investmentAmount: 2000000, investmentRatio: 100 }],
    };
    const body1 = { previousExtracted: initial1, extracted: valid1, reason: "원문에서 인수 금액을 다시 확인" };

    await call("reports.noAuth", { method: "POST", path: reportPath(id1), body: body1, auth: false, csrf: false });
    await call("reports.noCsrf", { method: "POST", path: reportPath(id1), body: body1, csrf: false });
    await call("reports.notFound", { method: "POST", path: reportPath(999999), body: body1, csrfToken });
    await call("reports.unchanged", {
      method: "POST", path: reportPath(id1), csrfToken,
      body: { previousExtracted: initial1, extracted: initial1, reason: "아무 변화도 없는 정정 요청" },
    });
    await call("reports.staleConflict", {
      method: "POST", path: reportPath(id1), csrfToken,
      body: { ...body1, previousExtracted: { ...initial1, fundingAmount: 999 } },
    });
    await call("reports.invalidStatus400", {
      method: "POST", path: reportPath(id1), csrfToken,
      body: {
        previousExtracted: initial1,
        extracted: { ...initial1, recipientDetails: [{ name: "포커스 인수인", amountStatus: "PENDING", investmentAmount: null }] },
        reason: "잘못된 금액 상태 값 검증 확인",
      },
    });
    await call("reports.heldWithAmount400", {
      method: "POST", path: reportPath(id1), csrfToken,
      body: {
        previousExtracted: initial1,
        extracted: { ...initial1, recipientDetails: [{ name: "포커스 인수인", amountStatus: "HELD", investmentAmount: 100, allocationRowKey: "r1" }], amountCandidates: [{ name: "포커스 인수인", amountStatus: "HELD", candidateAmount: null, allocationRowKey: "r1" }] },
        reason: "보류 상태와 금액 동시 존재 검증 확인",
      },
    });
    await call("reports.candidateMissing400", {
      method: "POST", path: reportPath(id1), csrfToken,
      body: {
        previousExtracted: initial1,
        extracted: { ...initial1, recipientDetails: [{ name: "포커스 인수인", amountStatus: "HELD", investmentAmount: null, allocationRowKey: "r1" }], amountCandidates: [] },
        reason: "amountCandidates 대응 근거 누락 검증",
      },
    });
    const validRes = await call("reports.validNormal200", { method: "POST", path: reportPath(id1), csrfToken, body: body1 });
    if (validRes.status === 200) {
      await call("reports.dbBackfillAfterValid", { method: "GET", path: reportPath(id1), csrfToken });
    }
    const dbAfterValid = (await client.query("SELECT extracted FROM dart_disclosures WHERE id = $1", [id1])).rows[0]?.extracted;
    const pmDbAfterValid = (await client.query("SELECT extracted FROM dart_power_map_disclosures WHERE receipt_no = $1", [RECEIPT_1])).rows[0]?.extracted;
    results.push({
      label: "reports.dbStateAfterValid",
      reportFundingAmount: dbAfterValid?.fundingAmount ?? null,
      reportRecipientAmount: dbAfterValid?.recipientDetails?.[0]?.investmentAmount ?? null,
      reportHistoricalOnlyField: dbAfterValid?.historicalOnlyField ?? null,
      backfillFundingAmount: pmDbAfterValid?.fundingAmount ?? null,
      backfillRecipientAmount: pmDbAfterValid?.recipientDetails?.[0]?.investmentAmount ?? null,
      backfillHistoricalBackfill: pmDbAfterValid?.historicalBackfill ?? null,
    });

    // P1-D valid HELD correction (requires matching amountCandidates evidence).
    const previousForHeld = dbAfterValid;
    const heldExtracted = {
      ...dbAfterValid,
      fundingAmount: 2000000,
      recipientDetails: [{ name: "포커스 인수인", amountStatus: "HELD", investmentAmount: null, allocationRowKey: "r1" }],
      amountCandidates: [{ name: "포커스 인수인", amountStatus: "HELD", candidateAmount: null, allocationRowKey: "r1" }],
    };
    const heldRes = await call("reports.validHeldConsistent", {
      method: "POST", path: reportPath(id1), csrfToken,
      body: { previousExtracted: previousForHeld, extracted: heldExtracted, reason: "보류 상태 정합 정정 검증" },
    });
    if (heldRes.status === 200) {
      results.push({
        label: "reports.heldPersisted",
        amountStatus: heldRes.json?.extracted?.recipientDetails?.[0]?.amountStatus ?? null,
        investmentAmount: heldRes.json?.extracted?.recipientDetails?.[0]?.investmentAmount ?? null,
        amountCandidates: heldRes.json?.extracted?.amountCandidates?.length ?? null,
      });
    }

    // --- 2) power-map correction route ---
    const pmCurrentBefore = (await client.query("SELECT extracted FROM dart_disclosures WHERE id = $1", [id1])).rows[0]?.extracted;
    results.push({
      label: "pm.currentBeforeValid",
      fundingAmount: pmCurrentBefore?.fundingAmount ?? null,
      recipientAmount: pmCurrentBefore?.recipientDetails?.[0]?.investmentAmount ?? null,
      recipientStatus: pmCurrentBefore?.recipientDetails?.[0]?.amountStatus ?? null,
      historicalBackfill: pmCurrentBefore?.historicalBackfill ?? null,
    });
    const pmValidExtracted = {
      ...pmCurrentBefore,
      fundingAmount: 3000000,
      recipientDetails: [{ name: "포커스 인수인", investmentAmount: 3000000, investmentRatio: 100 }],
    };
    delete pmValidExtracted.amountCandidates;
    const pmBody = {
      previousExtracted: pmCurrentBefore,
      extracted: pmValidExtracted,
      reason: "세력지도 원천 정정 금액 재확인",
    };
    await call("pm.noAuth", { method: "POST", path: pmPath(RECEIPT_1), body: pmBody, auth: false, csrf: false });
    await call("pm.noCsrf", { method: "POST", path: pmPath(RECEIPT_1), body: pmBody, csrf: false });
    await call("pm.notFound", { method: "POST", path: pmPath("20991231focus-missing"), body: pmBody, csrfToken });
    await call("pm.unchanged", {
      method: "POST", path: pmPath(RECEIPT_1), csrfToken,
      body: { previousExtracted: pmCurrentBefore, extracted: pmCurrentBefore, reason: "변화 없는 세력지도 정정 요청" },
    });
    await call("pm.staleConflict", {
      method: "POST", path: pmPath(RECEIPT_1), csrfToken,
      body: { ...pmBody, previousExtracted: { ...pmCurrentBefore, fundingAmount: 777 } },
    });
    const pmValidRes = await call("pm.valid200", { method: "POST", path: pmPath(RECEIPT_1), csrfToken, body: pmBody });
    const dbAfterPmValid = (await client.query("SELECT extracted FROM dart_disclosures WHERE id = $1", [id1])).rows[0]?.extracted;
    const backfillAfterPmValid = (await client.query("SELECT extracted FROM dart_power_map_disclosures WHERE receipt_no = $1", [RECEIPT_1])).rows[0]?.extracted;
    results.push({
      label: "pm.dbStateAfterValid",
      reportFundingAmount: dbAfterPmValid?.fundingAmount ?? null,
      reportRecipientAmount: dbAfterPmValid?.recipientDetails?.[0]?.investmentAmount ?? null,
      backfillFundingAmount: backfillAfterPmValid?.fundingAmount ?? null,
      backfillHistoricalBackfill: backfillAfterPmValid?.historicalBackfill ?? null,
    });
    await call("pm.graphGet200", {
      path: `/api/admin/power-map?dateFrom=2099-12-30&dateTo=2099-12-30`,
    });
    await call("pm.subjectSearchGet200", { path: `/api/admin/power-map/subject-search?q=${encodeURIComponent("P2D 포커스")}` });

    // Power-map route P1-D consistency check on report 2 (expected to be validated if P1-D applies here too).
    const pm2Current = (await client.query("SELECT extracted FROM dart_disclosures WHERE id = $1", [id2])).rows[0]?.extracted;
    const pm2Invalid = {
      ...pm2Current,
      recipientDetails: [{ name: "두번째 인수인", amountStatus: "HELD", investmentAmount: 100, allocationRowKey: "r2" }],
      amountCandidates: [{ name: "두번째 인수인", amountStatus: "HELD", candidateAmount: null, allocationRowKey: "r2" }],
    };
    const pmInvalidRes = await call("pm.invalidAmountStatus", {
      method: "POST", path: pmPath(RECEIPT_2), csrfToken,
      body: { previousExtracted: pm2Current, extracted: pm2Invalid, reason: "세력지도 금액 상태 일관성 검증 확인" },
    });
    results.push({
      label: "pm.invalidAmountStatusVerdict",
      status: pmInvalidRes.status,
      rejected400: pmInvalidRes.status === 400,
      acceptedWithoutValidation: pmInvalidRes.status === 200,
      amountStatusIssues: Array.isArray(pmInvalidRes.json?.amountStatusIssues) ? pmInvalidRes.json.amountStatusIssues : null,
    });
  } finally {
    if (typeof server.closeAllConnections === "function") server.closeAllConnections();
    await new Promise((resolve, reject) => server.close((error) => error ? reject(error) : resolve()));
    await client.end();
    writeFileSync(OUT, JSON.stringify({
      tree: TREE,
      finishedAt: new Date().toISOString(),
      results,
    }, null, 2) + "\n");
  }
}

await main().then(() => process.exit(0)).catch((error) => {
  try {
    writeFileSync(OUT, JSON.stringify({ tree: TREE, error: String(error && error.stack || error), results }, null, 2) + "\n");
  } catch {}
  console.error(error);
  process.exit(1);
});
