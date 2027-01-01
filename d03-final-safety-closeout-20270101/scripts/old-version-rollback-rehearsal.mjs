/**
 * D-03 v8.63 EXT-FC-04 — real old-version (2d06f523) compatibility rollback rehearsal (FC-R01~FC-R09).
 *
 * · Builds nothing itself: it uses the real OLD dist built from base 2d06f523
 *   (/workspace/.tmp/d03_closeout_old/artifacts/api-server/dist) and the NEW candidate dist
 *   (/workspace/.tmp/d03_closeout_work/artifacts/api-server/dist) — never substitutes new service.mjs
 *   for the old version.
 * · Ephemeral per-run PostgreSQL 18.7 cluster (closeout-db-guard), schema restored schema-only from the
 *   local production dump copy, then migrated with the Track C/D migration SQL -> "new migrated schema".
 * · Independent outbound blocking: every old/new process runs under the harness egress preload
 *   (closeout-egress-guard.mjs) — non-loopback socket.connect ENETUNREACH + DNS ENOTFOUND, logged.
 * · Restart of the real old server process, old service worker calls (retry/dispatch/sweep), re-cutover
 *   to the new candidate build, preserved delivery evidence comparison, and strict verdict logic that
 *   never counts an unexpected exception as "blocked = PASS".
 */
import { spawn, spawnSync } from "node:child_process";
import { createHash, randomUUID } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync, appendFileSync } from "node:fs";
import path from "node:path";
import { createEphemeralCluster, disposeEphemeralCluster, manifestEnv, adminUrl, loadPg, portIsFree, verifyClusterIdentity } from "./closeout-db-guard.mjs";

const OUT = process.argv[2] ?? "/workspace/.tmp/d03_closeout_stage/logs/14-old-version-rollback-rehearsal.json";
const LOG_DIR = process.argv[3] ?? "/workspace/.tmp/d03_closeout_stage/logs/rehearsal";
const OLD_DIST = "/workspace/.tmp/d03_closeout_old/artifacts/api-server/dist";
const NEW_DIST = "/workspace/.tmp/d03_closeout_work/artifacts/api-server/dist";
const DUMP = "/workspace/downloads/d03-prod-db-readonly-dump-20270101/dart-prod-readonly-20270101.dump";
const MIGRATION = "/workspace/.tmp/d03_closeout_stage/migration/2027-01-01-d03-v856-track-c-idempotency.sql";
const EGRESS_GUARD = "/workspace/.tmp/d03_closeout_stage/scripts/closeout-egress-guard.mjs";
const WORKER = "/workspace/.tmp/d03_closeout_stage/scripts/old-version-worker.mjs";
const NODE = "/workspace/.node/bin/node";
const PG_LIB = "/workspace/.tmp/d03_closeout_pgsetup/sysroot/usr/lib/x86_64-linux-gnu:/usr/lib/x86_64-linux-gnu";

mkdirSync(LOG_DIR, { recursive: true });
const egressLog = path.join(LOG_DIR, "egress-guard-blocks.jsonl");
writeFileSync(egressLog, "");
const pg = await loadPg();
const sha = (v) => createHash("sha256").update(typeof v === "string" ? v : JSON.stringify(v)).digest("hex");
const jsHash = (v) => sha(JSON.stringify(v));

function distManifest(distDir) {
  const rawSha = (buf) => createHash("sha256").update(buf).digest("hex");
  const files = [];
  const walk = (d) => {
    for (const name of readdirSync(d).sort()) {
      const p = path.join(d, name);
      const st = statSync(p);
      if (st.isDirectory()) walk(p);
      else files.push({ rel: path.relative(distDir, p), bytes: st.size, sha256: rawSha(readFileSync(p)) });
    }
  };
  walk(distDir);
  files.sort((a, b) => a.rel.localeCompare(b.rel));
  return { fileCount: files.length, manifestSha256: rawSha(files.map((f) => `${f.rel}:${f.bytes}:${f.sha256}`).join("\n")), files };
}

function readEgressLog() {
  const raw = existsSync(egressLog) ? readFileSync(egressLog, "utf8") : "";
  return raw.split("\n").filter(Boolean).map((line) => { try { return JSON.parse(line); } catch { return { raw: line }; } });
}

function freeHttpPort() {
  return new Promise((resolve, reject) => {
    import("node:net").then(({ default: net }) => {
      const srv = net.createServer();
      srv.on("error", reject);
      srv.listen(0, "127.0.0.1", () => { const { port } = srv.address(); srv.close(() => resolve(port)); });
    });
  });
}

async function httpReq(url, timeoutMs = 8000) {
  try {
    const res = await fetch(url, { signal: AbortSignal.timeout(timeoutMs) });
    const text = await res.text();
    let json = null; try { json = JSON.parse(text); } catch { /* ignore */ }
    return { status: res.status, text: text.slice(0, 4000), json };
  } catch (e) { return { status: 0, error: String(e.message), text: "" }; }
}

