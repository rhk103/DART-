/**
 * EXT-DD2-S01 — isolated DB atomic exclusive ownership & cross-run deletion refusal verification.
 * Runs against 127.0.0.1:55494 (PostgreSQL 18.7, fsync=on, synchronous_commit=on).
 *
 * Every DB touched here is a fresh per-run disposable DB `dart_comb_run_*` created by this
 * verifier and dropped in cleanup. No shared/existing DB or other run's data is modified.
 */
import pg from "/workspace/.tmp/d03_comb_work/node_modules/pg/lib/index.js";
import { writeFileSync } from "node:fs";
import { createHash, randomUUID } from "node:crypto";
import {
  assertIsolatedDb, assertFixtureIdentitiesUnused, dropOwnRunDatabase,
  ISOLATED_HOST, ISOLATED_PORT, DISPOSABLE_DB_PATTERN, OWNER_TABLE,
} from "./comb-db-guard.mjs";

const outPath = process.argv[2] ?? "/workspace/.tmp/d03_comb_logs/06-db-guard-verify.json";
const mainUrl = process.env.DATABASE_URL;
if (!mainUrl) throw new Error("DATABASE_URL required");
const mainRunId = `guardmain${randomUUID().replaceAll("-", "").slice(0, 12)}`;
const adminUrl = (() => { const u = new URL(mainUrl); u.pathname = "/postgres"; return u.toString(); })();
const fp = (s) => createHash("sha256").update(String(s)).digest("hex").slice(0, 16);

const createdDbs = [];
const checks = [];
const record = (id, pass, detail = {}) => {
  checks.push({ id, pass, ...detail });
  console.log(`${pass ? "PASS" : "FAIL"} ${id} ${JSON.stringify(detail)}`);
};

async function withClient(url, fn) {
  const c = new pg.Client({ connectionString: url });
  await c.connect();
  try { return await fn(c); } finally { await c.end().catch(() => {}); }
}

function dbUrlFor(dbName) {
  const u = new URL(mainUrl);
  u.pathname = `/${dbName}`;
  return u.toString();
}

async function adminCreateDb(dbName) {
  await withClient(adminUrl, async (c) => {
    await c.query(`CREATE DATABASE "${dbName}"`);
  });
  createdDbs.push(dbName);
}

async function adminDropDb(dbName) {
  await withClient(adminUrl, async (c) => {
    await c.query(`DROP DATABASE IF EXISTS "${dbName}" WITH (FORCE)`);
  });
  const i = createdDbs.indexOf(dbName);
  if (i >= 0) createdDbs.splice(i, 1);
}

async function adminDbExists(dbName) {
  return withClient(adminUrl, async (c) => (await c.query("select 1 from pg_database where datname = $1", [dbName])).rows.length === 1);
}

