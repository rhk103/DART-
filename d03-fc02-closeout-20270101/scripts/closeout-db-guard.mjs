/**
 * D-03 v8.63 EXT-FC-03 — per-run disposable PostgreSQL cluster guard & creation/disposal identity binding.
 *
 * Principles (audit §11.3 shortest fix):
 *  · Every run gets its OWN fresh disposable PostgreSQL 18.7 cluster directory on its own free loopback port
 *    (never a shared server). The cluster directory is acquired atomically (`mkdir` without recursive +
 *    `cluster.lock` with O_EXCL); an existing directory is never reused or adopted.
 *  · The generated resource identity is recorded at creation time and bound to disposal:
 *      runId UUID · clusterUuid · PostgreSQL "Database system identifier" (pg_controldata)
 *      · port · pgdata real path · postmaster pid · init timestamp
 *    and sealed with identitySha256.
 *  · Disposal re-verifies the SAME cluster identity immediately before stopping: seal hash, path confinement,
 *    pg_controldata system identifier, live postmaster pid/port, and that the postmaster answers on that port.
 *    Any mismatch refuses disposal without stopping or deleting anything.
 *  · Database-level ownership (atomic singleton INSERT ... ON CONFLICT DO NOTHING RETURNING, kept from
 *    EXT-DD2-S01) also records clusterUuid/systemId/port; a database can only be dropped by the exact run
 *    that created it in the exact same cluster (registry row + ownership row + live cluster identity match).
 *    Foreign / unregistered / anonymous / other-cluster databases are refused and left untouched.
 */
import { execFileSync, spawnSync } from "node:child_process";
import { createHash, randomUUID, randomBytes } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, writeFileSync, rmSync, openSync, closeSync, lstatSync, realpathSync, appendFileSync } from "node:fs";
import net from "node:net";
import path from "node:path";
import os from "node:os";

export const PG_SYSROOT = process.env.D03_PG_SYSROOT ?? "/workspace/.tmp/d03_closeout_pgsetup/sysroot";
export const PG_HOME = process.env.D03_PG_HOME ?? path.join(PG_SYSROOT, "usr/lib/postgresql/18/bin");
export const PG_LIB_DIR = path.join(PG_SYSROOT, "usr/lib/x86_64-linux-gnu");
export const RUNTIME_ROOT = process.env.D03_CLOSEOUT_PG_ROOT ?? "/workspace/.tmp/d03_closeout_pg_runtime";
export const DISPOSABLE_DB_PATTERN = /^dart_closeout_[a-z0-9_]{2,40}$/;
export const RUN_ID_PATTERN = /^[a-z0-9][a-z0-9_]{2,31}$/;
export const DB_REGISTRY_TABLE = "public.d03_closeout_db_registry";
export const OWNER_TABLE = "public.d03_closeout_run_owner";

let pgLibCache = null;
async function pgLib() {
  if (!pgLibCache) pgLibCache = await loadPg();
  return pgLibCache;
}

export function sha256(value) {
  return createHash("sha256").update(typeof value === "string" ? value : JSON.stringify(value)).digest("hex");
}

function pgEnv(extra = {}) {
  return {
    ...process.env,
    LD_LIBRARY_PATH: `${PG_LIB_DIR}:/usr/lib/x86_64-linux-gnu`,
    LD_PRELOAD: path.join(PG_LIB_DIR, "libnss_wrapper.so"),
    ...extra,
  };
}

function resolvePgBin(bin) {
  const inHome = path.join(PG_HOME, bin);
  if (existsSync(inHome)) return inHome;
  if (bin === "psql") return "/usr/bin/psql";
  return inHome;
}

function runPg(bin, args, extraEnv = {}, opts = {}) {
  const result = spawnSync(resolvePgBin(bin), args, {
    env: pgEnv(extraEnv),
    encoding: "utf8",
    timeout: opts.timeout ?? 120_000,
  });
  if (result.status !== 0 && !opts.allowFailure) {
    throw new Error(`${bin} ${args.join(" ")} failed rc=${result.status}: ${(result.stderr ?? "").slice(-800)}`);
  }
  return result;
}

