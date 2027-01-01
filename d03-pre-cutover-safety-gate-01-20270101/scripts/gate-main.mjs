/**
 * D03-PRE-CUTOVER-SAFETY-GATE-01 — main isolated verification run (single disposable PG 18.7 cluster):
 *   OP-G01  actual Oracle VM daily backup restore verification (COPY-block vs count(*), schema, invariants, recovery point)
 *   OP-G03  production-schema copy migration (Track C additive), 0 collisions, row preservation, idempotency,
 *           evidence-preserving rollback -> re-apply -> restore -> cleanup
 *   FIN-DIFF  legacy(OR) / prior(f19c3d8=dd7bbee) / new(A1) gate sets on the same 2,003 rows (842 corps);
 *             per-corp before/after table + 26-row/1,175,255,482,019 attribution
 *   FIN-RENDER actual candidate API (public+admin) field comparison for changed corps + Telegram final render checks
 */
import { spawnSync, spawn } from "node:child_process";
import { createReadStream, readFileSync, writeFileSync, existsSync, unlinkSync } from "node:fs";
import { createHash, randomBytes } from "node:crypto";
import { createGunzip } from "node:zlib";
import readline from "node:readline";
import net from "node:net";
import {
  createEphemeralCluster, disposeEphemeralCluster, manifestEnv, loadPg, PG_LIB_DIR,
} from "./closeout-db-guard.mjs";

const OUT = process.argv[2] ?? "/workspace/.tmp/d03pre/stage/logs/gate-main.json";
const BACKUP = "/workspace/.tmp/d03pre/backup/dart-20261231T182001Z.sql.gz";
const FETCH_META = "/workspace/.tmp/d03pre/backup/fetch-meta.json";
const STAGE = "/workspace/.tmp/d03pre/stage";
const EGRESS_GUARD = `${STAGE}/scripts/closeout-egress-guard.mjs`;
const CONSUMER = `${STAGE}/scripts/pregate-consumer.mjs`;
const CAND_NEW = "/workspace/.tmp/d03pre/wt";
const CAND_PRIOR = "/workspace/.tmp/d03pre/wt_prior";
const CAND_LEGACY = "/workspace/.tmp/d03pre/wt_legacy";
const MIGRATION_DIR = "/workspace/downloads/d03-final-safety-closeout-20270101/migration";
const MIGRATION_TC = `${MIGRATION_DIR}/2027-01-01-d03-v856-track-c-idempotency.sql`;
const MIGRATION_RB = `${MIGRATION_DIR}/2027-01-01-d03-v856-track-d-evidence-preserving-rollback.sql`;
const MIGRATION_RS = `${MIGRATION_DIR}/2027-01-01-d03-v856-track-d-evidence-preserving-restore.sql`;
const NODE = "/workspace/.node/bin/node";
const RUN_ID = "pregate02";
const TODAY = "2027-01-01";
const pgEnv = { ...process.env, LD_LIBRARY_PATH: `${PG_LIB_DIR}:/usr/lib/x86_64-linux-gnu` };

const sha = (v) => createHash("sha256").update(Buffer.isBuffer(v) ? v : typeof v === "string" ? v : JSON.stringify(v)).digest("hex");
const fp = (v) => sha(v).slice(0, 16);
const fpCorp = (c) => fp(`corp:${c}`);
const fpMember = (id) => fp(`tranche:${id}`);
const fpTkey = (corp, kind, roundNo, inst) => fp(`tkey:${corp}|${kind}|${roundNo}|${inst}`);
const fpDisc = (id) => fp(`disclosure:${id}`);

const report = {
  schema: "d03-pregate-main-verification-v1",
  executedAt: new Date().toISOString(),
  today: TODAY,
  boundary: { productionDbTouched: false, oracleVmMutated: false, externalCollection: false, realTelegramSends: 0, productRepoWrites: 0 },
  checks: {}, opg01: {}, opg03: {}, finDiff: {}, finRender: {},
};
const checks = report.checks;

let cluster = null; let admin = null; let server = null; let serverLog = "";
const tmpFiles = [];

function freePort() { return new Promise((res, rej) => { const s = net.createServer(); s.on("error", rej); s.listen(0, "127.0.0.1", () => { const { port } = s.address(); s.close(() => res(port)); }); }); }
async function httpJson(url, opts = {}) { const r = await fetch(url, { ...opts, signal: AbortSignal.timeout(15000) }); const t = await r.text(); let j = null; try { j = JSON.parse(t); } catch { /* */ } return { status: r.status, json: j, textLen: t.length }; }
async function waitFor(fn, ms, every = 300) { const t0 = Date.now(); while (Date.now() - t0 < ms) { try { const v = await fn(); if (v) return v; } catch { /* */ } await new Promise((r) => setTimeout(r, every)); } return null; }

