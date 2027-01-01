/**
 * Reconcile the 40억 point-in-time gap: run the three gates (legacy OR / prior candidate / new candidate)
 * on the 12:57 KST preserved local production dump (custom format) that the audit numbers were measured on,
 * and compare with the actual 03:20 KST Oracle VM daily backup results (gate-main.json).
 */
import { spawnSync } from "node:child_process";
import { readFileSync, writeFileSync, existsSync, unlinkSync } from "node:fs";
import { createHash } from "node:crypto";
import { createEphemeralCluster, disposeEphemeralCluster, manifestEnv, loadPg, PG_LIB_DIR } from "./closeout-db-guard.mjs";

const OUT = process.argv[2] ?? "/workspace/.tmp/d03pre/stage/logs/dumpcmp.json";
const GATE = JSON.parse(readFileSync("/workspace/.tmp/d03pre/stage/logs/gate-main.json", "utf8"));
const DUMP = "/workspace/downloads/d03-prod-db-readonly-dump-20270101/dart-prod-readonly-20270101.dump";
const MIGRATION_TC = "/workspace/downloads/d03-final-safety-closeout-20270101/migration/2027-01-01-d03-v856-track-c-idempotency.sql";
const STAGE = "/workspace/.tmp/d03pre/stage";
const NODE = "/workspace/.node/bin/node";
const TODAY = "2027-01-01";
const pgEnv = { ...process.env, LD_LIBRARY_PATH: `${PG_LIB_DIR}:/usr/lib/x86_64-linux-gnu` };
const sha = (v) => createHash("sha256").update(Buffer.isBuffer(v) ? v : typeof v === "string" ? v : JSON.stringify(v)).digest("hex");
const report = { schema: "d03-pregate-dumpcmp-v1", executedAt: new Date().toISOString(), dumpSha256: sha(readFileSync(DUMP)), checks: {} };

