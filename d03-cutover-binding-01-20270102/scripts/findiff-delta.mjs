/**
 * FIN-DIFF delta vs 95f2b5da — same preserved 2027-01-01 12:57 dump, same 2,003 candidate rows / 842 corps.
 * Runs BOTH the prior candidate (95f2b5da, old non-instance event matching SQL) and the new candidate
 * (EXT-PCS-B01 strict instance-bound SQL + fail-closed JS) against their own built dist modules.
 */
import { spawnSync } from "node:child_process";
import { readFileSync, writeFileSync, unlinkSync, existsSync } from "node:fs";
import { createHash } from "node:crypto";
import { createEphemeralCluster, disposeEphemeralCluster, manifestEnv, PG_LIB_DIR, loadPg } from "./closeout-db-guard.mjs";

const DUMP = "/workspace/downloads/d03-prod-db-readonly-dump-20270101/dart-prod-readonly-20270101.dump";
const STAGE = "/workspace/.tmp/d03_pcs_stage";
const PRIOR_DIR = `${STAGE}/wt_prior`;
const NEW_DIR = `${STAGE}/wt`;
const CONSUMER = `${STAGE}/scripts/pcs-consumer.mjs`;
const EGRESS_GUARD = `${STAGE}/scripts/closeout-egress-guard.mjs`;
const NODE = "/workspace/.node/bin/node";
const TODAY = "2027-01-01";
const pgEnv = { ...process.env, LD_LIBRARY_PATH: `${PG_LIB_DIR}:/usr/lib/x86_64-linux-gnu` };
const sha = (v) => createHash("sha256").update(Buffer.isBuffer(v) ? v : typeof v === "string" ? v : JSON.stringify(v)).digest("hex");
const fp = (v) => sha(v).slice(0, 16);
const fpCorp = (c) => fp(`corp:${c}`);
const fpTkey = (corp, kind, roundNo, inst) => fp(`tkey:${corp}|${kind}|${roundNo}|${inst}`);

// prior candidate SQL (verbatim from 95f2b5da A1)
const PRIOR_EW_SQL = `(select count(*) from company_capital_events e
              where e.corp_code = t.corp_code
                and (e.tranche_key = t.bond_kind || ':' || t.round_no
                  or (coalesce(t.round_instance, 1) > 1 and e.tranche_key = t.bond_kind || ':' || t.round_no || '#' || t.round_instance))
                and e.event_type = 'issuance' and e.status = 'settled')::int as ew_settled_issuance_events,
            (select count(*) from company_capital_events e
              where e.corp_code = t.corp_code
                and (e.tranche_key = t.bond_kind || ':' || t.round_no
                  or (coalesce(t.round_instance, 1) > 1 and e.tranche_key = t.bond_kind || ':' || t.round_no || '#' || t.round_instance))
                and e.event_type = 'withdrawal')::int as ew_withdrawal_events`;