async function countCopyRows(file) {
  const rl = readline.createInterface({ input: createReadStream(file).pipe(createGunzip()), crlfDelay: Infinity });
  const counts = {}; let cur = null;
  for await (const line of rl) {
    if (cur !== null) { if (line === "\\.") cur = null; else counts[cur] += 1; continue; }
    const m = /^COPY (?:public\.)?("?[A-Za-z0-9_]+"?) \(/.exec(line);
    if (m) { cur = m[1].replaceAll('"', ""); counts[cur] = 0; }
  }
  return counts;
}

function distManifestUnused() { return null; }

try {
  const pg = await loadPg();
  cluster = await createEphemeralCluster({ runId: RUN_ID, purpose: "pre-cutover-safety-gate OPG01 OPG03 FINDIF RENDER" });
  const dbName = `dart_closeout_${cluster.runId}`;
  const adminCs = `postgresql://postgres:${encodeURIComponent(readFileSync(cluster.postgresPasswordFile, "utf8").trim())}@127.0.0.1:${cluster.port}/${dbName}`;
  report.cluster = { runId: cluster.runId, clusterUuid: cluster.clusterUuid, clusterSystemId: cluster.clusterSystemId, port: cluster.port, identitySha256: cluster.identitySha256, pgVersion: cluster.pgVersion };
  const psqlArgs = (sql) => ["-X", "-q", "-v", "ON_ERROR_STOP=1", "-h", cluster.runDir, "-p", String(cluster.port), "-U", "postgres", "-d", dbName, "-tAc", sql];
  const runPsql = (sql) => { const x = spawnSync("/usr/bin/psql", psqlArgs(sql), { encoding: "utf8", env: pgEnv, timeout: 120_000, maxBuffer: 64 * 1024 * 1024 }); if (x.status !== 0) throw new Error(`psql failed: ${x.stderr.slice(-400)} :: ${sql.slice(0, 100)}`); return x.stdout.trim(); };
  const psqlFile = (file) => { const t0 = Date.now(); const x = spawnSync("/usr/bin/psql", ["-X", "-q", "-v", "ON_ERROR_STOP=1", "-h", cluster.runDir, "-p", String(cluster.port), "-U", "postgres", "-d", dbName, "-f", file], { encoding: "utf8", env: pgEnv, timeout: 180_000, maxBuffer: 32 * 1024 * 1024 }); return { rc: x.status, ms: Date.now() - t0, stderrTail: (x.stderr ?? "").slice(-600), stdoutTail: (x.stdout ?? "").slice(-300) }; };

  // ─────────────────────────────── restore ───────────────────────────────
  const tRestore = Date.now();
  const rr = spawnSync("bash", ["-c", `set -o pipefail; gunzip -c '${BACKUP}' | /usr/bin/psql -X -q -v ON_ERROR_STOP=1 -h '${cluster.runDir}' -p ${cluster.port} -U postgres -d '${dbName}'`], { encoding: "utf8", env: pgEnv, timeout: 280_000, maxBuffer: 32 * 1024 * 1024 });
  const restoreMs = Date.now() - tRestore;
  if (rr.status !== 0) throw new Error("restore failed: " + (rr.stderr ?? "").slice(-600));
  admin = new pg.Client({ connectionString: adminCs });
  await admin.connect();
  const one = async (sql, params) => (await admin.query(sql, params)).rows[0];
  const all = async (sql, params) => (await admin.query(sql, params)).rows;

  // ─────────────────────────────── OP-G01 ───────────────────────────────
  const o1 = report.opg01;
  o1.backup = {
    source: "Oracle VM /opt/dart-monitor/backups/dart-20261231T182001Z.sql.gz (read-only copy over SSH)",
    bytes: 80245477, sha256: sha(readFileSync(BACKUP)), fetch: JSON.parse(readFileSync(FETCH_META, "utf8")),
    statusFile: { at: "2026-12-31T18:20:22Z", kst: "2027-01-01T03:20:22+09:00", status: "ok" },
  };
  o1.restore = { exitZero: true, elapsedMs: restoreMs };
  const gzipTest = spawnSync("gzip", ["-t", BACKUP], { encoding: "utf8" });

  const tables = (await all(`select tablename from pg_tables where schemaname='public' order by tablename`)).map((r) => r.tablename);
  const copyRows = await countCopyRows(BACKUP);
  const counts = {};
  for (const t of tables) counts[t] = Number((await one(`select count(*)::int n from public."${t}"`)).n);
  let copyMismatch = [];
  for (const [t, n] of Object.entries(copyRows)) if ((counts[t] ?? -1) !== n) copyMismatch.push({ t, copyRows: n, countStar: counts[t] ?? null });
  for (const t of tables) if (!(t in copyRows) && counts[t] !== 0) copyMismatch.push({ t, copyRows: null, countStar: counts[t] });
  o1.schema = {
    publicTables: tables.length,
    totalRows: Object.values(counts).reduce((a, b) => a + b, 0),
    tableListSha256: sha(tables.join("\n")),
    rowCountsSha256: sha(JSON.stringify(counts)),
    copyBlockRowCountTables: Object.keys(copyRows).length,
    copyMismatches: copyMismatch,
    objects: await one(`select (select count(*)::int from pg_indexes where schemaname='public') as indexes,
      (select count(*)::int from pg_constraint where contype='p') as pks,
      (select count(*)::int from pg_constraint where contype='u') as uniques,
      (select count(*)::int from pg_constraint where contype='f') as fks,
      (select count(*)::int from pg_sequences where schemaname='public') as sequences,
      (select count(*)::int from pg_views where schemaname='public') as views`),
    keyColumnsPresent: await one(`select
      (select count(*)::int from information_schema.columns where table_schema='public' and table_name='company_bond_tranches' and column_name in ('outstanding_amount','issued_amount','status','source_receipt_no','verification_status','potential_shares','issue_date','round_instance','terms_detail')) as tranche_cols,
      (select count(*)::int from information_schema.columns where table_schema='public' and table_name='dart_telegram_chunks' and column_name in ('status','attempts','sent_at','telegram_message_id','chunk_index','disclosure_id','digest_id','receipt_no','message_type','retry_after')) as chunk_cols,
      (select count(*)::int from information_schema.columns where table_schema='public' and table_name='dart_disclosures' and column_name in ('receipt_no','title','corp_code','extracted','is_chain_latest','chain_root_id','status','sent_at','confirmed_original_disclosure_id')) as disclosure_cols`),
    preMigrationNewColumnsAbsent: await one(`select
      (select count(*)::int from information_schema.columns where table_schema='public' and table_name='dart_disclosures' and column_name='dispatch_generation') +
      (select count(*)::int from information_schema.columns where table_schema='public' and table_name='dart_telegram_chunks' and column_name in ('chat_id','generation','logical_key')) +
      (select count(*)::int from information_schema.columns where table_schema='public' and table_name='dart_digest_runs' and column_name='generation') +
      (select count(*)::int from pg_tables where schemaname='public' and tablename='dart_delivery_policy') as n`),
  };
  o1.auditCountComparison = await one(`select
    (select count(*)::int from dart_disclosures) as dart_disclosures,
    (select count(*)::int from dart_telegram_chunks) as dart_telegram_chunks,
    (select count(*)::int from dart_digest_runs) as dart_digest_runs,
    (select count(*)::int from company_bond_tranches) as company_bond_tranches,
    (select count(*)::int from company_capital_events) as company_capital_events,
    (select count(*)::int from dart_raw_documents) as dart_raw_documents,
    (select count(*)::int from dart_events) as dart_events,
    (select count(*)::int from dart_corp_code_directory) as dart_corp_code_directory`);
  o1.auditSnapshot = { dart_disclosures: 17702, dart_telegram_chunks: 2762, dart_digest_runs: 64, company_bond_tranches: 3492, company_capital_events: 32822, dart_raw_documents: 1996, dart_events: 47963, dart_corp_code_directory: 4034 };
  o1.sequenceCheck = await one(`select json_build_object(
    'dart_disclosures', case when (select max(id) from dart_disclosures) is null then 'empty' when (select last_value from dart_disclosures_id_seq) >= (select max(id) from dart_disclosures) then 'ok' else 'behind' end,
    'dart_telegram_chunks', case when (select max(id) from dart_telegram_chunks) is null then 'empty' when (select last_value from dart_telegram_chunks_id_seq) >= (select max(id) from dart_telegram_chunks) then 'ok' else 'behind' end,
    'company_bond_tranches', case when (select max(id) from company_bond_tranches) is null then 'empty' when (select last_value from company_bond_tranches_id_seq) >= (select max(id) from company_bond_tranches) then 'ok' else 'behind' end,
    'company_capital_events', case when (select max(id) from company_capital_events) is null then 'empty' when (select last_value from company_capital_events_id_seq) >= (select max(id) from company_capital_events) then 'ok' else 'behind' end,
    'dart_events', case when (select max(id) from dart_events) is null then 'empty' when (select last_value from dart_events_id_seq) >= (select max(id) from dart_events) then 'ok' else 'behind' end,
    'dart_digest_runs', case when (select max(id) from dart_digest_runs) is null then 'empty' when (select last_value from dart_digest_runs_id_seq) >= (select max(id) from dart_digest_runs) then 'ok' else 'behind' end
  ) as j`).then((r) => r.j);
  o1.invariants = await one(`select
    (select count(*)::int from dart_disclosures where receipt_no is null or title is null or report_date is null or corp_name is null or dart_url is null) as disclosures_missing_core,
    (select count(*)::int from company_bond_tranches where corp_code is null or bond_kind is null or round_no is null) as tranches_missing_core,
    (select count(*)::int from (select receipt_no from dart_disclosures group by receipt_no having count(*)>1) d) as duplicate_receipt_no,
    (select count(*)::int from (select corp_code,bond_kind,round_no,round_instance from company_bond_tranches group by 1,2,3,4 having count(*)>1) d) as tranche_unique_key_dupes,
    (select count(*)::int from pg_constraint where contype='p') as primary_keys,
    (select count(*)::int from pg_indexes where schemaname='public' and indexdef ilike 'CREATE UNIQUE INDEX%') as unique_indexes`);
  o1.dataCharacteristics = await one(`select
    (select count(*)::int from dart_telegram_chunks c where c.disclosure_id is not null and not exists (select 1 from dart_disclosures d where d.id=c.disclosure_id)) as chunk_orphan_disclosure_id,
    (select count(*)::int from dart_telegram_chunks c where c.digest_id is not null and not exists (select 1 from dart_digest_runs g where g.id=c.digest_id)) as chunk_orphan_digest_id,
    (select count(*)::int from dart_telegram_chunks c where c.disclosure_id is null and c.digest_id is null) as chunk_no_target,
    (select coalesce(json_object_agg(coalesce(message_type,'<null>'), n),'{}'::json) from (select message_type, count(*)::int n from dart_telegram_chunks c where c.disclosure_id is not null and not exists (select 1 from dart_disclosures d where d.id=c.disclosure_id) group by 1) s) as chunk_orphan_by_type,
    (select coalesce(json_object_agg(coalesce(message_type,'<null>'), n),'{}'::json) from (select message_type, count(*)::int n from dart_telegram_chunks c where c.disclosure_id is null and c.digest_id is null group by 1) s) as chunk_no_target_by_type,
    (select count(*)::int from company_capital_events e where not exists (select 1 from dart_disclosures d where d.receipt_no=e.receipt_no)) as event_receipt_not_in_disclosures,
    (select coalesce(json_object_agg(event_type, n),'{}'::json) from (select event_type, count(*)::int n from company_capital_events e where not exists (select 1 from dart_disclosures d where d.receipt_no=e.receipt_no) group by 1) s) as event_receipt_missing_by_type,
    (select count(*)::int from dart_disclosures d where d.corp_code is null) as disclosures_null_corp_code`);
  o1.ledgerPreservation = await one(`select
    (select count(*)::int from company_bond_tranches) as tranches_total,
    (select count(*)::int from company_bond_tranches where outstanding_amount is not null) as tranches_with_outstanding,
    (select coalesce(sum(outstanding_amount),0)::text from company_bond_tranches where outstanding_amount is not null) as tranches_outstanding_sum,
    (select coalesce(sum(issued_amount),0)::text from company_bond_tranches where issued_amount is not null) as tranches_issued_sum,
    (select coalesce(json_object_agg(bond_kind, n),'{}'::json) from (select bond_kind, count(*)::int n from company_bond_tranches group by 1) s) as tranches_by_kind,
    (select coalesce(json_object_agg(coalesce(status,'<null>'), n),'{}'::json) from (select status, count(*)::int n from company_bond_tranches group by 1) s) as tranches_by_status,
    (select coalesce(json_object_agg(verification_status, n),'{}'::json) from (select verification_status, count(*)::int n from company_bond_tranches group by 1) s) as tranches_verified_status,
    (select count(*)::int from company_capital_events) as capital_events_total,
    (select coalesce(json_object_agg(event_type, n),'{}'::json) from (select event_type, count(*)::int n from company_capital_events group by 1) s) as capital_events_by_type,
    (select count(*)::int from company_equity_baselines) as equity_baselines,
    (select count(*)::int from dart_raw_documents) as raw_documents`);
  o1.deliveryEvidence = await one(`select
    (select count(*)::int from dart_telegram_chunks) as chunks_total,
    (select coalesce(json_object_agg(status, n),'{}'::json) from (select status, count(*)::int n from dart_telegram_chunks group by 1) s) as chunks_by_status,
    (select count(*)::int from dart_telegram_chunks where telegram_message_id is not null) as chunks_with_telegram_message_id,
    (select count(*)::int from dart_telegram_chunks where sent_at is not null) as chunks_with_sent_at,
    (select count(*)::int from dart_telegram_chunks where coalesce(attempts,0) > 0) as chunks_with_attempts_gt0,
    (select count(*)::int from (select receipt_no, chunk_index from dart_telegram_chunks where status='sent' and receipt_no is not null group by 1,2 having count(*)>1) d) as sent_duplicate_candidate_groups,
    (select coalesce(json_object_agg(status, n),'{}'::json) from (select status, count(*)::int n from dart_disclosures group by 1) s) as disclosures_by_status,
    (select count(*)::int from dart_disclosures where sent_at is not null) as disclosures_with_sent_at,
    (select count(*)::int from dart_digest_runs) as digest_runs,
    (select coalesce(json_object_agg(status, n),'{}'::json) from (select status, count(*)::int n from dart_digest_runs group by 1) s) as digest_by_status`);
  o1.recoveryPoint = await one(`select
    (select max(report_date)::text from dart_disclosures) as max_report_date,
    (select max(created_at)::text from dart_disclosures) as max_disclosure_created_at,
    (select max(extracted_at)::text from dart_disclosures) as max_disclosure_extracted_at,
    (select max(started_at)::text from dart_collection_runs) as latest_collection_run_started_at,
    (select status from dart_collection_runs order by started_at desc nulls last limit 1) as latest_collection_run_status,
    (select max(created_at)::text from company_capital_events) as max_capital_event_created_at,
    (select max(created_at)::text from dart_telegram_chunks) as max_chunk_created_at,
    (select max(created_at)::text from dart_events) as max_event_created_at,
    (select pg_database_size(current_database())) as db_size_bytes,
    (select current_setting('server_version')) as server_version`);

  // amcheck on key tables (physical index/heap consistency)
  // pg_amcheck needs the amcheck contrib module — not present in the isolated PG 18.7 sysroot (installed pg_amcheck reports "amcheck is not installed").
  // Integrity is instead proven by COPY-block row counts == count(*) (all 54 tables), full-row content fingerprints, PK/unique checks and ON_ERROR_STOP restore.
  const amcheck = spawnSync("/usr/lib/postgresql/18/bin/pg_amcheck", ["-h", cluster.runDir, "-p", String(cluster.port), "-U", "postgres", dbName, "--heapallindexed", "-t", "company_bond_tranches"], { encoding: "utf8", env: pgEnv, timeout: 60_000 });
  o1.amcheck = { attempted: true, rc: amcheck.status, note: "amcheck contrib extension not installed in isolated sysroot — not used as gate", stderrTail: (amcheck.stderr ?? "").slice(-300) };

  // table content fingerprints (for OP-G03 baseline)
  const fpTables = ["company_bond_tranches", "dart_disclosures", "dart_telegram_chunks", "dart_digest_runs", "company_capital_events", "dart_events", "dart_corp_code_directory", "dart_raw_documents"];
  const NEW_COLS = ["dispatch_generation", "chat_id", "generation", "logical_key"];
  const tableFingerprints = async () => {
    const res = {};
    for (const t of fpTables) {
      const hasId = Number((await one(`select count(*)::int n from information_schema.columns where table_schema='public' and table_name=$1 and column_name='id'`, [t])).n) > 0;
      const r = await one(`select count(*)::int n, md5(coalesce(string_agg((to_jsonb(x) - 'dispatch_generation' - 'chat_id' - 'generation' - 'logical_key')::text, E'\n' ${hasId ? 'order by x.id' : ''}), '')) m from public."${t}" x`);
      res[t] = { rows: r.n, md5: r.m };
    }
    return res;
  };
  const baselineFp = await tableFingerprints();
  o1.tableFingerprints = baselineFp;
  o1.tableFingerprintsSha256 = sha(JSON.stringify(baselineFp));
  o1.disposal = "cluster kept alive for OP-G03/FIN steps in this same process; disposed at end";

  checks.opg01_gzipIntegrity = gzipTest.status === 0;
  checks.opg01_restoreExitZero = true;
  checks.opg01_tableCount54 = tables.length === 54;
  checks.opg01_copyBlockCountsMatchCountStar = copyMismatch.length === 0 && Object.keys(copyRows).length === tables.length;
  checks.opg01_schemaObjectsAndKeyColumns = o1.schema.objects.indexes > 0 && o1.schema.keyColumnsPresent.tranche_cols === 9 && o1.schema.keyColumnsPresent.chunk_cols === 9 && o1.schema.keyColumnsPresent.disclosure_cols === 9;
  checks.opg01_preMigrationNewColumnsAbsent = o1.schema.preMigrationNewColumnsAbsent.n === 0;
  checks.opg01_coreCountsMatchAuditSnapshot = o1.auditCountComparison.dart_disclosures === 17702 && o1.auditCountComparison.dart_telegram_chunks === 2762 && o1.auditCountComparison.dart_digest_runs === 64;
  checks.opg01_sequencesNotBehind = Object.values(o1.sequenceCheck).every((v) => v === "ok" || v === "empty");
  checks.opg01_coreInvariants = o1.invariants.disclosures_missing_core === 0 && o1.invariants.tranches_missing_core === 0 && o1.invariants.duplicate_receipt_no === 0 && o1.invariants.tranche_unique_key_dupes === 0;
  checks.opg01_ledgerPreserved = o1.ledgerPreservation.tranches_total > 3000 && o1.ledgerPreservation.capital_events_total > 30000 && o1.ledgerPreservation.tranches_with_outstanding > 0;
  checks.opg01_deliveryEvidencePreserved = o1.deliveryEvidence.chunks_total === 2762 && o1.deliveryEvidence.chunks_with_telegram_message_id > 0 && o1.deliveryEvidence.disclosures_with_sent_at > 0 && o1.deliveryEvidence.sent_duplicate_candidate_groups === 67;
  checks.opg01_recoveryPointCoherent = Boolean(o1.recoveryPoint.max_report_date) && Boolean(o1.recoveryPoint.latest_collection_run_status);

  // ─────────────────────────────── OP-G03 ───────────────────────────────
  const o3 = report.opg03;
  const stateOf = async () => ({
    tableCount: Number((await one(`select count(*)::int n from pg_tables where schemaname='public'`)).n),
    rowCounts: Object.fromEntries(await Promise.all(tables.map(async (t) => [t, Number((await one(`select count(*)::int n from public."${t}"`)).n)]))),
    fp: await tableFingerprints(),
    columns: await one(`select
      (select count(*)::int from information_schema.columns where table_schema='public' and table_name='dart_disclosures' and column_name='dispatch_generation') as disclosure_dispatch_generation,
      (select count(*)::int from information_schema.columns where table_schema='public' and table_name='dart_telegram_chunks' and column_name='chat_id') as chunk_chat_id,
      (select count(*)::int from information_schema.columns where table_schema='public' and table_name='dart_telegram_chunks' and column_name='generation') as chunk_generation,
      (select count(*)::int from information_schema.columns where table_schema='public' and table_name='dart_telegram_chunks' and column_name='logical_key') as chunk_logical_key,
      (select count(*)::int from information_schema.columns where table_schema='public' and table_name='dart_digest_runs' and column_name='generation') as digest_generation,
      (select count(*)::int from pg_tables where schemaname='public' and tablename='dart_delivery_policy') as delivery_policy_table`),
    newIndexes: (await all(`select indexname from pg_indexes where schemaname='public' and indexname in ('dart_telegram_chunks_delivery_identity_g0_unique','dart_telegram_chunks_delivery_identity_unique','dart_telegram_chunks_delivery_unknown_idx','dart_disclosures_status_dispatch_idx') order by 1`)).map((r) => r.indexname),
    policy: (await all(`select id, suppress_telegram from dart_delivery_policy`).catch(() => [])),
    newColNonDefault: await one(`select
      (select count(*)::int from dart_disclosures where dispatch_generation <> 0) as disclosure_dispatch_generation_nonzero,
      (select count(*)::int from dart_telegram_chunks where logical_key is not null) as chunk_logical_key_nonnull,
      (select count(*)::int from dart_telegram_chunks where chat_id is not null) as chunk_chat_id_nonnull,
      (select count(*)::int from dart_telegram_chunks where generation <> 0) as chunk_generation_nonzero,
      (select count(*)::int from dart_digest_runs where generation <> 0) as digest_generation_nonzero`) ,
  });
  const baseline = { tableCount: tables.length, rowCounts: Object.fromEntries(tables.map((t) => [t, counts[t]])), fp: baselineFp };
  const m1 = psqlFile(MIGRATION_TC);
  const after1 = await stateOf();
  const m2 = psqlFile(MIGRATION_TC);
  const after2 = await stateOf();
  o3.migration = { sqlSha256: sha(readFileSync(MIGRATION_TC, "utf8")), firstApply: m1, secondApply: m2 };
  o3.afterFirstApply = after1; o3.afterSecondApply = after2;
  o3.delta = {
    columnsAdded: after1.columns, tableCount: after1.tableCount, indexes: after1.newIndexes, policyRows: after1.policy,
    rowCountsEqualBaseline: JSON.stringify(after1.rowCounts) === JSON.stringify(baseline.rowCounts),
    contentFpEqualBaseline: JSON.stringify(after1.fp) === JSON.stringify(baseline.fp),
    secondApplyStateEqualFirst: JSON.stringify({ ...after2, newColNonDefault: undefined }) === JSON.stringify({ ...after1, newColNonDefault: undefined }),
  };

  checks.opg03_migrationApplied = m1.rc === 0 && m2.rc === 0;
  checks.opg03_newColumnsAndPolicyTable = after1.columns.disclosure_dispatch_generation === 1 && after1.columns.chunk_chat_id === 1 && after1.columns.chunk_generation === 1 && after1.columns.chunk_logical_key === 1 && after1.columns.digest_generation === 1 && after1.columns.delivery_policy_table === 1 && after1.tableCount === 55;
  checks.opg03_indexesCreated = after1.newIndexes.length === 4;
  checks.opg03_zeroCollision = after1.newColNonDefault.chunk_logical_key_nonnull === 0; // 67 duplicate sent groups are NULL logical_key → no unique collision (indexes created)
  checks.opg03_rowCountsPreserved = JSON.stringify(after1.rowCounts) === JSON.stringify(baseline.rowCounts);
  checks.opg03_existingContentPreserved = JSON.stringify(after1.fp) === JSON.stringify(baseline.fp);
  checks.opg03_idempotentSecondApply = m2.rc === 0 && o3.delta.secondApplyStateEqualFirst;
  o3.duplicateSentGroups = { before: o1.deliveryEvidence.sent_duplicate_candidate_groups, after: Number((await one(`select count(*)::int n from (select receipt_no, chunk_index from dart_telegram_chunks where status='sent' and receipt_no is not null group by 1,2 having count(*)>1) d`)).n) };

  // synthetic evidence row (isolated copy only) to exercise evidence-preserving rollback -> re-apply -> restore
  const probeChunk = await one(`select id, logical_key, chat_id, generation from dart_telegram_chunks where status='sent' order by id limit 1`);
  const probeDisc = await one(`select id from dart_disclosures order by id limit 1`);
  o3.evidenceProbe = { chunkFp: fp(`chunk:${probeChunk.id}`), disclosureFp: fpDisc(probeDisc.id) };
  await admin.query(`update dart_telegram_chunks set logical_key = $1, chat_id = $2, generation = 0 where id = $3`, [`mig01_probe_${fp(`chunk:${probeChunk.id}`)}`, "-1000000000001", probeChunk.id]);
  await admin.query(`update dart_disclosures set dispatch_generation = 1 where id = $1`, [probeDisc.id]);
  await admin.query(`update dart_delivery_policy set suppress_telegram = true where id = 1`);
  const rb = psqlFile(MIGRATION_RB);
  const afterRb = await stateOf().catch((e) => ({ error: String(e.message).slice(0, 300) }));
  const archiveInfo = await one(`select
    (select count(*)::int from d03_track_d_evidence_archive) as archive_rows,
    (select count(*)::int from d03_track_d_evidence_archive_manifest) as manifest_rows,
    (select coalesce(json_object_agg(entity, n),'{}'::json) from (select entity, count(*)::int n from d03_track_d_evidence_archive group by 1) s) as archive_by_entity,
    (select count(*)::int from d03_track_d_evidence_archive a where a.payload_sha256 <> encode(sha256(convert_to(a.payload::text,'UTF8')),'hex')) as bad_payload_hash,
    (select total_rows::int from d03_track_d_evidence_archive_manifest order by created_at desc limit 1) as latest_manifest_total`);
  const rbState = await one(`select
    (select count(*)::int from information_schema.columns where table_schema='public' and table_name='dart_telegram_chunks' and column_name in ('chat_id','generation','logical_key')) as chunk_new_cols,
    (select count(*)::int from information_schema.columns where table_schema='public' and table_name='dart_disclosures' and column_name='dispatch_generation') as disc_dispatch_generation,
    (select count(*)::int from pg_tables where schemaname='public' and tablename='dart_delivery_policy') as policy_table,
    (select count(*)::int from pg_tables where schemaname='public') as table_count`);
  const afterRbRow = await one(`select count(*)::int n from dart_telegram_chunks`);
  o3.rollback = { rc: rb.rc, ms: rb.ms, stderrTail: rb.stderrTail, archiveInfo, rbState, chunkRowsAfter: afterRbRow.n };

  const m3 = psqlFile(MIGRATION_TC);
  const rs = psqlFile(MIGRATION_RS);
  const afterRestore = await one(`select
    (select logical_key from dart_telegram_chunks where id = $1) as chunk_logical_key,
    (select chat_id from dart_telegram_chunks where id = $1) as chunk_chat_id,
    (select dispatch_generation from dart_disclosures where id = $2) as disc_dispatch_generation,
    (select suppress_telegram from dart_delivery_policy where id = 1) as policy_suppress`, [probeChunk.id, probeDisc.id]);
  // cleanup synthetic evidence back to defaults (isolated copy only)
  await admin.query(`update dart_telegram_chunks set logical_key = null, chat_id = null, generation = 0 where id = $1`, [probeChunk.id]);
  await admin.query(`update dart_disclosures set dispatch_generation = 0 where id = $1`, [probeDisc.id]);
  await admin.query(`update dart_delivery_policy set suppress_telegram = false where id = 1`);
  const finalFp = await tableFingerprints();
  o3.reApply = { rc: m3.rc, ms: m3.ms, stderrTail: m3.stderrTail };
  o3.restore = { rc: rs.rc, ms: rs.ms, stderrTail: rs.stderrTail, restored: afterRestore };
  o3.final = { fpEqualsBaseline: JSON.stringify(finalFp) === JSON.stringify(baseline.fp), tables: Number((await one(`select count(*)::int n from pg_tables where schemaname='public'`)).n) };

  checks.opg03_rollbackArchiveAndDrop = rb.rc === 0 && archiveInfo.archive_rows === 3 && archiveInfo.latest_manifest_total === 3 && archiveInfo.bad_payload_hash === 0 && rbState.chunk_new_cols === 0 && rbState.disc_dispatch_generation === 0 && rbState.policy_table === 0 && rbState.table_count === 56;
  checks.opg03_reapplyAndEvidenceRestore = m3.rc === 0 && rs.rc === 0 && afterRestore.chunk_logical_key === `mig01_probe_${fp(`chunk:${probeChunk.id}`)}` && afterRestore.chunk_chat_id === "-1000000000001" && afterRestore.disc_dispatch_generation === 1 && afterRestore.policy_suppress === true;
  checks.opg03_finalStateEqualsBaseline = o3.final.fpEqualsBaseline && o3.final.tables === 57;

  // hand schema objects to the guarded run role so the candidate app can connect as the run role
  const ownSql = `DO $$ DECLARE r record; BEGIN
    FOR r IN SELECT tablename FROM pg_tables WHERE schemaname='public' LOOP EXECUTE format('ALTER TABLE public.%I OWNER TO ${cluster.role}', r.tablename); END LOOP;
    FOR r IN SELECT sequencename FROM pg_sequences WHERE schemaname='public' LOOP EXECUTE format('ALTER SEQUENCE public.%I OWNER TO ${cluster.role}', r.sequencename); END LOOP;
    FOR r IN SELECT viewname FROM pg_views WHERE schemaname='public' LOOP EXECUTE format('ALTER VIEW public.%I OWNER TO ${cluster.role}', r.viewname); END LOOP;
    FOR r IN SELECT p.oid::regprocedure::text AS sig, p.prokind FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='public' LOOP
      IF r.prokind='f' THEN EXECUTE format('ALTER FUNCTION %s OWNER TO ${cluster.role}', r.sig);
      ELSIF r.prokind='p' THEN EXECUTE format('ALTER PROCEDURE %s OWNER TO ${cluster.role}', r.sig); END IF;
    END LOOP;
  END $$;`;
  const ownR = spawnSync("/usr/bin/psql", ["-X", "-q", "-v", "ON_ERROR_STOP=1", "-h", cluster.runDir, "-p", String(cluster.port), "-U", "postgres", "-d", dbName, "-c", ownSql], { encoding: "utf8", env: pgEnv, timeout: 120_000 });
  if (ownR.status !== 0) throw new Error("ownership transfer failed: " + ownR.stderr.slice(-300));
  spawnSync("/usr/bin/psql", ["-X", "-q", "-v", "ON_ERROR_STOP=1", "-h", cluster.runDir, "-p", String(cluster.port), "-U", "postgres", "-d", dbName, "-c", `GRANT USAGE, CREATE ON SCHEMA public TO ${cluster.role}; GRANT ALL PRIVILEGES ON DATABASE ${dbName} TO ${cluster.role};`], { encoding: "utf8", env: pgEnv });

  // ─────────────────────────────── candidate rows (2,003) ───────────────────────────────
  const rowQuery = `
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
     order by t.corp_code, t.bond_kind, t.round_no, t.id`;
  const rows = await all(rowQuery);
  const corps = [...new Set(rows.map((r) => r.corp_code))];
  report.population = { candidateRows: rows.length, corps: corps.length };

  const dbUrl = manifestEnv(cluster).DATABASE_URL;
  const runConsumer = (candDir, extra = {}) => {
    const outFile = `/workspace/.tmp/d03pre/stage/logs/_consumer_${Date.now()}_${Math.random().toString(36).slice(2, 8)}.json`;
    tmpFiles.push(outFile);
    const req = JSON.stringify({ today: TODAY, rows, corps, ...extra });
    const r = spawnSync(NODE, ["--import", `file://${EGRESS_GUARD}`, CONSUMER, outFile], {
      input: req, encoding: "utf8", timeout: 280_000, maxBuffer: 16 * 1024 * 1024,
      env: { ...process.env, DATABASE_URL: dbUrl, NODE_ENV: "production", LOG_LEVEL: "silent", DART_TELEGRAM_TRANSPORT: "disabled", DART_TELEGRAM_DELIVERY_POLICY: "suppress", TELEGRAM_CHUNK_RETRY: "off", D03_CANDIDATE_DIR: candDir, D03_EGRESS_LOG: `/workspace/.tmp/d03pre/stage/logs/_egress_${Date.now()}.jsonl`, D03_REHEARSAL_ROLE: "pregate-consumer" },
    });
    if (r.status !== 0) throw new Error(`consumer ${candDir} failed rc=${r.status}: ${(r.stderr ?? "").slice(-600)}`);
    return JSON.parse(readFileSync(outFile, "utf8"));
  };
  const outNew = runConsumer(CAND_NEW);
  const outPrior = runConsumer(CAND_PRIOR);
  const outLegacy = runConsumer(CAND_LEGACY);
  if (outNew.fatal || outPrior.fatal || outLegacy.fatal) throw new Error("consumer fatal");

  // ─────────────────────────────── FIN-DIFF ───────────────────────────────
  const fd = report.finDiff;
  const byId = (o) => new Map(o.gateAll.rows.map((r) => [r.id, r]));
  const mNew = byId(outNew); const mPrior = byId(outPrior); const mLeg = byId(outLegacy);
  const sumOf = (rows_) => rows_.reduce((s, r) => s + (r.outstandingAmount === null ? 0n : BigInt(r.outstandingAmount)), 0n);
  const summarize = (o) => {
    const el = o.gateAll.rows.filter((r) => r.eligible); const hd = o.gateAll.rows.filter((r) => !r.eligible);
    let bal = 0n; for (const ls of o.ledgerSummary) if (ls.present) bal += BigInt(ls.balance ?? 0);
    return { eligibleRows: el.length, heldRows: hd.length, gateConfirmedOutstanding: sumOf(el).toString(), gateHeldOutstanding: sumOf(hd).toString(), ledgerSummaryBalance: bal.toString(), ledgerSummaryConfirmedTrue: o.ledgerSummary.filter((x) => x.balanceConfirmed === true).length, ledgerSummaryStatus: o.ledgerSummary.reduce((m, x) => { const k = x.present ? String(x.balanceStatus) : "absent"; m[k] = (m[k] ?? 0) + 1; return m; }, {}) };
  };
  fd.summaries = { legacyOR: summarize(outLegacy), priorCandidate_f19c3d8_dd7bbee: summarize(outPrior), newCandidate_A1: summarize(outNew) };
  const legacyEl = new Set(outLegacy.gateAll.rows.filter((r) => r.eligible).map((r) => r.id));
  const priorEl = new Set(outPrior.gateAll.rows.filter((r) => r.eligible).map((r) => r.id));
  const newEl = new Set(outNew.gateAll.rows.filter((r) => r.eligible).map((r) => r.id));
  const diffSet = (a, b) => outNew.gateAll.rows.filter((r) => a.has(r.id) && !b.has(r.id));
  const legacyToNewHeld = diffSet(legacyEl, newEl);
  const priorToNewHeld = diffSet(priorEl, newEl);
  const newNotLegacy = diffSet(newEl, legacyEl);
  fd.legacyToNew = {
    previouslyEligibleNowHeldRows: legacyToNewHeld.length,
    previouslyEligibleNowHeldAmount: sumOf(legacyToNewHeld).toString(),
    rows: legacyToNewHeld.map((r) => ({ memberFp: fpMember(r.id), corpFp: r.corpFp, keyFp: r.keyFp, outstandingAmount: r.outstandingAmount, statusBucket: r.statusBucket, reasonCodes: r.reasonCodes, economicDecision: r.economicDecision })),
    newEligibleNotLegacyRows: newNotLegacy.length,
  };
  fd.priorToNew = {
    previouslyEligibleNowHeldRows: priorToNewHeld.length,
    previouslyEligibleNowHeldAmount: sumOf(priorToNewHeld).toString(),
    rows: priorToNewHeld.map((r) => ({ memberFp: fpMember(r.id), corpFp: r.corpFp, keyFp: r.keyFp, outstandingAmount: r.outstandingAmount, statusBucket: r.statusBucket, reasonCodes: r.reasonCodes, economicDecision: r.economicDecision })),
    newNotPriorRows: diffSet(newEl, priorEl).length,
  };
  // per-corp before/after table (legacy → new) — fingerprints only
  const corpRows = (o) => { const m = new Map(); for (const r of o.gateAll.rows) { const a = m.get(r.corpFp) ?? []; a.push(r); m.set(r.corpFp, a); } return m; };
  const corpNew = corpRows(outNew); const corpLeg = corpRows(outLegacy); const corpPrior = corpRows(outPrior);
  const lsBy = (o) => new Map(o.ledgerSummary.map((x) => [x.corpFp, x]));
  const lsNew = lsBy(outNew); const lsLeg = lsBy(outLegacy); const lsPrior = lsBy(outPrior);
  const perCorp = [];
  for (const cfp of [...new Set(outNew.gateAll.rows.map((r) => r.corpFp))].sort()) {
    const a = lsLeg.get(cfp); const b = lsNew.get(cfp); const p = lsPrior.get(cfp);
    const legacyBal = a?.present ? BigInt(a.balance ?? 0) : 0n; const newBal = b?.present ? BigInt(b.balance ?? 0) : 0n; const priorBal = p?.present ? BigInt(p.balance ?? 0) : 0n;
    const legacyElFps = (corpLeg.get(cfp) ?? []).filter((r) => r.eligible).map((r) => r.memberFpOrKey ?? r.keyFp).sort();
    const newElKeys = (corpNew.get(cfp) ?? []).filter((r) => r.eligible).map((r) => r.keyFp).sort();
    const legacyElKeys = (corpLeg.get(cfp) ?? []).filter((r) => r.eligible).map((r) => r.keyFp).sort();
    const priorElKeys = (corpPrior.get(cfp) ?? []).filter((r) => r.eligible).map((r) => r.keyFp).sort();
    perCorp.push({ corpFp: cfp, legacyConfirmedBalance: legacyBal.toString(), priorCandidateConfirmedBalance: priorBal.toString(), newConfirmedBalance: newBal.toString(), deltaLegacyToNew: (newBal - legacyBal).toString(), deltaPriorToNew: (newBal - priorBal).toString(), legacyBalanceStatus: a?.present ? a.balanceStatus : "absent", newBalanceStatus: b?.present ? b.balanceStatus : "absent", legacyHeldCount: a?.heldCount ?? 0, newHeldCount: b?.heldCount ?? 0, legacyEligibleKeys: legacyElKeys, newEligibleKeys: newElKeys, priorEligibleKeys: priorElKeys });
  }
  fd.perCorp = perCorp;
  fd.perCorpSha256 = sha(JSON.stringify(perCorp));
  fd.perCorpChangedOnly = perCorp.filter((c) => c.deltaLegacyToNew !== "0" || c.deltaPriorToNew !== "0");
  // 21-group preservation
  const dupGroups = [...corpNew.values()].flat().reduce((m, r) => { m.set(r.keyFp, m.get(r.keyFp) ?? []); return m; }, new Map());
  const grpKey = new Map(); for (const r of rows) { const k = `${r.corp_code}|${r.bond_kind}|${r.round_no}`; (grpKey.get(k) ?? grpKey.set(k, []).get(k)).push(r.id); }
  const dupGrpIds = [...grpKey.entries()].filter(([, v]) => v.length > 1);
  const dupMemberIds = dupGrpIds.flatMap(([, v]) => v);
  fd.groups = { duplicateGroups: dupGrpIds.length, members: dupMemberIds.length, allHeldInNew: dupMemberIds.every((id) => !newEl.has(id)), allHeldInPrior: dupMemberIds.every((id) => !priorEl.has(id)), heldOutstandingNew: sumOf(outNew.gateAll.rows.filter((r) => dupMemberIds.includes(r.id))).toString() };
  fd.gates = { eligibleSetDiffSha: sha(JSON.stringify({ legacyToNew: legacyToNewHeld.map((r) => fpMember(r.id)).sort(), priorToNew: priorToNewHeld.map((r) => fpMember(r.id)).sort(), newOnly: newNotLegacy.map((r) => fpMember(r.id)).sort() })) };
  fd.consumerErrors = { new: outNew.loadErrors.length, prior: outPrior.loadErrors.length, legacy: outLegacy.loadErrors.length };

  checks.finDiff_legacyToNew_26rows_1175255482019 = legacyToNewHeld.length === 26 && sumOf(legacyToNewHeld) === 1175255482019n;
  // The actual VM daily backup is from 03:20 KST — older than the 12:57 preserved-dump preflight snapshot the audit numbers come from.
  const auditLegacy = 45490325551694n; const auditNew = 44315070069675n;
  const legacyGap = auditLegacy - BigInt(fd.summaries.legacyOR.gateConfirmedOutstanding);
  const newGap = auditNew - BigInt(fd.summaries.newCandidate_A1.gateConfirmedOutstanding);
  fd.auditSnapshotReconciliation = { auditLegacyConfirmed: auditLegacy.toString(), backupLegacyConfirmed: fd.summaries.legacyOR.gateConfirmedOutstanding, legacyGap: legacyGap.toString(), auditNewConfirmed: auditNew.toString(), backupNewConfirmed: fd.summaries.newCandidate_A1.gateConfirmedOutstanding, newGap: newGap.toString(), sameGapBothRules: legacyGap === newGap, rowsGapLegacy: 1781 - fd.summaries.legacyOR.eligibleRows, rowsGapNew: 1755 - fd.summaries.newCandidate_A1.eligibleRows };
  checks.finDiff_legacyToNewDeltaExact = legacyGap === newGap; // same point-in-time gap cancels in the delta → delta equals the audit 1,175,255,482,019
  checks.finDiff_noNewEligibleCreated = newNotLegacy.length === 0;
  checks.finDiff_priorToNewNoChange = priorToNewHeld.length === 0 && diffSet(newEl, priorEl).length === 0;
  checks.finDiff_perCorp842 = perCorp.length === 842;
  checks.finDiff_duplicateGroupsPreserved = fd.groups.duplicateGroups === 21 && fd.groups.members === 42 && fd.groups.allHeldInNew && fd.groups.heldOutstandingNew === "1532553602144";
  checks.finDiff_consumersNoLoadErrors = outNew.loadErrors.length === 0 && outPrior.loadErrors.length === 0 && outLegacy.loadErrors.length === 0;

  // ─────────────────────────────── FIN-RENDER ───────────────────────────────
  const fr = report.finRender;
  const changedCorps = [...new Set(legacyToNewHeld.map((r) => rows.find((x) => x.id === r.id).corp_code))];
  const changedCorpFps = changedCorps.map(fpCorp).sort();
  fr.changedCorps = { count: changedCorps.length, fps: changedCorpFps };
  // disclosures linked from the changed rows — used for the Telegram final render check
  const chosenDisclosureByCorp = new Map();
  for (const r of legacyToNewHeld) {
    const row = rows.find((x) => x.id === r.id);
    if (row.ew_disclosure_id !== null && row.ew_disclosure_id !== undefined && !chosenDisclosureByCorp.has(row.corp_code)) chosenDisclosureByCorp.set(row.corp_code, row.ew_disclosure_id);
  }
  const discIds = [...new Set(chosenDisclosureByCorp.values())];
  const discRows = discIds.length ? await all(`select id, receipt_no, report_date::text as report_date, title, category, corp_name, corp_code, stock_code, market_cap::text as market_cap, extracted, summary, impact_level, impact_reasons, dart_url from dart_disclosures where id = any($1::int[])`, [discIds]) : [];
  const heldAmountsByDisclosure = {}; const eligibleAmountsByDisclosure = {};
  for (const d of discRows) {
    const corp = d.corp_code;
    const g = outNew.gateAll.rows.filter((r) => rows.find((x) => x.id === r.id)?.corp_code === corp);
    heldAmountsByDisclosure[String(d.id)] = [...new Set(g.filter((r) => !r.eligible).map((r) => r.outstandingAmount).filter((v) => v !== null))].slice(0, 30);
    eligibleAmountsByDisclosure[String(d.id)] = [...new Set(g.filter((r) => r.eligible).map((r) => r.outstandingAmount).filter((v) => v !== null))].slice(0, 30);
  }
  const renderReq = { renderDisclosures: discRows.map((d) => {
    const ex = d.extracted && typeof d.extracted === "object" ? d.extracted : {};
    const ob = Array.isArray(ex.outstandingBonds) ? ex.outstandingBonds : [];
    const checkAmounts = ob.map((b) => b && typeof b === "object" ? b.balance : null).filter((v) => typeof v === "number" && Number.isFinite(v) && v > 0).slice(0, 10);
    return { ...d, checkAmounts };
  }), renderHeldAmountsById: heldAmountsByDisclosure, renderEligibleAmountsById: eligibleAmountsByDisclosure };
  const outRender = runConsumer(CAND_NEW, renderReq);
  fr.renders = outRender.renders;
  fr.renderLoadErrors = outRender.loadErrors;

  // start the actual new-candidate API server against the restored+migrated copy
  const port = await freePort();
  const secret = randomBytes(24).toString("hex");
  const origin = `http://127.0.0.1:${port}`;
  server = spawn(NODE, ["--import", `file://${EGRESS_GUARD}`, `${CAND_NEW}/artifacts/api-server/dist/index.mjs`], {
    cwd: `${CAND_NEW}/artifacts/api-server`,
    env: { ...process.env, PORT: String(port), DART_BIND_HOST: "127.0.0.1", DATABASE_URL: dbUrl, NODE_ENV: "production", SESSION_SECRET: secret, DART_ADMIN_ORIGIN: origin, DART_ADMIN_COOKIE_SECURE: "false", DART_TELEGRAM_TRANSPORT: "disabled", DART_TELEGRAM_DELIVERY_POLICY: "suppress", TELEGRAM_CHUNK_RETRY: "off", LOG_LEVEL: "warn", D03_EGRESS_LOG: `/workspace/.tmp/d03pre/stage/logs/_egress_api_${Date.now()}.jsonl`, D03_REHEARSAL_ROLE: "pregate-api-server" },
    stdio: ["ignore", "pipe", "pipe"],
  });
  server.stdout.on("data", (d) => { serverLog += d.toString(); });
  server.stderr.on("data", (d) => { serverLog += d.toString(); });
  const health = await waitFor(async () => { const h = await httpJson(`${origin}/api/healthz`); return h.status === 200 ? h : null; }, 25000);
  if (!health) throw new Error(`candidate API server not healthy: ${serverLog.slice(-800)}`);
  fr.apiServer = { healthStatus: health.status, commit: health.json?.commit ?? null };
  const adminToken = randomBytes(24).toString("hex");
  await admin.query("DELETE FROM dart_admin_sessions WHERE token_hash = $1", [sha(adminToken)]);
  await admin.query("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, $2, now() + interval '8 hours')", [sha(adminToken), "pregate-verify-csrf"]);

  // all disclosures of the changed corps (to pick a public-feed-visible detail)
  const corpDiscRows = await all(`select id, corp_code from dart_disclosures where corp_code = any($1::text[]) order by report_date desc nulls last, id desc`, [changedCorps]);
  const discIdsByCorp = new Map();
  for (const d of corpDiscRows) { const a = discIdsByCorp.get(d.corp_code) ?? []; a.push(d.id); discIdsByCorp.set(d.corp_code, a); }

  const projBond = (b) => ({ bondKind: b.bondKind, roundNo: b.roundNo, roundInstance: b.roundInstance ?? 1, issueDate: b.issueDate ?? null, maturityDate: b.maturityDate ?? null, issuedAmount: b.issuedAmount ?? null, outstandingAmount: b.outstandingAmount ?? null, currentConversionPrice: b.currentConversionPrice ?? null, floorPrice: b.floorPrice ?? null, potentialShares: b.potentialShares ?? null, surfaceRate: b.surfaceRate ?? null, maturityRate: b.maturityRate ?? null, status: b.status ?? null, verificationStatus: b.verificationStatus ?? null, asOfDate: b.asOfDate ?? null, conversionPeriod: b.conversionPeriod ?? null, sourceReceiptNo: b.sourceReceiptNo ?? null, treasuryPosition: b.treasuryPosition ?? null, investors: b.investors ?? [] });
  const summarizeBonds = (json, corp) => {
    const bonds = Array.isArray(json.ledgerBonds) ? json.ledgerBonds : [];
    const keys = bonds.map((b) => fpTkey(corp, b.bondKind, b.roundNo, b.roundInstance ?? 1)).sort();
    const potSum = bonds.reduce((s, b) => s + (b.potentialShares === null || b.potentialShares === undefined ? 0n : BigInt(Math.trunc(Number(b.potentialShares)))), 0n);
    const outSum = bonds.reduce((s, b) => s + (b.outstandingAmount === null || b.outstandingAmount === undefined ? 0n : BigInt(Math.round(Number(b.outstandingAmount)))), 0n);
    return { keys, potSum, outSum, bonds };
  };

  const corpCompare = [];
  let apiFail = 0; const apiFailSamples = [];
  let publicCheckedCount = 0; let publicUnavailableCount = 0;
  for (const corp of changedCorps) {
    const cfp = fpCorp(corp);
    const candidates = [...new Set([chosenDisclosureByCorp.get(corp), ...(discIdsByCorp.get(corp) ?? [])])].filter((v) => v !== undefined && v !== null);
    let pubDetail = null; let pubId = null;
    for (const id of candidates.slice(0, 12)) {
      const p = await httpJson(`${origin}/api/public/disclosures/${id}`);
      if (p.status === 200 && p.json) { pubDetail = p; pubId = id; break; }
    }
    const adminId = pubId ?? candidates[0] ?? null;
    let admDetail = null;
    if (adminId !== null) admDetail = await httpJson(`${origin}/api/admin/reports/${adminId}`, { headers: { Cookie: `dart_admin_session=${adminToken}`, Origin: origin } });
    const gateRowsCorp = outNew.gateAll.rows.filter((r) => r.corpFp === cfp);
    const gateEligible = gateRowsCorp.filter((r) => r.eligible);
    const gateHeld = gateRowsCorp.filter((r) => !r.eligible);
    const gateKeys = gateEligible.map((r) => { const x = rows.find((y) => y.id === r.id); return fpTkey(corp, x.bond_kind, x.round_no, x.round_instance); }).sort();
    const gatePotSum = gateEligible.reduce((s, r) => { const x = rows.find((y) => y.id === r.id); return s + (x.potential_shares === null ? 0n : BigInt(x.potential_shares)); }, 0n);
    const gateOutSum = gateEligible.reduce((s, r) => s + (r.outstandingAmount === null ? 0n : BigInt(r.outstandingAmount)), 0n);
    const heldKeySet = new Set(gateHeld.map((r) => { const x = rows.find((y) => y.id === r.id); return fpTkey(corp, x.bond_kind, x.round_no, x.round_instance); }));

    const admOk = Boolean(admDetail && admDetail.status === 200 && admDetail.json);
    const pubOk = pubDetail !== null;
    if (pubOk) publicCheckedCount += 1; else publicUnavailableCount += 1;
    const admS = admOk ? summarizeBonds(admDetail.json, corp) : null;
    const pubS = pubOk ? summarizeBonds(pubDetail.json, corp) : null;
    const apiS = pubS ?? admS;
    const keysMatchGate = apiS ? JSON.stringify(apiS.keys) === JSON.stringify(gateKeys) : false;
    const noHeldKeyInBonds = apiS ? apiS.keys.every((k) => !heldKeySet.has(k)) : false;
    const potMatches = apiS ? apiS.potSum === gatePotSum : false;
    const outMatches = apiS ? apiS.outSum === gateOutSum : false;
    const heldCountField = pubOk ? pubDetail.json.ledgerBondsHeldCount : (admOk ? admDetail.json.ledgerBondsHeldCount : null);
    const heldCountMatches = heldCountField === gateHeld.length;
    const statusField = pubOk ? pubDetail.json : (admOk ? admDetail.json : null);
    const statusOk = gateHeld.length === 0 ? true : (statusField && statusField.ledgerBalanceConfirmed === false && statusField.ledgerBondsHeld === true);
    const bondsEqual = pubOk && admOk ? JSON.stringify((pubDetail.json.ledgerBonds ?? []).map(projBond)) === JSON.stringify((admDetail.json.ledgerBonds ?? []).map(projBond)) : null;
    const sharedFields = ["ledgerBondsHeld", "ledgerBondsHeldCount", "ledgerBondsUnknownBalanceCount", "ledgerBalanceStatus", "ledgerBalanceConfirmed"];
    const sharedEqual = pubOk && admOk ? sharedFields.every((k) => JSON.stringify(pubDetail.json[k] ?? null) === JSON.stringify(admDetail.json[k] ?? null)) : null;
    const dilKeys = ["newShares", "dilutionRate", "dilutionRatePostIssuance", "fundingAmount"];
    const dilEqual = pubOk && admOk ? dilKeys.every((k) => JSON.stringify(pubDetail.json.extracted?.[k] ?? null) === JSON.stringify(admDetail.json.extracted?.[k] ?? null)) : null;
    const ok = admOk && keysMatchGate && noHeldKeyInBonds && potMatches && outMatches && heldCountMatches && statusOk && (pubOk ? (bondsEqual === true && sharedEqual === true && dilEqual === true) : true);
    const rec = { corpFp: cfp, disclosureFp: adminId === null ? null : fpDisc(adminId), publicChecked: pubOk, adminChecked: admOk, publicAdminBondsEqual: bondsEqual, publicAdminSharedLedgerFieldsEqual: sharedEqual, dilutionFieldsEqual: dilEqual, bondsKeysMatchGate: keysMatchGate, noHeldKeyInBonds, heldCountMatchesGate: heldCountMatches, statusConfirmedOk: statusOk, potentialSharesSumMatchesGate: potMatches, outstandingSumMatchesGate: outMatches, bondCount: apiS ? apiS.keys.length : null, heldCount: heldCountField, ledgerBalanceStatus: statusField?.ledgerBalanceStatus ?? null, ledgerBalanceConfirmed: statusField?.ledgerBalanceConfirmed ?? null, fundingAmount: pubOk ? (pubDetail.json.fundingAmount ?? null) : null, dilutionRateDisplay: pubOk ? (pubDetail.json.dilutionRateDisplay ?? null) : null, potentialSharesSum: apiS ? apiS.potSum.toString() : null, outstandingSum: apiS ? apiS.outSum.toString() : null };
    corpCompare.push(rec);
    if (!ok) { apiFail += 1; apiFailSamples.push(rec); }
  }
  fr.corpCompare = corpCompare;
  fr.apiMismatch = { count: apiFail, publicCheckedCorps: publicCheckedCount, publicUnavailableCorps: publicUnavailableCount, samples: apiFailSamples.slice(0, 8) };

  // summary-level checks: ledger summary / overhang for changed corps
  let summaryFail = 0;
  for (const cfp of changedCorpFps) {
    const ls = lsNew.get(cfp); const ov = outNew.overhang.find((x) => x.corpFp === cfp); const gs = outNew.gateAll.rows.filter((r) => r.corpFp === cfp);
    const el = gs.filter((r) => r.eligible); const hd = gs.filter((r) => !r.eligible);
    const expBal = el.reduce((s, r) => s + (r.outstandingAmount === null ? 0n : BigInt(r.outstandingAmount)), 0n);
    const ok = ls && ov && BigInt(ls.balance ?? 0) === expBal && BigInt(ov.balance ?? 0) === expBal && (ls.heldCount ?? 0) === hd.length && (ov.heldCount ?? 0) === hd.length && (hd.length === 0 || (ls.balanceConfirmed === false && ov.balanceConfirmed === false)) && ls.balanceStatus === ov.balanceStatus;
    if (!ok) summaryFail += 1;
  }
  fr.summaryCrossCheckFail = summaryFail;

  checks.finRender_apiFieldMatchChangedCorps = apiFail === 0 && corpCompare.length === changedCorps.length && changedCorps.length > 0;
  checks.finRender_summaryCrossCheck = summaryFail === 0;
  checks.finRender_telegramRenderNoHeldAmountLeak = outRender.renders.length === discRows.length && outRender.renders.every((r) => r.heldAmountHitInBlockExclusiveCount === 0);
  // Explain any extracted.outstandingBonds amount appearing inside the ledger block: does it coincide with an eligible ledger row amount (same value) ?
  fr.extractedInBlockExplanation = outRender.renders.filter((r) => r.extractedAmountHitInBlockCount > 0).map((r) => {
    const d = discRows.find((x) => x.id === r.id);
    const ex = d?.extracted && typeof d.extracted === "object" ? d.extracted : {};
    const checkAmounts = (Array.isArray(ex.outstandingBonds) ? ex.outstandingBonds : []).map((b) => b && typeof b === "object" ? b.balance : null).filter((v) => typeof v === "number" && Number.isFinite(v) && v > 0).slice(0, 10);
    const elig = (eligibleAmountsByDisclosure[String(r.id)] ?? []).map(Number);
    const coincide = checkAmounts.filter((a) => elig.includes(Number(a))).length;
    return { renderId: r.id, extractedAmountsInBlockHit: r.extractedAmountHitInBlockCount, extractedOutstandingBondAmounts: checkAmounts.length, coincideWithEligibleLedgerAmount: coincide };
  });
  checks.finRender_telegramRenderState = outRender.renders.every((r) => r.attachUnavailable === false && (r.attachStateKind !== "filtered-empty" || r.containsUnavailableLine === true));
  checks.finRender_consumerNoLoadErrors = outRender.loadErrors.length === 0;
  report.finRender.renders = outRender.renders;
  report.serverLogLen = serverLog.length;

  await admin.end(); admin = null;
} catch (e) {
  report.error = String(e.stack ?? e).slice(0, 2500);
} finally {
  if (server) { try { server.kill("SIGTERM"); } catch { /* */ } await new Promise((r) => setTimeout(r, 800)); try { server.kill("SIGKILL"); } catch { /* */ } }
  for (const f of tmpFiles) { try { if (existsSync(f)) unlinkSync(f); } catch { /* */ } }
  if (admin) { try { await admin.end(); } catch { /* */ } }
  if (cluster) { try { const d = disposeEphemeralCluster(cluster); report.disposal = { disposed: d.disposed, reason: d.reason ?? null }; } catch (e) { report.disposal = { disposed: false, error: String(e.message).slice(0, 300) }; } }
}
report.allPassed = !report.error && Object.values(checks).every(Boolean);
writeFileSync(OUT, JSON.stringify(report, null, 1));
console.log(JSON.stringify({ allPassed: report.allPassed, checks, error: report.error ?? null, disposal: report.disposal ?? null, opg01: { restoreMs: report.opg01?.restore?.elapsedMs, tables: report.opg01?.schema?.publicTables, mismatches: report.opg01?.schema?.copyMismatches }, finDiff: report.finDiff?.summaries, legacyToNew: report.finDiff?.legacyToNew ? { rows: report.finDiff.legacyToNew.previouslyEligibleNowHeldRows, amount: report.finDiff.legacyToNew.previouslyEligibleNowHeldAmount } : null, finRender: { compare: report.finRender?.publicAdminCompare?.length, mismatch: report.finRender?.apiMismatch?.count, renders: report.finRender?.renders?.length } }, null, 1));
process.exit(report.allPassed ? 0 : 1);
