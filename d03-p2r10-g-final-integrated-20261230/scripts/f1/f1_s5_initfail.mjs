// D-03 P2-R1-D — F1 scenario 5: 초기화 실패 시 업무 데이터 미변경 (schema init failure -> business data unchanged).
// Fresh app process (schemaReady=false). A PostgreSQL event trigger raises an error for ALTER TABLE
// executed by the app role, so ensureDisclosureDispatchSchema() fails at the first DDL statement.
// The route must surface the failure (500, not swallowed), write nothing, and recover after unblocking.
import {
  pg, appUrl, freshQuery, superExec, clone, sameJson, snapshot, snapshotHashes, seedFixture, fetchExtracted,
  createSession, httpCall, ddlLines, pgErrorLines, startAppServer, writeOut, REASON,
} from "./f1_common.mjs";

const logPath = process.env.F1_PG_LOG;
const results = { scenario: "F1-S5", title: "초기화 실패 시 업무 데이터 미변경", startedAt: new Date().toISOString(), checks: [] };
const add = (name, pass, detail) => { results.checks.push({ name, pass: Boolean(pass), detail: detail === undefined ? null : detail }); };

const client = new pg.Client({ connectionString: appUrl() });
await client.connect();
const app = await startAppServer();
try {
  await createSession(client);
  const s = await httpCall(app.baseUrl, { method: "GET", path: "/api/admin/auth/session", csrf: false });
  const csrfToken = s.json?.csrfToken;
  if (s.status !== 200 || typeof csrfToken !== "string") throw new Error(`session bootstrap failed: ${s.status}`);

  // Block ALTER TABLE on dart_disclosures for the app role via an event trigger.
  await superExec(`
    CREATE OR REPLACE FUNCTION public.e2e_block_alter_r3b() RETURNS event_trigger LANGUAGE plpgsql AS $$
    BEGIN
      IF current_user = 'r10g_test' AND current_query() ILIKE '%dart_disclosures%' THEN
        RAISE EXCEPTION 'e2e simulated schema init failure (ALTER TABLE blocked)' USING ERRCODE = '42501';
      END IF;
    END $$;`);
  await superExec(`CREATE EVENT TRIGGER e2e_block_alter_r3b ON ddl_command_start WHEN TAG IN ('ALTER TABLE') EXECUTE FUNCTION public.e2e_block_alter_r3b();`);
  results.blocker = "event trigger e2e_block_alter_r3b (raises 42501 on r10g_test ALTER TABLE ... dart_disclosures)";

  const receipt = "2099122905001";
  const v1 = { fundingAmount: 1_000_000_000, recipientDetails: [{ name: "초기화실패 투자조합", investmentAmount: 1_000_000_000, investmentRatio: 100 }] };
  const v2 = { fundingAmount: 2_000_000_000, recipientDetails: [{ name: "초기화실패 투자조합", investmentAmount: 2_000_000_000, investmentRatio: 100 }] };
  const fixture = await seedFixture(client, receipt, v1, { ...clone(v1), siblingOnlyField: "keep-sibling" });

  const before = await snapshot(client, receipt);
  const errBefore = pgErrorLines(logPath).length;
  const post = await httpCall(app.baseUrl, { method: "POST", path: `/api/admin/reports/${fixture.id}/extraction-corrections`, csrfToken, body: { previousExtracted: v1, extracted: v2, reason: REASON } });
  const after = await snapshot(client, receipt);
  const errLines = pgErrorLines(logPath).slice(errBefore);
  const ex = await fetchExtracted(client, receipt);

  results.initFailureRequest = { status: post.status, durationMs: post.durationMs, bodySnippet: post.text.slice(0, 400) };
  results.snapshotBefore = snapshotHashes(before);
  results.snapshotAfter = snapshotHashes(after);
  results.pgErrors = errLines.slice(0, 6);

  add("init failure → HTTP 500 (not swallowed, not 200)", post.status === 500, post.status);
  add("init failure response does not claim success", !(post.json && post.json.extracted), post.text.slice(0, 200));
  add("PG log records the DDL failure (simulated init error surfaced)", errLines.some((l) => l.includes("e2e simulated schema init failure")), errLines.slice(0, 3));
  add("business data unchanged: dart_disclosures row", sameJson(before.normalRow, after.normalRow) && sameJson(ex.normal, v1), { normalRowHash: results.snapshotAfter.normalRow });
  add("business data unchanged: backfill row", sameJson(before.backfillRow, after.backfillRow) && sameJson(ex.backfill, { ...clone(v1), siblingOnlyField: "keep-sibling" }), null);
  add("business data unchanged: corrections/edges/events/ledger", sameJson({ ...before, normalRow: null, backfillRow: null }, { ...after, normalRow: null, backfillRow: null }), results.snapshotAfter);

  // Verify the failure did not cache success: the immediate retry must also fail with 500 and no writes.
  const retryFail = await httpCall(app.baseUrl, { method: "POST", path: `/api/admin/reports/${fixture.id}/extraction-corrections`, csrfToken, body: { previousExtracted: v1, extracted: v2, reason: REASON } });
  const after2 = await snapshot(client, receipt);
  add("retry while still blocked → 500 again, still no writes", retryFail.status === 500 && sameJson({ ...before, normalRow: null, backfillRow: null }, { ...after2, normalRow: null, backfillRow: null }) && sameJson(after2.normalRow, before.normalRow), retryFail.status);

  // Unblock and retry in the SAME process → schemaReady was not falsely set; correction succeeds.
  await superExec("DROP EVENT TRIGGER e2e_block_alter_r3b;");
  const retryOk = await httpCall(app.baseUrl, { method: "POST", path: `/api/admin/reports/${fixture.id}/extraction-corrections`, csrfToken, body: { previousExtracted: v1, extracted: v2, reason: REASON } });
  const after3 = await snapshot(client, receipt);
  add("after unblocking: same process retry → 200", retryOk.status === 200, { status: retryOk.status, durationMs: retryOk.durationMs });
  add("after unblocking: correction persisted", sameJson(after3.normalRow?.extracted, v2) && sameJson(after3.backfillRow?.extracted, { ...clone(v2), siblingOnlyField: "keep-sibling" }) && after3.corrections === 1, { corrections: after3.corrections });

  results.summary = { pass: results.checks.filter((c) => c.pass).length, total: results.checks.length, allPass: results.checks.every((c) => c.pass) };
  writeOut("f1-s5.json", results);
  for (const c of results.checks) console.log(`${c.pass ? "PASS" : "FAIL"} ${c.name}` + (c.pass ? "" : ` :: ${JSON.stringify(c.detail)}`));
  console.log("SUMMARY", JSON.stringify(results.summary));
} finally {
  try { await superExec("DROP EVENT TRIGGER IF EXISTS e2e_block_alter_r3b; DROP FUNCTION IF EXISTS public.e2e_block_alter_r3b();"); } catch {}
  await app.close();
  await client.end();
}
process.exit(results.summary?.allPass ? 0 : 1);