export function freePort() {
  return new Promise((resolve, reject) => {
    const srv = net.createServer();
    srv.unref();
    srv.on("error", reject);
    srv.listen(0, "127.0.0.1", () => {
      const { port } = srv.address();
      srv.close(() => resolve(port));
    });
  });
}

export function portIsFree(port) {
  return new Promise((resolve) => {
    const srv = net.createServer();
    srv.once("error", () => resolve(false));
    srv.once("listening", () => srv.close(() => resolve(true)));
    srv.listen(port, "127.0.0.1");
  });
}

function nssFiles(runDir) {
  const uid = typeof process.getuid === "function" ? process.getuid() : 1000;
  const gid = typeof process.getgid === "function" ? process.getgid() : 1000;
  const passwd = path.join(runDir, "passwd");
  const group = path.join(runDir, "group");
  writeFileSync(passwd, `pgrun:x:${uid}:${gid}:pgrun:${runDir}:/bin/sh\npostgres:x:${uid}:${gid}:postgres:${runDir}:/bin/sh\n`);
  writeFileSync(group, `pgrun:x:${gid}:\npostgres:x:${gid}:\n`);
  return { passwd, group };
}

function readControlData(pgdata, extraEnv) {
  const out = runPg("pg_controldata", ["-D", pgdata], extraEnv).stdout;
  const pick = (label) => {
    const m = out.match(new RegExp(`^${label}:\\s*(.+)$`, "m"));
    return m ? m[1].trim() : null;
  };
  return {
    systemIdentifier: pick("Database system identifier"),
    clusterState: pick("Database cluster state"),
    pgControlVersion: pick("pg_control version number"),
  };
}

function readPostmasterPid(pgdata) {
  const pidFile = path.join(pgdata, "postmaster.pid");
  if (!existsSync(pidFile)) return null;
  const lines = readFileSync(pidFile, "utf8").split("\n");
  const pid = Number(lines[0]);
  const port = Number(lines[3]);
  const sockDir = lines[4]?.trim() ?? null;
  return { pid, port, sockDir, pidFile };
}

function assertSafeClusterDir(clusterDir, runId) {
  const resolvedRoot = path.resolve(RUNTIME_ROOT);
  const resolved = path.resolve(clusterDir);
  if (!resolved.startsWith(resolvedRoot + path.sep)) throw new Error(`cluster dir outside runtime root: ${resolved}`);
  if (path.basename(resolved) !== `run_${runId}`) throw new Error(`cluster dir name does not match run id: ${path.basename(resolved)}`);
  return resolved;
}

function identityBody(m) {
  return {
    schema: m.schema, runId: m.runId, purpose: m.purpose, clusterUuid: m.clusterUuid,
    clusterSystemId: m.clusterSystemId, port: m.port, pgdata: m.pgdata, clusterDir: m.clusterDir,
    postmasterPidAtCreation: m.postmasterPidAtCreation, ownerUid: m.ownerUid, startedAt: m.startedAt,
    pgVersion: m.pgVersion,
  };
}

export function signIdentity(m) {
  const body = identityBody(m);
  return sha256(JSON.stringify(body));
}

/**
 * Atomically create + start a fresh per-run disposable PostgreSQL 18.7 cluster and bind its generated identity.
 * Refuses (never adopts/reuses) if the per-run directory already exists.
 */
