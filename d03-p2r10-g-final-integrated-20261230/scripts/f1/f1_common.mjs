// D-03 P2-R1-D — shared harness helpers for F1 real PG18.7 + real HTTP verification.
// No operation DB, no external egress (preload guard), no real telegram sends.
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { readFileSync, existsSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";

export const TREE = process.env.F1_TREE;
export const OUT_DIR = process.env.F1_OUT_DIR;
export const RUN_DIR = process.env.F1_RUN_DIR;
export const PORT = Number(process.env.F1_PORT);

const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
export const pg = requireFromTree("pg");

export function appUrl() {
  return process.env.DATABASE_URL;
}
export function superConfig() {
  return { host: RUN_DIR, port: PORT, user: "postgres", database: "r10g_test" };
}

export async function freshQuery(sql, params = [], clientConfig = null) {
  const cfg = clientConfig || { connectionString: appUrl() };
  const c = new pg.Client(cfg);
  await c.connect();
  try { return await c.query(sql, params); } finally { await c.end(); }
}

export async function superExec(sql, params = []) {
  return freshQuery(sql, params, superConfig());
}

export function clone(v) { return JSON.parse(JSON.stringify(v)); }
export function stable(v) {
  if (Array.isArray(v)) return v.map(stable);
  if (v && typeof v === "object") {
    return Object.fromEntries(Object.keys(v).sort().map((k) => [k, stable(v[k])]));
  }
  return v;
}
export const canon = (v) => JSON.stringify(stable(v));
export const sameJson = (a, b) => canon(a) === canon(b);
export function hash(v) {
  return createHash("sha256").update(typeof v === "string" ? v : canon(v)).digest("hex");
}

/** Install only the primary-market stock list mock used by earlier harnesses (loopback-free, no external egress). */
export function installFetchMock() {
  const originalFetch = globalThis.fetch.bind(globalThis);
  globalThis.fetch = async (input, init) => {
    let url;
    try { url = input instanceof URL ? input : new URL(typeof input === "string" ? input : input.url); } catch { url = null; }
    if (url) {
      const market = url.pathname.match(/^\/api\/stocks\/marketValue\/(KOSPI|KOSDAQ)$/)?.[1];
      if (market) {
        const codes = market === "KOSPI" ? ["654321", "654401"] : ["654322", "654402"];
        return new Response(JSON.stringify({ page: 1, pageSize: 100, totalCount: codes.length, stocks: codes.map((itemCode) => ({ itemCode })) }), {
          status: 200, headers: { "content-type": "application/json" },
        });
      }
    }
    return originalFetch(input, init);
  };
}

export async function startAppServer({ adminDist = null } = {}) {
  if (adminDist) process.env.DART_ADMIN_DIST_DIR = adminDist;
  const app = (await import(`file://${TREE}/artifacts/api-server/dist/app.mjs`)).default;
  installFetchMock();
  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  const baseUrl = `http://127.0.0.1:${server.address().port}`;
  return {
    server, baseUrl,
    async close() {
      if (typeof server.closeAllConnections === "function") server.closeAllConnections();
      await new Promise((resolve, reject) => server.close((err) => (err ? reject(err) : resolve())));
    },
  };
}

export const TOKEN = "r3b-session-token";
export const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
export function tokenHash() { return createHash("sha256").update(TOKEN).digest("hex"); }

export async function createSession(dbClient) {
  await dbClient.query(
    "INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, $2, $3)",
    [tokenHash(), "r3b-csrf", new Date("2199-01-01T00:00:00.000Z")],
  );
}

export async function httpCall(baseUrl, { method = "POST", path, body, auth = true, csrf = true, csrfToken, headers: extraHeaders }) {
  const headers = { ...(extraHeaders || {}) };
  if (auth) headers.cookie = COOKIE;
  if (body !== undefined) headers["content-type"] = "application/json";
  if (csrf && csrfToken) headers["x-csrf-token"] = csrfToken;
  const started = Date.now();
  const res = await fetch(`${baseUrl}${path}`, {
    method, headers, body: body === undefined ? undefined : JSON.stringify(body),
    signal: AbortSignal.timeout(60000),
  });
  const text = await res.text();
  let json = null;
  try { json = text ? JSON.parse(text) : null; } catch { json = null; }
  return { status: res.status, json, text, durationMs: Date.now() - started };
}

export const CORP = "알디 검증 법인";
export const STOCK = "654321";
export const REPORT_DATE = "2099-12-27";
export const REASON = "R1-D 검증용 정정 사유 — 원문 대조 확인";

export async function seedFixture(client, receiptNo, normalExtracted, backfillExtracted) {
  const ins = await client.query(
    `INSERT INTO dart_disclosures
       (receipt_no, report_date, title, category, corp_name, stock_code, extracted, summary, dart_url, status)
     VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, $5::jsonb, 'summary', $6, 'sent')
     RETURNING id`,
    [receiptNo, REPORT_DATE, CORP, STOCK, JSON.stringify(normalExtracted), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`],
  );
  await client.query(
    `INSERT INTO dart_power_map_disclosures
       (receipt_no, report_date, title, category, corp_name, stock_code, extracted, dart_url)
     VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, $5::jsonb, $6)`,
    [receiptNo, REPORT_DATE, CORP, STOCK, JSON.stringify(backfillExtracted), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`],
  );
  return { id: ins.rows[0].id, receiptNo };
}

