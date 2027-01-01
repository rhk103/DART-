/**
 * EXT-FC-03 verification — per-run disposable PostgreSQL cluster + creation/disposal identity binding.
 *
 * Every check runs on fresh per-run disposable clusters created and disposed inside this process
 * (127.0.0.1, dynamic free ports, PostgreSQL 18.7, fsync=on, synchronous_commit=on).
 * No shared server, no production DB, no other run's data.
 */
import { writeFileSync, existsSync, readFileSync } from "node:fs";
import { createHash, randomUUID } from "node:crypto";
import {
  createEphemeralCluster, disposeEphemeralCluster, verifyClusterIdentity, manifestEnv, adminUrl,
  createRunDatabase, dropRunDatabase, acquireDatabaseOwnership, verifyOwnershipRow,
  signIdentity, portIsFree, loadPg, DB_REGISTRY_TABLE, OWNER_TABLE, RUNTIME_ROOT,
} from "./closeout-db-guard.mjs";

const outPath = process.argv[2] ?? "/workspace/.tmp/d03_closeout_stage/logs/06-db-guard-verify.json";
const pg = await loadPg();
const fp = (s) => createHash("sha256").update(String(s)).digest("hex").slice(0, 16);
const checks = [];
const record = (id, pass, detail = {}) => { checks.push({ id, pass, ...detail }); console.log(`${pass ? "PASS" : "FAIL"} ${id} ${JSON.stringify(detail).slice(0, 300)}`); };
const tag = () => randomUUID().replaceAll("-", "").slice(0, 8);
const runUrl = (m, db) => `postgresql://${m.role}:${encodeURIComponent(readFileSync(m.rolePasswordFile, "utf8").trim())}@127.0.0.1:${m.port}/${db}`;

const report = { schema: "d03-closeout-db-guard-verify-v1", executedAt: new Date().toISOString(), runtimeRoot: RUNTIME_ROOT, checks: [], clusters: [] };

async function withClient(urlOpts, fn) {
  const c = new pg.Client(urlOpts);
  await c.connect();
  try { return await fn(c); } finally { await c.end().catch(() => {}); }
}

const runA = `guarda${tag()}`;
const runB = `guardb${tag()}`;
let A = null;
let B = null;
let raceWinner = null;