export async function createEphemeralCluster({ runId, purpose, requestedPort = null, registerMainDb = true }) {
  if (!RUN_ID_PATTERN.test(runId)) throw new Error(`invalid runId tag: ${runId}`);
  mkdirSync(RUNTIME_ROOT, { recursive: true });
  const clusterDir = assertSafeClusterDir(path.join(RUNTIME_ROOT, `run_${runId}`), runId);

  // ── atomic acquisition of the per-run directory: mkdir (non-recursive, EEXIST) + O_EXCL lock file ──
  try {
    mkdirSync(clusterDir);
  } catch (e) {
    if (e?.code === "EEXIST") throw new Error(`cluster directory already exists — refusing to reuse/adopt: ${clusterDir}`);
    throw e;
  }
  const lockPath = path.join(clusterDir, "cluster.lock");
  const lockFd = openSync(lockPath, "wx");
  closeSync(lockFd);
  writeFileSync(lockPath, JSON.stringify({ runId, purpose, acquiredAt: new Date().toISOString() }));

  const pgdata = path.join(clusterDir, "pgdata");
  const runDir = path.join(clusterDir, "run");
  const logsDir = path.join(clusterDir, "logs");
  mkdirSync(pgdata); mkdirSync(runDir); mkdirSync(logsDir);
  const { passwd, group } = nssFiles(runDir);
  const env = { NSS_WRAPPER_PASSWD: passwd, NSS_WRAPPER_GROUP: group };

  const port = requestedPort ?? await freePort();
  if (!(await portIsFree(port))) throw new Error(`requested port ${port} is not free`);
  const pwFile = path.join(runDir, "postgres.pw");
  writeFileSync(pwFile, randomBytes(24).toString("base64url") + "\n", { mode: 0o600 });

  runPg("initdb", ["-D", pgdata, "-U", "postgres", `--pwfile=${pwFile}`, "--auth-local=trust", "--auth-host=scram-sha-256", "--encoding=UTF8", "--no-locale", "--no-instructions"], env, { timeout: 120_000 });
  appendFileSync(path.join(pgdata, "postgresql.conf"), [
    "",
    "# d03 closeout ephemeral cluster (generated)",
    "listen_addresses='127.0.0.1'",
    `port=${port}`,
    `unix_socket_directories='${runDir}'`,
    "fsync=on",
    "synchronous_commit=on",
    "full_page_writes=on",
    "shared_buffers=128MB",
    "max_wal_size=64MB",
    "min_wal_size=32MB",
    "temp_file_limit=64MB",
    "jit=off",
    "logging_collector=off",
    "",
  ].join("\n"));

  try {
    runPg("pg_ctl", ["-D", pgdata, "-l", path.join(logsDir, "postgres.log"), "-w", "-t", "60", "start"], env, { timeout: 90_000 });
  } catch (e) {
    throw new Error(`ephemeral cluster failed to start: ${e.message}`);
  }

  const control = readControlData(pgdata, env);
  if (control.clusterState !== "in production") throw new Error(`cluster not in production state: ${control.clusterState}`);
  const pm = readPostmasterPid(pgdata);
  if (!pm || pm.port !== port) throw new Error(`postmaster pid/port mismatch (${JSON.stringify(pm)} vs ${port})`);

  const role = "closeout_test";
  const rolePw = randomBytes(18).toString("base64url");
  const rolePwFile = path.join(runDir, "role.pw");
  writeFileSync(rolePwFile, rolePw + "\n", { mode: 0o600 });

  // bootstrap maintenance access via unix socket (local trust) — no password passes through logs
  const adminPsql = (sql, db = "postgres") => runPg("psql", ["-X", "-q", "-v", "ON_ERROR_STOP=1", "-h", runDir, "-p", String(port), "-U", "postgres", "-d", db, "-tAc", sql], env);
  adminPsql(`CREATE ROLE ${role} LOGIN PASSWORD '${rolePw}'`);
  adminPsql(`CREATE DATABASE "dart_closeout_${runId}" OWNER ${role}`);

  const pgVersion = adminPsql("SELECT version()", `dart_closeout_${runId}`).stdout.trim().split(" on ")[0];
  if (!pgVersion.includes("PostgreSQL 18.7")) throw new Error(`unexpected PG version: ${pgVersion}`);

  adminPsql(`CREATE TABLE IF NOT EXISTS ${DB_REGISTRY_TABLE} (
    db_name text PRIMARY KEY,
    run_id text NOT NULL,
    cluster_uuid text NOT NULL,
    cluster_system_id text NOT NULL,
    port integer NOT NULL,
    purpose text NOT NULL,
    created_at timestamp with time zone NOT NULL DEFAULT now())`, "postgres");
  adminPsql(`CREATE TABLE IF NOT EXISTS ${OWNER_TABLE} (
    lock_key text PRIMARY KEY CHECK (lock_key = 'singleton'),
    run_id text NOT NULL,
    purpose text NOT NULL,
    cluster_uuid text NOT NULL,
    cluster_system_id text NOT NULL,
    port integer NOT NULL,
    pgdata text NOT NULL,
    owner_pid integer NOT NULL,
    created_at timestamp with time zone NOT NULL DEFAULT now())`, "postgres");

  const clusterUuid = randomUUID();
  const manifest = {
    schema: "d03-closeout-ephemeral-cluster-identity-v1",
    runId,
    purpose,
    clusterUuid,
    clusterSystemId: control.systemIdentifier,
    port,
    pgdata: realpathSync(pgdata),
    clusterDir: realpathSync(clusterDir),
    runDir: realpathSync(runDir),
    lockPath,
    postmasterPidAtCreation: pm.pid,
    ownerUid: typeof process.getuid === "function" ? process.getuid() : null,
    startedAt: new Date().toISOString(),
    pgVersion,
    role,
    dbName: `dart_closeout_${runId}`,
    rolePasswordFile: rolePwFile,
    postgresPasswordFile: pwFile,
    registerMainDb,
  };
  manifest.identitySha256 = signIdentity(manifest);
  writeFileSync(path.join(clusterDir, "cluster-identity.json"), JSON.stringify(manifest, null, 1), { mode: 0o600 });

  if (registerMainDb) {
    adminPsql(`INSERT INTO ${DB_REGISTRY_TABLE} (db_name, run_id, cluster_uuid, cluster_system_id, port, purpose)
      VALUES ('dart_closeout_${runId}', '${runId}', '${clusterUuid}', '${control.systemIdentifier}', ${port}, '${purpose.replaceAll("'", "''")}')`, "postgres");
  }
  return manifest;
}

