/**
 * OP-G02 — isolated simulation of the rollback write-control / queue-preservation procedure on the
 * restored actual Oracle VM backup copy (disposable PG 18.7 cluster):
 *  · old (deployed 2d06f52) version booted with credentials ABSENT under a socket-level deny-all-non-loopback
 *    policy (functional equivalent of systemd IPAddressDeny=any + IPAddressAllow=localhost) and read-only probes;
 *  · full-table snapshot before/after startup: which tables change (startup write targets) and whether
 *    delivery evidence / queue state is untouched;
 *  · read-only DB role boot attempt (audit v8.65 §13.2): result recorded, failure not hidden.
 */
import { spawn, spawnSync } from "node:child_process";
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { createHash, randomBytes } from "node:crypto";
import net from "node:net";
import {
  createEphemeralCluster, disposeEphemeralCluster, manifestEnv, loadPg, PG_LIB_DIR,
} from "./closeout-db-guard.mjs";

const OUT = process.argv[2] ?? "/workspace/.tmp/d03pre/stage/logs/opg02-sim.json";
const BACKUP = "/workspace/.tmp/d03pre/backup/dart-20261231T182001Z.sql.gz";
const OLD_DIST = "/workspace/.tmp/d03pre/wt_old/artifacts/api-server/dist";
const EGRESS_GUARD = "/workspace/.tmp/d03pre/stage/scripts/closeout-egress-guard.mjs";
const NODE = "/workspace/.node/bin/node";
const MIGRATION_TC = "/workspace/downloads/d03-final-safety-closeout-20270101/migration/2027-01-01-d03-v856-track-c-idempotency.sql";
const pgEnv = { ...process.env, LD_LIBRARY_PATH: `${PG_LIB_DIR}:/usr/lib/x86_64-linux-gnu` };
const sha = (v) => createHash("sha256").update(v).digest("hex");
const fp = (v) => sha(v).slice(0, 16);

const report = { schema: "d03-pregate-opg02-simulation-v1", executedAt: new Date().toISOString(), checks: {}, details: {} };

function freePort() { return new Promise((res, rej) => { const s = net.createServer(); s.on("error", rej); s.listen(0, "127.0.0.1", () => { const { port } = s.address(); s.close(() => res(port)); }); }); }
async function httpJson(url, opts = {}) { try { const r = await fetch(url, { ...opts, signal: AbortSignal.timeout(8000) }); const t = await r.text(); let j = null; try { j = JSON.parse(t); } catch { /* */ } return { status: r.status, json: j, textLen: t.length }; } catch (e) { return { status: 0, error: String(e.message).slice(0, 200) }; } }
async function waitFor(fn, ms, every = 300) { const t0 = Date.now(); while (Date.now() - t0 < ms) { try { const v = await fn(); if (v) return v; } catch { /* */ } await new Promise((r) => setTimeout(r, every)); } return null; }