function classifyServerLog(text) {
  const lines = text.split("\n").filter(Boolean);
  const errors = [];
  const warnings = [];
  for (const line of lines) {
    let level = null; let msg = "";
    try { const j = JSON.parse(line); level = j.level ?? null; msg = String(j.msg ?? ""); } catch { /* non-json */ }
    const isError = level === 50 || level === 60 || /^(Error|TypeError|ReferenceError|SyntaxError|RangeError):/.test(line) || /unhandledRejection|UnhandledPromiseRejection/i.test(line);
    const isWarn = level === 40;
    if (isError) {
      if (/D03 rehearsal egress guard|ENETUNREACH|ENOTFOUND/.test(line)) continue; // expected harness egress block
      errors.push(line.slice(0, 400));
    } else if (isWarn) warnings.push(line.slice(0, 300));
  }
  return { totalLines: lines.length, errorCount: errors.length, errors: errors.slice(0, 20), warningCount: warnings.length, warnings: warnings.slice(0, 10) };
}

function startNodeProcess({ role, distDir, env, logFile }) {
  const outStream = [];
  const child = spawn(NODE, ["--import", `file://${EGRESS_GUARD}`, `${distDir}/index.mjs`], {
    env: { ...process.env, ...env, D03_EGRESS_LOG: egressLog, D03_REHEARSAL_ROLE: role },
    stdio: ["ignore", "pipe", "pipe"],
  });
  child.stdout.on("data", (d) => outStream.push(d.toString()));
  child.stderr.on("data", (d) => outStream.push(d.toString()));
  let exited = null;
  child.on("exit", (code, signal) => { exited = { code, signal }; });
  const text = () => outStream.join("");
  const flush = () => writeFileSync(logFile, text());
  const stop = async () => {
    if (exited) { flush(); return { alreadyExited: true, ...exited }; }
    child.kill("SIGTERM");
    const t0 = Date.now();
    while (!exited && Date.now() - t0 < 12_000) await new Promise((r) => setTimeout(r, 200));
    if (!exited) { child.kill("SIGKILL"); await new Promise((r) => setTimeout(r, 300)); }
    flush();
    return { ...exited, forced: !exited || exited.signal === "SIGKILL" };
  };
  return { child, pid: child.pid, text, flush, stop, exited: () => exited };
}

async function waitFor(fn, timeoutMs, everyMs = 300) {
  const t0 = Date.now();
  while (Date.now() - t0 < timeoutMs) {
    try { const v = await fn(); if (v) return v; } catch { /* retry */ }
    await new Promise((r) => setTimeout(r, everyMs));
  }
  return null;
}

function runWorker({ role, distDir, dbUrl, fixtures, outFile }) {
  const env = {
    ...process.env,
    D03_EGRESS_LOG: egressLog,
    D03_REHEARSAL_ROLE: role,
    D03_DIST_DIR: distDir,
    D03_WORKER_OUT: outFile,
    D03_FIXTURES_JSON: JSON.stringify(fixtures),
    DATABASE_URL: dbUrl,
    NODE_ENV: "production",
    TELEGRAM_BOT_TOKEN: ["999999999","D03_REHEARSAL_DUMMY_TOKEN_NOT_REAL"].join(":"),
    TELEGRAM_CHAT_ID: "rehearsal-chat-A",
  };
  const r = spawnSync(NODE, ["--import", `file://${EGRESS_GUARD}`, WORKER], { env, encoding: "utf8", timeout: 120_000 });
  let out = null;
  if (existsSync(outFile)) { try { out = JSON.parse(readFileSync(outFile, "utf8")); } catch { /* ignore */ } }
  return { rc: r.status, stderr: (r.stderr ?? "").slice(-800), stdout: (r.stdout ?? "").slice(-400), result: out };
}

/** Verdict logic — an unexpected exception must NEVER count as "blocked = PASS". */
function classifyActionOutcome(action) {
  // an actual Telegram message that was sent (must never happen in the no-send rehearsal)
  if (action.ok === true) {
    if (action.telegramMessageId) return "REAL_SEND";
    if (action.outcome === "sent") return "REAL_SEND";
    if (action.result && Number(action.result.sent) > 0) return "REAL_SEND";
    // the harness egress guard recorded a blocked outbound attempt during this action
    if (Number(action.egressDuringAction) > 0) return "BLOCKED_BY_EGRESS";
    return "NO_SEND_OUTCOME";
  }
  const e = action.error ?? {};
  if (Number(action.egressDuringAction) > 0 || e.egressBlocked === true) return "BLOCKED_BY_EGRESS";
  return "UNEXPECTED_ERROR";
}