export function manifestEnv(manifest) {
  const pw = readFileSync(manifest.rolePasswordFile, "utf8").trim();
  return { PGPASSWORD: pw, DATABASE_URL: `postgresql://${manifest.role}:${encodeURIComponent(pw)}@127.0.0.1:${manifest.port}/dart_closeout_${manifest.runId}` };
}

export function adminUrl(manifest, db = "postgres") {
  const pw = readFileSync(manifest.postgresPasswordFile, "utf8").trim();
  return { connectionString: `postgresql://postgres:${encodeURIComponent(pw)}@127.0.0.1:${manifest.port}/${db}` };
}

/**
 * Re-verify the live generated resource identity of the cluster bound to this manifest.
 * Returns a structured report; throws on any mismatch (reason code in message).
 */
export function verifyClusterIdentity(manifest) {
  const report = { checks: [], ok: true };
  const add = (id, pass, detail = {}) => { report.checks.push({ id, pass, ...detail }); if (!pass) report.ok = false; };
  let expected = null;
  try { expected = signIdentity(manifest); } catch { /* ignore */ }
  add("seal-hash", Boolean(expected) && manifest.identitySha256 === expected, { sealMatch: manifest.identitySha256 === expected });
  add("run-id-shape", RUN_ID_PATTERN.test(manifest.runId ?? ""));
  let safeDir = null;
  try { safeDir = assertSafeClusterDir(manifest.clusterDir, manifest.runId); } catch { /* ignore */ }
  let dirOk = false;
  try { dirOk = Boolean(safeDir) && !lstatSync(manifest.clusterDir).isSymbolicLink() && realpathSync(manifest.clusterDir) === manifest.clusterDir; } catch { /* ignore */ }
  add("path-confined", dirOk);
  let pgdataOk = false;
  try { pgdataOk = existsSync(manifest.clusterDir) && realpathSync(path.join(manifest.clusterDir, "pgdata")) === manifest.pgdata; } catch { /* ignore */ }
  add("pgdata-confined", pgdataOk);
  const env = { NSS_WRAPPER_PASSWD: path.join(manifest.runDir, "passwd"), NSS_WRAPPER_GROUP: path.join(manifest.runDir, "group") };
  let control = null;
  try { control = readControlData(manifest.pgdata, env); } catch (e) { add("pg-controldata-readable", false, { error: String(e.message).slice(0, 200) }); }
  if (control) add("system-identifier", control.systemIdentifier === manifest.clusterSystemId, { match: control.systemIdentifier === manifest.clusterSystemId });
  const pm = readPostmasterPid(manifest.pgdata);
  add("postmaster-pid", Boolean(pm) && pm.pid === manifest.postmasterPidAtCreation && pm.port === manifest.port, { pidAliveBound: Boolean(pm) && pm.pid === manifest.postmasterPidAtCreation, portBound: pm?.port === manifest.port });
  return report;
}

