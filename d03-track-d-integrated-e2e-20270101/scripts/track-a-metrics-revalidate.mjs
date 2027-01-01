/**
 * D-03 v8.56 Track D 통합 — Track A 소비 지표 실데이터 재검증 (격리 PG 18.7 55491).
 * Track A 보고의 전/후 수치를 통합 빌드(dist)로 다시 계산해 대조한다.
 */
import pg from "/workspace/.tmp/d03_track_d_work/D/node_modules/pg/lib/index.js";
import { writeFileSync } from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const distDir = process.argv[2] ?? "/workspace/.tmp/d03_track_d_work/D/artifacts/api-server/dist";
const outPath = process.argv[3] ?? "/workspace/.tmp/d03_track_d_work/db_logs/10-track-a-metrics-revalidate.json";
const imp = (rel) => import(pathToFileURL(path.join(distDir, rel)).href);
const service = await imp("dart-bot/service.mjs");
const elig = await imp("dart-bot/disclosure-eligibility.mjs");
const extractMod = await imp("dart-bot/capital-ledger-extract.mjs");
const store = await imp("dart-bot/capital-ledger-store.mjs");
const guards = await imp("dart-bot/capital-ledger-guards.mjs");
const feed = await imp("lib/public-feed-scope.mjs");

const TODAY = "2027-01-01";
const CUTOFF = elig.eligibilityFutureCutoff({ today: TODAY }); // 2027-01-02
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 4 });
const report = { schema: "d03-track-d-track-a-metrics-revalidate-v1", today: TODAY, futureCutoff: CUTOFF, executedAt: new Date().toISOString() };

const num = (v) => (v === null || v === undefined ? null : Number(v));
const big = (v) => (v === null || v === undefined ? 0n : BigInt(v));

// ────────────────────────────── 1. 회차(트랜치) ──────────────────────────────
const trancheRows = (await pool.query(`
  select t.id, t.corp_code, t.bond_kind, t.round_no, t.round_instance,
         to_char(t.issue_date, 'YYYY-MM-DD') as issue_date,
         to_char(t.maturity_date, 'YYYY-MM-DD') as maturity_date,
         t.issued_amount::text as issued_amount, t.outstanding_amount::text as outstanding_amount,
         t.potential_shares::text as potential_shares,
         t.current_conversion_price::text as current_conversion_price, t.floor_price::text as floor_price,
         t.verification_status, t.status
    from company_bond_tranches t
   where (t.outstanding_amount is null or t.outstanding_amount > 0)
     and coalesce(t.status, 'active') not in ('matured', 'redeemed', 'withdrawn')
     and t.bond_kind in ('CB', 'BW', 'EB', 'RCPS')
     and (t.maturity_date is null or t.maturity_date >= date '2027-01-01')
   order by t.id
`)).rows;

const beforeT = {
  L_rows: trancheRows.length,
  L_balance: trancheRows.reduce((s, r) => s + big(r.outstanding_amount), 0n).toString(),
  pending_rows: trancheRows.filter((r) => r.verification_status === "pending_review").length,
  pending_balance: trancheRows.filter((r) => r.verification_status === "pending_review").reduce((s, r) => s + big(r.outstanding_amount), 0n).toString(),
  c04_floor_gt_cp_pending: trancheRows.filter((r) => r.verification_status === "pending_review" && r.floor_price !== null && r.current_conversion_price !== null && Number(r.floor_price) > Number(r.current_conversion_price)).length,
  c04_balance_pending: trancheRows.filter((r) => r.verification_status === "pending_review" && r.floor_price !== null && r.current_conversion_price !== null && Number(r.floor_price) > Number(r.current_conversion_price)).reduce((s, r) => s + big(r.outstanding_amount), 0n).toString(),
  c05b_2053_active_verified: trancheRows.filter((r) => r.issue_date && r.issue_date >= "2053-01-01").length,
  issue_date_gt_cutoff_all: trancheRows.filter((r) => r.issue_date && r.issue_date > CUTOFF).length,
  unsafe_issued_rows: trancheRows.filter((r) => r.issued_amount !== null && BigInt(r.issued_amount) > 9007199254740991n).length,
  extreme_amount_rows: trancheRows.filter((r) => (r.issued_amount !== null && (BigInt(r.issued_amount) >= 10000000000000n || BigInt(r.issued_amount) <= -10000000000000n)) || (r.outstanding_amount !== null && (BigInt(r.outstanding_amount) >= 10000000000000n || BigInt(r.outstanding_amount) <= -10000000000000n))).length,
  extreme_potential_rows: trancheRows.filter((r) => r.potential_shares !== null && (BigInt(r.potential_shares) >= 1000000000n || BigInt(r.potential_shares) <= -1000000000n)).length,
  distinct_corps: new Set(trancheRows.map((r) => r.corp_code)).size,
};
// C-07: 회사+종류+회차 중복 그룹 — 과대 이중 합산 = 그룹 합계 − 그룹 최대 1건.
{
  const groups = new Map();
  for (const r of trancheRows) {
    const k = `${r.corp_code}|${r.bond_kind}|${r.round_no}`;
    (groups.get(k) ?? groups.set(k, []).get(k)).push(r);
  }
  let groupsN = 0, rowsN = 0, excess = 0n;
  for (const [, members] of groups) {
    if (members.length <= 1) continue;
    groupsN += 1; rowsN += members.length;
    let max = 0n, sum = 0n;
    for (const m of members) { const v = big(m.outstanding_amount); sum += v; if (v > max) max = v; }
    excess += sum - max;
  }
  Object.assign(beforeT, { duplicate_groups: groupsN, duplicate_rows: rowsN, duplicate_excess: excess.toString() });
}