let cluster = null;
try {
  const pg = await loadPg();
  cluster = await createEphemeralCluster({ runId: "dumpcmp01", purpose: "point-in-time reconciliation" });
  const dbName = `dart_closeout_${cluster.runId}`;
  const adminCs = `postgresql://postgres:${encodeURIComponent(readFileSync(cluster.postgresPasswordFile, "utf8").trim())}@127.0.0.1:${cluster.port}/${dbName}`;
  let r = spawnSync("/usr/lib/postgresql/18/bin/pg_restore", ["--schema-only", "--no-owner", "--no-privileges", "-d", adminCs, DUMP], { encoding: "utf8", env: pgEnv, timeout: 240_000 });
  if (r.status !== 0) throw new Error("schema restore failed: " + r.stderr.slice(-300));
  r = spawnSync("/usr/lib/postgresql/18/bin/pg_restore", ["--data-only", "--no-owner", "--no-privileges", "-d", adminCs, DUMP], { encoding: "utf8", env: pgEnv, timeout: 280_000, maxBuffer: 64 * 1024 * 1024 });
  if (r.status !== 0) throw new Error("data restore failed: " + r.stderr.slice(-300));
  r = spawnSync("/usr/bin/psql", ["-X", "-q", "-v", "ON_ERROR_STOP=1", "-h", cluster.runDir, "-p", String(cluster.port), "-U", "postgres", "-d", dbName, "-f", MIGRATION_TC], { encoding: "utf8", env: pgEnv, timeout: 120_000 });
  if (r.status !== 0) throw new Error("migration failed: " + r.stderr.slice(-300));
  const admin = new pg.Client({ connectionString: adminCs }); await admin.connect();
  const ownSql = `DO $$ DECLARE r record; BEGIN
    FOR r IN SELECT tablename FROM pg_tables WHERE schemaname='public' LOOP EXECUTE format('ALTER TABLE public.%I OWNER TO ${cluster.role}', r.tablename); END LOOP;
    FOR r IN SELECT sequencename FROM pg_sequences WHERE schemaname='public' LOOP EXECUTE format('ALTER SEQUENCE public.%I OWNER TO ${cluster.role}', r.sequencename); END LOOP;
    FOR r IN SELECT viewname FROM pg_views WHERE schemaname='public' LOOP EXECUTE format('ALTER VIEW public.%I OWNER TO ${cluster.role}', r.viewname); END LOOP;
  END $$;`;
  await admin.query(ownSql);
  await admin.query(`GRANT USAGE, CREATE ON SCHEMA public TO ${cluster.role}`);
  await admin.query(`GRANT ALL PRIVILEGES ON DATABASE ${dbName} TO ${cluster.role}`);
  const rows = (await admin.query(`
    select t.id, t.corp_code, t.bond_kind, t.round_no, t.round_instance,
           to_char(t.issue_date,'YYYY-MM-DD') as issue_date, t.issued_amount::text as issued_amount,
           t.outstanding_amount::text as outstanding_amount, t.potential_shares::text as potential_shares,
           t.verification_status, t.status as tranche_status, t.source_receipt_no,
           d.id as ew_disclosure_id, d.receipt_no as ew_receipt_no, d.title as ew_title,
           d.corp_code as ew_corp_code, d.is_chain_latest as ew_is_chain_latest, d.chain_root_id as ew_chain_root_id,
           d.confirmed_original_disclosure_id as ew_confirmed_original_id,
           (select count(*)::int from company_capital_events e where e.corp_code = t.corp_code
              and (e.tranche_key = t.bond_kind || ':' || t.round_no
                or (coalesce(t.round_instance,1) > 1 and e.tranche_key = t.bond_kind || ':' || t.round_no || '#' || t.round_instance))
              and e.event_type='issuance' and e.status='settled') as ew_settled_issuance_events,
           (select count(*)::int from company_capital_events e where e.corp_code = t.corp_code
              and (e.tranche_key = t.bond_kind || ':' || t.round_no
                or (coalesce(t.round_instance,1) > 1 and e.tranche_key = t.bond_kind || ':' || t.round_no || '#' || t.round_instance))
              and e.event_type='withdrawal') as ew_withdrawal_events
      from company_bond_tranches t
      left join dart_disclosures d on d.receipt_no = t.source_receipt_no
     where coalesce(t.status,'active') not in ('matured','redeemed','withdrawn')
       and (t.outstanding_amount is null or t.outstanding_amount > 0)
       and t.bond_kind in ('CB','BW','EB','RCPS')
       and (t.maturity_date is null or t.maturity_date >= date '${TODAY}')
     order by t.corp_code, t.bond_kind, t.round_no, t.id`)).rows;
  await admin.end();
  report.dumpCandidateRows = rows.length;
  const dbUrl = manifestEnv(cluster).DATABASE_URL;
  const run = (candDir) => {
    const f = `/workspace/.tmp/d03pre/stage/logs/_dcc_${Date.now()}_${Math.random().toString(36).slice(2, 7)}.json`;
    const rr = spawnSync(NODE, ["--import", `file://${STAGE}/scripts/closeout-egress-guard.mjs`, `${STAGE}/scripts/pregate-consumer.mjs`, f], { input: JSON.stringify({ today: TODAY, rows, corps: [] }), encoding: "utf8", timeout: 200_000, maxBuffer: 16 * 1024 * 1024, env: { ...process.env, DATABASE_URL: dbUrl, NODE_ENV: "production", LOG_LEVEL: "silent", DART_TELEGRAM_TRANSPORT: "disabled", DART_TELEGRAM_DELIVERY_POLICY: "suppress", TELEGRAM_CHUNK_RETRY: "off", D03_CANDIDATE_DIR: candDir, D03_EGRESS_LOG: `/workspace/.tmp/d03pre/stage/logs/_dcce_${Date.now()}.jsonl` } });
    if (rr.status !== 0) throw new Error(`consumer failed rc=${rr.status} stdout=${(rr.stdout ?? "").slice(-400)} stderr=${(rr.stderr ?? "").slice(-400)}`);
    const o = JSON.parse(readFileSync(f, "utf8")); if (existsSync(f)) unlinkSync(f); return o;
  };
  const sums = (o) => { const el = o.gateAll.rows.filter((r) => r.eligible); const s = el.reduce((a, r) => a + (r.outstandingAmount === null ? 0n : BigInt(r.outstandingAmount)), 0n); return { eligibleRows: el.length, heldRows: o.gateAll.rows.length - el.length, confirmedOutstanding: s.toString() }; };
  const nw = run("/workspace/.tmp/d03pre/wt"); const pr = run("/workspace/.tmp/d03pre/wt_prior"); const lg = run("/workspace/.tmp/d03pre/wt_legacy");
  report.gatesOnPreservedDump = { newCandidate: sums(nw), priorCandidate: sums(pr), legacyOR: sums(lg) };
  report.backupGates = { newCandidate: GATE.finDiff.summaries.newCandidate_A1, priorCandidate: GATE.finDiff.summaries.priorCandidate_f19c3d8_dd7bbee, legacyOR: GATE.finDiff.summaries.legacyOR };
  report.audit = { newConfirmed: "44315070069675", legacyConfirmed: "45490325551694", legacyToNewRows: 26, legacyToNewAmount: "1175255482019" };
  const newSum = sums(nw); const legSum = sums(lg);
  report.delta = { newVsAudit: (BigInt("44315070069675") - BigInt(newSum.confirmedOutstanding)).toString(), legacyVsAudit: (BigInt("45490325551694") - BigInt(legSum.confirmedOutstanding)).toString() };
  report.checks.dumpNewMatchesAudit = newSum.confirmedOutstanding === "44315070069675";
  report.checks.dumpLegacyMatchesAudit = legSum.confirmedOutstanding === "45490325551694";
  report.checks.dumpPriorMatchesAudit = sums(pr).confirmedOutstanding === "44315070069675";
  report.checks.dumpHeldCountsMatchAudit = newSum.heldRows === 248 && legSum.eligibleRows === 1781;
  report.checks.gapIsPointInTimeOnly = report.delta.newVsAudit === "0" && report.delta.legacyVsAudit === "0";
  report.allPassed = Object.values(report.checks).every(Boolean);
} catch (e) { report.error = String(e.stack ?? e).slice(0, 1500); } finally { if (cluster) { const d = disposeEphemeralCluster(cluster); report.disposal = { disposed: d.disposed, reason: d.reason ?? null }; } }
writeFileSync(OUT, JSON.stringify(report, null, 1));
console.log(JSON.stringify({ allPassed: report.allPassed, checks: report.checks, dumpGates: report.gatesOnPreservedDump, delta: report.delta, error: report.error ?? null }, null, 1));
