// D-03 P2-R1-D — F1 scenario 6: 정정 트랜잭션 실패 시 공시·backfill·이력 원복 (tx failure rollback).
// A test-only BEFORE UPDATE trigger on dart_power_map_disclosures raises inside the transaction AFTER
// the history insert and disclosure update have run. The whole tx must roll back (all three writes).
import {
  pg, appUrl, freshQuery, superExec, clone, sameJson, snapshot, snapshotHashes, seedFixture, fetchExtracted,
  createSession, httpCall, ddlLines, pgErrorLines, startAppServer, writeOut, REASON,
} from "./f1_common.mjs";

const logPath = process.env.F1_PG_LOG;
const results = { scenario: "F1-S6", title: "정정 트랜잭션 실패 시 공시·backfill·이력 원복", startedAt: new Date().toISOString(), checks: [], cases: [] };
const add = (name, pass, detail) => { results.checks.push({ name, pass: Boolean(pass), detail: detail === undefined ? null : detail }); };

const client = new pg.Client({ connectionString: appUrl() });
await client.connect();
const app = await startAppServer();
try {
  await createSession(client);
  const s = await httpCall(app.baseUrl, { method: "GET", path: "/api/admin/auth/session", csrf: false });
  const csrfToken = s.json?.csrfToken;
  if (s.status !== 200 || typeof csrfToken !== "string") throw new Error(`session bootstrap failed: ${s.status}`);

  const targets = ["2099122906001", "2099122906002"];
  await superExec(`
    CREATE OR REPLACE FUNCTION public.e2e_fail_backfill_update() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
      IF NEW.receipt_no IN ('2099122906001', '2099122906002') THEN
        RAISE EXCEPTION 'e2e simulated tx failure in backfill update' USING ERRCODE = 'P0001';
      END IF;
      RETURN NEW;
    END $$;`);
  await superExec("CREATE TRIGGER e2e_fail_backfill_update BEFORE UPDATE ON public.dart_power_map_disclosures FOR EACH ROW EXECUTE FUNCTION public.e2e_fail_backfill_update();");

  const mk = (f) => ({ fundingAmount: f, recipientDetails: [{ name: "원복검증 투자조합", investmentAmount: f, investmentRatio: 100 }] });
  const v1 = mk(1_000_000_000), v2 = mk(2_000_000_000);
  const sibling = { ...clone(v1), siblingOnlyField: "keep-sibling" };

  const errBefore = pgErrorLines(logPath).length;

  /* ── S6a: reports path (insert history -> persistExtracted(disclosure) -> update backfill FAILS) ── */
  {
    const receipt = targets[0];
    const fixture = await seedFixture(client, receipt, v1, sibling);
    const before = await snapshot(client, receipt);
    const res = await httpCall(app.baseUrl, { method: "POST", path: `/api/admin/reports/${fixture.id}/extraction-corrections`, csrfToken, body: { previousExtracted: clone(v1), extracted: clone(v2), reason: REASON + " (rollback)" } });
    const after = await snapshot(client, receipt);
    const ex = await fetchExtracted(client, receipt);
    const c = {
      caseId: "S6a", title: "reports 경로 — backfill UPDATE 실패로 트랜잭션 중단",
      status: res.status, durationMs: res.durationMs, bodySnippet: res.text.slice(0, 300),
      before: snapshotHashes(before), after: snapshotHashes(after),
    };
    results.cases.push(c);
    add("S6a tx failure → HTTP 500", res.status === 500, res.status);
    add("S6a correction history rolled back (count 0)", after.corrections === 0, after.corrections);
    add("S6a disclosure row fully restored (byte-identical JSONB)", sameJson(before.normalRow, after.normalRow) && sameJson(ex.normal, v1), { hashBefore: c.before.normalRow, hashAfter: c.after.normalRow });
    add("S6a backfill row fully restored", sameJson(before.backfillRow, after.backfillRow) && sameJson(ex.backfill, sibling), { hashBefore: c.before.backfillRow, hashAfter: c.after.backfillRow });
    add("S6a edges/events/ledger unchanged", sameJson({ edges: before.edges, events: before.events, ledger: before.ledger }, { edges: after.edges, events: after.events, ledger: after.ledger }), null);
    results.cases[results.cases.length - 1].recovered = null;
  }

  /* ── S6b: power-map(disclosure) path (insert history -> persistExtracted(normal) -> update backfill FAILS) ── */
  {
    const receipt = targets[1];
    const fixture = await seedFixture(client, receipt, v1, sibling);
    const before = await snapshot(client, receipt);
    const res = await httpCall(app.baseUrl, { method: "POST", path: `/api/admin/power-map/disclosures/${receipt}/extraction-corrections?sourceType=disclosure`, csrfToken, body: { previousExtracted: clone(v1), extracted: clone(v2), reason: REASON + " (rollback pm)" } });
    const after = await snapshot(client, receipt);
    const ex = await fetchExtracted(client, receipt);
    const c = {
      caseId: "S6b", title: "power-map(disclosure) 경로 — backfill UPDATE 실패로 트랜잭션 중단",
      status: res.status, durationMs: res.durationMs, bodySnippet: res.text.slice(0, 300),
      before: snapshotHashes(before), after: snapshotHashes(after),
    };
    results.cases.push(c);
    add("S6b tx failure → HTTP 500", res.status === 500, res.status);
    add("S6b correction history rolled back (count 0)", after.corrections === 0, after.corrections);
    add("S6b disclosure row fully restored", sameJson(before.normalRow, after.normalRow) && sameJson(ex.normal, v1), null);
    add("S6b backfill row fully restored", sameJson(before.backfillRow, after.backfillRow) && sameJson(ex.backfill, sibling), null);
    add("S6b edges/events/ledger unchanged", sameJson({ edges: before.edges, events: before.events, ledger: before.ledger }, { edges: after.edges, events: after.events, ledger: after.ledger }), null);
  }

  const errLines = pgErrorLines(logPath).slice(errBefore);
  results.pgErrors = errLines.slice(0, 8);
  add("PG log records simulated tx failure twice (once per case)", errLines.filter((l) => l.includes("e2e simulated tx failure in backfill update")).length >= 2, errLines.length);

  // Remove the failure trigger and verify the SAME corrections now commit (proves the failed state was clean).
  await superExec("DROP TRIGGER e2e_fail_backfill_update ON public.dart_power_map_disclosures;");
  {
    const receipt = targets[0];
    const row = await freshQuery("SELECT id FROM dart_disclosures WHERE receipt_no = $1", [receipt]);
    const res = await httpCall(app.baseUrl, { method: "POST", path: `/api/admin/reports/${row.rows[0].id}/extraction-corrections`, csrfToken, body: { previousExtracted: clone(v1), extracted: clone(v2), reason: REASON + " (after rollback)" } });
    const ex = await fetchExtracted(client, receipt);
    const hist = await freshQuery("SELECT count(*)::int AS c FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1", [receipt]);
    results.recovery = { status: res.status, durationMs: res.durationMs, history: hist.rows[0].c };
    add("after trigger removed: same correction commits (200, history 1, DB v2)", res.status === 200 && hist.rows[0].c === 1 && sameJson(ex.normal, v2) && sameJson(ex.backfill, { ...clone(v2), siblingOnlyField: "keep-sibling" }), results.recovery);
  }

  results.summary = { pass: results.checks.filter((c) => c.pass).length, total: results.checks.length, allPass: results.checks.every((c) => c.pass) };
  writeOut("f1-s6.json", results);
  for (const c of results.checks) console.log(`${c.pass ? "PASS" : "FAIL"} ${c.name}` + (c.pass ? "" : ` :: ${JSON.stringify(c.detail)}`));
  console.log("SUMMARY", JSON.stringify(results.summary));
} finally {
  try { await superExec("DROP TRIGGER IF EXISTS e2e_fail_backfill_update ON public.dart_power_map_disclosures; DROP FUNCTION IF EXISTS public.e2e_fail_backfill_update();"); } catch {}
  await app.close();
  await client.end();
}
process.exit(results.summary?.allPass ? 0 : 1);
