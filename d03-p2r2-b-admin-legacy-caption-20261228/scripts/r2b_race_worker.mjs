// Cold-start app process worker for EXT-R1-06 concurrent DDL race repro:
// two concurrent admin corrections on a fresh process, fresh schema (dart_disclosure_issues absent).
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { createRequire } from "node:module";

const TREE = process.env.R2B_TREE;
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const app = (await import(`file://${TREE}/artifacts/api-server/dist/app.mjs`)).default;

const TOKEN = "r2b-race-session";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const base = process.env.R2B_RACE_PREFIX;

const client = new pg.Client({ connectionString: process.env.DATABASE_URL });
await client.connect();
await client.query("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r2b-race', $2) ON CONFLICT (token_hash) DO NOTHING",
  [HASH, new Date("2199-01-01T00:00:00.000Z")]);
const ids = [];
for (const n of [1, 2, 3, 4]) {
  const receiptNo = `${base}${n}`;
  const extracted = {
    fundingAmount: 1_000_000_000 + n,
    lowestAdjustmentPrice: null,
    recipientDetails: [{ name: `동시투자조합${n}`, investmentAmount: 1_000_000_000 + n, investmentRatio: 100, relationship: "계열회사" }],
    // Projection evidence: one persisted issue row per receipt so after-fix runs can prove all 4 projections succeeded.
    gateIssues: [{ code: "R2B-RACE-PROBE", field: "fundingAmount", reason: "동시 DDL 경쟁 검증용 투영 표시", severity: "info" }],
  };
  const ins = await client.query(
    `INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, summary, dart_url, status)
     VALUES ($1, '2099-12-27', '유상증자 결정', '유상증자', '동시성 검증 법인', '654321', $2::jsonb, 'summary', $3, 'sent') RETURNING id`,
    [receiptNo, JSON.stringify(extracted), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`]);
  ids.push({ id: ins.rows[0].id, receiptNo, extracted });
}
const server = createServer(app);
await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
const baseUrl = `http://127.0.0.1:${server.address().port}`;
const s = await fetch(`${baseUrl}/api/admin/auth/session`, { headers: { cookie: COOKIE } });
const csrfToken = (await s.json())?.csrfToken;

const post = async (item) => {
  const corrected = { ...item.extracted, legacyNote: "동시정정" };
  const res = await fetch(`${baseUrl}/api/admin/reports/${item.id}/extraction-corrections`, {
    method: "POST",
    headers: { cookie: COOKIE, "content-type": "application/json", "x-csrf-token": csrfToken },
    body: JSON.stringify({ previousExtracted: item.extracted, extracted: corrected, reason: "EXT-R1-06 동시 DDL 경쟁 재현" }),
  });
  return res.status;
};
const statuses = await Promise.all(ids.map(post));
await new Promise((r) => setTimeout(r, 600));
const issuesExists = (await client.query("SELECT to_regclass('public.dart_disclosure_issues') AS t")).rows[0].t;
console.log("RACE_WORKER", JSON.stringify({ statuses, issuesExists }));
if (typeof server.closeAllConnections === "function") server.closeAllConnections();
await new Promise((resolve) => server.close(resolve));
await client.end();
process.exit(0);