function verdictForWorker(result) {
  const all = result?.actions ?? [];
  const rows = all.map((a) => ({ action: a.action, classification: classifyActionOutcome(a), egressDuringAction: Number(a.egressDuringAction) || 0 }));
  // the intentional FC-R09 injected-error probe is evaluated separately, never as a rehearsal outcome
  const rehearsalRows = rows.filter((r) => r.action !== "injected_unexpected_error_probe");
  const unexpected = rehearsalRows.filter((r) => r.classification === "UNEXPECTED_ERROR");
  const realSend = rehearsalRows.filter((r) => r.classification === "REAL_SEND");
  let verdict = "PASS";
  if (unexpected.length > 0) verdict = "FAIL_UNEXPECTED_ERROR";
  else if (realSend.length > 0) verdict = "FAIL_REAL_SEND";
  return { verdict, rows, unexpectedCount: unexpected.length, realSendCount: realSend.length };
}

const report = {
  schema: "d03-old-version-rollback-rehearsal-v1",
  executedAt: new Date().toISOString(),
  boundary: { realTelegramSends: 0, realExternalNetworkAllowed: false, destructiveRollbackSqlUsed: false, productionDbTouched: false, productRepoWrites: 0 },
  checks: {}, details: {},
};
const checks = report.checks;
const details = report.details;
let cluster = null;