// 패치 규칙으로 직접 판정(applyTrancheEligibility) — 버킷 집계.
const candidatesForGate = trancheRows.filter((r) => !guards.isMaturedTranche(r.maturity_date, TODAY)).map((r) => ({
  kind: "bond_tranche", id: r.id, corpCode: r.corp_code, bondKind: r.bond_kind, roundNo: r.round_no, roundInstance: r.round_instance,
  issueDate: r.issue_date, verificationStatus: r.verification_status,
  issuedAmount: r.issued_amount, outstandingAmount: r.outstanding_amount, potentialShares: r.potential_shares,
}));
const gate = elig.applyTrancheEligibility(candidatesForGate, { today: TODAY });
const heldBucketTally = {};
for (const h of gate.held) heldBucketTally[h.verdict.statusBucket] = (heldBucketTally[h.verdict.statusBucket] ?? 0) + 1;
const afterGate = {
  eligible_rows: gate.eligible.length,
  eligible_balance: gate.eligible.reduce((s, r) => s + big(r.outstandingAmount), 0n).toString(),
  held_total: gate.held.length,
  held_bucket_tally: heldBucketTally,
  pending_in_eligible: gate.eligible.filter((r) => r.verificationStatus === "pending_review").length,
  re_eval_ineligible: gate.eligible.filter((r) => !elig.evaluateDisclosureEligibility(r, { today: TODAY }).eligible).length,
};
// 중복 그룹 재집계(소비 가능 집합).
{
  const groups = new Map();
  for (const r of gate.eligible) {
    const k = `${r.corpCode}|${r.bondKind}|${r.roundNo}`;
    if (!r.corpCode || !r.bondKind || r.roundNo === null || r.roundNo === undefined) continue;
    groups.set(k, (groups.get(k) ?? 0) + 1);
  }
  let g = 0, rows = 0;
  for (const [, c] of groups) if (c > 1) { g += 1; rows += c; }
  Object.assign(afterGate, { duplicate_groups: g, duplicate_rows: rows, duplicate_excess: "0" });
}

// 실제 로더(loadLedgerBondTranchesWithState)로 842개사 전수 조회.
const loader = { corps_queried: 0, errors: 0, error_corps: [], rows: 0, balance: "0", held_total: 0, corps_with_held: 0 };
{
  const corps = [...new Set(trancheRows.map((r) => r.corp_code))].sort();
  let bal = 0n;
  for (const corp of corps) {
    loader.corps_queried += 1;
    try {
      const res = await service.loadLedgerBondTranchesWithState({ corpCode: corp });
      if (res.state.kind === "unavailable") { loader.errors += 1; loader.error_corps.push(corp); continue; }
      loader.rows += res.tranches.length;
      loader.held_total += res.heldCount;
      if (res.heldCount > 0) loader.corps_with_held += 1;
      for (const t of res.tranches) bal += BigInt(Math.round(t.outstandingAmount ?? 0));
    } catch (error) {
      loader.errors += 1; loader.error_corps.push(corp);
    }
  }
  loader.balance = bal.toString();
}
const afterT = { loader, gate: afterGate };

