/**
 * D-03 EXT-FC-02-C (2027-01-02) — actual consumption verification through the candidate's OWN
 * SQL / JS / ledger / API paths (not a member-count proxy).
 *
 * Environment: a disposable PostgreSQL 18.7 cluster created with closeout-db-guard.mjs (identity sealed,
 * disposed on exit). Loaded read-only from the LOCAL preserved production dump copy
 * (/workspace/downloads/d03-prod-db-readonly-dump-20270101/, sha256 01268e67…). No external collection,
 * no production DB, no real Telegram sends (transport disabled + egress guard), no product repo writes.
 *
 * Output contains fingerprints only (no corp codes / receipt numbers / company names).
 */
import { spawn, spawnSync } from "node:child_process";
import { readFileSync, writeFileSync, mkdirSync, existsSync, unlinkSync } from "node:fs";
import { createHash, randomBytes } from "node:crypto";
import net from "node:net";
import path from "node:path";
import {
  createEphemeralCluster,
  disposeEphemeralCluster,
  manifestEnv,
  loadPg,
} from "./closeout-db-guard.mjs";

const OUT = process.argv[2] ?? "/workspace/.tmp/d03_fc02_stage/logs/fc02-actual-consumption.json";
const CAND = process.env.D03_CANDIDATE_DIR ?? "/workspace/.tmp/d03_fc02_work/dart";
const DUMP = "/workspace/downloads/d03-prod-db-readonly-dump-20270101/dart-prod-readonly-20270101.dump";
const MIGRATION = "/workspace/.tmp/d03_fc02_stage/migration/2027-01-01-d03-v856-track-c-idempotency.sql";
const EGRESS_GUARD = "/workspace/.tmp/d03_fc02_stage/scripts/closeout-egress-guard.mjs";
const CHILD = "/workspace/.tmp/d03_fc02_stage/scripts/fc02-candidate-consumer.mjs";
const PRIOR_A01 = "/workspace/downloads/d03-track-d-delta2-20270101/07-FC04-A01-ECONOMIC-IDENTITY.json";
const PRIOR_FC02 = "/workspace/downloads/d03-final-safety-closeout-20270101/06-FC02-ECONOMIC-IDENTITY-PRIORITY8.json";
const NODE = "/workspace/.node/bin/node";
const PG_LIB = "/workspace/.tmp/d03_closeout_pgsetup/sysroot/usr/lib/x86_64-linux-gnu:/usr/lib/x86_64-linux-gnu";
const PRIORITY = ["G05", "G06", "G08", "G09", "G13", "G14", "G15", "G21"];
const TODAY = "2027-01-01";

const sha = (v) => createHash("sha256").update(String(v)).digest("hex");
const fp = (v) => sha(v).slice(0, 16);
const fpCorp = (c) => fp(`corp:${c}`);
const fpTkey = (corp, kind, roundNo, instance) => fp(`tkey:${corp}|${kind}|${roundNo}|${instance}`);
const eok = (n) => Number(n) / 100_000_000;

const report = {
  schema: "d03-fc02-actual-consumption-verify-v1",
  executedAt: new Date().toISOString(),
  today: TODAY,
  scope: "EXT-FC-02-C — 8 priority groups + full candidate dataset measured through the candidate's actual SQL / JS gate / ledger loaders / ledger summary / overhang summary / public API / admin API / telegram attach paths",
  boundary: {
    productionDbTouched: false,
    externalCollection: false,
    realTelegramSends: 0,
    productRepoWrites: 0,
    outputAnonymized: "fingerprints only",
  },
  checks: {},
  metrics: {},
  details: {},
};
const checks = report.checks;
const metrics = report.metrics;
const details = report.details;

let cluster = null;
let server = null;
let serverLog = "";
let childOutFile = null;
const egressLog = `/workspace/.tmp/d03_fc02_stage/logs/fc02-egress-${Date.now()}.jsonl`;

function freePort() {
  return new Promise((resolve, reject) => {
    const srv = net.createServer();
    srv.on("error", reject);
    srv.listen(0, "127.0.0.1", () => { const { port } = srv.address(); srv.close(() => resolve(port)); });
  });
}
async function httpJson(url, opts = {}) {
  const res = await fetch(url, { ...opts, signal: AbortSignal.timeout(15000) });
  const text = await res.text();
  let json = null; try { json = JSON.parse(text); } catch { /* ignore */ }
  return { status: res.status, json, textLen: text.length };
}
async function waitFor(fn, timeoutMs, everyMs = 300) {
  const t0 = Date.now();
  while (Date.now() - t0 < timeoutMs) {
    try { const v = await fn(); if (v) return v; } catch { /* retry */ }
    await new Promise((r) => setTimeout(r, everyMs));
  }
  return null;
}

