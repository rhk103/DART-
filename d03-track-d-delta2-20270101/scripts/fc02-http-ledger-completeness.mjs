/**
 * EXT-DD1-B01 · FC-02 HTTP — 공개 상세 응답이 heldCount + 잔액 unknownCount 를 같은 판정식으로 내리는지 실측.
 * 정상+미확정 → partial/confirmed false, 전부 미확정 → unconfirmed/confirmed false(0원 확정 금지),
 * 전부 보류 → held, 회차 없음(실제 0) → complete/confirmed true.
 */
process.env.NODE_ENV = "test";
import pg from "/workspace/.tmp/d03_delta2_work/dart/node_modules/pg/lib/index.js";
import { createServer } from "node:http";
import { writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { createHash, randomUUID } from "node:crypto";
import { assertIsolatedDb, assertFixtureIdentitiesUnused } from "./db-target-guard.mjs";

const dist = "/workspace/.tmp/d03_delta2_work/dart/artifacts/api-server/dist";
const app = (await import(pathToFileURL(`${dist}/app.mjs`).href)).default;
const runId = randomUUID().replaceAll("-", "");
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 4 });
const guard = await assertIsolatedDb(pool, "fc02-http-completeness", runId);
const outPath = process.argv[2] ?? "/workspace/.tmp/d03_delta2_work/logs/fc02-http.json";
const fp = (s) => createHash("sha256").update(String(s)).digest("hex").slice(0, 16);
const TODAY = new Date(Date.now() + 9 * 3_600_000).toISOString().slice(0, 10);
const CORPS = { partial: "99000980", unconfirmed: "99000981", held: "99000982", zero: "99000983" };
const RECEIPTS = { partial: "29990301000001", unconfirmed: "29990301000002", held: "29990301000003", zero: "29990301000004" };
await assertFixtureIdentitiesUnused(pool, { corpCodes: Object.values(CORPS), receiptNos: Object.values(RECEIPTS) });

const insertTranche = (v) => pool.query(
  `INSERT INTO company_bond_tranches (corp_code, bond_kind, round_no, round_instance, issue_date, maturity_date, issued_amount, outstanding_amount, potential_shares, verification_status, status, source_receipt_no)
   VALUES ($1,$2,$3,$4,$5::date,$6::date,$7::numeric,$8::numeric,$9::numeric,$10,'active',$11)`,
  [v.corp, v.kind ?? "CB", v.round, v.inst, v.issueDate, v.maturity, v.issued, v.outstanding, v.potential ?? "1000", v.verification ?? "verified", v.receipt]);
await insertTranche({ corp: CORPS.partial, round: 1, inst: 1, issueDate: "2025-01-01", maturity: "2028-01-01", issued: "10000000000", outstanding: "10000000000", receipt: "29990301000011" });
await insertTranche({ corp: CORPS.partial, round: 1, inst: 2, issueDate: "2026-01-01", maturity: "2029-01-01", issued: "5000000000", outstanding: null, receipt: "29990301000012" });
await insertTranche({ corp: CORPS.unconfirmed, round: 1, inst: 1, issueDate: "2025-01-01", maturity: "2028-01-01", issued: "3000000000", outstanding: null, receipt: "29990301000013" });
await insertTranche({ corp: CORPS.unconfirmed, round: 1, inst: 2, issueDate: "2026-01-01", maturity: "2029-01-01", issued: "4000000000", outstanding: null, receipt: "29990301000014" });
await insertTranche({ corp: CORPS.held, round: 7, inst: 1, issueDate: "2026-01-05", maturity: "2029-01-05", issued: "10000000000", outstanding: "7000000000", receipt: "29990301000015" });
await insertTranche({ corp: CORPS.held, round: 7, inst: 2, issueDate: "2026-01-05", maturity: "2029-01-05", issued: "10000000000", outstanding: null, receipt: "29990301000015" });

const ids = {};
for (const key of Object.keys(CORPS)) {
  const row = (await pool.query(
    `INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, corp_code, stock_code, extracted, summary, dart_url, status)
     VALUES ($1, $2::date, '주요사항보고서(전환사채권발행결정)', '전환사채', 'B01 HTTP 합성 법인', $3, '990980', '{}'::jsonb, '', $4, 'skipped') RETURNING id`,
    [RECEIPTS[key], TODAY, CORPS[key], `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${RECEIPTS[key]}`])).rows[0];
  ids[key] = row.id;
}

const server = createServer(app);
await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
const baseUrl = `http://127.0.0.1:${server.address().port}`;
const results = {};
try {
  for (const key of Object.keys(CORPS)) {
    const res = await fetch(`${baseUrl}/api/public/disclosures/${ids[key]}`);
    const body = await res.json();
    results[key] = {
      status: res.status,
      ledgerBalanceStatus: body.ledgerBalanceStatus,
      ledgerBalanceConfirmed: body.ledgerBalanceConfirmed,
      ledgerBondsHeld: body.ledgerBondsHeld,
      ledgerBondsHeldCount: body.ledgerBondsHeldCount,
      ledgerBondsUnknownBalanceCount: body.ledgerBondsUnknownBalanceCount,
      ledgerBondsCount: Array.isArray(body.ledgerBonds) ? body.ledgerBonds.length : null,
    };
  }
} finally {
  await new Promise((resolve, reject) => server.close((e) => (e ? reject(e) : resolve())));
}
const checks = {
  partialKnownPlusUnknown: results.partial.status === 200 && results.partial.ledgerBalanceStatus === "partial" && results.partial.ledgerBalanceConfirmed === false && results.partial.ledgerBondsUnknownBalanceCount === 1 && results.partial.ledgerBondsCount === 2,
  unconfirmedAllUnknown: results.unconfirmed.status === 200 && results.unconfirmed.ledgerBalanceStatus === "unconfirmed" && results.unconfirmed.ledgerBalanceConfirmed === false && results.unconfirmed.ledgerBondsUnknownBalanceCount === 2,
  heldAllHeld: results.held.status === 200 && results.held.ledgerBalanceStatus === "held" && results.held.ledgerBalanceConfirmed === false && results.held.ledgerBondsHeld === true && results.held.ledgerBondsHeldCount === 2,
  actualZeroComplete: results.zero.status === 200 && results.zero.ledgerBalanceStatus === "complete" && results.zero.ledgerBalanceConfirmed === true && results.zero.ledgerBondsUnknownBalanceCount === 0,
};
const report = { schema: "d03-track-d-delta2-b01-http-completeness-v1", runId, guard, executedAt: new Date().toISOString(), results, checks, allPassed: Object.values(checks).every(Boolean) };
await pool.end();
writeFileSync(outPath, JSON.stringify(report, null, 2));
console.log(JSON.stringify(report, null, 2));
process.exit(report.allPassed ? 0 : 1);