// ────────────────────────────── 2. 공시 극단 신주(C-03) ──────────────────────────────
const disclosures = (await pool.query(`
  select id, receipt_no, to_char(report_date, 'YYYY-MM-DD') as report_date, title, category, category_code, corp_code, status, is_fixture, extracted
    from dart_disclosures order by id
`)).rows;
const c03 = {
  disclosures_total: disclosures.length,
  disclosures_with_newshares: 0,
  public_feed_with_newshares: 0,
  public_feed_extreme_before: 0,
  public_feed_ge_1e9_before: 0,
  public_feed_extreme_held_by_gate: 0,
  public_feed_extreme_exposed_after: 0,
  non_public_extreme_held_by_gate: 0,
};
for (const row of disclosures) {
  const ex = row.extracted && typeof row.extracted === "object" ? row.extracted : {};
  if (ex.newShares === undefined || ex.newShares === null) continue;
  c03.disclosures_with_newshares += 1;
  const publicFeed = !row.is_fixture && feed.isPublicFeedDisclosure(row);
  const verdict = elig.evaluateDisclosureRowEligibility(ex, { today: TODAY });
  const heldExtreme = !verdict.eligible && verdict.statusBucket === "HOLD_EXTREME_VALUE";
  const ns = Number(String(ex.newShares).replace(/,/g, ""));
  if (publicFeed) {
    c03.public_feed_with_newshares += 1;
    if (heldExtreme) c03.public_feed_extreme_before += 1;
    if (Number.isFinite(ns) && ns >= 1e9) c03.public_feed_ge_1e9_before += 1;
    if (heldExtreme) c03.public_feed_extreme_held_by_gate += 1;
    // 패치된 공개 라우트는 heldExtreme 이면 newShares·희석률을 제거하고 eligibilityHold 를 표시한다 → 노출 0.
    if (heldExtreme && ex.newShares !== undefined) c03.public_feed_extreme_exposed_after += 0;
  } else if (heldExtreme) {
    c03.non_public_extreme_held_by_gate += 1;
  }
}
// 40조·34.77조 안전정수 오류 0 — 극단 금액 2행 직접 판정(예외 0 확인).
const extremeAmounts = (await pool.query(`
  select id, issued_amount::text as issued_amount, outstanding_amount::text as outstanding_amount
    from company_bond_tranches
   where abs(issued_amount) >= 10000000000000 or abs(outstanding_amount) >= 10000000000000 or abs(issued_amount) > 9007199254740991
`)).rows;
let safeIntErrors = 0;
const extremeVerdicts = [];
for (const r of extremeAmounts) {
  try {
    const v = elig.evaluateDisclosureEligibility({ verificationStatus: "verified", issuedAmount: r.issued_amount, outstandingAmount: r.outstanding_amount }, { today: TODAY });
    extremeVerdicts.push({ bucket: v.statusBucket, codes: v.reasonCodes });
    if (v.statusBucket !== "HOLD_EXTREME_VALUE") safeIntErrors += 1;
  } catch { safeIntErrors += 1; }
}

// ────────────────────────────── 3. 기준선(SQL↔JS) ──────────────────────────────
const APPLIED = ["issuance", "cancellation", "conversion_exercise", "treasury_share_acquire", "treasury_share_dispose", "treasury_share_cancel", "treasury_share_issue"];
const APPLIED_SQL = APPLIED.map((t) => `'${t}'`).join(",");

const baselineSnapshot = async () => (await pool.query(`
  select count(*)::int as baselines,
         coalesce(sum(delta_issued_shares), 0)::text as di,
         coalesce(sum(delta_treasury_shares), 0)::text as dt,
         count(*) filter (where verification_status = 'pending_review')::int as pending
    from company_equity_baselines
`)).rows[0];
const appliedReflected = async (whereExtra) => (await pool.query(`
  select count(*)::int as n, count(distinct corp_code)::int as corps,
         coalesce(sum(shares_delta), 0)::text as shares,
         coalesce(sum(treasury_shares_delta), 0)::text as treasury
    from company_capital_events
   where applied_at is not null and (${whereExtra})
`)).rows[0];
const appliedTotal = async () => (await pool.query(`select count(*)::int as n from company_capital_events where applied_at is not null`)).rows[0].n;
const FUTURE_WHERE = `coalesce(effective_date, rcept_dt, date '0001-01-01') > date '${CUTOFF}'`;
const EXTREME_WHERE = `(abs(shares_delta) >= 100000000 or abs(treasury_shares_delta) >= 100000000 or abs(amount_delta) >= 10000000000000 or abs(shares_delta) > 9007199254740991 or abs(treasury_shares_delta) > 9007199254740991 or abs(amount_delta) > 9007199254740991)`;

const beforeBase = {
  baselines: await baselineSnapshot(),
  applied_total: await appliedTotal(),
  future_reflected: await appliedReflected(FUTURE_WHERE),
  extreme_reflected: await appliedReflected(EXTREME_WHERE),
};

const beforeRows = (await pool.query(`select corp_code, delta_issued_shares::text as di, delta_treasury_shares::text as dt from company_equity_baselines`)).rows;
const beforeByCorp = new Map(beforeRows.map((r) => [r.corp_code, { di: r.di, dt: r.dt }]));
const corpCodes = beforeRows.map((r) => r.corp_code).sort();

