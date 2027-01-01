/**
 * D04 pre-cutover safety gate — impacted regression runner on an isolated ephemeral PostgreSQL 18.7 cluster.
 * usage: node run-regressions.mjs <admin|api|r17|golden> <out.json>
 */
import { spawnSync } from "node:child_process";
import { readFileSync, writeFileSync, readdirSync, mkdirSync } from "node:fs";
import { createHash } from "node:crypto";
import path from "node:path";
import { createEphemeralCluster, disposeEphemeralCluster, manifestEnv, loadPg } from "./closeout-db-guard.mjs";

const mode = process.argv[2];
const OUT = process.argv[3] ?? `/workspace/.tmp/d03_pcs_stage/logs/reg-${mode}.json`;
const WORK = "/workspace/.tmp/d03_pcs_stage/wt";
const LOGDIR = "/workspace/.tmp/d03_pcs_stage/logs";
const NODE = "/workspace/.node/bin/node";
const PATH_ENV = "/workspace/.node/bin:/usr/bin:/bin";
const PG_LIB = "/workspace/.tmp/d03_closeout_pgsetup/sysroot/usr/lib/x86_64-linux-gnu:/usr/lib/x86_64-linux-gnu";
const SCHEMA_SQL = `${WORK}/tests/fixtures/local-db-schema.sql`;
const MIGRATION_SQL = "/workspace/.tmp/d03_pcs_stage/repo_final/lib/db/migrations/2027-01-01-d03-v856-track-c-idempotency.sql";
const GOLDEN_SCRIPT = "/workspace/downloads/d03-p2r17-g-final-integrated-20270101/scripts/golden63_hashes.mjs";
const GOLDEN_BASELINE = "/workspace/downloads/d03-p2r17-g-final-integrated-20270101/results/golden63-r17g.json";

const API_TARGETED = [
  "disclosure-eligibility", "d03-fc02-economic-identity-rule", "d03-fc02-a1-establishment-rule", "d03-pcs-b01-event-binding", "d03-pcs-op01-suppression-default", "track-a-eligibility-api", "dilution-unified", "public-sort", "withdrawal-display",
  "render-siseon-adjustment", "d009-ui-chain", "cumulative-funding", "e3-d013-disposal-period", "flow-kind-derivation",
  "dart-public-transport-and-prospectus", "derived-metrics-overhang", "company-name-search-api", "capital-ledger",
  "ledger-batch-186", "dart-golden", "track-c-idempotency", "dispatch-state-machine", "dispatch-state-series2",
  "dispatch-v01-v08", "dispatch-cp-repair", "parallel-paths-series3", "telegram-chunk-balance", "batch2-collection-stability",
  "disclosure-issues", "issuance-performance", "p0-wiring", "admin-digests-api",
];
const R17_DESIGNATED = [
  "d03-r17a-financial-arithmetic-cost-identity", "d03-r16a-maximum-budget-exactness", "d03-r15a-financial-range-exactness",
  "d03-r14a-ownership-cover-exactness", "d03-r12a-amount-binding-zk", "d03-r13a-physical-origin-feasible-min",
  "d03-r11a-finance-v3-zj", "d03-r11a-ownership-ow", "d03-r11a-history-binding-hb", "d03-r11a-v3-semantic-mapping",
  "d03-r10a-finance-overlap-zi", "d03-r10b-ownership-envelope", "d03-r9a-finance-scope-zh", "d03-r8a-finance-identity-zg",
  "d03-r7a-finance-identity-zf", "d03-r6a-finance-identity-ze", "d03-r4a-attribution-zc", "d03-r5a-financial-cell-authority",
  "d03-r3a-attribution-fallback", "d03-r2a-event-attribution", "d03-p2a-price-regression", "d03-r1b-price-conflict",
  "d03-p2c-identity-evidence", "d03-p1d-structural-fixes", "d03-r1b-rc2-semantic", "dart-golden", "parser-root-cause",
];

const report = { schema: "d03-pregate-regression-v1", mode, executedAt: new Date().toISOString(), checks: {} };
const shaFile = (p) => createHash("sha256").update(readFileSync(p)).digest("hex");