const out = { schema: "d03-pcs-findiff-delta-v1", executedAt: new Date().toISOString(), today: TODAY, dumpSha256: sha(readFileSync(DUMP)), checks: {} };
let cluster = null;
const tmpFiles = [];
let failed = false;
try {
  const newStore = await import(`${NEW_DIR}/artifacts/api-server/dist/dart-bot/capital-ledger-store.mjs`);
  const NEW_EW_SQL = newStore.ECONOMIC_IDENTITY_ESTABLISHMENT_SQL_COLUMNS;
  if (!NEW_EW_SQL || NEW_EW_SQL === PRIOR_EW_SQL) throw new Error("new EW SQL missing or identical to prior");

  cluster = await createEphemeralCluster({ runId: "pcsfd01", purpose: "D03-PCS FIN-DIFF delta vs 95f2b5da" });
  const dbName = `dart_closeout_${cluster.runId}`;
  out.cluster = { runId: cluster.runId, clusterSystemId: cluster.clusterSystemId, port: cluster.port, pgVersion: cluster.pgVersion };
  const rr = spawnSync("/usr/bin/pg_restore", ["-h", cluster.runDir, "-p", String(cluster.port), "-U", "postgres", "-d", dbName, "--no-owner", "--no-privileges", DUMP], { encoding: "utf8", env: pgEnv, timeout: 280000, maxBuffer: 32 * 1024 * 1024 });
  if (rr.status !== 0) throw new Error("restore failed: " + (rr.stderr ?? "").slice(-500));
  const ownSql = `DO $$ DECLARE r record; BEGIN
    FOR r IN SELECT tablename FROM pg_tables WHERE schemaname='public' LOOP EXECUTE format('ALTER TABLE public.%I OWNER TO ${cluster.role}', r.tablename); END LOOP;
    FOR r IN SELECT sequencename FROM pg_sequences WHERE schemaname='public' LOOP EXECUTE format('ALTER SEQUENCE public.%I OWNER TO ${cluster.role}', r.sequencename); END LOOP;
    FOR r IN SELECT p.oid::regprocedure::text AS sig, p.prokind FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='public' LOOP
      IF r.prokind='f' THEN EXECUTE format('ALTER FUNCTION %s OWNER TO ${cluster.role}', r.sig);
      ELSIF r.prokind='p' THEN EXECUTE format('ALTER PROCEDURE %s OWNER TO ${cluster.role}', r.sig); END IF;
    END LOOP;
  END $$;`;
  spawnSync("/usr/bin/psql", ["-X", "-q", "-v", "ON_ERROR_STOP=1", "-h", cluster.runDir, "-p", String(cluster.port), "-U", "postgres", "-d", dbName, "-c", ownSql], { encoding: "utf8", env: pgEnv, timeout: 120000 });
  spawnSync("/usr/bin/psql", ["-X", "-q", "-v", "ON_ERROR_STOP=1", "-h", cluster.runDir, "-p", String(cluster.port), "-U", "postgres", "-d", dbName, "-c", `GRANT USAGE, CREATE ON SCHEMA public TO ${cluster.role}; GRANT ALL PRIVILEGES ON DATABASE ${dbName} TO ${cluster.role};`], { encoding: "utf8", env: pgEnv });

  const pg = await loadPg();
  const pwP = readFileSync(cluster.postgresPasswordFile, "utf8").trim();
  const client = new pg.Client({ connectionString: `postgresql://postgres:${encodeURIComponent(pwP)}@127.0.0.1:${cluster.port}/${dbName}` });
  await client.connect();
  const all = async (sql, params) => (await client.query(sql, params)).rows;

  const rowQuery = (ewSql) => `
    select t.id, t.corp_code, t.bond_kind, t.round_no, t.round_instance,
           to_char(t.issue_date,'YYYY-MM-DD') as issue_date, t.issued_amount::text as issued_amount,
           t.outstanding_amount::text as outstanding_amount, t.potential_shares::text as potential_shares,
           t.verification_status, t.status as tranche_status, t.source_receipt_no,
           d.id as ew_disclosure_id, d.receipt_no as ew_receipt_no, d.title as ew_title,
           d.corp_code as ew_corp_code, d.is_chain_latest as ew_is_chain_latest, d.chain_root_id as ew_chain_root_id,
           d.confirmed_original_disclosure_id as ew_confirmed_original_id,
           ${ewSql}
      from company_bond_tranches t
      left join dart_disclosures d on d.receipt_no = t.source_receipt_no
     where coalesce(t.status,'active') not in ('matured','redeemed','withdrawn')
       and (t.outstanding_amount is null or t.outstanding_amount > 0)
       and t.bond_kind in ('CB','BW','EB','RCPS')
       and (t.maturity_date is null or t.maturity_date >= date '${TODAY}')
     order by t.corp_code, t.bond_kind, t.round_no, t.id`;
  const priorRows = await all(rowQuery(PRIOR_EW_SQL));
  const newRows = await all(rowQuery(NEW_EW_SQL));
  out.population = { priorRows: priorRows.length, newRows: newRows.length, priorCorps: new Set(priorRows.map((r) => r.corp_code)).size, newCorps: new Set(newRows.map((r) => r.corp_code)).size };
  if (priorRows.length !== newRows.length || priorRows.length !== 2003) throw new Error(`unexpected population ${priorRows.length}/${newRows.length}`);
  if (priorRows.some((r, i) => r.id !== newRows[i].id)) throw new Error("row id order differs");
  // count SQL differences (the B01 fix surface on real rows)
  const countDiff = [];
  for (let i = 0; i < priorRows.length; i += 1) {
    const a = priorRows[i], b = newRows[i];
    if (Number(a.ew_settled_issuance_events) !== Number(b.ew_settled_issuance_events) || Number(a.ew_withdrawal_events) !== Number(b.ew_withdrawal_events)) {
      countDiff.push({ memberFp: fp(`tranche:${a.id}`), corpFp: fpCorp(a.corp_code), keyFp: fpTkey(a.corp_code, a.bond_kind, a.round_no, a.round_instance),
        priorSettled: Number(a.ew_settled_issuance_events), newSettled: Number(b.ew_settled_issuance_events),
        priorWithdrawal: Number(a.ew_withdrawal_events), newWithdrawal: Number(b.ew_withdrawal_events) });
    }
  }
  out.sqlEventCountChanges = { rows: countDiff.length, detail: countDiff };

  const dbUrl = manifestEnv(cluster).DATABASE_URL;
  const runConsumer = (candDir, rows) => {
    const outFile = `${STAGE}/logs/_consumer_${candDir === NEW_DIR ? "new" : "prior"}_${Date.now()}.json`;
    tmpFiles.push(outFile);
    const corps = [...new Set(rows.map((r) => r.corp_code))];
    const req = JSON.stringify({ today: TODAY, rows, corps });
    const r = spawnSync(NODE, ["--import", `file://${EGRESS_GUARD}`, CONSUMER, outFile], {
      input: req, encoding: "utf8", timeout: 280000, maxBuffer: 64 * 1024 * 1024,
      env: { ...process.env, DATABASE_URL: dbUrl, NODE_ENV: "production", LOG_LEVEL: "silent", DART_TELEGRAM_TRANSPORT: "disabled", DART_TELEGRAM_DELIVERY_POLICY: "suppress", TELEGRAM_CHUNK_RETRY: "off", D03_CANDIDATE_DIR: candDir, D03_EGRESS_LOG: `${STAGE}/logs/_egress_${Date.now()}.jsonl`, D03_REHEARSAL_ROLE: "pcs-consumer" },
    });
    if (r.status !== 0) throw new Error(`consumer ${candDir} rc=${r.status}: ${(r.stderr ?? "").slice(-600)}`);
    const parsed = JSON.parse(readFileSync(outFile, "utf8"));
    if (parsed.fatal) throw new Error(`consumer fatal: ${parsed.fatal}`);
    return parsed;
  };
  const priorOut = runConsumer(PRIOR_DIR, priorRows);
  const newOut = runConsumer(NEW_DIR, newRows);

  const byId = (o) => new Map(o.gateAll.rows.map((r) => [r.id, r]));
  const mp = byId(priorOut), mn = byId(newOut);
  const sumOf = (rows) => rows.reduce((s, r) => s + (r.outstandingAmount === null ? 0n : BigInt(r.outstandingAmount)), 0n);
  const summarize = (o) => {
    const el = o.gateAll.rows.filter((r) => r.eligible); const hd = o.gateAll.rows.filter((r) => !r.eligible);
    let bal = 0n; for (const ls of o.ledgerSummary) if (ls.present) bal += BigInt(ls.balance ?? 0);
    return { eligibleRows: el.length, heldRows: hd.length, gateConfirmedOutstanding: sumOf(el).toString(), gateHeldOutstanding: sumOf(hd).toString(),
      ledgerSummaryBalance: bal.toString(), ledgerSummaryConfirmedTrue: o.ledgerSummary.filter((x) => x.balanceConfirmed === true).length,
      ledgerSummaryStatus: o.ledgerSummary.reduce((m, x) => { const k = x.present ? String(x.balanceStatus) : "absent"; m[k] = (m[k] ?? 0) + 1; return m; }, {}),
      loadErrors: o.loadErrors.length };
  };
  out.summaries = { priorCandidate_95f2b5da: summarize(priorOut), newCandidate_PCS_B01: summarize(newOut) };
  const priorEl = new Set([...mp.values()].filter((r) => r.eligible).map((r) => r.id));
  const newEl = new Set([...mn.values()].filter((r) => r.eligible).map((r) => r.id));
  const rowsChanged = [...mp.values()].filter((r) => (r.eligible !== mn.get(r.id).eligible) || r.statusBucket !== mn.get(r.id).statusBucket || JSON.stringify(r.reasonCodes) !== JSON.stringify(mn.get(r.id).reasonCodes));
  const priorToNewHeld = [...mp.values()].filter((r) => r.eligible && !mn.get(r.id).eligible);
  const newNotPrior = [...mn.values()].filter((r) => r.eligible && !mp.get(r.id).eligible);
  out.priorToNewChange = {
    rowsChanged: rowsChanged.length,
    previouslyEligibleNowHeldRows: priorToNewHeld.length,
    previouslyEligibleNowHeldAmount: sumOf(priorToNewHeld).toString(),
    newlyEligibleRows: newNotPrior.length,
    newlyEligibleAmount: sumOf(newNotPrior).toString(),
    samples: rowsChanged.slice(0, 50).map((r) => ({ memberFp: fp(`tranche:${r.id}`), corpFp: r.corpFp, keyFp: r.keyFp, prior: { eligible: r.eligible, statusBucket: r.statusBucket, economicDecision: r.economicDecision }, new: { eligible: mn.get(r.id).eligible, statusBucket: mn.get(r.id).statusBucket, economicDecision: mn.get(r.id).economicDecision } })),
  };
  // per-corp summary comparison
  const lsBy = (o) => new Map(o.ledgerSummary.map((x) => [x.corpFp, x]));
  const lp = lsBy(priorOut), ln = lsBy(newOut);
  const corpFps = [...new Set(newOut.gateAll.rows.map((r) => r.corpFp))].sort();
  const perCorpDiff = [];
  for (const cfp of corpFps) {
    const a = lp.get(cfp), b = ln.get(cfp);
    const pa = a?.present ? BigInt(a.balance ?? 0) : 0n, nb = b?.present ? BigInt(b.balance ?? 0) : 0n;
    if (pa !== nb || (a?.heldCount ?? 0) !== (b?.heldCount ?? 0) || a?.balanceStatus !== b?.balanceStatus) {
      perCorpDiff.push({ corpFp: cfp, priorBalance: pa.toString(), newBalance: nb.toString(), priorHeld: a?.heldCount ?? 0, newHeld: b?.heldCount ?? 0, priorStatus: a?.balanceStatus ?? "absent", newStatus: b?.balanceStatus ?? "absent" });
    }
  }
  out.perCorp = { corps: corpFps.length, changedCorps: perCorpDiff.length, sha256: sha(JSON.stringify(corpFps)), perCorpTableSha256: sha(JSON.stringify(priorOut.ledgerSummary.map((x) => ({ corpFp: x.corpFp, balance: x.balance, status: x.balanceStatus, held: x.heldCount, confirmed: x.balanceConfirmed })))), diff: perCorpDiff };
  // duplicate groups preservation (21 groups / 42 members)
  const grpKey = new Map(); for (const r of priorRows) { const k = `${r.corp_code}|${r.bond_kind}|${r.round_no}`; (grpKey.get(k) ?? grpKey.set(k, []).get(k)).push(r.id); }
  const dupGrp = [...grpKey.entries()].filter(([, v]) => v.length > 1);
  const dupIds = new Set(dupGrp.flatMap(([, v]) => v));
  out.groups = { duplicateGroups: dupGrp.length, members: dupIds.size,
    allHeldPrior: [...dupIds].every((id) => !priorEl.has(id)), allHeldNew: [...dupIds].every((id) => !newEl.has(id)),
    heldOutstandingPrior: sumOf([...mp.values()].filter((r) => dupIds.has(r.id))).toString(),
    heldOutstandingNew: sumOf([...mn.values()].filter((r) => dupIds.has(r.id))).toString() };
  // unchanged eligible set & amount checks
  out.checks = {
    population2003: priorRows.length === 2003 && newRows.length === 2003,
    perCorp842: corpFps.length === 842,
    priorToNewRowsChangedZero: rowsChanged.length === 0,
    priorToNewConfirmedAmountDeltaZero: BigInt(out.summaries.priorCandidate_95f2b5da.gateConfirmedOutstanding) === BigInt(out.summaries.newCandidate_PCS_B01.gateConfirmedOutstanding),
    existingAuditEligible1755Held248: out.summaries.newCandidate_PCS_B01.eligibleRows === 1755 && out.summaries.newCandidate_PCS_B01.heldRows === 248,
    existingAuditConfirmed44315070069675: out.summaries.newCandidate_PCS_B01.gateConfirmedOutstanding === "44315070069675",
    duplicateGroups21Members42Held: dupGrp.length === 21 && dupIds.size === 42 && out.groups.allHeldNew,
    consumersNoLoadErrors: priorOut.loadErrors.length === 0 && newOut.loadErrors.length === 0,
  };
  await client.end();
} catch (e) {
  failed = true;
  out.error = String(e.stack ?? e).slice(0, 2500);
} finally {
  for (const f of tmpFiles) { try { if (existsSync(f)) unlinkSync(f); } catch { /* */ } }
  if (cluster) { const d = disposeEphemeralCluster(cluster); out.disposal = { disposed: d.disposed, reason: d.reason ?? null }; }
}
out.allPassed = !failed && Object.values(out.checks).every(Boolean);
writeFileSync(`${STAGE}/logs/findiff-delta.json`, JSON.stringify(out, null, 1));
console.log(JSON.stringify({ allPassed: out.allPassed, checks: out.checks, summaries: out.summaries, population: out.population, priorToNewChange: { rowsChanged: out.priorToNewChange?.rowsChanged, amount: out.priorToNewChange?.previouslyEligibleNowHeldAmount, newly: out.priorToNewChange?.newlyEligibleRows }, sqlCountRows: out.sqlEventCountChanges?.rows, disposal: out.disposal, error: out.error ?? null }, null, 1));
process.exit(out.allPassed ? 0 : 1);
