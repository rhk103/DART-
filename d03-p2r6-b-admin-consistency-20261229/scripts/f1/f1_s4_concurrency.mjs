// D-03 P2-R1-D — F1 scenario 4: 두 관리자 정정 동시 실행 (concurrent admin corrections).
// Fresh app process (schemaReady=false at start): exercises concurrent ensureDisclosureDispatchSchema()
// on cold start, same-report optimistic-lock race (one 200 / one 409), cross-route concurrency.
import {
  pg, appUrl, freshQuery, superExec, clone, sameJson, seedFixture, fetchExtracted, createSession, httpCall,
  ddlLines, pgErrorLines, lockWaitLines, startAppServer, writeOut, REASON,
} from "./f1_common.mjs";

const logPath = process.env.F1_PG_LOG;
const results = { scenario: "F1-S4", title: "두 관리자 정정 동시 실행", startedAt: new Date().toISOString(), checks: [], cases: [] };
const add = (name, pass, detail) => { results.checks.push({ name, pass: Boolean(pass), detail: detail === undefined ? null : detail }); };

const client = new pg.Client({ connectionString: appUrl() });
await client.connect();
const app = await startAppServer();
try {
  // Fixture prep: the 45-table test schema lacks the runtime-ensured `dart_disclosure_issues` table that
  // production already has. Pre-create it so the post-commit issues projection does not race on
  // CREATE TABLE IF NOT EXISTS under concurrency (unrelated to F1's dispatch schema init; observed in
  // results/f1-s4-concurrency-obs-projection-race).
  await freshQuery(`
    CREATE TABLE IF NOT EXISTS "dart_disclosure_issues" (
      "id" serial PRIMARY KEY NOT NULL,
      "receipt_no" text NOT NULL,
      "source" text NOT NULL,
      "code" text NOT NULL,
      "field" text NOT NULL DEFAULT '',
      "severity" text NOT NULL DEFAULT 'info',
      "reason" text NOT NULL,
      "evidence" jsonb,
      "detected_at" timestamp with time zone NOT NULL DEFAULT now(),
      "updated_at" timestamp with time zone NOT NULL DEFAULT now()
    );
    DROP INDEX IF EXISTS "dart_disclosure_issues_key_idx";
    CREATE UNIQUE INDEX IF NOT EXISTS "dart_disclosure_issues_key_idx"
      ON "dart_disclosure_issues" ("receipt_no", "source", "code", "field", (md5("reason")));
    CREATE INDEX IF NOT EXISTS "dart_disclosure_issues_severity_idx" ON "dart_disclosure_issues" ("severity", "source");
    CREATE INDEX IF NOT EXISTS "dart_disclosure_issues_receipt_idx" ON "dart_disclosure_issues" ("receipt_no");
  `);
  results.fixturePrep = "pre-created dart_disclosure_issues (runtime-ensured table absent from 45-table fixture; production has it)";
  await createSession(client);
  const s = await httpCall(app.baseUrl, { method: "GET", path: "/api/admin/auth/session", csrf: false });
  const csrfToken = s.json?.csrfToken;
  if (s.status !== 200 || typeof csrfToken !== "string") throw new Error(`session bootstrap failed: ${s.status}`);

  const mk = (funding, name) => ({
    fundingAmount: funding,
    recipientDetails: [{ name, investmentAmount: funding, investmentRatio: 100 }],
  });
  const v1 = (name) => mk(1_000_000_000, name);
  const v2 = (name) => mk(2_000_000_000, name);
  const v3 = (name) => mk(3_000_000_000, name);
  const sibling = (v) => ({ ...clone(v), siblingOnlyField: "keep-sibling" });

  const ddlBefore = ddlLines(logPath).length;
  const errBefore = pgErrorLines(logPath).length;

  /* ── S4a: cold-start concurrent corrections on two different reports (schemaReady=false in both) ── */
  {
    const name = "동시콜드 투자조합";
    const fA = await seedFixture(client, "2099122904011", v1(name), sibling(v1(name)));
    const fB = await seedFixture(client, "2099122904012", v1(name), sibling(v1(name)));
    const [ra, rb] = await Promise.all([
      httpCall(app.baseUrl, { method: "POST", path: `/api/admin/reports/${fA.id}/extraction-corrections`, csrfToken, body: { previousExtracted: v1(name), extracted: v2(name), reason: REASON } }),
      httpCall(app.baseUrl, { method: "POST", path: `/api/admin/reports/${fB.id}/extraction-corrections`, csrfToken, body: { previousExtracted: v1(name), extracted: v2(name), reason: REASON } }),
    ]);
    const exA = await fetchExtracted(client, fA.receiptNo);
    const exB = await fetchExtracted(client, fB.receiptNo);
    const ddlAfter = ddlLines(logPath).length;
    const c = {
      caseId: "S4a", title: "콜드 스타트 동시 정정(서로 다른 보고서 2건)",
      statuses: [ra.status, rb.status], durationsMs: [ra.durationMs, rb.durationMs],
      ddlBefore, ddlAfter,
    };
    results.cases.push(c);
    add("S4a both 200", ra.status === 200 && rb.status === 200, c.statuses);
    add("S4a both persisted (normal+backfill)", sameJson(exA.normal, v2(name)) && sameJson(exA.backfill, sibling(v2(name))) && sameJson(exB.normal, v2(name)) && sameJson(exB.backfill, sibling(v2(name))), null);
    add("S4a both under timeout (<15s)", ra.durationMs < 15000 && rb.durationMs < 15000, c.durationsMs);
    add("S4a schema init DDL ran concurrently without error", ddlAfter > ddlBefore, { ddlBefore, ddlAfter });
  }

  /* ── S4b: same report, same previousExtracted, two concurrent corrections → exactly one 200 / one 409 ── */
  {
    const name = "동시동일 투자조합";
    const fC = await seedFixture(client, "2099122904013", v1(name), sibling(v1(name)));
    const [rx, ry] = await Promise.all([
      httpCall(app.baseUrl, { method: "POST", path: `/api/admin/reports/${fC.id}/extraction-corrections`, csrfToken, body: { previousExtracted: v1(name), extracted: v2(name), reason: REASON + " (A)" } }),
      httpCall(app.baseUrl, { method: "POST", path: `/api/admin/reports/${fC.id}/extraction-corrections`, csrfToken, body: { previousExtracted: v1(name), extracted: v3(name), reason: REASON + " (B)" } }),
    ]);
    const statuses = [rx.status, ry.status].sort((a, b) => a - b);
    const winner = rx.status === 200 ? v2(name) : ry.status === 200 ? v3(name) : null;
    const exC = await fetchExtracted(client, fC.receiptNo);
    const hist = await freshQuery("SELECT count(*)::int AS c FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1", [fC.receiptNo]);
    const c = {
      caseId: "S4b", title: "동일 보고서 동시 정정(같은 previousExtracted, 다른 값)",
      statuses: [rx.status, ry.status], sortedStatuses: statuses, durationsMs: [rx.durationMs, ry.durationMs], history: hist.rows[0].c,
    };
    results.cases.push(c);
    add("S4b exactly one 200 and one 409", statuses[0] === 200 && statuses[1] === 409, [rx.status, ry.status]);
    add("S4b single history row", hist.rows[0].c === 1, hist.rows[0].c);
    add("S4b stored extracted equals winner", winner !== null && sameJson(exC.normal, winner) && sameJson(exC.backfill, sibling(winner)), { winner: winner?.fundingAmount ?? null, stored: exC.normal?.fundingAmount ?? null });
    add("S4b both settled under timeout (<15s)", rx.durationMs < 15000 && ry.durationMs < 15000, c.durationsMs);
  }

  /* ── S4c: different reports, reports path + power-map(disclosure) path concurrently → both 200 ── */
  {
    const name = "동시경로 투자조합";
    const fD = await seedFixture(client, "2099122904014", v1(name), sibling(v1(name)));
    const fE = await seedFixture(client, "2099122904015", v1(name), sibling(v1(name)));
    const [rd, re] = await Promise.all([
      httpCall(app.baseUrl, { method: "POST", path: `/api/admin/reports/${fD.id}/extraction-corrections`, csrfToken, body: { previousExtracted: v1(name), extracted: v2(name), reason: REASON + " (reports)" } }),
      httpCall(app.baseUrl, { method: "POST", path: `/api/admin/power-map/disclosures/${fE.receiptNo}/extraction-corrections?sourceType=disclosure`, csrfToken, body: { previousExtracted: v1(name), extracted: v3(name), reason: REASON + " (power-map)" } }),
    ]);
    const exD = await fetchExtracted(client, fD.receiptNo);
    const exE = await fetchExtracted(client, fE.receiptNo);
    const c = {
      caseId: "S4c", title: "서로 다른 보고서 · reports + power-map(disclosure) 동시 정정",
      statuses: [rd.status, re.status], durationsMs: [rd.durationMs, re.durationMs],
    };
    results.cases.push(c);
    add("S4c both 200", rd.status === 200 && re.status === 200, c.statuses);
    add("S4c D persisted (reports path)", sameJson(exD.normal, v2(name)) && sameJson(exD.backfill, sibling(v2(name))), null);
    add("S4c E persisted (power-map path)", sameJson(exE.normal, v3(name)) && sameJson(exE.backfill, sibling(v3(name))), null);
  }

  /* ── S4d: same receipt, reports path + power-map(disclosure) path concurrently → one 200 / one 409 ── */
  {
    const name = "동시교차 투자조합";
    const fF = await seedFixture(client, "2099122904016", v1(name), sibling(v1(name)));
    const [rr, rp] = await Promise.all([
      httpCall(app.baseUrl, { method: "POST", path: `/api/admin/reports/${fF.id}/extraction-corrections`, csrfToken, body: { previousExtracted: v1(name), extracted: v2(name), reason: REASON + " (reports)" } }),
      httpCall(app.baseUrl, { method: "POST", path: `/api/admin/power-map/disclosures/${fF.receiptNo}/extraction-corrections?sourceType=disclosure`, csrfToken, body: { previousExtracted: v1(name), extracted: v3(name), reason: REASON + " (power-map)" } }),
    ]);
    const statuses = [rr.status, rp.status].sort((a, b) => a - b);
    const winner = rr.status === 200 ? v2(name) : rp.status === 200 ? v3(name) : null;
    const exF = await fetchExtracted(client, fF.receiptNo);
    const hist = await freshQuery("SELECT count(*)::int AS c FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1", [fF.receiptNo]);
    const c = {
      caseId: "S4d", title: "같은 접수번호 · reports + power-map(disclosure) 동시 정정",
      statuses: [rr.status, rp.status], sortedStatuses: statuses, durationsMs: [rr.durationMs, rp.durationMs], history: hist.rows[0].c,
    };
    results.cases.push(c);
    add("S4d exactly one 200 and one 409", statuses[0] === 200 && statuses[1] === 409, [rr.status, rp.status]);
    add("S4d single history row", hist.rows[0].c === 1, hist.rows[0].c);
    add("S4d stored extracted equals winner (both copies consistent)", winner !== null && sameJson(exF.normal, winner) && sameJson(exF.backfill, sibling(winner)), { winner: winner?.fundingAmount ?? null, normal: exF.normal?.fundingAmount ?? null, backfill: exF.backfill?.fundingAmount ?? null });
  }

  const errLines = pgErrorLines(logPath).slice(errBefore);
  const lockLines = lockWaitLines(logPath);
  results.pgLog = {
    newErrorLines: errLines,
    errorLineCount: errLines.length,
    lockWaitLineCount: lockLines.length,
    lockWaitSample: lockLines.slice(0, 8),
    ddlTotalLines: ddlLines(logPath).length,
  };
  add("no statement timeout / deadlock / ERROR in PG log during concurrency run", errLines.length === 0, errLines.slice(0, 5));

  results.summary = {
    pass: results.checks.filter((c) => c.pass).length,
    total: results.checks.length,
    allPass: results.checks.every((c) => c.pass),
  };
  writeOut("f1-s4.json", results);
  for (const c of results.checks) console.log(`${c.pass ? "PASS" : "FAIL"} ${c.name}` + (c.pass ? "" : ` :: ${JSON.stringify(c.detail)}`));
  console.log("SUMMARY", JSON.stringify(results.summary));
} finally {
  await app.close();
  await client.end();
}
process.exit(results.summary?.allPass ? 0 : 1);