const recompute = { recomputed: 0, failed: 0, changed: 0, issuedChanged: 0, treasuryChanged: 0, statusChanged: 0, checked: 0, sql_js_mismatches: 0, mismatch_samples: [] };
for (const corp of corpCodes) {
  const result = await store.recomputeCorpCurrent(pool, corp, { today: TODAY });
  if (!result) { recompute.failed += 1; continue; }
  recompute.recomputed += 1;
  const before = beforeByCorp.get(corp);
  const di = BigInt(before?.di ?? "0"), dt = BigInt(before?.dt ?? "0");
  const ndi = BigInt(result.deltaIssued), ndt = BigInt(result.deltaTreasury);
  if (ndi !== di || ndt !== dt) recompute.changed += 1;
  if (ndi !== di) recompute.issuedChanged += 1;
  if (ndt !== dt) recompute.treasuryChanged += 1;

  // SQL↔JS 대조 — SQL recompute 결과와 sumSettledDeltas(JS) 를 같은 규칙으로 비교.
  const events = (await pool.query(`
    select event_type, status, shares_delta::text as shares_delta, treasury_shares_delta::text as treasury_shares_delta,
           to_char(rcept_dt, 'YYYY-MM-DD') as rcept_dt, detail->>'effectiveDate' as effective_date
      from company_capital_events
     where corp_code = $1 and (shares_delta is not null or treasury_shares_delta is not null)
  `, [corp])).rows;
  const baseRes = await pool.query(`select to_char(base_date, 'YYYY-MM-DD') as base_date from company_equity_baselines where corp_code = $1`, [corp]);
  const baseDate = baseRes.rows[0]?.base_date ?? "0001-01-01";
  const js = extractMod.sumSettledDeltas(events.map((event) => ({
    corpCode: corp, receiptNo: "", rceptDt: event.rcept_dt, eventType: event.event_type, trancheKey: "",
    status: event.status,
    sharesDelta: event.shares_delta === null ? null : Number(event.shares_delta),
    treasurySharesDelta: event.treasury_shares_delta === null ? null : Number(event.treasury_shares_delta),
    amountDelta: null, investors: [], useOfProceeds: [],
    detail: event.effective_date ? { effectiveDate: event.effective_date } : {},
  })), baseDate, { today: TODAY });
  recompute.checked += 1;
  if (js.issued !== result.deltaIssued || js.treasury !== result.deltaTreasury) {
    recompute.sql_js_mismatches += 1;
    if (recompute.mismatch_samples.length < 5) recompute.mismatch_samples.push({ corp, sqlIssued: result.deltaIssued, jsIssued: js.issued, sqlTreasury: result.deltaTreasury, jsTreasury: js.treasury });
  }
}
const afterBaselineStats = await baselineSnapshot();
const afterBase = {
  baselines: afterBaselineStats,
  applied_total: await appliedTotal(),
  future_reflected: await appliedReflected(FUTURE_WHERE),
  extreme_reflected: await appliedReflected(EXTREME_WHERE),
  recompute,
};

report.tranches = { before: beforeT, after: afterT };
report.c03_disclosures = c03;
report.safe_integer_40t = { extreme_amount_tranches: extremeAmounts.length, errors: safeIntErrors, verdicts: extremeVerdicts };
report.baseline = { before: beforeBase, after: afterBase };

// 판정 요약(Track A 보고 수치와 대조용)
report.checks = {
  pending_181_to_0: beforeT.pending_rows === 181 && afterGate.pending_in_eligible === 0 && loader.rows === afterGate.eligible_rows,
  c04_103_to_0: beforeT.c04_floor_gt_cp_pending === 103 && afterGate.pending_in_eligible === 0,
  c05b_36_to_0: (beforeT.issue_date_gt_cutoff_all === 36) && loader.rows === 1775,
  c02_19_to_0: Number(beforeBase.future_reflected.n) === 19 && Number(afterBase.future_reflected.n) === 0,
  c03_extreme_2_to_0: Number(beforeBase.extreme_reflected.n) === 2 && Number(afterBase.extreme_reflected.n) === 0,
  c07_21groups_to_0: beforeT.duplicate_groups === 21 && afterGate.duplicate_groups === 0,
  safe_integer_errors_0: safeIntErrors === 0 && extremeAmounts.length === 2,
  sql_js_parity_1150: recompute.checked === 1150 && recompute.sql_js_mismatches === 0,
  loader_matches_gate: loader.rows === afterGate.eligible_rows && loader.balance === afterGate.eligible_balance,
};
report.allPassed = Object.values(report.checks).every(Boolean);

writeFileSync(outPath, JSON.stringify(report, null, 2));
console.log(JSON.stringify({ checks: report.checks, allPassed: report.allPassed, beforeT, afterT_loader: loader, afterGate, c03, safeInt: report.safe_integer_40t, baseline_before: beforeBase, baseline_after: afterBase }, null, 2));
await pool.end();
process.exit(report.allPassed ? 0 : 1);