function parseTapSummary(text) {
  const m = (re) => { const x = text.match(re); return x ? Number(x[1]) : null; };
  return {
    tests: m(/^# tests (\d+)$/m), pass: m(/^# pass (\d+)$/m), fail: m(/^# fail (\d+)$/m),
    cancelled: m(/^# cancelled (\d+)$/m), skipped: m(/^# skipped (\d+)$/m), todo: m(/^# todo (\d+)$/m),
  };
}

let cluster = null;
try {
  if (mode === "golden") {
    const outHashes = `${LOGDIR}/golden63-new-candidate.json`;
    const r = spawnSync(NODE, [GOLDEN_SCRIPT, WORK, outHashes], { encoding: "utf8", timeout: 120_000, env: { ...process.env, PATH: PATH_ENV } });
    if (r.status !== 0) throw new Error(`golden script failed: ${r.stderr.slice(-500)}`);
    const base = JSON.parse(readFileSync(GOLDEN_BASELINE, "utf8"));
    const cand = JSON.parse(readFileSync(outHashes, "utf8"));
    const baseR = base.result ?? base; const candR = cand.result ?? cand;
    const bDocs = Object.keys(baseR).sort(); const cDocs = Object.keys(candR).sort();
    const extraDocs = cDocs.filter((d) => !bDocs.includes(d)); const missingDocs = bDocs.filter((d) => !cDocs.includes(d));
    let changedDocs = 0; let changedFields = 0;
    for (const d of bDocs) {
      if (!candR[d]) continue;
      const bf = baseR[d].hashes ?? {}; const cf = candR[d].hashes ?? {};
      const keys = new Set([...Object.keys(bf), ...Object.keys(cf)]);
      let docChanged = false;
      for (const k of keys) { if (bf[k] !== cf[k]) { changedFields += 1; docChanged = true; } }
      if (docChanged) changedDocs += 1;
    }
    report.golden63 = {
      baseline: GOLDEN_BASELINE, baselineSha256: shaFile(GOLDEN_BASELINE), candidate: `tree ${process.env.D03_CAND_TREE ?? "1c311e6d"}`,
      docs: bDocs.length, changedDocs, changedFields, extraDocs, missingDocs,
      allPassed: bDocs.length === 63 && changedDocs === 0 && changedFields === 0 && extraDocs.length === 0 && missingDocs.length === 0,
    };
    report.checks.golden63Unchanged = report.golden63.allPassed;
  } else {
    cluster = await createEphemeralCluster({ runId: `reg${mode}${Date.now().toString(36).slice(-4)}`, purpose: `regression-${mode}` });
    const dbUrl = manifestEnv(cluster).DATABASE_URL;
    const psqlEnv = { ...process.env, LD_LIBRARY_PATH: PG_LIB, PATH: PATH_ENV };
    const connArgs = ["-X", "-q", "-v", "ON_ERROR_STOP=1", "-h", cluster.runDir, "-p", String(cluster.port), "-U", "postgres", "-d", `dart_closeout_${cluster.runId}`];
    let r = spawnSync("psql", [...connArgs, "-f", SCHEMA_SQL], { encoding: "utf8", env: psqlEnv, timeout: 120_000 });
    if (r.status !== 0) throw new Error(`schema load failed: ${r.stderr.slice(-400)}`);
    r = spawnSync("psql", [...connArgs, "-f", MIGRATION_SQL], { encoding: "utf8", env: psqlEnv, timeout: 120_000 });
    if (r.status !== 0) throw new Error(`migration failed: ${r.stderr.slice(-400)}`);
    // EXT-PCS-OP01: 새 마이그레이션은 정책 초기값 true(무발송)다. 기존 발송 경로 회귀 시험군은
    // 일반 모드(정책 false)를 전제하므로, 하네스가 마이그레이션 직후 일반 모드로 전환한다.
    // 제한 실가동 초기값 true 자체는 d03-pcs-op01-suppression-default 시험이 새로 검증한다.
    r = spawnSync("psql", [...connArgs, "-c", "UPDATE public.dart_delivery_policy SET suppress_telegram = false WHERE id = 1"], { encoding: "utf8", env: psqlEnv, timeout: 60_000 });
    if (r.status !== 0) throw new Error(`harness policy reset failed: ${r.stderr.slice(-300)}`);
    const ownSql = `DO $$ DECLARE r record; BEGIN
      FOR r IN SELECT tablename FROM pg_tables WHERE schemaname='public' LOOP EXECUTE format('ALTER TABLE public.%I OWNER TO ${cluster.role}', r.tablename); END LOOP;
      FOR r IN SELECT sequencename FROM pg_sequences WHERE schemaname='public' LOOP EXECUTE format('ALTER SEQUENCE public.%I OWNER TO ${cluster.role}', r.sequencename); END LOOP;
      FOR r IN SELECT p.oid::regprocedure::text AS sig, p.prokind FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='public' LOOP
        IF r.prokind='f' THEN EXECUTE format('ALTER FUNCTION %s OWNER TO ${cluster.role}', r.sig);
        ELSIF r.prokind='p' THEN EXECUTE format('ALTER PROCEDURE %s OWNER TO ${cluster.role}', r.sig); END IF;
      END LOOP;
    END $$;`;
    r = spawnSync("psql", [...connArgs, "-c", ownSql], { encoding: "utf8", env: psqlEnv, timeout: 120_000 });
    if (r.status !== 0) throw new Error(`ownership transfer failed: ${r.stderr.slice(-400)}`);
    r = spawnSync("psql", [...connArgs, "-c", `GRANT USAGE, CREATE ON SCHEMA public TO ${cluster.role}; GRANT ALL PRIVILEGES ON DATABASE dart_closeout_${cluster.runId} TO ${cluster.role};`], { encoding: "utf8", env: psqlEnv, timeout: 60_000 });
    const pg = await loadPg();
    const c = new pg.Client({ connectionString: dbUrl }); await c.connect();
    const tableCount = Number((await c.query("select count(*)::int n from information_schema.tables where table_schema='public'")).rows[0].n);
    const policyRows = (await c.query("select count(*)::int n from dart_delivery_policy")).rows[0].n;
    await c.end();
    report.db = { port: cluster.port, clusterSystemId: cluster.clusterSystemId, tableCount, policyRows, schema: path.basename(SCHEMA_SQL), migration: path.basename(MIGRATION_SQL) };

    const env = { ...process.env, PATH: PATH_ENV, NODE_ENV: "test", DATABASE_URL: dbUrl, TELEGRAM_CHUNK_RETRY: "off", LOG_LEVEL: "silent", SESSION_SECRET: "d03-pregate-rehearsal-session-secret-not-for-production", TELEGRAM_BOT_TOKEN: "999999999:d03-test-dummy-token-not-real", TELEGRAM_CHAT_ID: "-1000000000001" };
    if (mode === "admin") {
      const start = Date.now();
      r = spawnSync(`${WORK}/artifacts/dart-admin/node_modules/.bin/tsx`, ["--test", ...readdirSync(`${WORK}/artifacts/dart-admin/test`).filter((f) => f.endsWith(".test.ts")).sort().map((f) => `test/${f}`)], {
        cwd: `${WORK}/artifacts/dart-admin`, encoding: "utf8", env, timeout: 240_000, maxBuffer: 64 * 1024 * 1024,
      });
      const tap = parseTapSummary(r.stdout ?? "");
      report.adminFull = { rc: r.status, files: readdirSync(`${WORK}/artifacts/dart-admin/test`).filter((f) => f.endsWith(".test.ts")).length, ...tap, durationMs: Date.now() - start };
      report.checks.adminFullPassed = r.status === 0 && tap.fail === 0 && (tap.pass ?? 0) >= 378;
      writeFileSync(`${LOGDIR}/reg-admin-tap.txt`, r.stdout ?? "");
      writeFileSync(`${LOGDIR}/reg-admin-stderr.txt`, r.stderr ?? "");
    } else {
      const list = (mode === "api" ? API_TARGETED : R17_DESIGNATED).map((f) => `test/${f}.test.mjs`);
      const start = Date.now();
      r = spawnSync(NODE, ["--experimental-strip-types", "--test", "--test-force-exit", "--test-concurrency=1", ...list], {
        cwd: `${WORK}/artifacts/api-server`, encoding: "utf8", env, timeout: 260_000, maxBuffer: 128 * 1024 * 1024,
      });
      const tap = parseTapSummary(r.stdout ?? "");
      report[mode === "api" ? "apiTargeted" : "r17gDesignated"] = { rc: r.status, files: list.length, ...tap, durationMs: Date.now() - start };
      report.checks[mode === "api" ? "apiTargetedPassed" : "r17DesignatedPassed"] = r.status === 0 && tap.fail === 0;
      writeFileSync(`${LOGDIR}/reg-${mode}-tap.txt`, r.stdout ?? "");
      writeFileSync(`${LOGDIR}/reg-${mode}-stderr.txt`, r.stderr ?? "");
    }
  }
  report.allPassed = Object.values(report.checks).every(Boolean);
} catch (e) {
  report.error = String(e.stack ?? e).slice(0, 1500);
  report.allPassed = false;
} finally {
  if (cluster) { const d = disposeEphemeralCluster(cluster); report.clusterDisposal = { disposed: d.disposed, reason: d.reason ?? null }; }
}
mkdirSync(path.dirname(OUT), { recursive: true });
writeFileSync(OUT, JSON.stringify(report, null, 1));
console.log(JSON.stringify({ mode, allPassed: report.allPassed, checks: report.checks, adminFull: report.adminFull, apiTargeted: report.apiTargeted, r17gDesignated: report.r17gDesignated, golden63: report.golden63, db: report.db, error: report.error ?? null }, null, 1));
process.exit(report.allPassed ? 0 : 1);