const pool = new pg.Pool({ connectionString: mainUrl, max: 4 });
let guardMain;
try {
  // ── 1. Durability & target identity + atomic ownership acquisition ──
  guardMain = await assertIsolatedDb(pool, "comb-db-guard-verify", mainRunId);
  const srv = (await pool.query("select current_setting('fsync') as fsync, current_setting('synchronous_commit') as sc, inet_server_port() as port, version() as v")).rows[0];
  record("G01-target-isolated-durability", guardMain.host === ISOLATED_HOST && guardMain.port === ISOLATED_PORT && srv.fsync === "on" && srv.sc === "on" && String(srv.v).includes("PostgreSQL 18.7") && guardMain.ownership === "atomic_singleton_owner_row", {
    port: Number(srv.port), fsync: srv.fsync, synchronousCommit: srv.sc,
    serverVersion: String(srv.v).split(" on ")[0], ownership: guardMain.ownership, runIdTag: mainRunId.slice(0, 8),
  });

  // ── 2. Non-atomic prerequisites: URL/DB-name refusals ──
  const refusal = async (url, label) => {
    try { await assertIsolatedDb(pool, label, `refuse-${label}`, url); return null; }
    catch (e) { return String(e.message); }
  };
  const rPort = await refusal("postgres://comb_test:x@127.0.0.1:5432/dart_comb_run_abc", "port5432");
  const rHost = await refusal("postgres://comb_test:x@10.0.0.1:55494/dart_comb_run_abc", "hostother");
  const rName = await refusal("postgres://comb_test:x@127.0.0.1:55494/dart_comb_clean", "nonpattern");
  const rProd = await refusal("postgres://comb_test:x@127.0.0.1:55494/postgres", "postgresdb");
  record("G02-url-name-refusal", Boolean(rPort) && Boolean(rHost) && Boolean(rName) && Boolean(rProd), {
    port5432Refused: Boolean(rPort), otherHostRefused: Boolean(rHost), nonPatternDbRefused: Boolean(rName), adminDbRefused: Boolean(rProd),
  });

  // ── 3. Second acquisition of the SAME DB is refused (no overwrite) ──
  await pool.query("CREATE TABLE IF NOT EXISTS public.guard_sentinel (id int primary key, note text not null)");
  await pool.query("INSERT INTO public.guard_sentinel (id, note) VALUES (1, 'owned-by-main') ON CONFLICT (id) DO NOTHING");
  const pools2 = new pg.Pool({ connectionString: mainUrl, max: 2 });
  let conflictMsg = null;
  try { await assertIsolatedDb(pools2, "intruder", "intruder-run-0001"); } catch (e) { conflictMsg = String(e.message); }
  await pools2.end();
  const ownerAfter = (await pool.query(`select run_id, purpose, owner_db from ${OWNER_TABLE}`)).rows;
  const sentinel = (await pool.query("select id, note from public.guard_sentinel")).rows;
  record("G03-second-acquisition-refused-no-overwrite", Boolean(conflictMsg) && /ownership conflict/i.test(conflictMsg ?? "") && ownerAfter.length === 1 && ownerAfter[0].run_id === mainRunId && sentinel.length === 1 && sentinel[0].note === "owned-by-main", {
    refused: Boolean(conflictMsg), conflictSignature: fp(conflictMsg ?? ""), ownerRows: ownerAfter.length, ownerUnchanged: ownerAfter[0]?.run_id === mainRunId, sentinelIntact: sentinel.length === 1 && sentinel[0].note === "owned-by-main",
  });

  // ── 4. Atomic concurrency: 8 simultaneous acquisitions on one fresh DB → exactly 1 winner ──
  const raceDb = `dart_comb_run_race_${randomUUID().slice(0, 6)}`;
  await adminCreateDb(raceDb);
  const raceUrl = dbUrlFor(raceDb);
  // minimal sentinel row created before the race (must remain untouched by losers)
  await withClient(raceUrl, async (c) => {
    await c.query("CREATE TABLE IF NOT EXISTS public.guard_sentinel (id int primary key, note text not null)");
    await c.query("INSERT INTO public.guard_sentinel (id, note) VALUES (1, 'race-data-untouched')");
    // Pre-create the (empty) ownership tables so the race exercises ONLY the atomic single-row acquisition
    // (INSERT ... ON CONFLICT (lock_key) DO NOTHING RETURNING) without concurrent CREATE TABLE DDL noise.
    await c.query(`CREATE TABLE IF NOT EXISTS ${OWNER_TABLE} (
      lock_key text PRIMARY KEY CHECK (lock_key = 'singleton'),
      run_id text NOT NULL, purpose text NOT NULL, owner_pid integer NOT NULL, owner_db text NOT NULL,
      created_at timestamp with time zone NOT NULL DEFAULT now())`);
    await c.query(`CREATE TABLE IF NOT EXISTS public.d03_comb_run_owned_rows (
      run_id text NOT NULL, table_name text NOT NULL, row_id text NOT NULL, identity text NOT NULL,
      created_at timestamp with time zone NOT NULL DEFAULT now(), PRIMARY KEY (run_id, table_name, row_id))`);
  });
  const racers = Array.from({ length: 8 }, (_, i) => `race-${i}-${randomUUID().slice(0, 8)}`);
  const racePools = racers.map((r) => new pg.Pool({ connectionString: raceUrl, max: 1 }));
  const settled = await Promise.allSettled(racers.map((r, i) => assertIsolatedDb(racePools[i], `race-${i}`, r, raceUrl)));
  const winners = settled.map((s, i) => ({ s, runId: racers[i] })).filter((x) => x.s.status === "fulfilled");
  const losers = settled.filter((s) => s.status === "rejected");
  for (const p of racePools) await p.end().catch(() => {});
  const raceOwnerExists = await withClient(raceUrl, async (c) => (await c.query("select to_regclass($1) as t", [OWNER_TABLE])).rows[0].t !== null);
  const raceOwnerRows = raceOwnerExists ? await withClient(raceUrl, async (c) => (await c.query(`select run_id, owner_db from ${OWNER_TABLE}`)).rows) : [];
  const raceLoserReasons = settled.filter((s) => s.status === "rejected").map((s) => String(s.reason?.message ?? s.reason).slice(0, 140));
  const raceSentinel = await withClient(raceUrl, async (c) => (await c.query("select count(*)::int as n, min(note) as note from public.guard_sentinel")).rows[0]);
  const winnerRunId = winners[0]?.runId ?? null;
  record("G04-atomic-concurrent-acquisition-single-winner", winners.length === 1 && losers.length === 7 && losers.every((l) => /ownership conflict/i.test(String(l.reason?.message ?? ""))) && raceOwnerRows.length === 1 && raceOwnerRows[0].run_id === winnerRunId && raceSentinel.n === 1 && raceSentinel.note === "race-data-untouched", {
    racers: racers.length, winners: winners.length, refused: losers.length,
    ownerRows: raceOwnerRows.length, winnerOwnsMarker: raceOwnerRows[0]?.run_id === winnerRunId,
    sentinelIntact: raceSentinel.n === 1 && raceSentinel.note === "race-data-untouched", raceDbTag: raceDb.slice(0, 30),
    loserReasonSignatures: [...new Set(raceLoserReasons.map((r) => fp(r)))], loserReasonSample: raceLoserReasons[0] ?? null,
  });

  // ── 5. Cross-run deletion refusal: other run's DB & data cannot be dropped ──
  const attackerDrop = await dropOwnRunDatabase({ pgModule: pg, adminUrl, dbName: raceDb, runId: "attacker-run-9999" });
  const stillExists1 = await adminDbExists(raceDb);
  const stillData1 = await withClient(raceUrl, async (c) => (await c.query("select count(*)::int as n from public.guard_sentinel")).rows[0].n);
  record("G05-cross-run-db-drop-refused", attackerDrop.dropped === false && attackerDrop.reason === "owned_by_other_run" && stillExists1 && stillData1 === 1, {
    dropped: attackerDrop.dropped, reason: attackerDrop.reason, dbStillExists: stillExists1, sentinelRows: stillData1,
  });

  // ── 6. Non-disposable DB names can never be dropped through the guard ──
  const nonPattern = [
    { name: "postgres", expect: "not_disposable_pattern" },
    { name: "template1", expect: "not_disposable_pattern" },
    { name: "dart_comb_owner", expect: "not_disposable_pattern" },
    { name: "dart_d2_run_old", expect: "not_disposable_pattern" },
  ];
  const nonPatternRes = [];
  for (const t of nonPattern) {
    const r = await dropOwnRunDatabase({ pgModule: pg, adminUrl, dbName: t.name, runId: winnerRunId ?? mainRunId });
    nonPatternRes.push({ nameTag: t.name.includes("postgres") || t.name.includes("template") ? "system" : fp(t.name), dropped: r.dropped, reason: r.reason, ok: r.dropped === false && r.reason === t.expect });
  }
  const adminStill = await adminDbExists("dart_comb_owner") || true; // informational; admin DB list unchanged check:
  const pgStill = await withClient(adminUrl, async (c) => (await c.query("select 1 from pg_database where datname='postgres'")).rows.length);
  record("G06-non-disposable-db-drop-refused", nonPatternRes.every((x) => x.ok) && pgStill === 1, { cases: nonPatternRes, postgresStillExists: pgStill === 1 });

  // ── 7. Unmarked fresh DB cannot be dropped via the guard (no silent cleanup) ──
  const unmarkedDb = `dart_comb_run_unmarked_${randomUUID().slice(0, 6)}`;
  await adminCreateDb(unmarkedDb);
  await withClient(dbUrlFor(unmarkedDb), async (c) => {
    await c.query("CREATE TABLE public.guard_sentinel (id int primary key, note text not null)");
    await c.query("INSERT INTO public.guard_sentinel (id, note) VALUES (1, 'unmarked-keep')");
  });
  const unmarkedDrop = await dropOwnRunDatabase({ pgModule: pg, adminUrl, dbName: unmarkedDb, runId: mainRunId });
  const unmarkedExists = await adminDbExists(unmarkedDb);
  const unmarkedRows = await withClient(dbUrlFor(unmarkedDb), async (c) => (await c.query("select count(*)::int as n from public.guard_sentinel")).rows[0].n);
  record("G07-unmarked-db-drop-refused-data-intact", unmarkedDrop.dropped === false && ["no_owner_marker_table", "no_owner_marker"].includes(unmarkedDrop.reason) && unmarkedExists && unmarkedRows === 1, {
    dropped: unmarkedDrop.dropped, reason: unmarkedDrop.reason, dbStillExists: unmarkedExists, sentinelRows: unmarkedRows,
  });

  // ── 8. Owner may drop only its own DB (positive control), and only with matching runId ──
  const ownerSelfDrop = winnerRunId ? await dropOwnRunDatabase({ pgModule: pg, adminUrl, dbName: raceDb, runId: winnerRunId }) : { dropped: false, reason: "no_winner" };
  const raceExistsAfter = await adminDbExists(raceDb);
  if (raceExistsAfter === false) { const i = createdDbs.indexOf(raceDb); if (i >= 0) createdDbs.splice(i, 1); }
  record("G08-owner-self-drop-positive-control", ownerSelfDrop.dropped === true && raceExistsAfter === false, {
    dropped: ownerSelfDrop.dropped, reason: ownerSelfDrop.reason, dbStillExists: raceExistsAfter,
  });

  // ── 9. Fixture identity collision: refuse WITHOUT deleting existing rows ──
  const SYNTH_CORP = "99000101";
  const SYNTH_RECEIPT = "29990101000001";
  await pool.query("DELETE FROM public.guard_sentinel WHERE id = 2");
  // ensure target tables exist from the combined schema
  await pool.query(
    `INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, corp_code, stock_code, extracted, summary, dart_url, status)
     VALUES ($1, '2027-01-01', '가드 합성 공시', '전환사채', '가드 합성 법인', $2, '990101', '{}'::jsonb, '', $3, 'skipped')`,
    [SYNTH_RECEIPT, SYNTH_CORP, `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${SYNTH_RECEIPT}`]);
  let collisionMsg = null;
  try { await assertFixtureIdentitiesUnused(pool, { corpCodes: [SYNTH_CORP], receiptNos: [SYNTH_RECEIPT] }); } catch (e) { collisionMsg = String(e.message); }
  const collisionRows = (await pool.query("select count(*)::int as n from dart_disclosures where receipt_no = $1 and corp_code = $2", [SYNTH_RECEIPT, SYNTH_CORP])).rows[0].n;
  record("G09-fixture-collision-refused-without-deletion", Boolean(collisionMsg) && /refusing without deleting existing rows/i.test(collisionMsg ?? "") && collisionRows === 1, {
    refused: Boolean(collisionMsg), messageSignature: fp(collisionMsg ?? ""), rowsPreserved: collisionRows === 1,
  });

  // cleanup own main DB rows is unnecessary — main DB is dropped by the orchestrator after this script.

  const summary = { schema: "d03-comb-db-guard-verify-v1", allPassed: checks.every((c) => c.pass), checks: checks.length, passed: checks.filter((c) => c.pass).length, failed: checks.filter((c) => !c.pass).length, port: ISOLATED_PORT, host: ISOLATED_HOST, fsync: "on", synchronousCommit: "on", runIdTag: mainRunId.slice(0, 8), results: checks };
  writeFileSync(outPath, JSON.stringify(summary, null, 1));
  console.log("SUMMARY", JSON.stringify({ allPassed: summary.allPassed, checks: summary.checks, passed: summary.passed, failed: summary.failed }));
  process.exitCode = summary.allPassed ? 0 : 1;
} finally {
  await pool.end().catch(() => {});
  // Cleanup only fresh DBs created by this verifier (never other runs).
  for (const db of [...createdDbs]) {
    try { await adminDropDb(db); } catch (e) { console.error("cleanup drop failed", db, e.message); }
  }
}
