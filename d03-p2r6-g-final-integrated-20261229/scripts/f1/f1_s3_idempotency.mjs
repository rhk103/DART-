// D-03 P2-R1-D — F1 scenario 3: 동일 스키마 초기화 함수 중복 호출(멱등성).
// Drops the dispatch schema objects to a genuine pre-initialized state, then calls the real exported
// ensureDisclosureDispatchSchema() sequentially and concurrently across fresh module instances.
import { pathToFileURL } from "node:url";
import {
  pg, appUrl, freshQuery, superExec, clone, sameJson, snapshot, snapshotHashes, seedFixture,
  ddlLines, pgErrorLines, writeOut, TREE,
} from "./f1_common.mjs";

const logPath = process.env.F1_PG_LOG;
const results = { scenario: "F1-S3", title: "동일 스키마 초기화 함수 중복 호출(멱등성)", startedAt: new Date().toISOString(), checks: [] };
const add = (name, pass, detail) => { results.checks.push({ name, pass: Boolean(pass), detail: detail === undefined ? null : detail }); };

const client = new pg.Client({ connectionString: appUrl() });
await client.connect();
const DISPATCH_COLS = ["parser_version", "extracted_at", "dispatch_started_at", "dispatch_attempts", "released_holds", "skip_reason"];

async function dropDispatchObjects() {
  await superExec(`
    DROP INDEX IF EXISTS public.dart_disclosures_status_dispatch_idx;
    ALTER TABLE public.dart_disclosures
      DROP COLUMN IF EXISTS parser_version,
      DROP COLUMN IF EXISTS extracted_at,
      DROP COLUMN IF EXISTS dispatch_started_at,
      DROP COLUMN IF EXISTS dispatch_attempts,
      DROP COLUMN IF EXISTS released_holds,
      DROP COLUMN IF EXISTS skip_reason;
    ALTER TABLE public.dart_telegram_chunks DROP COLUMN IF EXISTS message_type;
  `);
}
async function missingDispatchColumns() {
  const r = await freshQuery(
    `SELECT column_name FROM information_schema.columns
      WHERE table_schema='public' AND table_name='dart_disclosures' AND column_name = ANY($1::text[])
      ORDER BY column_name`,
    [DISPATCH_COLS],
  );
  return DISPATCH_COLS.filter((c) => !r.rows.some((x) => x.column_name === c));
}
async function dispatchIndexExists() {
  const r = await freshQuery("SELECT indexname FROM pg_indexes WHERE schemaname='public' AND indexname='dart_disclosures_status_dispatch_idx'");
  return r.rows.length === 1;
}
const moduleUrl = pathToFileURL(`${TREE}/artifacts/api-server/dist/dart-bot/disclosure-dispatch.mjs`).href;