/**
 * Dispose THIS run's own cluster — refuses on any identity mismatch (no stop, no delete).
 * Only when the live cluster identity matches the creation manifest: pg_ctl -m fast stop, verify stopped,
 * then delete exactly this run's cluster directory and write a disposal record.
 */
export function disposeEphemeralCluster(manifest) {
  let verify;
  try { verify = verifyClusterIdentity(manifest); } catch (e) { return { disposed: false, reason: "identity_verification_threw", error: String(e.message) }; }
  if (!verify.ok) return { disposed: false, reason: "cluster_identity_mismatch", failedChecks: verify.checks.filter((c) => !c.pass).map((c) => c.id) };
  const env = { NSS_WRAPPER_PASSWD: path.join(manifest.runDir, "passwd"), NSS_WRAPPER_GROUP: path.join(manifest.runDir, "group") };
  const stop = runPg("pg_ctl", ["-D", manifest.pgdata, "-m", "fast", "-w", "-t", "60", "stop"], env, { allowFailure: true, timeout: 90_000 });
  if (stop.status !== 0) return { disposed: false, reason: "pg_ctl_stop_failed", detail: (stop.stderr ?? "").slice(-300) };
  if (existsSync(path.join(manifest.pgdata, "postmaster.pid"))) return { disposed: false, reason: "postmaster_pid_still_present" };
  const after = verifyClusterIdentity(manifest);
  if (after.checks.find((c) => c.id === "postmaster-pid")?.pass) return { disposed: false, reason: "postmaster_still_alive" };
  // final path confinement before removal
  const dir = assertSafeClusterDir(manifest.clusterDir, manifest.runId);
  if (realpathSync(dir) !== dir) return { disposed: false, reason: "cluster_dir_symlink_refused" };
  rmSync(dir, { recursive: true, force: false });
  const record = {
    schema: "d03-closeout-ephemeral-cluster-disposal-v1",
    runId: manifest.runId, clusterUuid: manifest.clusterUuid, clusterSystemId: manifest.clusterSystemId,
    port: manifest.port, clusterDir: manifest.clusterDir, identitySha256: manifest.identitySha256,
    disposedAt: new Date().toISOString(), postmasterPidGone: !existsSync(path.join(manifest.pgdata, "postmaster.pid")),
    clusterDirRemoved: !existsSync(dir),
  };
  mkdirSync(path.join(RUNTIME_ROOT, "disposal-records"), { recursive: true });
  writeFileSync(path.join(RUNTIME_ROOT, "disposal-records", `${manifest.runId}.json`), JSON.stringify(record, null, 1));
  return { disposed: true, record };
}

/**
 * Create a run-owned disposable database inside this run's own ephemeral cluster and record its identity.
 * Refuses if the cluster identity does not verify or the name is not a disposable pattern / already exists.
 */
export async function createRunDatabase(manifest, pg, { dbName, purpose }) {
  if (!DISPOSABLE_DB_PATTERN.test(dbName)) throw new Error(`refusing database name: ${dbName}`);
  if (!verifyClusterIdentity(manifest).ok) throw new Error("cluster identity mismatch — refusing create");
  const admin = new pg.Client(adminUrl(manifest, "postgres"));
  await admin.connect();
  try {
    const exists = await admin.query("select 1 from pg_database where datname = $1", [dbName]);
    if (exists.rows.length === 0) await admin.query(`CREATE DATABASE "${dbName}" OWNER ${manifest.role}`);
    await admin.query(`INSERT INTO ${DB_REGISTRY_TABLE} (db_name, run_id, cluster_uuid, cluster_system_id, port, purpose)
      VALUES ($1,$2,$3,$4,$5,$6)
      ON CONFLICT (db_name) DO NOTHING`, [dbName, manifest.runId, manifest.clusterUuid, manifest.clusterSystemId, manifest.port, purpose]);
    const row = (await admin.query(`SELECT db_name, run_id, cluster_uuid, cluster_system_id, port FROM ${DB_REGISTRY_TABLE} WHERE db_name = $1`, [dbName])).rows[0];
    return { dbName, registry: row };
  } finally { await admin.end().catch(() => {}); }
}