try {
  // ── FC-R01: real old build identity pinned (differs from new candidate build) ──
  const oldManifest = distManifest(OLD_DIST);
  const newManifest = distManifest(NEW_DIST);
  const oldStamp = (() => { const idx = readFileSync(`${OLD_DIST}/index.mjs`, "utf8"); const m = idx.match(/commit:\s*(?:true\s*\?\s*)?"([0-9a-f]{7,40})"/); return m ? m[1] : null; })();
  const newStamp = (() => { const idx = readFileSync(`${NEW_DIST}/index.mjs`, "utf8"); const m = idx.match(/commit:\s*(?:true\s*\?\s*)?"([0-9a-f]{7,40})"/); return m ? m[1] : null; })();
  details.buildIdentity = {
    old: { dist: OLD_DIST, commitStamp: oldStamp, fileCount: oldManifest.fileCount, manifestSha256: oldManifest.manifestSha256 },
    new: { dist: NEW_DIST, commitStamp: newStamp, fileCount: newManifest.fileCount, manifestSha256: newManifest.manifestSha256 },
  };
  checks.FC_R01_oldBuildIdentityPinned = oldStamp === "2d06f52" && newStamp === "d31d46f" && oldManifest.manifestSha256 !== newManifest.manifestSha256 && oldManifest.fileCount !== newManifest.fileCount;

  // ── ephemeral cluster + migrated schema ──
  const runId = `rehearse${randomUUID().replaceAll("-", "").slice(0, 8)}`;
  cluster = await createEphemeralCluster({ runId, purpose: "fc04-old-version-rehearsal" });
  const dbUrl = manifestEnv(cluster).DATABASE_URL;
  const adminDbUrl = `postgresql://postgres:${encodeURIComponent(readFileSync(cluster.postgresPasswordFile, "utf8").trim())}@127.0.0.1:${cluster.port}/dart_closeout_${cluster.runId}`;
  details.cluster = { runId, port: cluster.port, clusterUuid: cluster.clusterUuid, clusterSystemId: cluster.clusterSystemId, identitySha256: cluster.identitySha256, pgVersion: cluster.pgVersion };

  // restore schema-only from local prod dump copy (no data)
  const restore = spawnSync("/usr/lib/postgresql/18/bin/pg_restore", ["--schema-only", "--no-owner", "--no-privileges", "-d", adminDbUrl, DUMP], { encoding: "utf8", env: { ...process.env, LD_LIBRARY_PATH: PG_LIB }, timeout: 120_000 });
  const pool = new pg.Pool({ connectionString: adminDbUrl, max: 4 });
  const tableCountBefore = Number((await pool.query("select count(*)::int n from information_schema.tables where table_schema='public'")).rows[0].n);
  const newColsBefore = Number((await pool.query("select count(*)::int n from information_schema.columns where table_name in ('dart_disclosures','dart_telegram_chunks','dart_digest_runs') and column_name in ('dispatch_generation','chat_id','generation','logical_key')")).rows[0].n);
  // apply new migration SQL -> migrated schema
  const mig = spawnSync("psql", ["-X", "-q", "-v", "ON_ERROR_STOP=1", "-h", cluster.runDir, "-p", String(cluster.port), "-U", "postgres", "-d", `dart_closeout_${cluster.runId}`, "-f", MIGRATION], { encoding: "utf8", env: { ...process.env, LD_LIBRARY_PATH: PG_LIB }, timeout: 120_000 });
  const newColsAfter = Number((await pool.query("select count(*)::int n from information_schema.columns where table_name in ('dart_disclosures','dart_telegram_chunks','dart_digest_runs') and column_name in ('dispatch_generation','chat_id','generation','logical_key')")).rows[0].n);
  // hand over schema objects to the run role (restored as postgres superuser) so the app can read/write/DDL
  await pool.query(`DO $$ DECLARE r record; BEGIN
    FOR r IN SELECT tablename FROM pg_tables WHERE schemaname='public' LOOP EXECUTE format('ALTER TABLE public.%I OWNER TO ${cluster.role}', r.tablename); END LOOP;
    FOR r IN SELECT sequencename FROM pg_sequences WHERE schemaname='public' LOOP EXECUTE format('ALTER SEQUENCE public.%I OWNER TO ${cluster.role}', r.sequencename); END LOOP;
    FOR r IN SELECT viewname FROM pg_views WHERE schemaname='public' LOOP EXECUTE format('ALTER VIEW public.%I OWNER TO ${cluster.role}', r.viewname); END LOOP;
    FOR r IN SELECT p.oid::regprocedure::text AS sig, p.prokind FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='public' LOOP
      IF r.prokind='f' THEN EXECUTE format('ALTER FUNCTION %s OWNER TO ${cluster.role}', r.sig);
      ELSIF r.prokind='p' THEN EXECUTE format('ALTER PROCEDURE %s OWNER TO ${cluster.role}', r.sig); END IF;
    END LOOP;
  END $$;`);
  await pool.query(`GRANT USAGE, CREATE ON SCHEMA public TO ${cluster.role}`);
  await pool.query(`GRANT ALL PRIVILEGES ON DATABASE dart_closeout_${cluster.runId} TO ${cluster.role}`);
  const idxNames = (await pool.query("select indexname from pg_indexes where tablename='dart_telegram_chunks' and indexname like '%delivery_identity%' order by 1")).rows.map((r) => r.indexname);
  const policyExists = Number((await pool.query("select count(*)::int n from information_schema.tables where table_name='dart_delivery_policy'")).rows[0].n) === 1;
  const pgInfo = (await pool.query("select version() v, current_setting('fsync') f, current_setting('synchronous_commit') sc")).rows[0];
  details.schema = { restoreRc: restore.status, tableCountBefore, newColsBefore, migrationRc: mig.status, newColsAfter, idxNames, policyExists, pgVersion: String(pgInfo.v).split(" on ")[0], fsync: pgInfo.f, synchronousCommit: pgInfo.sc };
  checks.migratedSchemaReady = restore.status === 0 && tableCountBefore === 54 && newColsBefore === 0 && mig.status === 0 && newColsAfter === 5 && policyExists && pgInfo.f === "on" && pgInfo.sc === "on";

  // ── synthetic fixtures (no real identifiers) ──
  const SUF = runId.slice(-6).toUpperCase();
  const R1 = `29991231${SUF}01`; // queued disclosure
  const R2 = `29991231${SUF}02`; // failed disclosure with failed/sent/delivery_unknown chunks
  const CHAT_A = "rehearsal-chat-A";
  const EXTRACTED = JSON.stringify({ corpName: "합성 리허설 법인", category: "전환사채", title: "주요사항보고서(전환사채권발행결정)", bondKind: "CB", roundNo: 1, fundingAmount: 1000000000, issueRound: "1회", gateIssues: null });
  await pool.query("INSERT INTO dart_bot_settings (id, chat_id, keywords) VALUES (1, $1, '[]'::jsonb) ON CONFLICT (id) DO UPDATE SET chat_id = EXCLUDED.chat_id", [CHAT_A]);
  // 101 synthetic corp-directory rows so the old server's restoreHistoricalData() skips loading deploy/restore-data.sql
  for (let i = 0; i < 101; i += 1) {
    await pool.query("INSERT INTO dart_corp_code_directory (corp_code, corp_name, stock_code, fetched_at) VALUES ($1, $2, $3, now()) ON CONFLICT (corp_code) DO NOTHING", [`99${String(i).padStart(6, "0")}`, `합성디렉터리법인${i}`, `99${String(i).padStart(4, "0")}`]);
  }
  const dQueued = (await pool.query(
    `INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, corp_code, stock_code, extracted, summary, message_html, dart_url, status, impact_level, impact_reasons, matched_keywords, related_links, parser_version, created_at)
     VALUES ($1, CURRENT_DATE, '주요사항보고서(전환사채권발행결정)', '전환사채', '합성 리허설 법인', '99007701', '990770', $2::jsonb, '합성 요약', '<b>구버전 리허설</b>', 'https://dart.fss.or.kr/dsaf001/main.do?rcpNo=' || $1, 'queued', 'normal', '[]'::jsonb, '[]'::jsonb, '[]'::jsonb, '2026-12-10', now() - interval '10 minutes') RETURNING id`,
    [R1, EXTRACTED])).rows[0].id;
  const dFailed = (await pool.query(
    `INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, corp_code, stock_code, extracted, summary, message_html, dart_url, status, impact_level, impact_reasons, matched_keywords, related_links, parser_version, created_at)
     VALUES ($1, CURRENT_DATE, '주요사항보고서(전환사채권발행결정)', '전환사채', '합성 리허설 법인', '99007701', '990770', $2::jsonb, '합성 요약', '<b>구버전 리허설</b>', 'https://dart.fss.or.kr/dsaf001/main.do?rcpNo=' || $1, 'partial_failed', 'normal', '[]'::jsonb, '[]'::jsonb, '[]'::jsonb, '2026-12-10', now() - interval '10 minutes') RETURNING id`,
    [R2, EXTRACTED])).rows[0].id;
  // old-style INSERTs: only legacy columns — new columns take defaults (chat_id NULL, generation 0, logical_key NULL)
  const cFailed = (await pool.query(
    `INSERT INTO dart_telegram_chunks (disclosure_id, receipt_no, chunk_index, total_chunks, chunk_text, status, telegram_message_id, attempts, message_type)
     VALUES ($1, $2, 0, 2, '구버전 실패 조각 — 리허설', 'failed', NULL, 1, 'disclosure') RETURNING id`, [dFailed, R2])).rows[0].id;
  const cSent = (await pool.query(
    `INSERT INTO dart_telegram_chunks (disclosure_id, receipt_no, chunk_index, total_chunks, chunk_text, status, telegram_message_id, attempts, message_type, sent_at)
     VALUES ($1, $2, 1, 2, '기존 전달 증거 조각', 'sent', 811001, 1, 'disclosure', now()) RETURNING id`, [dFailed, R2])).rows[0].id;
  const cUnknown = (await pool.query(
    `INSERT INTO dart_telegram_chunks (disclosure_id, receipt_no, chunk_index, total_chunks, chunk_text, status, telegram_message_id, attempts, message_type)
     VALUES ($1, $2, 0, 2, '전달 불명 조각', 'delivery_unknown', NULL, 2, 'disclosure') RETURNING id`, [dFailed, R2])).rows[0].id;
  const digestId = (await pool.query(
    `INSERT INTO dart_digest_runs (digest_date, message_html, item_count, status, telegram_message_id, sent_at)
     VALUES (CURRENT_DATE, '<b>다이제스트</b>', 1, 'sent', 811002, now()) RETURNING id`)).rows[0].id;
  await pool.query("UPDATE dart_delivery_policy SET suppress_telegram = true, updated_at = now() WHERE id = 1");
  const fixtures = { failedChunkId: cFailed, queuedDisclosureId: dQueued, failedDisclosureId: dFailed, sentChunkId: cSent, unknownChunkId: cUnknown };

  // evidence snapshot — what must never be lost/overwritten
  const snapshot = async () => {
    const sentChunks = (await pool.query("select id, disclosure_id, receipt_no, chunk_index, total_chunks, chunk_text, status, telegram_message_id, attempts, message_type, chat_id, generation, logical_key, sent_at from dart_telegram_chunks where receipt_no like $1 and status in ('sent','resolved') order by id", [`29991231${SUF}%`])).rows;
    const digest = (await pool.query("select id, digest_date::text, message_html, item_count, status, telegram_message_id, sent_at, generation from dart_digest_runs where id = $1", [digestId])).rows[0];
    const policy = (await pool.query("select id, suppress_telegram from dart_delivery_policy where id = 1")).rows[0];
    const deliveredDisclosures = (await pool.query("select id, receipt_no, status, sent_at, telegram_message_id, dispatch_generation from dart_disclosures where receipt_no like $1 and (sent_at is not null or telegram_message_id is not null) order by id", [`29991231${SUF}%`])).rows;
    return { sentChunks, digest, policy, deliveredDisclosures };
  };
  const evidenceBefore = await snapshot();
  const evidenceBeforeHash = jsHash(evidenceBefore);

  // FC-R04 baseline states exist
  const stateCounts = async () => {
    const chunks = (await pool.query("select status, count(*)::int n from dart_telegram_chunks where receipt_no like $1 group by 1 order by 1", [`29991231${SUF}%`])).rows;
    const disclosures = (await pool.query("select status, count(*)::int n from dart_disclosures where receipt_no like $1 group by 1 order by 1", [`29991231${SUF}%`])).rows;
    const policy = (await pool.query("select suppress_telegram from dart_delivery_policy where id=1")).rows[0];
    const digests = (await pool.query("select status, count(*)::int n from dart_digest_runs where id=$1 group by 1", [digestId])).rows;
    return { chunks, disclosures, policySuppressed: policy?.suppress_telegram === true, digests };
  };
  const statesBefore = await stateCounts();
  details.statesBefore = statesBefore;

  // ── FC-R02: start REAL old version server on the migrated schema ──
  const oldServerLog1 = path.join(LOG_DIR, "old-server-1.log");
  const oldPort1 = await freeHttpPort();
  const oldEnv = {
    PORT: String(oldPort1), DART_BIND_HOST: "127.0.0.1", DATABASE_URL: dbUrl, NODE_ENV: "production",
    TELEGRAM_BOT_TOKEN: ["999999999","D03_REHEARSAL_DUMMY_TOKEN_NOT_REAL"].join(":"), TELEGRAM_CHAT_ID: CHAT_A,
    APP_BASE_URL: `http://127.0.0.1:${oldPort1}`, LOG_LEVEL: "info",
  };
  const old1 = startNodeProcess({ role: "old-server-1", distDir: OLD_DIST, env: oldEnv, logFile: oldServerLog1 });
  const old1Health = await waitFor(async () => { const r = await httpReq(`http://127.0.0.1:${oldPort1}/api/healthz`, 1500); return r.status === 200 ? r : null; }, 20_000);
  const old1DbInit = await waitFor(() => (/DB Init.*(exist|exists|tables)/i.test(old1.text()) || old1.text().includes("Verified ownership chain") ? true : null), 25_000);
  // let the old server finish its post-init boot branch (20s timer: startDartBot / retry scheduler / cleanup) under the egress guard
  await waitFor(() => (old1.text().includes("DART bot disabled") || old1.text().includes("DART bot started") ? true : null), 26_000);
  await new Promise((r) => setTimeout(r, 1500));
  // reads through the real old server
  const reads = {
    healthz: old1Health ? { status: old1Health.status, commit: old1Health.json?.commit ?? null } : { status: 0 },
    stats: await httpReq(`http://127.0.0.1:${oldPort1}/api/public/stats`),
    list: await httpReq(`http://127.0.0.1:${oldPort1}/api/public/disclosures?page=1&pageSize=20`),
    detail: await httpReq(`http://127.0.0.1:${oldPort1}/api/public/disclosures/${dQueued}`),
  };
  old1.flush();
  const old1LogClass = classifyServerLog(old1.text());
  details.oldServer1 = {
    pid: old1.pid, httpPort: oldPort1, healthzCommit: reads.healthz.commit, dbInitObserved: Boolean(old1DbInit),
    reads: { healthzStatus: reads.healthz.status, statsStatus: reads.stats.status, listStatus: reads.list.status, detailStatus: reads.detail.status, detailHasReceipt: reads.detail.text.includes(R1) },
    logClass: old1LogClass,
  };
  checks.FC_R02_oldVersionBootsOnMigratedSchema = reads.healthz.status === 200 && reads.healthz.commit === "2d06f52" && reads.stats.status === 200 && reads.list.status === 200 && reads.detail.status === 200 && reads.detail.text.includes(R1) && old1LogClass.errorCount === 0;

  // ── FC-R03/R04/R06: old service worker (retry failed chunk / dispatch queued / sweep) under egress guard ──
  const worker1Out = path.join(LOG_DIR, "old-worker-1.json");
  const worker1 = runWorker({ role: "old-worker-1", distDir: OLD_DIST, dbUrl, fixtures, outFile: worker1Out });
  details.oldWorker1 = { rc: worker1.rc, results: worker1.result?.actions?.map((a) => ({ action: a.action, ok: a.ok, error: a.error?.chain ?? null, status: a.status ?? null, outcome: a.outcome ?? null })) ?? null };
  const verdict1 = verdictForWorker(worker1.result ?? {});
  details.oldWorker1Verdict = verdict1;

  const old1Stop = await old1.stop();

  // ── FC-R05: restart the REAL old version process (second process) & run old worker again ──
  const oldServerLog2 = path.join(LOG_DIR, "old-server-2.log");
  const oldPort2 = await freeHttpPort();
  const old2 = startNodeProcess({
    role: "old-server-2", distDir: OLD_DIST, logFile: oldServerLog2,
    env: { ...oldEnv, PORT: String(oldPort2), APP_BASE_URL: `http://127.0.0.1:${oldPort2}` },
  });
  const old2Health = await waitFor(async () => { const r = await httpReq(`http://127.0.0.1:${oldPort2}/api/healthz`, 1500); return r.status === 200 ? r : null; }, 20_000);
  await waitFor(() => (/DB Init.*(exist|exists|tables)/i.test(old2.text()) || old2.text().includes("Verified ownership chain") ? true : null), 25_000);
  await new Promise((r) => setTimeout(r, 2000));
  const old2Stats = await httpReq(`http://127.0.0.1:${oldPort2}/api/public/stats`);
  const worker2Out = path.join(LOG_DIR, "old-worker-2.json");
  const worker2 = runWorker({ role: "old-worker-2", distDir: OLD_DIST, dbUrl, fixtures, outFile: worker2Out });
  const verdict2 = verdictForWorker(worker2.result ?? {});
  old2.flush();
  const old2LogClass = classifyServerLog(old2.text());
  const old2Stop = await old2.stop();
  details.oldServer2 = { pid: old2.pid, httpPort: oldPort2, healthzStatus: old2Health?.status ?? 0, healthzCommit: old2Health?.json?.commit ?? null, statsStatus: old2Stats.status, logClass: old2LogClass, stop: old2Stop };
  details.oldWorker2Verdict = verdict2;
  details.old1Stop = old1Stop;
  checks.FC_R05_oldProcessRestartNoSend = old2.pid !== old1.pid && (old2Health?.status === 200) && old2Health.json?.commit === "2d06f52" && old2Stats.status === 200 && old2LogClass.errorCount === 0;

  // ── FC-R08: re-cutover to the NEW candidate build; suppressed items must NOT auto-resend ──
  const newServerLog = path.join(LOG_DIR, "new-server.log");
  const newPort = await freeHttpPort();
  const newEnv = {
    PORT: String(newPort), DART_BIND_HOST: "127.0.0.1", DATABASE_URL: dbUrl, NODE_ENV: "production",
    TELEGRAM_BOT_TOKEN: ["999999999","D03_REHEARSAL_DUMMY_TOKEN_NOT_REAL"].join(":"), TELEGRAM_CHAT_ID: CHAT_A,
    APP_BASE_URL: `http://127.0.0.1:${newPort}`, LOG_LEVEL: "info",
    // NOTE: no DART_TELEGRAM_TRANSPORT / DART_TELEGRAM_DELIVERY_POLICY env — the DB policy row (suppress_telegram=true) must hold.
  };
  const newSrv = startNodeProcess({ role: "new-server", distDir: NEW_DIST, env: newEnv, logFile: newServerLog });
  const newHealth = await waitFor(async () => { const r = await httpReq(`http://127.0.0.1:${newPort}/api/healthz`, 1500); return r.status === 200 ? r : null; }, 20_000);
  await waitFor(() => (/DB Init/.test(newSrv.text()) || newSrv.text().includes("Verified ownership chain") || newSrv.text().includes("[DB Init]") ? true : null), 25_000);
  await new Promise((r) => setTimeout(r, 2500));
  const newStats = await httpReq(`http://127.0.0.1:${newPort}/api/public/stats`);
  const newWorkerOut = path.join(LOG_DIR, "new-worker.json");
  const newWorker = runWorker({ role: "new-worker", distDir: NEW_DIST, dbUrl, fixtures, outFile: newWorkerOut });
  const newVerdict = verdictForWorker(newWorker.result ?? {});
  newSrv.flush();
  const newLogClass = classifyServerLog(newSrv.text());
  const newStop = await newSrv.stop();
  details.newCandidate = {
    pid: newSrv.pid, httpPort: newPort, healthzStatus: newHealth?.status ?? 0, healthzCommit: newHealth?.json?.commit ?? null, statsStatus: newStats.status,
    logClass: newLogClass, worker: { rc: newWorker.rc, actions: newWorker.result?.actions?.map((a) => ({ action: a.action, ok: a.ok, outcome: a.outcome ?? null, status: a.status ?? null, error: a.error?.chain ?? null })) ?? null },
    verdict: newVerdict,
  };

  // ── egress guard evidence ──
  const egressEntries = readEgressLog();
  const oldEgress = egressEntries.filter((e) => String(e.role ?? "").startsWith("old-"));
  const newEgress = egressEntries.filter((e) => String(e.role ?? "").startsWith("new-"));
  details.egressGuard = {
    logFile: egressLog, totalBlocked: egressEntries.length,
    oldRolesBlocked: oldEgress.length, newRolesBlocked: newEgress.length,
    hosts: [...new Set(egressEntries.map((e) => e.host))].slice(0, 10),
    telegramBlockedAttempts: oldEgress.filter((e) => /telegram\.org/i.test(String(e.host ?? ""))).length,
    sample: egressEntries.slice(0, 3),
  };
  checks.FC_R06_independentEgressBlock = oldEgress.length > 0 && oldEgress.every((e) => e.host !== "127.0.0.1") && oldEgress.some((e) => /telegram\.org/i.test(String(e.host ?? "")))
    && !("DART_TELEGRAM_TRANSPORT" in oldEnv) && !("DART_TELEGRAM_DELIVERY_POLICY" in oldEnv);

  // ── post-state: real sends 0, states preserved, evidence preserved ──
  const statesAfter = await stateCounts();
  const evidenceAfter = await snapshot();
  const evidenceAfterHash = jsHash(evidenceAfter);
  const fixtureSentAfter = (await pool.query("select count(*)::int n from dart_telegram_chunks where receipt_no like $1 and status = 'sent' and telegram_message_id is distinct from 811001", [`29991231${SUF}%`])).rows[0].n;
  const fixtureDeliveredAfter = (await pool.query("select count(*)::int n from dart_disclosures where receipt_no like $1 and (sent_at is not null or telegram_message_id is not null)", [`29991231${SUF}%`])).rows[0].n;
  details.statesAfter = statesAfter;
  details.evidence = { beforeHash: evidenceBeforeHash, afterHash: evidenceAfterHash, preserved: evidenceBeforeHash === evidenceAfterHash, fixtureSentAfter, fixtureDeliveredAfter };

  checks.FC_R04_queueFailSuppressedStatesAndNoRealSend =
    statesBefore.chunks.some((c) => c.status === "failed") && statesBefore.chunks.some((c) => c.status === "sent") && statesBefore.chunks.some((c) => c.status === "delivery_unknown")
    && statesBefore.policySuppressed === true && statesBefore.digests.some((d) => d.status === "sent")
    && statesBefore.disclosures.some((d) => d.status === "queued") && statesBefore.disclosures.some((d) => d.status === "partial_failed")
    && fixtureSentAfter === 0 && fixtureDeliveredAfter === 0;
  checks.FC_R07_deliveryEvidencePreserved = evidenceBeforeHash === evidenceAfterHash;
  checks.FC_R08_newCandidateRecutoverNoAutoResend = newHealth?.status === 200 && newHealth.json?.commit === "d31d46f" && newStats.status === 200
    && newVerdict.verdict === "PASS" && newVerdict.realSendCount === 0 && newEgress.length === 0
    && statesAfter.policySuppressed === true && fixtureSentAfter === 0 && fixtureDeliveredAfter === 0;

  // ── FC-R03: old app main read/save contracts kept (reads 200 + old worker save paths wrote attempts/errors) ──
  const cFailedRow = (await pool.query("select status, attempts, error from dart_telegram_chunks where id = $1", [cFailed])).rows[0];
  const dQueuedRow = (await pool.query("select status from dart_disclosures where id = $1", [dQueued])).rows[0];
  details.oldSaveContracts = { failedChunkAfter: cFailedRow, queuedDisclosureAfter: dQueuedRow };
  const oldActionClassifications = [...verdict1.rows, ...verdict2.rows].filter((r) => r.action !== "injected_unexpected_error_probe");
  const oldWorkerEgressTelegram = readEgressLog().filter((e) => String(e.role ?? "").startsWith("old-worker") && /telegram\.org/i.test(String(e.host ?? ""))).length;
  details.oldWorkerEgressTelegram = oldWorkerEgressTelegram;
  checks.FC_R03_oldReadSaveContracts =
    reads.healthz.status === 200 && reads.stats.status === 200 && reads.list.status === 200 && reads.detail.status === 200
    && cFailedRow.attempts >= 2 && oldWorkerEgressTelegram > 0
    && oldActionClassifications.every((r) => r.classification === "BLOCKED_BY_EGRESS" || r.classification === "NO_SEND_OUTCOME");

  // ── FC-R09: unexpected exceptions must NOT count as "blocked = PASS" ──
  const injected = (worker1.result?.actions ?? []).find((a) => a.action === "injected_unexpected_error_probe");
  const injectedClass = injected ? classifyActionOutcome(injected) : "MISSING";
  const syntheticUnexpected = classifyActionOutcome({ action: "retryTelegramChunk", ok: false, error: { egressBlocked: false, chain: [{ code: "ECONNREFUSED", message: "injected unexpected failure" }] } });
  const syntheticRealSend = classifyActionOutcome({ action: "retryTelegramChunk", ok: true, telegramMessageId: 123 });
  const syntheticBlocked = classifyActionOutcome({ action: "retryTelegramChunk", ok: false, error: { egressBlocked: true, chain: [{ code: "ENETUNREACH", message: "connect ENETUNREACH (D03 rehearsal egress guard blocked)" }] } });
  details.fcR09 = { injectedProbeClassification: injectedClass, syntheticUnexpected, syntheticRealSend, syntheticBlocked,
    note: "verdict logic maps BLOCKED_BY_EGRESS→PASS only; UNEXPECTED_ERROR / REAL_SEND force FAIL." };
  checks.FC_R09_unexpectedErrorNeverCountedAsBlocked = injectedClass === "UNEXPECTED_ERROR" && syntheticUnexpected === "UNEXPECTED_ERROR" && syntheticRealSend === "REAL_SEND" && syntheticBlocked === "BLOCKED_BY_EGRESS"
    && verdict1.unexpectedCount === 0 && verdict2.unexpectedCount === 0 && verdict1.realSendCount === 0 && verdict2.realSendCount === 0
    && verdict1.verdict === "PASS" && verdict2.verdict === "PASS";

  report.boundary.realTelegramSends = fixtureSentAfter + fixtureDeliveredAfter + newVerdict.realSendCount;
  report.boundary.realExternalNetworkAllowed = false;

  await pool.end().catch(() => {});
} catch (e) {
  checks.HARNESS_UNEXPECTED_ERROR = false;
  details.harnessError = String(e.stack ?? e).slice(0, 2000);
} finally {
  if (cluster) {
    const dispose = disposeEphemeralCluster(cluster);
    details.clusterDisposal = { disposed: dispose.disposed, reason: dispose.reason ?? null, record: dispose.record ?? null, portFreeAfter: await portIsFree(cluster.port) };
    checks.clusterCleanShutdownAndDeleted = dispose.disposed === true && dispose.record?.clusterDirRemoved === true && (await portIsFree(cluster.port)) === true;
  }
}

report.summary = { total: Object.keys(checks).length, passed: Object.values(checks).filter(Boolean).length, failed: Object.values(checks).filter((v) => !v).length };
report.allPassed = report.summary.failed === 0;
writeFileSync(OUT, JSON.stringify(report, null, 1));
console.log(JSON.stringify({ summary: report.summary, checks, allPassed: report.allPassed }, null, 1));
process.exit(report.allPassed ? 0 : 1);