try {
  // Business data that must stay untouched by schema initialization calls.
  const receipt = "2099122903001";
  const data = { fundingAmount: 7_000_000_000, recipientDetails: [{ name: "멱등성 투자조합", investmentAmount: 7_000_000_000, investmentRatio: 100 }] };
  const fixture = await seedFixture(client, receipt, data, { ...clone(data), siblingOnlyField: "keep-sibling" });
  const before = await snapshot(client, receipt);

  const modSeq = await import(`${moduleUrl}?instance=seq`);
  add("module exports ensureDisclosureDispatchSchema + DISCLOSURE_DISPATCH_DDL",
    typeof modSeq.ensureDisclosureDispatchSchema === "function" && typeof modSeq.DISCLOSURE_DISPATCH_DDL === "string", null);

  // Static DDL guard: every statement must be idempotent (IF NOT EXISTS).
  const stmts = modSeq.DISCLOSURE_DISPATCH_DDL.split(";").map((s) => s.replace(/--.*$/gm, "").trim()).filter(Boolean);
  const allIfNotExists = stmts.every((s) => /IF NOT EXISTS/i.test(s));
  results.ddl = { statementCount: stmts.length, allIfNotExists, statementHeads: stmts.map((s) => s.split("\n")[0].slice(0, 120)) };
  add("every DDL statement uses IF NOT EXISTS (idempotent DDL)", allIfNotExists, results.ddl.statementHeads);

  /* ── Sequential duplicate calls on a pre-initialized (columns absent) schema ── */
  await dropDispatchObjects();
  const missingBefore = await missingDispatchColumns();
  add("precondition: dispatch columns/index dropped", missingBefore.length === 6 && !(await dispatchIndexExists()), missingBefore);
  const ddl0 = ddlLines(logPath).length;

  const t0 = Date.now(); await modSeq.ensureDisclosureDispatchSchema(); const firstMs = Date.now() - t0;
  const ddl1 = ddlLines(logPath).length;
  const t1 = Date.now(); await modSeq.ensureDisclosureDispatchSchema(); const secondMs = Date.now() - t1;
  const t2 = Date.now(); await modSeq.ensureDisclosureDispatchSchema(); const thirdMs = Date.now() - t2;
  const ddl3 = ddlLines(logPath).length;
  const missingAfter = await missingDispatchColumns();
  const idxAfter = await dispatchIndexExists();
  results.sequential = { firstMs, secondMs, thirdMs, ddl0, ddl1, ddl3, missingAfter, idxAfter };
  add("sequential duplicate calls: first applies DDL, columns/index created", missingAfter.length === 0 && idxAfter && ddl1 > ddl0, { firstMs, ddlDelta: ddl1 - ddl0 });
  add("sequential duplicate calls: 2nd and 3rd are cached no-ops (no new DDL)", ddl3 === ddl1 && secondMs < 200 && thirdMs < 200, { secondMs, thirdMs });
  add("sequential duplicate calls: no error", true, null);

  const mid = await snapshot(client, receipt);
  add("business data unchanged after repeated init calls", sameJson(snapshotHashes(before), snapshotHashes(mid)), null);

  /* ── Direct double-apply of the DDL text (schema already initialized) ── */
  await freshQuery(modSeq.DISCLOSURE_DISPATCH_DDL);
  await freshQuery(modSeq.DISCLOSURE_DISPATCH_DDL);
  results.directDoubleApply = { missingAfter: await missingDispatchColumns(), idxAfter: await dispatchIndexExists() };
  add("DDL text applied twice directly → no error, schema unchanged",
    results.directDoubleApply.missingAfter.length === 0 && results.directDoubleApply.idxAfter, results.directDoubleApply);

  /* ── Concurrent calls on a fresh module instance with columns absent (true cold concurrent init) ── */
  await dropDispatchObjects();
  const missing2 = await missingDispatchColumns();
  const modConc = await import(`${moduleUrl}?instance=conc`);
  const t3 = Date.now();
  const settled = await Promise.allSettled([
    modConc.ensureDisclosureDispatchSchema(),
    modConc.ensureDisclosureDispatchSchema(),
    modConc.ensureDisclosureDispatchSchema(),
    modConc.ensureDisclosureDispatchSchema(),
  ]);
  const concMs = Date.now() - t3;
  const rejected = settled.filter((x) => x.status === "rejected").map((x) => String(x.reason && x.reason.message || x.reason));
  const missing3 = await missingDispatchColumns();
  const idx3 = await dispatchIndexExists();
  results.concurrent = { preconditionMissing: missing2.length, fulfilled: settled.filter((x) => x.status === "fulfilled").length, rejected, concMs, missingAfter: missing3, idxAfter: idx3 };
  add("4 concurrent init calls on cold schema: all fulfilled, no rejection", rejected.length === 0 && missing2.length === 6, results.concurrent);
  add("concurrent init calls: schema complete (6 columns + index)", missing3.length === 0 && idx3, null);

  // Follow-up call on the same concurrent module instance is a cached no-op → no new DDL.
  const ddlBefore = ddlLines(logPath).length;
  await modConc.ensureDisclosureDispatchSchema();
  const ddlAfter = ddlLines(logPath).length;
  add("after concurrent init: next call is cached no-op (0 new DDL)", ddlAfter === ddlBefore, { ddlBefore, ddlAfter });

  const end = await snapshot(client, receipt);
  add("business data unchanged after cold concurrent init", sameJson(snapshotHashes(before), snapshotHashes(end)), null);
  add("rows count stable (dart_disclosures unchanged row set)", end.normalRow.id === before.normalRow.id && end.backfillRow.id === before.backfillRow.id, { id: fixture.id });

  const errLines = pgErrorLines(logPath);
  results.pgLog = { errorLineCount: errLines.length, errors: errLines.slice(0, 5), ddlLineCount: ddlLines(logPath).length };
  add("PG log has no errors during idempotency run", errLines.length === 0, errLines.slice(0, 3));

  results.summary = { pass: results.checks.filter((c) => c.pass).length, total: results.checks.length, allPass: results.checks.every((c) => c.pass) };
  writeOut("f1-s3.json", results);
  for (const c of results.checks) console.log(`${c.pass ? "PASS" : "FAIL"} ${c.name}` + (c.pass ? "" : ` :: ${JSON.stringify(c.detail)}`));
  console.log("SUMMARY", JSON.stringify(results.summary));
} finally {
  await client.end();
}
process.exit(results.summary?.allPass ? 0 : 1);