let cluster = null; let server = null; let serverLog = ""; let admin = null;
try {
  const pg = await loadPg();
  cluster = await createEphemeralCluster({ runId: "opg02sim", purpose: "opg02 rollback write-control simulation" });
  const dbName = `dart_closeout_${cluster.runId}`;
  const rr = spawnSync("bash", ["-c", `set -o pipefail; gunzip -c '${BACKUP}' | /usr/bin/psql -X -q -v ON_ERROR_STOP=1 -h '${cluster.runDir}' -p ${cluster.port} -U postgres -d '${dbName}'`], { encoding: "utf8", env: pgEnv, timeout: 280_000, maxBuffer: 16 * 1024 * 1024 });
  if (rr.status !== 0) throw new Error("restore failed " + rr.stderr.slice(-300));
  const mig = spawnSync("/usr/bin/psql", ["-X", "-q", "-v", "ON_ERROR_STOP=1", "-h", cluster.runDir, "-p", String(cluster.port), "-U", "postgres", "-d", dbName, "-f", MIGRATION_TC], { encoding: "utf8", env: pgEnv, timeout: 120_000 });
  if (mig.status !== 0) throw new Error("migration failed " + mig.stderr.slice(-300));
  admin = new pg.Client({ connectionString: `postgresql://postgres:${encodeURIComponent(readFileSync(cluster.postgresPasswordFile, "utf8").trim())}@127.0.0.1:${cluster.port}/${dbName}` });
  await admin.connect();
  const ownSql = `DO $$ DECLARE r record; BEGIN
    FOR r IN SELECT tablename FROM pg_tables WHERE schemaname='public' LOOP EXECUTE format('ALTER TABLE public.%I OWNER TO ${cluster.role}', r.tablename); END LOOP;
    FOR r IN SELECT sequencename FROM pg_sequences WHERE schemaname='public' LOOP EXECUTE format('ALTER SEQUENCE public.%I OWNER TO ${cluster.role}', r.sequencename); END LOOP;
  END $$;`;
  await admin.query(ownSql);
  await admin.query(`GRANT USAGE, CREATE ON SCHEMA public TO ${cluster.role}`);
  await admin.query(`GRANT ALL PRIVILEGES ON DATABASE ${dbName} TO ${cluster.role}`);
  const tables = (await admin.query(`select tablename from pg_tables where schemaname='public' order by 1`)).rows.map((r) => r.tablename);
  const snapshot = async () => {
    const out = {};
    for (const t of tables) {
      const r = (await admin.query(`select count(*)::int n, coalesce(sum(hashtextextended(x::text, 0)::numeric), 0)::text m from public."${t}" x`)).rows[0];
      out[t] = { n: r.n, m: r.m };
    }
    return out;
  };
  const before = await snapshot();
  report.details.tableCount = tables.length;

  const dbUrl = manifestEnv(cluster).DATABASE_URL;
  const oldPort = await freePort();
  const egressLog = `/workspace/.tmp/d03pre/stage/logs/_egress_opg02_${Date.now()}.jsonl`;
  // Old version with DART/TELEGRAM credentials ABSENT (startDartBot disabled); socket-level deny-all-non-loopback preload.
  const oldEnv = {
    ...process.env, PORT: String(oldPort), DART_BIND_HOST: "127.0.0.1", DATABASE_URL: dbUrl, NODE_ENV: "production",
    APP_BASE_URL: `http://127.0.0.1:${oldPort}`, LOG_LEVEL: "info", SESSION_SECRET: randomBytes(16).toString("hex"),
    DART_TELEGRAM_TRANSPORT: "disabled", DART_TELEGRAM_DELIVERY_POLICY: "suppress", TELEGRAM_CHUNK_RETRY: "off",
    D03_EGRESS_LOG: egressLog, D03_REHEARSAL_ROLE: "opg02-old-rollback",
  };
  delete oldEnv.TELEGRAM_BOT_TOKEN; delete oldEnv.DART_API_KEY;
  const tStart = Date.now();
  server = spawn(NODE, ["--import", `file://${EGRESS_GUARD}`, `${OLD_DIST}/index.mjs`], { cwd: "/workspace/.tmp/d03pre/wt_old/artifacts/api-server", env: oldEnv, stdio: ["ignore", "pipe", "pipe"] });
  server.stdout.on("data", (d) => { serverLog += d.toString(); });
  server.stderr.on("data", (d) => { serverLog += d.toString(); });
  const health = await waitFor(async () => { const h = await httpJson(`http://127.0.0.1:${oldPort}/api/healthz`); return h.status === 200 ? h : null; }, 25000);
  report.details.boot = { healthzStatus: health?.status ?? 0, commit: health?.json?.commit ?? null, msToHealthz: Date.now() - tStart };
  const stats = await httpJson(`http://127.0.0.1:${oldPort}/api/public/stats`);
  const list = await httpJson(`http://127.0.0.1:${oldPort}/api/public/disclosures?page=1&pageSize=10`);
  report.details.reads = { statsStatus: stats.status, listStatus: list.status, listCount: list.json?.items?.length ?? null };
  if (health) { // give startup tasks time (DB init, cleanup, scheduler timers) to run
    await new Promise((r) => setTimeout(r, 10000));
    await waitFor(() => (/DART bot disabled/i.test(serverLog) ? true : null), 35000);
    const stats2 = await httpJson(`http://127.0.0.1:${oldPort}/api/public/stats`);
    report.details.secondStatsStatus = stats2.status;
  }
  report.details.logHasDartBotDisabled = /DART bot disabled/i.test(serverLog);
  report.details.logLen = serverLog.length;
  report.details.logErrorLines = (serverLog.match(/\bERROR\b|error:/g) ?? []).length;
  try { server.kill("SIGTERM"); } catch { /* */ }
  await new Promise((r) => setTimeout(r, 1500));
  try { server.kill("SIGKILL"); } catch { /* */ }
  server = null;

  const after = await snapshot();
  const changedTables = [];
  for (const t of tables) {
    if (JSON.stringify(before[t]) !== JSON.stringify(after[t])) {
      changedTables.push({ tableName: t, before: before[t], after: after[t] });
    }
  }
  report.details.changedTables = changedTables;
  report.details.changedTableNames = changedTables.map((c) => c.tableName);
  const evidenceTables = ["dart_telegram_chunks", "dart_disclosures", "dart_digest_runs", "dart_delivery_policy"];
  report.details.evidenceTablesUnchanged = evidenceTables.every((t) => JSON.stringify(before[t]) === JSON.stringify(after[t]));
  // egress blocks
  let egressLines = [];
  if (existsSync(egressLog)) egressLines = readFileSync(egressLog, "utf8").split("\n").filter(Boolean);
  const hosts = [...new Set(egressLines.map((l) => { try { return String(JSON.parse(l).host ?? "?"); } catch { return "?"; } }))];
  report.details.egress = { blockedAttempts: egressLines.length, distinctHosts: hosts.slice(0, 10), allNonLoopback: egressLines.every((l) => { try { const h = String(JSON.parse(l).host ?? ""); return h !== "127.0.0.1" && h !== "localhost" && h !== "::1"; } catch { return true; } }) };
  // policy semantics probe under the same deny-all-non-loopback guard: loopback allowed, non-loopback blocked
  const loopPort = await freePort();
  const loopSrv = net.createServer((s) => s.end());
  await new Promise((r) => loopSrv.listen(loopPort, "127.0.0.1", r));
  const probeTargets = [{ label: "non-loopback", host: "2001:db8::1", port: 443 }, { label: "loopback", host: "127.0.0.1", port: loopPort }];
  const probeR = spawnSync(NODE, ["--import", `file://${EGRESS_GUARD}`, "/workspace/.tmp/d03pre/stage/scripts/egress-policy-probe.mjs", JSON.stringify(probeTargets)], { encoding: "utf8", timeout: 60_000, env: { ...process.env, D03_EGRESS_LOG: `/workspace/.tmp/d03pre/stage/logs/_egress_probe_${Date.now()}.jsonl`, D03_REHEARSAL_ROLE: "opg02-probe" } });
  try { report.details.egressPolicyProbe = JSON.parse(probeR.stdout.trim().split("\n").pop()); } catch { report.details.egressPolicyProbe = { raw: (probeR.stdout ?? "").slice(-200), err: (probeR.stderr ?? "").slice(-200) }; }
  await new Promise((r) => loopSrv.close(r));

  // read-only DB role boot attempt (audit §13.2)
  const roRole = "d03_readonly_probe";
  const roPw = randomBytes(18).toString("base64url");
  await admin.query(`DROP ROLE IF EXISTS ${roRole}`);
  await admin.query(`CREATE ROLE ${roRole} LOGIN PASSWORD '${roPw}'`);
  await admin.query(`GRANT CONNECT ON DATABASE ${dbName} TO ${roRole}`);
  await admin.query(`GRANT USAGE ON SCHEMA public TO ${roRole}`);
  await admin.query(`GRANT SELECT ON ALL TABLES IN SCHEMA public TO ${roRole}`);
  await admin.query(`GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO ${roRole}`);
  const roUrl = `postgresql://${roRole}:${encodeURIComponent(roPw)}@127.0.0.1:${cluster.port}/${dbName}`;
  const roPort = await freePort();
  let roLog = "";
  const roEnv = { ...oldEnv, PORT: String(roPort), DATABASE_URL: roUrl, APP_BASE_URL: `http://127.0.0.1:${roPort}`, LOG_LEVEL: "info", D03_EGRESS_LOG: `/workspace/.tmp/d03pre/stage/logs/_egress_ro_${Date.now()}.jsonl` };
  const roServer = spawn(NODE, ["--import", `file://${EGRESS_GUARD}`, `${OLD_DIST}/index.mjs`], { cwd: "/workspace/.tmp/d03pre/wt_old/artifacts/api-server", env: roEnv, stdio: ["ignore", "pipe", "pipe"] });
  roServer.stdout.on("data", (d) => { roLog += d.toString(); });
  roServer.stderr.on("data", (d) => { roLog += d.toString(); });
  const roHealth = await waitFor(async () => { const h = await httpJson(`http://127.0.0.1:${roPort}/api/healthz`); return h.status === 200 ? h : null; }, 18000);
  const roStats = await httpJson(`http://127.0.0.1:${roPort}/api/public/stats`);
  const roList = await httpJson(`http://127.0.0.1:${roPort}/api/public/disclosures?page=1&pageSize=5`);
  await new Promise((r) => setTimeout(r, 1200));
  const roAlive = roServer.exitCode === null;
  report.details.readOnlyRole = { bootHealthy: Boolean(roHealth), statsStatus: roStats.status, listStatus: roList.status, processStillAlive: roAlive, exitCode: roServer.exitCode, logLen: roLog.length, errorClassCount: (roLog.match(/error/gi) ?? []).length };
  try { roServer.kill("SIGTERM"); } catch { /* */ }
  await new Promise((r) => setTimeout(r, 800));
  try { roServer.kill("SIGKILL"); } catch { /* */ }
  // after read-only test: any changes?
  const after2 = await snapshot();
  report.details.changedTablesAfterRoAttempt = tables.filter((t) => JSON.stringify(after[t]) !== JSON.stringify(after2[t])).length;

  report.checks.oldVersionBootsWithCredentialsAbsent = report.details.boot.healthzStatus === 200 && report.details.boot.commit === "2d06f52" && report.details.logHasDartBotDisabled === true;
  report.checks.readContracts200 = report.details.reads.statsStatus === 200 && report.details.reads.listStatus === 200 && report.details.secondStatsStatus === 200;
  report.checks.egressPolicyBlockedAllNonLoopback = report.details.egress.allNonLoopback === true;
  report.checks.egressPolicyProbe = Array.isArray(report.details.egressPolicyProbe) && report.details.egressPolicyProbe.some((p) => p.label === "non-loopback" && p.ok === false) && report.details.egressPolicyProbe.some((p) => p.label === "loopback" && p.ok === true);
  report.checks.deliveryEvidenceTablesUnchangedAfterOldStartup = report.details.evidenceTablesUnchanged === true;
  report.details.readOnlyRoleNote = report.details.readOnlyRole.bootHealthy ? "old version boots with read-only DB role" : "old version does NOT boot with a read-only DB role (no hidden failure, no automatic privilege escalation) — per audit v8.65 §13.2 use gated manual procedure or stay-stopped / new-candidate re-cutover";
  await admin.end(); admin = null;
  report.allPassed = Object.values(report.checks).every(Boolean);
} catch (e) { report.error = String(e.stack ?? e).slice(0, 2000); } finally {
  if (server) { try { server.kill("SIGKILL"); } catch { /* */ } }
  if (admin) { try { await admin.end(); } catch { /* */ } }
  if (cluster) { const d = disposeEphemeralCluster(cluster); report.disposal = { disposed: d.disposed, reason: d.reason ?? null }; }
}
writeFileSync(OUT, JSON.stringify(report, null, 1));
console.log(JSON.stringify({ allPassed: report.allPassed, checks: report.checks, details: { boot: report.details.boot, reads: report.details.reads, egress: report.details.egress, changedTables: report.details.changedTableNames?.length, changed: report.details.changedTables?.map((c) => ({ before: c.before, after: c.after })), readOnlyRole: report.details.readOnlyRole }, error: report.error ?? null, disposal: report.disposal ?? null }, null, 1));