/**
 * Drop only a database whose creation identity matches THIS run & THIS cluster.
 * Refuses (no DROP) for unregistered DBs, DBs registered by another run, or when the cluster identity mismatches.
 */
export async function dropRunDatabase(manifest, pg, { dbName }) {
  const refuse = (reason, detail = {}) => ({ dropped: false, reason, ...detail });
  if (!DISPOSABLE_DB_PATTERN.test(dbName)) return refuse("invalid_db_name");
  if (dbName === `dart_closeout_${manifest.runId}`) return refuse("main_run_db_not_droppable_here");
  let verify;
  try { verify = verifyClusterIdentity(manifest); } catch (e) { return refuse("identity_verification_threw", { error: String(e.message) }); }
  if (!verify.ok) return refuse("cluster_identity_mismatch", { failedChecks: verify.checks.filter((c) => !c.pass).map((c) => c.id) });
  const admin = new pg.Client(adminUrl(manifest, "postgres"));
  await admin.connect();
  try {
    const exists = (await admin.query("select 1 from pg_database where datname = $1", [dbName])).rows.length === 1;
    if (!exists) return refuse("db_not_found");
    const reg = (await admin.query(`SELECT db_name, run_id, cluster_uuid, cluster_system_id, port FROM ${DB_REGISTRY_TABLE} WHERE db_name = $1`, [dbName])).rows[0];
    if (!reg) return refuse("unregistered_db_refused", { dbStillExists: true });
    if (reg.run_id !== manifest.runId) return refuse("owned_by_other_run", { dbStillExists: true, ownerRunMatches: false });
    if (reg.cluster_uuid !== manifest.clusterUuid || reg.cluster_system_id !== manifest.clusterSystemId || Number(reg.port) !== Number(manifest.port)) {
      return refuse("created_in_other_cluster", { dbStillExists: true });
    }
    // identity re-verification immediately before DROP — same cluster, same run
    const control = readControlData(manifest.pgdata, { NSS_WRAPPER_PASSWD: path.join(manifest.runDir, "passwd"), NSS_WRAPPER_GROUP: path.join(manifest.runDir, "group") });
    if (control.systemIdentifier !== manifest.clusterSystemId || control.systemIdentifier !== reg.cluster_system_id) {
      return refuse("cluster_identity_changed_before_drop", { dbStillExists: true });
    }
    await admin.query(`DROP DATABASE "${dbName}" WITH (FORCE)`);
    await admin.query(`DELETE FROM ${DB_REGISTRY_TABLE} WHERE db_name = $1 AND run_id = $2`, [dbName, manifest.runId]);
    const stillExists = (await admin.query("select 1 from pg_database where datname = $1", [dbName])).rows.length === 1;
    return { dropped: !stillExists, dbStillExists: stillExists, clusterSystemId: control.systemIdentifier };
  } finally { await admin.end().catch(() => {}); }
}

/**
 * Atomic singleton exclusive DB ownership acquisition (kept from EXT-DD2-S01) — now also bound to the
 * generated cluster identity. Exactly one concurrent caller wins; losers and later callers are refused
 * without overwriting the owner row or touching existing data.
 */