try {
  // ── D01: per-run dedicated disposable cluster provisioned, identity recorded & sealed ──
  A = await createEphemeralCluster({ runId: runA, purpose: "db-guard-verify-A" });
  const aEnv = manifestEnv(A);
  const srvA = await withClient({ connectionString: aEnv.DATABASE_URL }, async (c) => (await c.query(
    "select version() as v, inet_server_port() as port, current_setting('fsync') as fsync, current_setting('synchronous_commit') as sc, current_database() as db, (select system_identifier::text from pg_control_system()) as sysid",
  )).rows[0]);
  const manifestOnDisk = JSON.parse(readFileSync(`${A.clusterDir}/cluster-identity.json`, "utf8"));
  report.clusters.push({ runId: runA, port: A.port, clusterUuid: A.clusterUuid, clusterSystemId: A.clusterSystemId, identitySha256: A.identitySha256 });
  record("D01-per-run-cluster-provisioned-identity-sealed",
    srvA.fsync === "on" && srvA.sc === "on" && String(srvA.v).includes("PostgreSQL 18.7") && Number(srvA.port) === Number(A.port)
    && srvA.db === `dart_closeout_${runA}` && srvA.sysid === A.clusterSystemId && A.identitySha256 === signIdentity(A)
    && manifestOnDisk.identitySha256 === A.identitySha256 && A.clusterDir.endsWith(`run_${runA}`) && /^[a-f0-9]{64}$/.test(A.identitySha256),
    { port: A.port, pgVersion: String(srvA.v).split(" on ")[0], fsync: srvA.fsync, synchronousCommit: srvA.sc,
      systemIdMatchesPgControlSystem: srvA.sysid === A.clusterSystemId, clusterDirFresh: A.clusterDir.endsWith(`run_${runA}`), identitySeal64: /^[a-f0-9]{64}$/.test(A.identitySha256) });

  // ── D02: same-run directory is never reused/adopted (second creation refused) ──
  let reuseErr = null;
  try { await createEphemeralCluster({ runId: runA, purpose: "intruder-reuse" }); } catch (e) { reuseErr = String(e.message); }
  const sentinelAfterReuse = await withClient({ connectionString: aEnv.DATABASE_URL }, async (c) => {
    await c.query("CREATE TABLE IF NOT EXISTS public.closeout_sentinel (id int primary key, note text not null)");
    await c.query("INSERT INTO public.closeout_sentinel (id, note) VALUES (1, 'owned-by-A') ON CONFLICT (id) DO NOTHING");
    return (await c.query("SELECT id, note FROM public.closeout_sentinel")).rows;
  });
  record("D02-same-run-dir-reuse-refused", Boolean(reuseErr) && /already exists/.test(reuseErr ?? "") && sentinelAfterReuse.length === 1 && sentinelAfterReuse[0].note === "owned-by-A",
    { refused: Boolean(reuseErr), reason: fp(reuseErr ?? ""), sentinelIntact: sentinelAfterReuse.length === 1 });

  // ── D02b: concurrent creation of the same run dir → exactly 1 winner (atomic mkdir + O_EXCL) ──
  const raceRun = `guardrace${tag()}`;
  const raceSettled = await Promise.allSettled([
    createEphemeralCluster({ runId: raceRun, purpose: "race-create-0" }),
    createEphemeralCluster({ runId: raceRun, purpose: "race-create-1" }),
  ]);
  const raceWinners = raceSettled.filter((s) => s.status === "fulfilled");
  const raceLosers = raceSettled.filter((s) => s.status === "rejected");
  if (raceWinners.length === 1) raceWinner = raceWinners[0].value;
  record("D02b-concurrent-dir-acquisition-single-winner", raceWinners.length === 1 && raceLosers.length === 1 && /already exists|EEXIST/.test(String(raceLosers[0]?.reason?.message ?? "")),
    { racers: 2, winners: raceWinners.length, refused: raceLosers.length });

  // ── D03: atomic singleton ownership acquisition (8 concurrent) — 1 winner / 7 refused ──
  const mainPool = new pg.Pool({ connectionString: aEnv.DATABASE_URL, max: 4 });
  const owned = await acquireDatabaseOwnership(mainPool, A, { runId: `${runA}-main`, purpose: "guard-main" });
  await mainPool.query(`CREATE TABLE IF NOT EXISTS public.closeout_sentinel (id int primary key, note text not null)`);
  await mainPool.query(`INSERT INTO public.closeout_sentinel (id, note) VALUES (1, 'owned-by-A') ON CONFLICT (id) DO NOTHING`);
  // fresh DB for the race (owned by this same run & cluster so identity binding holds)
  const raceDb = `dart_closeout_race_${tag()}`;
  await createRunDatabase(A, pg, { dbName: raceDb, purpose: "ownership-race" });
  const raceUrl = runUrl(A, raceDb);
  const racePw = readFileSync(A.rolePasswordFile, "utf8").trim();
  const racePools = Array.from({ length: 8 }, () => new pg.Pool({ connectionString: raceUrl, max: 1 }));
  const racers = Array.from({ length: 8 }, (_, i) => `race-${i}-${tag()}`);
  const settled = await Promise.allSettled(racers.map((r, i) => acquireDatabaseOwnership(racePools[i], A, { runId: r, purpose: `race-${i}` })));
  const winners = settled.map((s, i) => ({ s, runId: racers[i] })).filter((x) => x.s.status === "fulfilled");
  const losers = settled.filter((s) => s.status === "rejected");
  const raceOwnerRows = await withClient({ connectionString: raceUrl }, async (c) => (await c.query(`SELECT run_id, cluster_uuid, cluster_system_id, port FROM ${OWNER_TABLE}`)).rows);
  for (const p of racePools) await p.end().catch(() => {});
  record("D03-atomic-singleton-ownership-single-winner",
    winners.length === 1 && losers.length === 7 && raceOwnerRows.length === 1 && raceOwnerRows[0].run_id === winners[0].runId
    && raceOwnerRows[0].cluster_uuid === A.clusterUuid && raceOwnerRows[0].cluster_system_id === A.clusterSystemId && losers.every((l) => /ownership conflict/i.test(String(l.reason?.message ?? ""))),
    { racers: 8, winners: winners.length, refused: losers.length, ownerRows: raceOwnerRows.length, winnerOwnsMarker: raceOwnerRows[0]?.run_id === winners[0]?.runId, ownerBoundToCluster: raceOwnerRows[0]?.cluster_uuid === A.clusterUuid });

  // ── D04: re-acquisition on the SAME owned DB refused, no overwrite, sentinel intact ──
  let reacquireErr = null;
  const intruderPool = new pg.Pool({ connectionString: aEnv.DATABASE_URL, max: 2 });
  try { await acquireDatabaseOwnership(intruderPool, A, { runId: `intruder-${tag()}`, purpose: "intruder" }); } catch (e) { reacquireErr = String(e.message); }
  await intruderPool.end().catch(() => {});
  const sentinelAfter = (await mainPool.query("SELECT id, note FROM public.closeout_sentinel")).rows;
  const mainOwnerAfter = (await mainPool.query(`SELECT run_id FROM ${OWNER_TABLE}`)).rows;
  record("D04-second-acquisition-refused-no-overwrite",
    Boolean(reacquireErr) && /ownership conflict/i.test(reacquireErr ?? "") && mainOwnerAfter.length === 1 && mainOwnerAfter[0].run_id === `${runA}-main` && sentinelAfter.length === 1 && sentinelAfter[0].note === "owned-by-A",
    { refused: Boolean(reacquireErr), ownerRows: mainOwnerAfter.length, ownerUnchanged: mainOwnerAfter[0]?.run_id === `${runA}-main`, sentinelIntact: sentinelAfter.length === 1 });

  // ── D05: drop of another run's DB (registered to a different run in same cluster) refused, data intact ──
  const foreignDb = `dart_closeout_other_${tag()}`;
  await withClient(adminUrl(A, "postgres"), async (c) => {
    await c.query(`CREATE DATABASE "${foreignDb}" OWNER ${A.role}`);
    await c.query(`INSERT INTO ${DB_REGISTRY_TABLE} (db_name, run_id, cluster_uuid, cluster_system_id, port, purpose) VALUES ($1,$2,$3,$4,$5,$6)`,
      [foreignDb, `otherrun-${tag()}`, randomUUID(), "0000000000000000000", A.port, "simulated-other-run"]);
  });
  const foreignUrl = runUrl(A, foreignDb);
  await withClient({ connectionString: foreignUrl }, async (c) => {
    await c.query("CREATE TABLE public.foreign_sentinel (id int primary key, note text)");
    await c.query("INSERT INTO public.foreign_sentinel VALUES (1, 'foreign-run-data')");
  });
  const dropForeign = await dropRunDatabase(A, pg, { dbName: foreignDb });
  const foreignInfo = await withClient(adminUrl(A, "postgres"), async (c) => {
    const exists = (await c.query("select 1 from pg_database where datname = $1", [foreignDb])).rows.length === 1;
    return { exists };
  });
  const foreignSentinel = existsSync("/dev/null") ? await withClient({ connectionString: foreignUrl }, async (c) => (await c.query("SELECT note FROM public.foreign_sentinel WHERE id = 1")).rows[0]?.note) : null;
  record("D05-foreign-other-run-db-drop-refused",
    dropForeign.dropped === false && dropForeign.reason === "owned_by_other_run" && foreignInfo.exists === true && foreignSentinel === "foreign-run-data",
    { dropped: dropForeign.dropped, reason: dropForeign.reason, dbStillExists: foreignInfo.exists, dataIntact: foreignSentinel === "foreign-run-data" });

  // ── D06: drop of an unregistered/anonymous DB refused, data intact ──
  const anonDb = `dart_closeout_anon_${tag()}`;
  await withClient(adminUrl(A, "postgres"), async (c) => { await c.query(`CREATE DATABASE "${anonDb}" OWNER ${A.role}`); });
  await withClient({ connectionString: runUrl(A, anonDb), password: racePw }, async (c) => {
    await c.query("CREATE TABLE public.anon_sentinel (id int primary key, note text)");
    await c.query("INSERT INTO public.anon_sentinel VALUES (1, 'unregistered-data')");
  });
  const dropAnon = await dropRunDatabase(A, pg, { dbName: anonDb });
  const anonStill = await withClient(adminUrl(A, "postgres"), async (c) => (await c.query("select 1 from pg_database where datname = $1", [anonDb])).rows.length === 1);
  const anonSentinel = await withClient({ connectionString: runUrl(A, anonDb) }, async (c) => (await c.query("SELECT note FROM public.anon_sentinel WHERE id = 1")).rows[0]?.note);
  record("D06-unregistered-db-drop-refused",
    dropAnon.dropped === false && dropAnon.reason === "unregistered_db_refused" && anonStill === true && anonSentinel === "unregistered-data",
    { dropped: dropAnon.dropped, reason: dropAnon.reason, dbStillExists: anonStill, dataIntact: anonSentinel === "unregistered-data" });

  // ── D07: positive control — this run's own registered DB can be dropped ──
  const ownDb = `dart_closeout_mine_${tag()}`;
  const ownCreated = await createRunDatabase(A, pg, { dbName: ownDb, purpose: "own-drop-positive" });
  const dropOwn = await dropRunDatabase(A, pg, { dbName: ownDb });
  const ownExists = await withClient(adminUrl(A, "postgres"), async (c) => (await c.query("select 1 from pg_database where datname = $1", [ownDb])).rows.length === 1);
  record("D07-own-registered-db-drop-succeeds", ownCreated.registry.run_id === A.runId && dropOwn.dropped === true && ownExists === false,
    { createdForOwnRun: ownCreated.registry.run_id === A.runId, dropped: dropOwn.dropped, dbStillExists: ownExists });

  // ── D08: disposal refused on tampered identity — cluster keeps running, data intact ──
  const tamperedSeal = { ...A, identitySha256: signIdentity({ ...A, clusterUuid: randomUUID() }) };
  const tamperedSystem = { ...A, clusterSystemId: "9999999999999999999" };
  tamperedSystem.identitySha256 = signIdentity(tamperedSystem);
  const disposeTamperedSeal = disposeEphemeralCluster(tamperedSeal);
  const disposeTamperedSystem = disposeEphemeralCluster(tamperedSystem);
  const stillAlive = verifyClusterIdentity(A).ok;
  const aliveQuery = await withClient({ connectionString: aEnv.DATABASE_URL }, async (c) => (await c.query("SELECT note FROM public.closeout_sentinel WHERE id = 1")).rows[0]?.note);
  record("D08-disposal-refused-on-identity-mismatch",
    disposeTamperedSeal.disposed === false && disposeTamperedSeal.reason === "cluster_identity_mismatch" && disposeTamperedSystem.disposed === false && disposeTamperedSystem.reason === "cluster_identity_mismatch"
    && stillAlive === true && aliveQuery === "owned-by-A",
    { sealTamperRefused: disposeTamperedSeal.disposed === false, systemIdTamperRefused: disposeTamperedSystem.disposed === false, clusterStillAlive: stillAlive, dataIntact: aliveQuery === "owned-by-A",
      sealFailedChecks: disposeTamperedSeal.failedChecks, systemFailedChecks: disposeTamperedSystem.failedChecks });

  // ── D09: cross-cluster disposal refused — A's authority cannot stop/delete cluster B's directory ──
  B = await createEphemeralCluster({ runId: runB, purpose: "db-guard-verify-B" });
  report.clusters.push({ runId: runB, port: B.port, clusterUuid: B.clusterUuid, clusterSystemId: B.clusterSystemId, identitySha256: B.identitySha256 });
  const crossManifest = { ...A, clusterDir: B.clusterDir, pgdata: B.pgdata, runDir: B.runDir };
  crossManifest.identitySha256 = signIdentity(crossManifest);
  const crossDispose = disposeEphemeralCluster(crossManifest);
  const bAlive = verifyClusterIdentity(B).ok;
  // also: A's manifest pointed at B's dir but claiming A's runId (dir basename mismatch)
  const crossName = { ...A, clusterDir: B.clusterDir, pgdata: B.pgdata, runDir: B.runDir, clusterUuid: B.clusterUuid, clusterSystemId: B.clusterSystemId, port: B.port };
  crossName.identitySha256 = signIdentity(crossName);
  const crossNameDispose = disposeEphemeralCluster(crossName);
  record("D09-cross-cluster-disposal-refused", crossDispose.disposed === false && crossNameDispose.disposed === false && bAlive === true && verifyClusterIdentity(A).ok === true,
    { crossDisposeRefused: crossDispose.disposed === false, crossReason: crossDispose.reason, crossNameRefused: crossNameDispose.disposed === false, crossNameReason: crossNameDispose.reason, clusterBAlive: bAlive });

  // ── D10: synthetic ownership conflict refused without deleting/modifying existing row (zero data loss) ──
  const conflictDb = `dart_closeout_conflict_${tag()}`;
  await createRunDatabase(A, pg, { dbName: conflictDb, purpose: "synthetic-conflict" });
  const conflictUrl = runUrl(A, conflictDb);
  await withClient({ connectionString: conflictUrl, password: racePw }, async (c) => {
    await c.query("CREATE TABLE public.conflict_sentinel (id int primary key, note text)");
    await c.query("INSERT INTO public.conflict_sentinel VALUES (1, 'pre-existing-row')");
    await c.query(`CREATE TABLE ${OWNER_TABLE} (lock_key text PRIMARY KEY CHECK (lock_key='singleton'), run_id text NOT NULL, purpose text NOT NULL, cluster_uuid text NOT NULL, cluster_system_id text NOT NULL, port integer NOT NULL, pgdata text NOT NULL, owner_pid integer NOT NULL, created_at timestamptz NOT NULL DEFAULT now())`);
    await c.query(`INSERT INTO ${OWNER_TABLE} VALUES ('singleton','synthetic-existing-owner','seeded-conflict',$1,$2,$3,$4,0,now())`, [A.clusterUuid, A.clusterSystemId, A.port, A.pgdata]);
  });
  const cp = new pg.Pool({ connectionString: conflictUrl, max: 2 });
  let conflictErr = null;
  try { await acquireDatabaseOwnership(cp, A, { runId: `new-run-${tag()}`, purpose: "conflict-attempt" }); } catch (e) { conflictErr = String(e.message); }
  const conflictOwner = (await cp.query(`SELECT run_id, created_at FROM ${OWNER_TABLE}`)).rows;
  const conflictSentinel = (await cp.query("SELECT note FROM public.conflict_sentinel WHERE id = 1")).rows[0]?.note;
  await cp.end().catch(() => {});
  record("D10-synthetic-conflict-refused-zero-data-loss",
    Boolean(conflictErr) && /ownership conflict/i.test(conflictErr ?? "") && conflictOwner.length === 1 && conflictOwner[0].run_id === "synthetic-existing-owner" && conflictSentinel === "pre-existing-row",
    { refused: Boolean(conflictErr), existingOwnerPreserved: conflictOwner[0]?.run_id === "synthetic-existing-owner", sentinelIntact: conflictSentinel === "pre-existing-row" });

  // ── D11: ownership guard refuses a non-run / non-isolated target DB ──
  const postgresPool = new pg.Pool({ connectionString: `postgresql://postgres:${encodeURIComponent(readFileSync(A.postgresPasswordFile, "utf8").trim())}@127.0.0.1:${A.port}/postgres`, max: 1 });
  let targetErr = null;
  try { await acquireDatabaseOwnership(postgresPool, A, { runId: "x", purpose: "non-isolated" }); } catch (e) { targetErr = String(e.message); }
  await postgresPool.end().catch(() => {});
  record("D11-non-run-db-target-refused", Boolean(targetErr) && /not a run-owned disposable database/.test(targetErr ?? ""), { refused: Boolean(targetErr), reasonSignature: fp(targetErr ?? "") });
  // unregistered/disposable-looking DB is also refused by the ownership guard
  const unregPool = new pg.Pool({ connectionString: runUrl(A, anonDb), max: 1 });
  let unregErr = null;
  try { await acquireDatabaseOwnership(unregPool, A, { runId: `unreg-${tag()}`, purpose: "unregistered" }); } catch (e) { unregErr = String(e.message); }
  await unregPool.end().catch(() => {});
  record("D11b-unregistered-db-ownership-refused", Boolean(unregErr) && /no creation registry row/.test(unregErr ?? ""), { refused: Boolean(unregErr), reasonSignature: fp(unregErr ?? "") });

  // ── D12: own cluster disposal succeeds — stop + verify + delete exact dir + record ──
  await mainPool.end().catch(() => {});
  const portBeforeA = A.port;
  const disposeA = disposeEphemeralCluster(A);
  const portFreeAfterA = await portIsFree(portBeforeA);
  record("D12-own-cluster-disposal-success",
    disposeA.disposed === true && disposeA.record.clusterDirRemoved === true && disposeA.record.postmasterPidGone === true && existsSync(A.clusterDir) === false && portFreeAfterA === true
    && disposeA.record.identitySha256 === A.identitySha256 && disposeA.record.clusterSystemId === A.clusterSystemId,
    { disposed: disposeA.disposed, clusterDirRemoved: disposeA.record?.clusterDirRemoved, postmasterPidGone: disposeA.record?.postmasterPidGone, portFree: portFreeAfterA, port: portBeforeA, identityRecorded: disposeA.record?.identitySha256 === A.identitySha256 });

  // ── D13: stale manifest after disposal refused (no re-dispose, no side effects) ──
  const disposeStale = disposeEphemeralCluster(A);
  record("D13-stale-manifest-after-disposal-refused", disposeStale.disposed === false, { disposed: disposeStale.disposed, reason: disposeStale.reason });

  // cleanup cluster B (own disposal, success path)
  const disposeB = disposeEphemeralCluster(B);
  record("D14-second-run-cluster-disposal-success", disposeB.disposed === true && existsSync(B.clusterDir) === false && (await portIsFree(B.port)) === true,
    { disposed: disposeB.disposed, clusterDirRemoved: disposeB.record?.clusterDirRemoved, portFree: await portIsFree(B.port) });
  B = null;
} catch (e) {
  record("HARNESS-UNEXPECTED-ERROR", false, { error: String(e.stack ?? e).slice(0, 1200) });
  // best-effort disposal of clusters that still match their own identity
  for (const m of [raceWinner, A, B]) {
    if (!m) continue;
    try { const r = disposeEphemeralCluster(m); console.log("cleanup", m.runId, r.disposed, r.reason ?? ""); } catch (err) { console.log("cleanup-error", m?.runId, String(err).slice(0, 200)); }
  }
}

report.checks = checks;
report.summary = { total: checks.length, passed: checks.filter((c) => c.pass).length, failed: checks.filter((c) => !c.pass).length };
report.allPassed = report.summary.failed === 0;
writeFileSync(outPath, JSON.stringify(report, null, 1));
console.log("SUMMARY", JSON.stringify(report.summary), "allPassed=", report.allPassed);
process.exit(report.allPassed ? 0 : 1);
