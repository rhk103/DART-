// D-03 P2-R1-D — F1 scenario 2: 사전 초기화 완료 후 정정 (pre-initialized -> correction, no re-DDL).
// Plus: statement_timeout runtime probe (lock wait -> 57014 at ~15s, proving the timeout was NOT increased).
import {
  pg, appUrl, freshQuery, clone, sameJson, canon, hash, snapshot, snapshotHashes, seedFixture, fetchExtracted,
  createSession, httpCall, ddlLines, ddlMentions, pgErrorLines, lockWaitLines, startAppServer, writeOut, OUT_DIR, REASON,
} from "./f1_common.mjs";

const logPath = process.env.F1_PG_LOG;
const results = { scenario: "F1-S2", title: "사전 초기화 완료 후 정정", startedAt: new Date().toISOString(), checks: [] };
const add = (name, pass, detail) => { results.checks.push({ name, pass: Boolean(pass), detail: detail === undefined ? null : detail }); };

const client = new pg.Client({ connectionString: appUrl() });
await client.connect();
const app = await startAppServer();
let timeoutProbe = null;
try {
  await createSession(client);
  const s = await httpCall(app.baseUrl, { method: "GET", path: "/api/admin/auth/session", csrf: false });
  const csrfToken = s.json?.csrfToken;
  if (s.status !== 200 || typeof csrfToken !== "string") throw new Error(`session bootstrap failed: ${s.status} ${s.text.slice(0, 200)}`);

  results.runtimeEnv = { DART_TEST_PGLITE: process.env.DART_TEST_PGLITE ?? null };

  const receipt = "2099122902001";
  const v1 = { fundingAmount: 1_000_000_000, recipientDetails: [{ name: "사전초기화 투자조합", investmentAmount: 1_000_000_000, investmentRatio: 100 }] };
  const v2 = { fundingAmount: 2_000_000_000, recipientDetails: [{ name: "사전초기화 투자조합", investmentAmount: 2_000_000_000, investmentRatio: 100 }] };
  const v3 = { fundingAmount: 2_500_000_000, recipientDetails: [{ name: "사전초기화 투자조합", investmentAmount: 2_500_000_000, investmentRatio: 100 }] };
  const fixture = await seedFixture(client, receipt, v1, { ...clone(v1), siblingOnlyField: "keep-sibling" });
  results.fixture = fixture;

  // Pre-initialized schema: dispatch columns already exist (45-table fixture state).
  const colsBefore = await freshQuery(
    "SELECT column_name FROM information_schema.columns WHERE table_schema='public' AND table_name='dart_disclosures' AND column_name IN ('parser_version','extracted_at','dispatch_started_at','dispatch_attempts','released_holds','skip_reason') ORDER BY column_name",
  );
  add("schema pre-initialized: 6 dispatch columns present", colsBefore.rows.length === 6, colsBefore.rows.map((r) => r.column_name));
  const ddlBefore = ddlLines(logPath).length;
  const ensureBefore = ddlMentions(logPath, "ADD COLUMN IF NOT EXISTS parser_version").length;

  // First correction in this fresh process: ensureDisclosureDispatchSchema() runs once BEFORE the tx.
  const post1 = await httpCall(app.baseUrl, {
    method: "POST", path: `/api/admin/reports/${fixture.id}/extraction-corrections`, csrfToken,
    body: { previousExtracted: v1, extracted: v2, reason: REASON },
  });
  await new Promise((r) => setTimeout(r, 600)); // let async post-commit projections settle
  const ddlAfter1 = ddlLines(logPath).length;
  const ex1 = await fetchExtracted(client, receipt);
  const hist1 = await freshQuery("SELECT count(*)::int AS c FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1", [receipt]);
  add("first correction after fresh process → 200", post1.status === 200, { status: post1.status, durationMs: post1.durationMs });
  add("first correction persisted (normal+backfill)", sameJson(ex1.normal, v2) && sameJson(ex1.backfill, { ...clone(v2), siblingOnlyField: "keep-sibling" }), null);
  add("first correction history = 1", hist1.rows[0].c === 1, hist1.rows[0].c);
  add("schema init DDL executed once before tx (DDL lines increased)", ddlAfter1 > ddlBefore && ddlMentions(logPath, "ADD COLUMN IF NOT EXISTS parser_version").length === ensureBefore + 1, { ddlBefore, ddlAfter1, ensureBefore, ensureAfter1: ddlMentions(logPath, "ADD COLUMN IF NOT EXISTS parser_version").length });

  // Second correction: initialization already completed → must not run DDL again and must be fast.
  const post2 = await httpCall(app.baseUrl, {
    method: "POST", path: `/api/admin/reports/${fixture.id}/extraction-corrections`, csrfToken,
    body: { previousExtracted: v2, extracted: v3, reason: REASON + " (사전 초기화 완료 후)" },
  });
  await new Promise((r) => setTimeout(r, 600));
  const ddlAfter2 = ddlLines(logPath).length;
  const ex2 = await fetchExtracted(client, receipt);
  const hist2 = await freshQuery("SELECT count(*)::int AS c FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1", [receipt]);
  add("post-initialization correction → 200", post2.status === 200, { status: post2.status, durationMs: post2.durationMs });
  add("post-initialization correction: 0 new DDL statements", ddlAfter2 === ddlAfter1 && ddlMentions(logPath, "ADD COLUMN IF NOT EXISTS parser_version").length === ensureBefore + 1, { ddlAfter1, ddlAfter2 });
  add("post-initialization correction persisted (normal+backfill)", sameJson(ex2.normal, v3) && sameJson(ex2.backfill, { ...clone(v3), siblingOnlyField: "keep-sibling" }), null);
  add("post-initialization correction history = 2", hist2.rows[0].c === 2, hist2.rows[0].c);
  add("post-initialization correction fast (<2s, no 15s timeout)", post2.durationMs < 2000, post2.durationMs);

  // statement_timeout runtime probe: hold AccessExclusiveLock from a separate superuser tx;
  // the app's GET /api/admin/reports/:id must be cancelled around 15s with 57014 (proves timeout NOT increased).
  const blocker = new pg.Client({ host: process.env.F1_RUN_DIR, port: Number(process.env.F1_PORT), user: "postgres", database: "r10g_test" });
  await blocker.connect();
  const errBefore = pgErrorLines(logPath).length;
  try {
    await blocker.query("BEGIN");
    await blocker.query("LOCK TABLE public.dart_disclosures IN ACCESS EXCLUSIVE MODE");
    const probe = await httpCall(app.baseUrl, { method: "GET", path: `/api/admin/reports/${fixture.id}`, csrf: false });
    timeoutProbe = { status: probe.status, durationMs: probe.durationMs, bodySnippet: probe.text.slice(0, 200) };
    await blocker.query("ROLLBACK");
  } catch (e) {
    timeoutProbe = { ...(timeoutProbe || {}), error: String(e && e.message || e) };
    try { await blocker.query("ROLLBACK"); } catch {}
  } finally {
    await blocker.end();
  }
  const errLines = pgErrorLines(logPath).slice(errBefore);
  timeoutProbe = {
    ...timeoutProbe,
    timeout57014Lines: errLines.filter((l) => /57014|canceling statement due to statement timeout/.test(l)).length,
    durationInRange: timeoutProbe.durationMs >= 14000 && timeoutProbe.durationMs <= 18000,
  };
  results.timeoutProbe = timeoutProbe;
  add("statement_timeout still 15s (lock-wait probe cancelled ~15s with 57014)", timeoutProbe.status >= 400 && timeoutProbe.durationInRange && timeoutProbe.timeout57014Lines > 0, timeoutProbe);

  results.summary = {
    pass: results.checks.filter((c) => c.pass).length,
    total: results.checks.length,
    allPass: results.checks.every((c) => c.pass),
  };
  writeOut("f1-s2.json", results);
  for (const c of results.checks) console.log(`${c.pass ? "PASS" : "FAIL"} ${c.name}` + (c.pass ? "" : ` :: ${JSON.stringify(c.detail)}`));
  console.log("SUMMARY", JSON.stringify(results.summary));
} finally {
  await app.close();
  await client.end();
}
process.exit(results.summary?.allPass ? 0 : 1);