export async function fetchExtracted(client, receiptNo) {
  const n = await client.query("SELECT extracted FROM dart_disclosures WHERE receipt_no = $1", [receiptNo]);
  const b = await client.query("SELECT extracted FROM dart_power_map_disclosures WHERE receipt_no = $1", [receiptNo]);
  return { normal: n.rows[0]?.extracted ?? null, backfill: b.rows[0]?.extracted ?? null };
}

export async function snapshot(client, receiptNo) {
  const normal = await client.query("SELECT to_jsonb(t) AS row FROM dart_disclosures t WHERE receipt_no = $1", [receiptNo]);
  const backfill = await client.query("SELECT to_jsonb(t) AS row FROM dart_power_map_disclosures t WHERE receipt_no = $1", [receiptNo]);
  const corrections = await client.query("SELECT count(*)::int AS c FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1", [receiptNo]);
  const edges = await client.query(
    `SELECT count(*)::int AS c, COALESCE(md5(string_agg(x::text, '|' ORDER BY x::text)), '') AS h
       FROM (SELECT to_jsonb(t) AS x FROM dart_power_map_edges t WHERE receipt_no = $1) s`,
    [receiptNo],
  );
  const events = await client.query("SELECT count(*)::int AS c FROM dart_events WHERE receipt_no = $1", [receiptNo]);
  const ledger = await client.query(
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

export function snapshotHashes(s) {
  return {
    normalRow: s.normalRow ? hash(s.normalRow) : null,
    backfillRow: s.backfillRow ? hash(s.backfillRow) : null,
    corrections: s.corrections,
    edges: s.edges,
    events: s.events,
    ledger: s.ledger,
  };
}

/** DDL entries logged by postgres (log_statement='ddl'). Multi-statement queries are one entry (may start with newline). */
export function ddlLines(logPath) {
  if (!logPath || !existsSync(logPath)) return [];
  const text = readFileSync(logPath, "utf8");
  const parts = text.split(/\n(?=\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})/);
  return parts
    .filter((entry) => /:\s+statement:/.test(entry))
    .map((entry) => entry.split(/\n[^\n]*LOCATION:/)[0].trim())
    .filter((entry) => /(ALTER TABLE|CREATE INDEX|CREATE TABLE|DROP INDEX|CREATE EVENT TRIGGER|ALTER EVENT TRIGGER|CREATE FUNCTION|DROP FUNCTION|DROP TRIGGER)/.test(entry));
}

export function ddlMentions(logPath, needle) {
  return ddlLines(logPath).filter((entry) => entry.includes(needle));
}

export function pgErrorLines(logPath) {
  if (!logPath || !existsSync(logPath)) return [];
  const text = readFileSync(logPath, "utf8");
  return text.split("\n").filter((line) => /57014|canceling statement due to statement timeout|deadlock detected|ERROR:/.test(line));
}

export function lockWaitLines(logPath) {
  if (!logPath || !existsSync(logPath)) return [];
  const text = readFileSync(logPath, "utf8");
  return text.split("\n").filter((line) => /still waiting for|acquired|process .* still waiting/.test(line));
}

export function writeOut(name, data) {
  const path = `${OUT_DIR}/${name}`;
  writeFileSync(path, JSON.stringify(data, null, 2) + "\n");
  return path;
}