try {
  const gitShort = spawnSync("git", ["rev-parse", "--short=7", "HEAD"], { cwd: CAND, encoding: "utf8" }).stdout.trim();
  const gitTree = spawnSync("git", ["rev-parse", "HEAD^{tree}"], { cwd: CAND, encoding: "utf8" }).stdout.trim();
  report.candidate = { commitShort: gitShort, tree: gitTree };

  const pg = await loadPg();
  cluster = await createEphemeralCluster({ runId: "fc02consume", purpose: "fc02-actual-consumption" });
  const adminDbUrl = `postgresql://postgres:${encodeURIComponent(readFileSync(cluster.postgresPasswordFile, "utf8").trim())}@127.0.0.1:${cluster.port}/dart_closeout_${cluster.runId}`;
  const dbUrl = manifestEnv(cluster).DATABASE_URL;
  report.cluster = { runId: cluster.runId, port: cluster.port, clusterUuid: cluster.clusterUuid, clusterSystemId: cluster.clusterSystemId, identitySha256: cluster.identitySha256, pgVersion: cluster.pgVersion };

  // ── restore schema + full data from the local preserved production dump copy (read-only copy) ──
  const pgEnv = { ...process.env, LD_LIBRARY_PATH: PG_LIB };
  let r = spawnSync("/usr/lib/postgresql/18/bin/pg_restore", ["--schema-only", "--no-owner", "--no-privileges", "-d", adminDbUrl, DUMP], { encoding: "utf8", env: pgEnv, timeout: 240_000 });
  if (r.status !== 0) throw new Error(`schema restore failed: ${r.stderr.slice(-400)}`);
  const tData = Date.now();
  r = spawnSync("/usr/lib/postgresql/18/bin/pg_restore", ["--data-only", "--no-owner", "--no-privileges", "-d", adminDbUrl, DUMP], { encoding: "utf8", env: pgEnv, timeout: 280_000, maxBuffer: 64 * 1024 * 1024 });
  if (r.status !== 0) throw new Error(`data restore failed: ${r.stderr.slice(-400)}`);
  report.details.restore = { dataRestoreMs: Date.now() - tData };
  // Track C migration on the ephemeral copy so the candidate build can run against it
  r = spawnSync("psql", ["-X", "-q", "-v", "ON_ERROR_STOP=1", "-h", cluster.runDir, "-p", String(cluster.port), "-U", "postgres", "-d", `dart_closeout_${cluster.runId}`, "-f", MIGRATION], { encoding: "utf8", env: pgEnv, timeout: 120_000 });
  if (r.status !== 0) throw new Error(`migration failed: ${r.stderr.slice(-400)}`);

  const admin = new pg.Client({ connectionString: adminDbUrl });
  await admin.connect();
  // hand schema objects to the run role so the app connects as the guarded run role
  await admin.query(`DO $$ DECLARE r record; BEGIN
    FOR r IN SELECT tablename FROM pg_tables WHERE schemaname='public' LOOP EXECUTE format('ALTER TABLE public.%I OWNER TO ${cluster.role}', r.tablename); END LOOP;
    FOR r IN SELECT sequencename FROM pg_sequences WHERE schemaname='public' LOOP EXECUTE format('ALTER SEQUENCE public.%I OWNER TO ${cluster.role}', r.sequencename); END LOOP;
    FOR r IN SELECT viewname FROM pg_views WHERE schemaname='public' LOOP EXECUTE format('ALTER VIEW public.%I OWNER TO ${cluster.role}', r.viewname); END LOOP;
    FOR r IN SELECT p.oid::regprocedure::text AS sig, p.prokind FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='public' LOOP
      IF r.prokind='f' THEN EXECUTE format('ALTER FUNCTION %s OWNER TO ${cluster.role}', r.sig);
      ELSIF r.prokind='p' THEN EXECUTE format('ALTER PROCEDURE %s OWNER TO ${cluster.role}', r.sig); END IF;
    END LOOP;
  END $$;`);
  await admin.query(`GRANT USAGE, CREATE ON SCHEMA public TO ${cluster.role}`);
  await admin.query(`GRANT ALL PRIVILEGES ON DATABASE dart_closeout_${cluster.runId} TO ${cluster.role}`);

  // ── candidate rows (same population as the product loaders: active, positive-or-null outstanding, CB/BW/EB/RCPS, not matured) ──
  const rowQuery = `
    select t.id, t.corp_code, t.bond_kind, t.round_no, t.round_instance,
           to_char(t.issue_date,'YYYY-MM-DD') as issue_date, t.issued_amount::text as issued_amount,
           t.outstanding_amount::text as outstanding_amount, t.potential_shares::text as potential_shares,
           t.verification_status, t.status, t.source_receipt_no,
           d.id as ew_disclosure_id, d.receipt_no as ew_receipt_no, d.title as ew_title,
           d.is_chain_latest as ew_is_chain_latest, d.chain_root_id as ew_chain_root_id,
           d.confirmed_original_disclosure_id as ew_confirmed_original_id
      from company_bond_tranches t
      left join dart_disclosures d on d.receipt_no = t.source_receipt_no
     where coalesce(t.status,'active') not in ('matured','redeemed','withdrawn')
       and (t.outstanding_amount is null or t.outstanding_amount > 0)
       and t.bond_kind in ('CB','BW','EB','RCPS')
       and (t.maturity_date is null or t.maturity_date >= date '${TODAY}')
     order by t.corp_code, t.bond_kind, t.round_no, t.id`;
  const rows = (await admin.query(rowQuery)).rows;
  const memberFp = (r) => fp(`tranche:${r.id}`);
  // deterministic duplicate group ids (same order as prior a01 / fc02 analysis)
  const groupMap = new Map();
  for (const r of rows) {
    const k = `${r.corp_code}|${r.bond_kind}|${r.round_no}`;
    (groupMap.get(k) ?? groupMap.set(k, []).get(k)).push(r);
  }
  const dupGroups = [...groupMap.entries()].filter(([, m]) => m.length > 1);
  const groupIdByMember = new Map();
  dupGroups.forEach(([, members], idx) => {
    const gid = `G${String(idx + 1).padStart(2, "0")}`;
    for (const m of members) groupIdByMember.set(m.id, gid);
  });

  // ── identity match with prior 8-group fingerprints (EI-01) ──
  const priorFc02 = JSON.parse(readFileSync(PRIOR_FC02, "utf8"));
  const rowsByMemberFp = new Map(rows.map((r) => [memberFp(r), r]));
  const priorityMatches = [];
  for (const g of priorFc02.groups) {
    const current = g.memberFingerprints.map((f) => rowsByMemberFp.get(f) ?? null);
    priorityMatches.push({ group: g.group, priorMemberFps: g.memberFingerprints, matched: current.every(Boolean), matchedCount: current.filter(Boolean).length });
  }
  checks.EI01_priority8FingerprintsMatchPrior = priorityMatches.every((m) => m.matched);
  report.details.priorityIdentityMatch = priorityMatches;

  // ── 1) run the candidate consumer child (JS gate + actual loaders + ledger summary + overhang + telegram attach) ──
  const allCorps = [...new Set(rows.map((r) => r.corp_code))];
  const priorityRows = rows.filter((r) => PRIORITY.includes(groupIdByMember.get(r.id)));
  const priorityCorps = [...new Set(priorityRows.map((r) => r.corp_code))];
  childOutFile = `/workspace/.tmp/d03_fc02_stage/logs/_fc02_child_${Date.now()}.json`;
  const childReq = JSON.stringify({ today: TODAY, corps: allCorps, priorityCorps, rows });
  const tChild = Date.now();
  const child = spawnSync(NODE, ["--import", `file://${EGRESS_GUARD}`, CHILD, childOutFile], {
    input: childReq, encoding: "utf8", timeout: 280_000, maxBuffer: 16 * 1024 * 1024,
    env: {
      ...process.env, DATABASE_URL: dbUrl, NODE_ENV: "production", LOG_LEVEL: "silent",
      DART_TELEGRAM_TRANSPORT: "disabled", DART_TELEGRAM_DELIVERY_POLICY: "suppress", TELEGRAM_CHUNK_RETRY: "off",
      D03_CANDIDATE_DIR: CAND, D03_EGRESS_LOG: egressLog, D03_REHEARSAL_ROLE: "fc02-consumer",
    },
  });
  if (child.status !== 0) throw new Error(`candidate consumer failed rc=${child.status}: ${(child.stderr ?? "").slice(-800)}`);
  const consumed = JSON.parse(readFileSync(childOutFile, "utf8"));
  report.details.consumerRunMs = Date.now() - tChild;
  if (consumed.fatal) throw new Error(`candidate consumer fatal: ${consumed.fatal}`);
  details.consumerStats = { mainLoaderCorps: consumed.mainLoader.length, ledgerSummaryCorps: consumed.ledgerSummary.length, attachCorps: consumed.attach.length, overhangCorps: consumed.overhang.length, loadErrors: consumed.loadErrors.length };
  checks.consumerNoLoadErrors = consumed.loadErrors.length === 0;

  const gateRows = consumed.gateAll.rows;
  const gateById = new Map(gateRows.map((g) => [g.id, g]));
  const gateByKeyFp = new Map(gateRows.map((g) => [g.keyFp, g]));
  const loaderByCorpFp = new Map(consumed.mainLoader.map((m) => [m.corpFp, m]));
  const ledgerByCorpFp = new Map(consumed.ledgerSummary.map((m) => [m.corpFp, m]));
  const overhangByCorpFp = new Map(consumed.overhang.map((o) => [o.corpFp, o]));
  const attachByCorpFp = new Map(consumed.attach.map((a) => [a.corpFp, a]));

  // ── 2) loaders vs JS gate equivalence per corp ──
  let loaderMismatch = 0; let loaderMismatchSample = [];
  let ledgerMismatch = 0; let ledgerMismatchSample = [];
  let overhangMismatch = 0; let overhangMismatchSample = [];
  const gateEligibleByCorp = new Map();
  for (const g of gateRows) {
    if (!g.eligible) continue;
    (gateEligibleByCorp.get(g.corpFp) ?? gateEligibleByCorp.set(g.corpFp, []).get(g.corpFp)).push(g);
  }
  const gateHeldByCorp = new Map();
  for (const g of gateRows) {
    if (g.eligible) continue;
    gateHeldByCorp.set(g.corpFp, (gateHeldByCorp.get(g.corpFp) ?? 0) + 1);
  }
  const expectedStatus = (eligibleCount, unknownCount, heldCount) => {
    const unknown = Math.min(eligibleCount, unknownCount);
    const known = eligibleCount - unknown;
    if (heldCount === 0 && unknown === 0) return { status: "complete", confirmed: true };
    if (eligibleCount === 0) return { status: "held", confirmed: false };
    if (known === 0) return { status: "unconfirmed", confirmed: false };
    return { status: "partial", confirmed: false };
  };
  const sumPositive = (list) => list.reduce((s, x) => s + (x.outstandingAmount === null ? 0n : BigInt(x.outstandingAmount)), 0n);

  for (const corp of allCorps) {
    const cfp = fpCorp(corp);
    const expEligible = (gateEligibleByCorp.get(cfp) ?? []).slice().sort((a, b) => a.keyFp.localeCompare(b.keyFp));
    const expHeld = gateHeldByCorp.get(cfp) ?? 0;
    const expUnknown = expEligible.filter((e) => e.outstandingAmount === null).length;
    // main loader (public/admin detail + telegram attach)
    const ml = loaderByCorpFp.get(cfp);
    const mlEligible = (ml?.eligible ?? []).slice().sort((a, b) => a.keyFp.localeCompare(b.keyFp));
    const sameKeys = ml && mlEligible.length === expEligible.length && mlEligible.every((e, i) => e.keyFp === expEligible[i].keyFp && String(e.outstandingAmount) === String(expEligible[i].outstandingAmount));
    const expectedStateKind = expEligible.length > 0 ? "rows" : ((expEligible.length + expHeld) > 0 ? "filtered-empty" : "empty");
    if (!ml || !sameKeys || ml.heldCount !== expHeld || ml.unknownCount !== expUnknown || ml.stateKind !== expectedStateKind) {
      loaderMismatch += 1;
      if (loaderMismatchSample.length < 5) loaderMismatchSample.push({ corpFp: cfp, sameKeys, mlHeld: ml?.heldCount, expHeld, mlUnknown: ml?.unknownCount, expUnknown, mlState: ml?.stateKind, expectedStateKind });
    }
    // ledger summary (admin company summary)
    const ls = ledgerByCorpFp.get(cfp);
    const expSum = expEligible.filter((e) => e.outstandingAmount !== null && BigInt(e.outstandingAmount) > 0n).reduce((s, e) => s + BigInt(e.outstandingAmount), 0n);
    const expPosCount = expEligible.filter((e) => e.outstandingAmount !== null && BigInt(e.outstandingAmount) > 0n).length;
    const expStatus = expectedStatus(expEligible.length, expUnknown, expHeld);
    if (expEligible.length === 0 && expHeld === 0) {
      // loader summary returns null when nothing live
      if (ls?.present !== false) { ledgerMismatch += 1; if (ledgerMismatchSample.length < 5) ledgerMismatchSample.push({ corpFp: cfp, reason: "expected null summary" }); }
    } else if (!ls || !ls.present || BigInt(ls.balance ?? 0) !== expSum || ls.bondCount !== expEligible.length || ls.heldCount !== expHeld || ls.unknownCount !== expUnknown || ls.balanceStatus !== expStatus.status || ls.balanceConfirmed !== expStatus.confirmed) {
      ledgerMismatch += 1;
      if (ledgerMismatchSample.length < 5) ledgerMismatchSample.push({ corpFp: cfp, lsBalance: ls?.balance, expSum: expSum.toString(), lsBondCount: ls?.bondCount, expEligible: expEligible.length, lsHeld: ls?.heldCount, expHeld, lsStatus: ls?.balanceStatus, expStatus: expStatus.status, expPositiveCount: expPosCount });
    }
    // overhang summary (all corps)
    const ov = overhangByCorpFp.get(cfp);
    if (expEligible.length > 0 || expHeld > 0) {
      if (!ov || BigInt(ov.balance) !== expSum || ov.tranches !== expPosCount || ov.eligibleCount !== expEligible.length || ov.unknownCount !== expUnknown || ov.heldCount !== expHeld || ov.balanceStatus !== expStatus.status || ov.balanceConfirmed !== expStatus.confirmed) {
        overhangMismatch += 1;
        if (overhangMismatchSample.length < 5) overhangMismatchSample.push({ corpFp: cfp, ovBalance: ov?.balance, expSum: expSum.toString(), ovTranches: ov?.tranches, expPosCount, ovEligible: ov?.eligibleCount, expEligible: expEligible.length, ovHeld: ov?.heldCount, expHeld, ovStatus: ov?.balanceStatus, expStatus: expStatus.status });
      }
    }
  }
  checks.SQL_JS_mainLoaderMismatch0 = loaderMismatch === 0;
  checks.SQL_JS_adminLedgerSummaryMismatch0 = ledgerMismatch === 0;
  checks.SQL_JS_overhangSummaryMismatch0 = overhangMismatch === 0;
  details.mismatches = { loaderMismatch, loaderMismatchSample, ledgerMismatch, ledgerMismatchSample, overhangMismatch, overhangMismatchSample };
  if (loaderMismatch > 0 || ledgerMismatch > 0 || overhangMismatch > 0) {
    const badCorps = new Set([...loaderMismatchSample, ...ledgerMismatchSample, ...overhangMismatchSample].map((s) => s.corpFp));
    details.debugMismatchRows = gateRows.filter((g) => badCorps.has(g.corpFp));
    details.debugMismatchLoaders = consumed.mainLoader.filter((m) => badCorps.has(m.corpFp));
  }

  // ── 3) SQL-side decision equivalence (independent SQL expression of the classifier) ──
  const sqlDecision = (await admin.query(`
    with base as (
      ${rowQuery.replace(/order by t\.corp_code, t\.bond_kind, t\.round_no, t\.id\s*$/, "")}
    ), ev as (
      select b.id, b.corp_code || '|' || upper(b.bond_kind) || '|' || b.round_no as base_key,
             coalesce(b.round_instance, 1) as inst,
             nullif(btrim(coalesce(b.source_receipt_no,'')),'') as receipt,
             b.issue_date, b.issued_amount,
             case when b.ew_disclosure_id is null or b.ew_title is null or btrim(b.ew_title) = '' then false else true end as disclosure_found,
             case
               when b.ew_disclosure_id is null or b.ew_title is null then 'missing'
               when b.ew_title ~ '전환가액\\s*의?\\s*조정|행사가액\\s*의?\\s*조정|조정가액|리픽싱' then 'conversion_price_adjustment'
               when b.ew_title ~ '증권발행결과|증권발행실적|발행결과|발행\\s*결과' then 'issuance_result'
               when b.ew_title ~ '발행결정' then 'issuance_decision'
               when b.ew_title ~ '증권신고서' then 'registration_statement'
               when b.ew_title ~ '전환청구|신주인수권\\s*행사|만기전\\s*취득|사채\\s*매도|소각|상환' then 'exercise_or_cancellation'
               when b.ew_title ~ '\\[(기재정정|첨부정정)\\]|기재정정|첨부정정' then 'correction_only'
               else 'other' end as role,
             (b.ew_title ~ '\\[(기재정정|첨부정정)\\]|기재정정|첨부정정') as correction_marked,
             coalesce(b.ew_is_chain_latest, false) as chain_latest,
             case when b.ew_disclosure_id is null then null
                  when b.ew_chain_root_id is not null then 'root:' || b.ew_chain_root_id
                  else 'doc:' || b.ew_disclosure_id end as chain_key,
             case when b.ew_confirmed_original_id is not null then 'doc:' || b.ew_confirmed_original_id else null end as correction_of_key
        from base b
    ), g as (
      select ev.*, ic.inst_count
        from ev join (select base_key, count(distinct inst) as inst_count from ev group by base_key) ic on ic.base_key = ev.base_key
    ), pairs as (
      select a.base_key,
        bool_and(
          a.receipt is not null and b.receipt is not null and a.receipt <> b.receipt
          and a.issue_date is not null and b.issue_date is not null and a.issue_date <> b.issue_date
          and a.disclosure_found and b.disclosure_found
          and a.role = 'issuance_decision' and b.role = 'issuance_decision'
          and not a.correction_marked and not b.correction_marked
          and a.correction_of_key is null and b.correction_of_key is null
          and a.chain_latest and b.chain_latest
          and a.chain_key is not null and b.chain_key is not null and a.chain_key <> b.chain_key
          and a.issued_amount is not null and b.issued_amount is not null
        ) as distinct_all,
        bool_or(
          (a.receipt is not null and a.receipt = b.receipt)
          or (a.chain_key is not null and a.chain_key = b.chain_key)
          or (a.correction_of_key is not null and a.correction_of_key = b.chain_key)
          or (b.correction_of_key is not null and b.correction_of_key = a.chain_key)
        ) as any_same
        from g a join g b on a.base_key = b.base_key and a.inst < b.inst
       where a.inst_count > 1
       group by a.base_key
    )
    select g.id,
           case when g.inst_count <= 1 then 'SINGLE_INSTANCE'
                when coalesce(p.distinct_all, false) then 'DISTINCT_OBLIGATION'
                when coalesce(p.any_same, false) then 'SAME_OBLIGATION'
                else 'UNRESOLVED' end as sql_decision
      from g left join pairs p on p.base_key = g.base_key
  `)).rows;
  let sqlJsDecisionMismatch = 0; const sqlJsSamples = [];
  for (const s of sqlDecision) {
    const js = gateById.get(Number(s.id));
    if (!js || js.economicDecision !== s.sql_decision) { sqlJsDecisionMismatch += 1; if (sqlJsSamples.length < 5) sqlJsSamples.push({ memberFp: memberFp({ id: s.id }), sql: s.sql_decision, js: js?.economicDecision }); }
  }
  checks.SQL_JS_decisionMismatch0 = sqlJsDecisionMismatch === 0 && sqlDecision.length === rows.length;
  details.sqlJsDecision = { comparedRows: sqlDecision.length, mismatch: sqlJsDecisionMismatch, samples: sqlJsSamples };

  // ── 4) priority 8 groups through JS gate / loader / ledger / overhang / API ──
  const groupResults = [];
  for (const gid of PRIORITY) {
    const members = rows.filter((r) => groupIdByMember.get(r.id) === gid);
    const memberFps = members.map(memberFp).sort();
    const gateMembers = members.map((m) => gateById.get(m.id));
    const eligibleOutstanding = gateMembers.filter((g) => g.eligible).reduce((s, g) => s + (g.outstandingAmount === null ? 0n : BigInt(g.outstandingAmount)), 0n);
    const heldOutstanding = gateMembers.filter((g) => !g.eligible).reduce((s, g) => s + (g.outstandingAmount === null ? 0n : BigInt(g.outstandingAmount)), 0n);
    // prior excluded (ranking: verified > partial, instance asc, issue_date desc, id desc)
    const rankOf = (s) => (s === "verified" || s === "accepted_manual" ? 2 : s === "partial" ? 1 : 0);
    const ranked = [...members].sort((l, rr) => {
      const a = rankOf(rr.verification_status) - rankOf(l.verification_status); if (a) return a;
      const b = Number(rr.round_instance ?? 1) - Number(l.round_instance ?? 1); if (b) return b;
      const c = String(rr.issue_date ?? "").localeCompare(String(l.issue_date ?? "")); if (c) return c;
      return Number(rr.id) - Number(l.id);
    });
    const priorExcludedBalance = ranked.slice(1).reduce((s, m) => s + BigInt(m.outstanding_amount ?? "0"), 0n);
    const corp = members[0].corp_code;
    const cfp = fpCorp(corp);
    const ml = loaderByCorpFp.get(cfp);
    const ls = ledgerByCorpFp.get(cfp);
    const ov = overhangByCorpFp.get(cfp);
    const groupKeys = new Set(members.map((m) => fpTkey(m.corp_code, m.bond_kind, m.round_no, m.round_instance ?? 1)));
    const loaderConsumedGroup = (ml?.eligible ?? []).filter((e) => groupKeys.has(e.keyFp));
    const loaderConsumedSum = loaderConsumedGroup.reduce((s, e) => s + (e.outstandingAmount === null ? 0n : BigInt(e.outstandingAmount)), 0n);
    const buckets = [...new Set(gateMembers.map((g) => g.statusBucket))];
    const decisions = [...new Set(gateMembers.map((g) => g.economicDecision))];
    groupResults.push({
      group: gid,
      memberFingerprints: memberFps,
      memberCount: members.length,
      priorExcludedBalance: priorExcludedBalance.toString(),
      positiveBalanceSum: (eligibleOutstanding + heldOutstanding).toString(),
      gateEligibleCount: gateMembers.filter((g) => g.eligible).length,
      gateHeldCount: gateMembers.filter((g) => !g.eligible).length,
      gateBuckets: buckets,
      economicDecisions: decisions,
      confirmedOutstanding: eligibleOutstanding.toString(),
      heldOutstanding: heldOutstanding.toString(),
      mainLoaderConsumedGroupSum: loaderConsumedSum.toString(),
      apiDisclosureIdFingerprint: null,
    });
  }
  const priorExcludedSum = groupResults.reduce((s, g) => s + BigInt(g.priorExcludedBalance), 0n);
  const heldSum8 = groupResults.reduce((s, g) => s + BigInt(g.heldOutstanding), 0n);
  const confirmedSum8 = groupResults.reduce((s, g) => s + BigInt(g.confirmedOutstanding), 0n);
  const positiveSum8 = groupResults.reduce((s, g) => s + BigInt(g.positiveBalanceSum), 0n);
  metrics.priority8 = {
    groups: 8,
    priorExcludedBalanceSum: priorExcludedSum.toString(),
    priorExcludedBalanceSumEok: eok(priorExcludedSum),
    positiveBalanceSum: positiveSum8.toString(),
    positiveBalanceSumEok: eok(positiveSum8),
    confirmedOutstandingSum: confirmedSum8.toString(),
    confirmedOutstandingSumEok: eok(confirmedSum8),
    heldOutstandingSum: heldSum8.toString(),
    heldOutstandingSumEok: eok(heldSum8),
  };
  checks.priority8_priorExcludedMatches9301eok = priorExcludedSum === 93010000000n;
  checks.priority8_positiveSumMatches1661_64eok = positiveSum8 === 166164000000n;
  checks.priority8_gateConfirmedZero = confirmedSum8 === 0n;
  checks.priority8_gateHeldEqualsFullPositiveSum = heldSum8 === positiveSum8;
  checks.priority8_allHeldEconomicIdentityBucket = groupResults.every((g) => (g.gateBuckets ?? []).every((b) => b === "HOLD_ECONOMIC_IDENTITY"));
  checks.priority8_mainLoaderConsumedZero = groupResults.every((g) => BigInt(g.mainLoaderConsumedGroupSum) === 0n);
  report.groups = groupResults;

  // ── 5) actual public + admin API detail consumption (HTTP) for the 8 priority groups ──
  const port = await freePort();
  const secret = randomBytes(24).toString("hex");
  const origin = `http://127.0.0.1:${port}`;
  server = spawn(NODE, ["--import", `file://${EGRESS_GUARD}`, `${CAND}/artifacts/api-server/dist/index.mjs`], {
    cwd: `${CAND}/artifacts/api-server`,
    env: {
      ...process.env, PORT: String(port), DART_BIND_HOST: "127.0.0.1", DATABASE_URL: dbUrl, NODE_ENV: "production",
      SESSION_SECRET: secret, DART_ADMIN_ORIGIN: origin, DART_ADMIN_COOKIE_SECURE: "false",
      DART_TELEGRAM_TRANSPORT: "disabled", DART_TELEGRAM_DELIVERY_POLICY: "suppress", TELEGRAM_CHUNK_RETRY: "off",
      LOG_LEVEL: "warn", D03_EGRESS_LOG: egressLog, D03_REHEARSAL_ROLE: "fc02-api-server",
    },
    stdio: ["ignore", "pipe", "pipe"],
  });
  server.stdout.on("data", (d) => { serverLog += d.toString(); });
  server.stderr.on("data", (d) => { serverLog += d.toString(); });
  const health = await waitFor(async () => {
    const h = await httpJson(`${origin}/api/healthz`);
    return h.status === 200 ? h : null;
  }, 25000);
  if (!health) throw new Error(`candidate API server did not become healthy: ${serverLog.slice(-1200)}`);
  checks.apiServerHealthy = health.status === 200 && health.json?.commit === gitShort;
  details.apiServer = { healthStatus: health.status, commit: health.json?.commit ?? null };

  // admin session fixture in the ephemeral copy (read-only verification of admin detail response)
  const adminToken = randomBytes(24).toString("hex");
  const adminTokenHash = sha(adminToken);
  await admin.query("DELETE FROM dart_admin_sessions WHERE token_hash = $1", [adminTokenHash]);
  await admin.query("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, $2, now() + interval '8 hours')", [adminTokenHash, "fc02-verify-csrf-digest"]);

  const apiResults = [];
  let apiMismatch = 0; const apiSamples = [];
  for (const g of groupResults) {
    const members = rows.filter((r) => groupIdByMember.get(r.id) === g.group);
    const corp = members[0].corp_code;
    const cfp = fpCorp(corp);
    const disclosureId = (members.find((m) => m.ew_disclosure_id !== null && m.ew_disclosure_id !== undefined) ?? {}).ew_disclosure_id ?? null;
    if (disclosureId === null) { apiMismatch += 1; apiSamples.push({ group: g.group, reason: "no linked disclosure id" }); continue; }
    const pub = await httpJson(`${origin}/api/public/disclosures/${disclosureId}`);
    const adm = await httpJson(`${origin}/api/admin/reports/${disclosureId}`, {
      headers: { Cookie: `dart_admin_session=${adminToken}`, Origin: origin },
    });
    if (pub.status !== 200 || adm.status !== 200 || !pub.json || !adm.json) {
      apiMismatch += 1; apiSamples.push({ group: g.group, pubStatus: pub.status, admStatus: adm.status, adminError: adm.json?.error ?? null });
      continue;
    }
    const groupKeySet = new Set(members.map((m) => `${m.bond_kind}|${m.round_no}|${m.round_instance ?? 1}`));
    const summarize = (body) => {
      const bonds = Array.isArray(body.ledgerBonds) ? body.ledgerBonds : [];
      const groupBonds = bonds.filter((b) => groupKeySet.has(`${b.bondKind}|${b.roundNo}|${b.roundInstance ?? 1}`));
      return {
        totalBonds: bonds.length,
        groupBondCount: groupBonds.length,
        groupBondSum: groupBonds.reduce((s, b) => s + (b.outstandingAmount === null || b.outstandingAmount === undefined ? 0n : BigInt(Math.round(Number(b.outstandingAmount)))), 0n).toString(),
        bondKeySig: bonds.map((b) => `${b.bondKind}|${b.roundNo}|${b.roundInstance ?? 1}`).sort().join(","),
        ledgerBondsHeld: body.ledgerBondsHeld,
        ledgerBondsHeldCount: body.ledgerBondsHeldCount,
        ledgerBondsUnknownBalanceCount: body.ledgerBondsUnknownBalanceCount,
        ledgerBalanceStatus: body.ledgerBalanceStatus,
        ledgerBalanceConfirmed: body.ledgerBalanceConfirmed,
      };
    };
    const pubS = summarize(pub.json);
    const admS = summarize(adm.json);
    const ml = loaderByCorpFp.get(cfp);
    const parity = pubS.bondKeySig === admS.bondKeySig && pubS.ledgerBondsHeld === admS.ledgerBondsHeld && pubS.ledgerBondsHeldCount === admS.ledgerBondsHeldCount
      && pubS.ledgerBondsUnknownBalanceCount === admS.ledgerBondsUnknownBalanceCount && pubS.ledgerBalanceStatus === admS.ledgerBalanceStatus && pubS.ledgerBalanceConfirmed === admS.ledgerBalanceConfirmed;
    const matchesGate = ml && pubS.totalBonds === ml.eligible.length && pubS.ledgerBondsHeldCount === ml.heldCount && pubS.ledgerBondsUnknownBalanceCount === ml.unknownCount;
    const groupNotConfirmed = pubS.groupBondCount === 0 && admS.groupBondCount === 0 && (pubS.ledgerBalanceConfirmed === false);
    if (!parity || !matchesGate || !groupNotConfirmed) {
      apiMismatch += 1;
      if (apiSamples.length < 8) apiSamples.push({ group: g.group, parity, matchesGate, groupNotConfirmed, pub: pubS, adm: admS });
    }
    g.api = {
      disclosureIdFingerprint: fp(`disclosure:${disclosureId}`),
      public: { ...pubS, bondKeySig: undefined },
      admin: { ...admS, bondKeySig: undefined },
      publicAdminParity: parity,
      matchesGate,
      groupConfirmedConsumption: "0",
    };
    apiResults.push({ group: g.group, parity, matchesGate, groupNotConfirmed, status: pubS.ledgerBalanceStatus, confirmed: pubS.ledgerBalanceConfirmed, held: pubS.ledgerBondsHeldCount });
  }
  checks.API_publicAdminDetailParityAndNoGroupConfirmed = apiMismatch === 0;
  details.apiMismatch = { count: apiMismatch, samples: apiSamples };

  // ── 6) telegram attach path for priority corps (actual candidate attach) ──
  let attachMismatch = 0; const attachSamples = [];
  for (const corp of priorityCorps) {
    const cfp = fpCorp(corp);
    const att = attachByCorpFp.get(cfp);
    const ml = loaderByCorpFp.get(cfp);
    if (!att || !ml || att.tranches.length !== ml.eligible.length || att.stateKind !== ml.stateKind || att.unavailable) {
      attachMismatch += 1; if (attachSamples.length < 5) attachSamples.push({ corpFp: cfp, attTranches: att?.tranches.length, mlEligible: ml?.eligible.length, attState: att?.stateKind, mlState: ml?.stateKind });
    }
    const groupKeys = new Set(rows.filter((r) => r.corp_code === corp && PRIORITY.includes(groupIdByMember.get(r.id)))
      .map((m) => fpTkey(m.corp_code, m.bond_kind, m.round_no, m.round_instance ?? 1)));
    const consumedGroup = (att?.tranches ?? []).filter((t) => groupKeys.has(t.keyFp));
    if (consumedGroup.length > 0) { attachMismatch += 1; if (attachSamples.length < 5) attachSamples.push({ corpFp: cfp, reason: "held group row appeared in telegram attach" }); }
  }
  checks.telegramAttachMatchesLoaderAndConsumesHeldZero = attachMismatch === 0;
  details.telegramAttach = { priorityCorps: priorityCorps.length, mismatch: attachMismatch, samples: attachSamples };

  // ── 7) overall dataset: confirmed / held / not-consumed + unresolved consumption = 0 ──
  const priorA01 = JSON.parse(readFileSync(PRIOR_A01, "utf8"));
  const priorEligibleFps = new Set();
  for (const g of priorA01.groups ?? []) for (const f of g?.newRule?.eligibleFingerprints ?? []) priorEligibleFps.add(f);
  const gateEligible = gateRows.filter((g) => g.eligible);
  const gateHeld = gateRows.filter((g) => !g.eligible);
  const sumOut = (list) => list.reduce((s, g) => s + (g.outstandingAmount === null ? 0n : BigInt(g.outstandingAmount)), 0n);
  const overallConfirmed = sumOut(gateEligible);
  const overallHeld = sumOut(gateHeld);
  const unresolvedHeldRows = gateHeld.filter((g) => ["UNRESOLVED", "SAME_OBLIGATION"].includes(g.economicDecision ?? ""));
  const unresolvedConfirmedRows = gateEligible.filter((g) => ["UNRESOLVED", "SAME_OBLIGATION"].includes(g.economicDecision ?? ""));
  // rows eligible under the prior (removed) OR rule but now held = impact of this minimal correction
  const previouslyEligibleNowHeld = gateHeld.filter((g) => priorEligibleFps.has(g.memberFp));
  const previouslyEligibleNowHeldSum = sumOut(previouslyEligibleNowHeld);
  // new eligible rows must be a subset of prior eligible (no new consumption created)
  const newEligibleNotPrior = gateEligible.filter((g) => g.economicDecision === "DISTINCT_OBLIGATION" && !priorEligibleFps.has(g.memberFp));
  // actual ledger summary (readLedgerOutstandingForCorp across all corps) aggregate
  let ledgerBalanceSum = 0n; let ledgerHeldCount = 0; let ledgerEligibleBondCount = 0;
  for (const ls of consumed.ledgerSummary) {
    if (ls.present) { ledgerBalanceSum += BigInt(ls.balance ?? 0); ledgerHeldCount += Number(ls.heldCount ?? 0); ledgerEligibleBondCount += Number(ls.bondCount ?? 0); }
  }
  // overhang aggregate (actual readVerifiedOverhangByCorp)
  let overhangBalanceSum = 0n; let overhangHeldCount = 0; let overhangEligibleCount = 0; let overhangTrancheCount = 0;
  for (const ov of consumed.overhang) {
    overhangBalanceSum += BigInt(ov.balance ?? 0); overhangHeldCount += Number(ov.heldCount ?? 0); overhangEligibleCount += Number(ov.eligibleCount ?? 0); overhangTrancheCount += Number(ov.tranches ?? 0);
  }
  // actual main loader aggregate
  let loaderEligibleSum = 0n; let loaderEligibleCount = 0; let loaderHeldCount = 0;
  for (const ml of consumed.mainLoader) {
    loaderEligibleSum += ml.eligible.reduce((s, e) => s + (e.outstandingAmount === null ? 0n : BigInt(e.outstandingAmount)), 0n);
    loaderEligibleCount += ml.eligible.length; loaderHeldCount += ml.heldCount;
  }
  // API aggregate: sum of public detail ledgerBonds across the 8 corp detail responses (corp-level; includes other rounds of the corp)
  metrics.overall = {
    candidateRows: rows.length,
    duplicateGroups: dupGroups.length,
    jsGate: { eligibleRows: gateEligible.length, heldRows: gateHeld.length, confirmedOutstanding: overallConfirmed.toString(), confirmedOutstandingEok: eok(overallConfirmed), heldOutstanding: overallHeld.toString(), heldOutstandingEok: eok(overallHeld), unresolvedOrSameHeldRows: unresolvedHeldRows.length, unresolvedOrSameHeldOutstanding: sumOut(unresolvedHeldRows).toString(), unresolvedOrSameConfirmedRows: unresolvedConfirmedRows.length, unresolvedOrSameConfirmedOutstanding: sumOut(unresolvedConfirmedRows).toString() },
    mainLoader: { eligibleRows: loaderEligibleCount, heldRows: loaderHeldCount, confirmedOutstanding: loaderEligibleSum.toString(), confirmedOutstandingEok: eok(loaderEligibleSum) },
    ledgerSummary: { corps: consumed.ledgerSummary.length, eligibleBonds: ledgerEligibleBondCount, heldRows: ledgerHeldCount, confirmedOutstanding: ledgerBalanceSum.toString(), confirmedOutstandingEok: eok(ledgerBalanceSum) },
    overhangSummary: { corps: consumed.overhang.length, eligibleRows: overhangEligibleCount, positivelyBalancedTranches: overhangTrancheCount, heldRows: overhangHeldCount, confirmedOutstanding: overhangBalanceSum.toString(), confirmedOutstandingEok: eok(overhangBalanceSum) },
    priorRuleImpact: { previouslyEligibleNowHeldRows: previouslyEligibleNowHeld.length, previouslyEligibleNowHeldOutstanding: previouslyEligibleNowHeldSum.toString(), previouslyEligibleNowHeldOutstandingEok: eok(previouslyEligibleNowHeldSum), newEligibleNotPriorCount: newEligibleNotPrior.length },
    unresolvedConfirmedConsumptionKrw: sumOut(unresolvedConfirmedRows).toString(),
    unresolvedConfirmedConsumptionAllowed: false,
  };
  checks.overall_mainLoaderEqualsJsGate = loaderEligibleCount === gateEligible.length && loaderHeldCount === gateHeld.length && loaderEligibleSum === overallConfirmed;
  checks.overall_ledgerSummaryEqualsJsGate = ledgerBalanceSum === overallConfirmed && ledgerEligibleBondCount === gateEligible.length && ledgerHeldCount === gateHeld.length;
  checks.overall_overhangMatchesLedgerSummary = overhangBalanceSum === overallConfirmed && overhangEligibleCount === gateEligible.length && overhangHeldCount === gateHeld.length;
  checks.overall_unresolvedConfirmedConsumptionKrwZero = sumOut(unresolvedConfirmedRows) === 0n;
  checks.overall_noNewConfirmedConsumptionFromCorrection = newEligibleNotPrior.length === 0;
  checks.overall_heldRowsPreservedNotDeleted = gateHeld.length === rows.length - gateEligible.length && rows.length === consumed.gateAll.rowCount;

  await admin.end();
} catch (e) {
  report.error = String(e.stack ?? e).slice(0, 2500);
} finally {
  if (server) {
    try { server.kill("SIGTERM"); } catch { /* ignore */ }
    await new Promise((res) => setTimeout(res, 1200));
    try { server.kill("SIGKILL"); } catch { /* ignore */ }
  }
  try {
    if (existsSync(egressLog)) {
      const lines = readFileSync(egressLog, "utf8").split("\n").filter(Boolean);
      report.details.egressBlockedAttempts = lines.length;
      unlinkSync(egressLog);
    } else report.details.egressBlockedAttempts = 0;
  } catch { /* ignore */ }
  try { if (childOutFile && existsSync(childOutFile)) unlinkSync(childOutFile); } catch { /* ignore */ }
  if (cluster) {
    const d = disposeEphemeralCluster(cluster);
    report.details.clusterDisposal = { disposed: d.disposed, reason: d.reason ?? null, clusterDirRemoved: d.record?.clusterDirRemoved ?? null };
  }
}
report.allPassed = !report.error && Object.values(report.checks).length > 0 && Object.values(report.checks).every(Boolean);
mkdirSync(path.dirname(OUT), { recursive: true });
writeFileSync(OUT, JSON.stringify(report, null, 1));
console.log(JSON.stringify({ allPassed: report.allPassed, checks: report.checks, metrics: report.metrics, error: report.error ?? null, disposal: report.details?.clusterDisposal ?? null, egressBlocked: report.details?.egressBlockedAttempts ?? null }, null, 1));
process.exit(report.allPassed ? 0 : 1);