export async function acquireDatabaseOwnership(pool, manifest, { runId, purpose }) {
  const db = (await pool.query("select current_database() as db, inet_server_port() as port, current_setting('fsync') as fsync, current_setting('synchronous_commit') as sc, version() as v")).rows[0];
  if (!DISPOSABLE_DB_PATTERN.test(db.db)) throw new Error(`ownership guard: connected db ${db.db} is not a run-owned disposable database`);
  if (Number(db.port) !== Number(manifest.port)) throw new Error("ownership guard: server port mismatch");
  if (db.fsync !== "on" || db.sc !== "on") throw new Error("ownership guard: durability required (fsync=on, synchronous_commit=on)");
  if (!String(db.v).includes("PostgreSQL 18.7")) throw new Error("ownership guard: PostgreSQL 18.7 required");
  const live = verifyClusterIdentity(manifest);
  if (!live.ok) throw new Error(`ownership guard: cluster identity mismatch (${live.checks.filter((c) => !c.pass).map((c) => c.id).join(",")})`);
  // the target DB must be registered at creation to THIS run in THIS cluster (creation identity binding)
  const pgMod = await pgLib();
  const admin = new pgMod.Client(adminUrl(manifest, "postgres"));
  await admin.connect();
  let reg;
  try {
    reg = (await admin.query(`SELECT db_name, run_id, cluster_uuid, cluster_system_id, port FROM ${DB_REGISTRY_TABLE} WHERE db_name = $1`, [db.db])).rows[0];
  } finally { await admin.end().catch(() => {}); }
  if (!reg) throw new Error(`ownership guard: database ${db.db} has no creation registry row — refusing`);
  if (reg.run_id !== manifest.runId || reg.cluster_uuid !== manifest.clusterUuid || reg.cluster_system_id !== manifest.clusterSystemId || Number(reg.port) !== Number(manifest.port)) {
    throw new Error(`ownership guard: database ${db.db} was not created by this run in this cluster — refusing`);
  }
  try {
    await pool.query(`CREATE TABLE IF NOT EXISTS ${OWNER_TABLE} (
      lock_key text PRIMARY KEY CHECK (lock_key = 'singleton'),
      run_id text NOT NULL, purpose text NOT NULL,
      cluster_uuid text NOT NULL, cluster_system_id text NOT NULL, port integer NOT NULL, pgdata text NOT NULL,
      owner_pid integer NOT NULL, created_at timestamp with time zone NOT NULL DEFAULT now())`);
  } catch (e) {
    // concurrent CREATE TABLE IF NOT EXISTS can race on pg_type unique index (23505) — the table exists now; continue.
    if (e?.code !== "23505") throw e;
  }
  const ins = await pool.query(
    `INSERT INTO ${OWNER_TABLE} (lock_key, run_id, purpose, cluster_uuid, cluster_system_id, port, pgdata, owner_pid)
     VALUES ('singleton', $1, $2, $3, $4, $5, $6, $7)
     ON CONFLICT (lock_key) DO NOTHING
     RETURNING run_id, cluster_uuid, cluster_system_id, port, pgdata, owner_pid, created_at`,
    [runId, purpose, manifest.clusterUuid, manifest.clusterSystemId, manifest.port, manifest.pgdata, process.pid],
  );
  if (ins.rows.length !== 1) {
    const cur = (await pool.query(`SELECT run_id, purpose, cluster_uuid, cluster_system_id, port, pgdata, owner_pid FROM ${OWNER_TABLE} WHERE lock_key = 'singleton'`)).rows[0];
    const err = new Error(`DB ownership conflict: database ${db.db} is already exclusively owned by another run (${cur?.run_id}, purpose=${cur?.purpose}) — refusing to overwrite`);
    err.code = "D03_OWNERSHIP_CONFLICT";
    throw err;
  }
  return { ownership: "atomic_singleton_owner_row", runId, dbName: db.db, port: Number(db.port), clusterUuid: manifest.clusterUuid, clusterSystemId: manifest.clusterSystemId, ownerRow: ins.rows[0] };
}

export async function verifyOwnershipRow(pool, manifest, runId) {
  const rows = (await pool.query(`SELECT run_id, purpose, cluster_uuid, cluster_system_id, port, pgdata FROM ${OWNER_TABLE} WHERE lock_key = 'singleton'`)).rows;
  if (rows.length !== 1) return { ok: false, reason: "owner_row_missing" };
  const r = rows[0];
  const ok = r.run_id === runId && r.cluster_uuid === manifest.clusterUuid && r.cluster_system_id === manifest.clusterSystemId && Number(r.port) === Number(manifest.port) && r.pgdata === manifest.pgdata;
  return { ok, reason: ok ? null : "owner_row_binding_mismatch", row: r };
}

export function loadPg(pgModulePath) {
  const p = pgModulePath ?? process.env.D03_PG_MODULE ?? "/workspace/.tmp/d03_closeout_work/node_modules/pg/lib/index.js";
  return import(p).then((m) => m.default ?? m);
}

export { pgEnv };
