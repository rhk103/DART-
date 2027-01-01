/**
 * EXT-PCS-B01 / EXT-PCS-OP01 dedicated evidence collector on an isolated disposable PG cluster.
 * Runs: Track C migration initial-policy check, PCS-E01~E08 test file, OP01 test file, EI rule file,
 * and the synthetic E01 old-SQL/prior-candidate vs new-SQL/new-candidate comparison (proof only).
 */
import { spawnSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { createEphemeralCluster, disposeEphemeralCluster, PG_LIB_DIR, loadPg } from "./closeout-db-guard.mjs";

const STAGE = "/workspace/.tmp/d03_pcs_stage";
const WT = `${STAGE}/wt`;
const WT_PRIOR = `${STAGE}/wt_prior`;
const NODE = "/workspace/.node/bin/node";
const pgEnv = { ...process.env, LD_LIBRARY_PATH: `${PG_LIB_DIR}:/usr/lib/x86_64-linux-gnu`, PATH: "/workspace/.node/bin:/usr/bin:/bin" };
const SCHEMA_SQL = `${WT}/tests/fixtures/local-db-schema.sql`;
const MIGRATION_SQL = `${WT}/lib/db/migrations/2027-01-01-d03-v856-track-c-idempotency.sql`;
const CONSUMER = `${STAGE}/scripts/pcs-consumer.mjs`;
const EGRESS_GUARD = `${STAGE}/scripts/closeout-egress-guard.mjs`;

const parseTap = (tap) => {
  const tests = [];
  const lines = tap.split("\n");
  let pending = null;
  for (const line of lines) {
    const m = /^(ok|not ok) (\d+) - (.+)$/.exec(line);
    if (m) { pending = { status: m[1] === "ok" ? "pass" : "fail", index: Number(m[2]), name: m[3].replace(/\\#/g, "#") }; tests.push(pending); }
    else if (pending && /^\s+duration_ms:/.test(line)) { pending.durationMs = Number(line.split(":")[1].trim()); }
  }
  const summary = (re) => { const m = tap.match(re); return m ? Number(m[1]) : null; };
  return { tests, totals: { tests: summary(/^# tests (\d+)$/m), pass: summary(/^# pass (\d+)$/m), fail: summary(/^# fail (\d+)$/m), skipped: summary(/^# skipped (\d+)$/m) } };
};

const out = { schema: "d03-pcs-evidence-v1", executedAt: new Date().toISOString() };
let cluster = null;
try {
  cluster = await createEphemeralCluster({ runId: "pcsev01", purpose: "D03-PCS B01 + OP01 dedicated evidence" });
  const dbName = `dart_closeout_${cluster.runId}`;
  out.cluster = { runId: cluster.runId, clusterSystemId: cluster.clusterSystemId, port: cluster.port, pgVersion: cluster.pgVersion };
  const runPsql = (args, timeout = 120000) => spawnSync("/usr/bin/psql", ["-X", "-q", "-v", "ON_ERROR_STOP=1", "-h", cluster.runDir, "-p", String(cluster.port), "-U", "postgres", "-d", dbName, ...args], { encoding: "utf8", env: pgEnv, timeout, maxBuffer: 32 * 1024 * 1024 });
  let r = runPsql(["-f", SCHEMA_SQL]); if (r.status !== 0) throw new Error("schema: " + r.stderr.slice(-400));
  r = runPsql(["-f", MIGRATION_SQL]); if (r.status !== 0) throw new Error("migration: " + r.stderr.slice(-400));

  const pg = await loadPg();
  const pwP = readFileSync(cluster.postgresPasswordFile, "utf8").trim();
  const adminCs = `postgresql://postgres:${encodeURIComponent(pwP)}@127.0.0.1:${cluster.port}/${dbName}`;
  const client = new pg.Client({ connectionString: adminCs });
  await client.connect();
  const q = async (sql, params) => (await client.query(sql, params)).rows;
  const policy = async () => (await q("select id, suppress_telegram from public.dart_delivery_policy where id = 1"))[0] ?? null;

  // 1) OP01 — fresh migration initial row state
  const op01 = { migrationFile: "lib/db/migrations/2027-01-01-d03-v856-track-c-idempotency.sql", migrationSqlSha256: (await import("node:crypto")).createHash("sha256").update(readFileSync(MIGRATION_SQL)).digest("hex") };
  op01.afterMigration = await policy();
  r = runPsql(["-f", MIGRATION_SQL]); if (r.status !== 0) throw new Error("migration reapply: " + r.stderr.slice(-400));
  op01.afterMigrationReapply = await policy();
  // idempotency of an explicit operator setting is not forced back (ON CONFLICT DO NOTHING)
  await client.query("update public.dart_delivery_policy set suppress_telegram = false where id = 1");
  r = runPsql(["-f", MIGRATION_SQL]); if (r.status !== 0) throw new Error("migration reapply2: " + r.stderr.slice(-400));
  op01.afterOperatorFalseThenReapply = await policy();
  // harness normal mode for test files
  await client.query("update public.dart_delivery_policy set suppress_telegram = false where id = 1");
  op01.checks = {
    migrationInitialTrue: op01.afterMigration?.suppress_telegram === true,
    reapplyKeepsTrue: op01.afterMigrationReapply?.suppress_telegram === true,
    reapplyDoesNotOverwriteOperatorSetting: op01.afterOperatorFalseThenReapply?.suppress_telegram === false,
  };

  // 2) Run PCS-E01~E08 + OP01 + EI rule tests against the same cluster DB (postgres role URL)
  const env = { ...process.env, PATH: "/workspace/.node/bin:/usr/bin:/bin", NODE_ENV: "test", DATABASE_URL: adminCs, TELEGRAM_CHUNK_RETRY: "off", LOG_LEVEL: "silent", SESSION_SECRET: "d03-evidence-session-secret-not-for-production", TELEGRAM_BOT_TOKEN: "999999999:d03-test-dummy-token-not-real", TELEGRAM_CHAT_ID: "-1000000000001" };
  const runTests = (files, cwd = `${WT}/artifacts/api-server`) => {
    const rr = spawnSync(NODE, ["--experimental-strip-types", "--test", "--test-force-exit", "--test-concurrency=1", ...files], { cwd, encoding: "utf8", env, timeout: 240000, maxBuffer: 64 * 1024 * 1024 });
    return { rc: rr.status, tap: rr.stdout ?? "", stderrTail: (rr.stderr ?? "").slice(-500), ...parseTap(rr.stdout ?? "") };
  };
  const pcsRun = runTests(["test/d03-pcs-b01-event-binding.test.mjs"]);
  const op01Run = runTests(["test/d03-pcs-op01-suppression-default.test.mjs"]);
  const eiRun = runTests(["test/d03-fc02-a1-establishment-rule.test.mjs", "test/disclosure-eligibility.test.mjs"]);
  out.pcs = {
    file: "artifacts/api-server/test/d03-pcs-b01-event-binding.test.mjs", rc: pcsRun.rc, totals: pcsRun.totals,
    cases: pcsRun.tests.map((t) => ({ id: (/^PCS-E\d+/.exec(t.name) ?? [/^PCS-E\d+/][0])?.[0] ?? t.name.slice(0, 8), name: t.name, status: t.status, durationMs: t.durationMs ?? null })),
    allPassed: pcsRun.rc === 0 && pcsRun.totals.fail === 0 && pcsRun.tests.length === 8,
  };
  op01.testFile = "artifacts/api-server/test/d03-pcs-op01-suppression-default.test.mjs";
  op01.testRun = { rc: op01Run.rc, totals: op01Run.totals, cases: op01Run.tests.map((t) => ({ name: t.name, status: t.status, durationMs: t.durationMs ?? null })) };
  op01.allPassed = Object.values(op01.checks).every(Boolean) && op01Run.rc === 0 && op01Run.totals.fail === 0;
  out.op01 = op01;
  out.ei = {
    files: ["artifacts/api-server/test/d03-fc02-a1-establishment-rule.test.mjs", "artifacts/api-server/test/disclosure-eligibility.test.mjs"],
    rc: eiRun.rc, totals: eiRun.totals,
    cases: eiRun.tests.filter((t) => /^EI-P|^FC-A01/.test(t.name)).map((t) => ({ id: (/^(EI-P\d+b?|FC-A01b?)/.exec(t.name) ?? [])[0] ?? null, name: t.name, status: t.status })),
    allTestNames: eiRun.tests.map((t) => t.name),
    allPassed: eiRun.rc === 0 && eiRun.totals.fail === 0,
  };

  // 3) Synthetic E01 fixture — show old SQL/prior candidate allowed 2 instances/120억 while new SQL/new candidate holds both.
  const CORP = "99000901";
  const cleanup = async () => {
    await client.query("delete from dart_disclosures where receipt_no like '29991231pcs-e01-%'");
    await client.query("delete from company_capital_events where corp_code = $1", [CORP]);
    await client.query("delete from company_bond_tranches where corp_code = $1", [CORP]);
  };
  await cleanup();
  for (const [inst, date, amt, suffix] of [[1, "2024-01-02", "5000000000", "a"], [2, "2024-06-02", "7000000000", "b"]]) {
    await client.query(`insert into dart_disclosures (receipt_no, report_date, title, category, corp_name, corp_code, stock_code, extracted, impact_reasons, summary, matched_keywords, related_links, dart_url, status)
      values ($1,$2,'주요사항보고서(전환사채권발행결정)','전환사채','결속증거산업',$3,'990901','{}'::jsonb,'[]'::jsonb,'','[]'::jsonb,'[]'::jsonb,'https://dart.fss.or.kr/dsaf001/main.do','skipped')`,
      [`29991231pcs-e01-${suffix}`, date, CORP]);
    await client.query(`insert into company_bond_tranches (corp_code,bond_kind,round_no,round_instance,issue_date,maturity_date,issued_amount,outstanding_amount,potential_shares,status,verification_status,source_receipt_no,terms_detail)
      values ($1,'CB',6,$2,$3,'2030-01-01',$4::numeric,$4::numeric,1000000,'active','verified',$5,'{}'::jsonb)`,
      [CORP, inst, inst === 1 ? "2025-05-01" : "2026-05-01", amt, `29991231pcs-e01-${suffix}`]);
  }
  await client.query(`insert into company_capital_events (corp_code,receipt_no,rcept_dt,event_type,tranche_key,status,amount_delta,detail)
    values ($1,'29991231pcs-e01-r','2026-06-03','issuance','CB:6','settled',7000000000,'{}'::jsonb)`, [CORP]);
  const OLD_SQL = `(select count(*) from company_capital_events e where e.corp_code = t.corp_code and (e.tranche_key = t.bond_kind || ':' || t.round_no or (coalesce(t.round_instance,1) > 1 and e.tranche_key = t.bond_kind || ':' || t.round_no || '#' || t.round_instance)) and e.event_type='issuance' and e.status='settled')::int as ew_settled_issuance_events,
    (select count(*) from company_capital_events e where e.corp_code = t.corp_code and (e.tranche_key = t.bond_kind || ':' || t.round_no or (coalesce(t.round_instance,1) > 1 and e.tranche_key = t.bond_kind || ':' || t.round_no || '#' || t.round_instance)) and e.event_type='withdrawal')::int as ew_withdrawal_events`;
  const newStore = await import(`${WT}/artifacts/api-server/dist/dart-bot/capital-ledger-store.mjs`);
  const NEW_SQL = newStore.ECONOMIC_IDENTITY_ESTABLISHMENT_SQL_COLUMNS;
  const selectRows = async (ewSql) => q(`select t.id,t.corp_code,t.bond_kind,t.round_no,t.round_instance,to_char(t.issue_date,'YYYY-MM-DD') as issue_date,
    t.issued_amount::text as issued_amount,t.outstanding_amount::text as outstanding_amount,t.potential_shares::text as potential_shares,
    t.verification_status,t.status as tranche_status,t.source_receipt_no,
    d.id as ew_disclosure_id,d.receipt_no as ew_receipt_no,d.title as ew_title,d.corp_code as ew_corp_code,
    d.is_chain_latest as ew_is_chain_latest,d.chain_root_id as ew_chain_root_id,d.confirmed_original_disclosure_id as ew_confirmed_original_id,
    ${ewSql}
    from company_bond_tranches t left join dart_disclosures d on d.receipt_no = t.source_receipt_no
    where t.corp_code = $1 order by t.round_instance, t.id`, [CORP]);
  const priorRows = await selectRows(OLD_SQL);
  const newRows = await selectRows(NEW_SQL);
  const runConsumer = (candDir, rows) => {
    const outFile = `${STAGE}/logs/_e01_consumer_${candDir === WT ? "new" : "prior"}.json`;
    const req = JSON.stringify({ today: "2027-01-01", rows, corps: [], renderDisclosures: [] });
    const rr = spawnSync(NODE, ["--import", `file://${EGRESS_GUARD}`, CONSUMER, outFile], { input: req, encoding: "utf8", timeout: 120000, env: { ...env, NODE_ENV: "production", DART_TELEGRAM_TRANSPORT: "disabled", DART_TELEGRAM_DELIVERY_POLICY: "suppress", LOG_LEVEL: "silent", D03_CANDIDATE_DIR: candDir, D03_EGRESS_LOG: `${STAGE}/logs/_e01_egress.jsonl`, D03_REHEARSAL_ROLE: "e01-consumer" } });
    if (rr.status !== 0) throw new Error("e01 consumer rc=" + rr.status + " " + (rr.stderr ?? "").slice(-300));
    return JSON.parse(readFileSync(outFile, "utf8"));
  };
  const priorEval = runConsumer(WT_PRIOR, priorRows);
  const newEval = runConsumer(WT, newRows);
  const sum = (rows) => rows.reduce((s, r) => s + (r.outstandingAmount === null ? 0n : BigInt(r.outstandingAmount)), 0n).toString();
  out.e01Demonstration = {
    fixture: "round 6 instance1 50억 + instance2 70억, single settled issuance event tranche_key CB:6 amount 70억",
    priorOldSql: { settledCounts: priorRows.map((r) => ({ instance: r.round_instance, settled: Number(r.ew_settled_issuance_events), withdrawal: Number(r.ew_withdrawal_events) })), eligibleRows: priorEval.gateAll.rows.filter((r) => r.eligible).length, consumedOutstandingSum: sum(priorEval.gateAll.rows.filter((r) => r.eligible)) },
    newSql: { settledCounts: newRows.map((r) => ({ instance: r.round_instance, settled: Number(r.ew_settled_issuance_events), withdrawal: Number(r.ew_withdrawal_events) })), eligibleRows: newEval.gateAll.rows.filter((r) => r.eligible).length, consumedOutstandingSum: sum(newEval.gateAll.rows.filter((r) => r.eligible)) },
  };
  out.e01Demonstration.checks = {
    priorMatchedBothInstancesFromSingleEvent: out.e01Demonstration.priorOldSql.settledCounts.every((x) => x.settled === 1) && out.e01Demonstration.priorOldSql.eligibleRows === 2 && out.e01Demonstration.priorOldSql.consumedOutstandingSum === "12000000000",
    newBindsOnlyInstance1AndConsumesZero: out.e01Demonstration.newSql.settledCounts[0].settled === 1 && out.e01Demonstration.newSql.settledCounts[1].settled === 0 && out.e01Demonstration.newSql.eligibleRows === 0 && out.e01Demonstration.newSql.consumedOutstandingSum === "0",
  };
  await cleanup();
  await client.end();
} catch (e) {
  out.error = String(e.stack ?? e).slice(0, 2500);
} finally {
  if (cluster) { const d = disposeEphemeralCluster(cluster); out.disposal = { disposed: d.disposed, reason: d.reason ?? null }; }
}
out.allPassed = !out.error && out.pcs?.allPassed && out.op01?.allPassed && out.ei?.allPassed && Object.values(out.e01Demonstration?.checks ?? {}).every(Boolean);
writeFileSync(`${STAGE}/logs/pcs-evidence.json`, JSON.stringify(out, null, 1));
console.log(JSON.stringify({ allPassed: out.allPassed, pcs: out.pcs?.totals, pcsCases: out.pcs?.cases?.map((c) => [c.id, c.status]), op01: out.op01?.testRun?.totals, op01Checks: out.op01?.checks, ei: out.ei?.totals, e01: out.e01Demonstration, disposal: out.disposal, error: out.error ?? null }, null, 1));
process.exit(out.allPassed ? 0 : 1);
